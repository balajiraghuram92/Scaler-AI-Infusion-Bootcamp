"""Thin Help Bots platform adapter mounting standalone P3 NPS Analyst into `/api/bots/nps-analyst`."""

import sys
import uuid
from pathlib import Path
from typing import Any

from fastapi import Request

from core.bot_router import ResumeRequest, build_bot_router

P3_ROOT = Path(__file__).resolve().parents[5] / "Capstone-Practice" / "p03-nps-analyst"


def _format_detail_row(row: Any) -> dict[str, str]:
    if isinstance(row, dict):
        return {"label": str(row.get("label", "")), "value": str(row.get("value", ""))}
    text = str(row)
    label, sep, rest = text.partition(" · ")
    return {"label": label, "value": rest} if sep else {"label": "Callback", "value": text}


def _normalize_interrupt(card: Any, intr_id: str | None) -> dict[str, Any]:
    """Adapt P3 interrupt card schema to Help Bots React UI types, binding id = payload_hash on approvals."""
    payload = dict(card) if isinstance(card, dict) else {"kind": "input", "title": str(card)}
    if payload.get("kind") == "approval":
        card_payload = payload.get("payload") or {}
        digest = str(card_payload.get("payload_hash") or intr_id or uuid.uuid4().hex)
        payload["id"] = digest
        raw_details = payload.get("details") or []
        payload["details"] = [_format_detail_row(row) for row in raw_details]
    else:
        payload["id"] = str(intr_id or uuid.uuid4().hex)
    return payload


def _translate_resume(req: ResumeRequest) -> dict[str, Any]:
    """Translate Help Bots UI ResumeValue into P3 `settings` / `callback_approval` payloads."""
    action = req.resume.get("action")
    if action == "submit":
        return dict(req.resume.get("values") or {})
    if action == "skip":
        return {"action": "skip"}
    if action == "approve":
        return {"decision": "approve", "payload_hash": req.interrupt_id}
    if action == "reject":
        return {"decision": "reject"}
    return dict(req.resume)


def _get_nps_graph(request: Request) -> Any:
    """Return cached or injected `nps_graph` lazily, with zero import-time side effects."""
    existing = getattr(request.app.state, "nps_graph", None)
    if existing is not None:
        return existing

    p3_str = str(P3_ROOT)
    if p3_str not in sys.path:
        sys.path.insert(0, p3_str)

    from app import config
    from app.core.llminfo import get_llm
    from app.graph import build_graph
    from app.store import PostgresRunStore, create_schema, make_engine, make_session_factory

    engine = make_engine(config.database_url())
    create_schema(engine)
    model = get_llm(max_tokens=500)
    writer_model = get_llm(max_tokens=1500)
    graph = build_graph(model, PostgresRunStore(make_session_factory(engine)), writer_model=writer_model)
    request.app.state.nps_graph = graph
    return graph


router = build_bot_router(
    _get_nps_graph,
    normalize_interrupt=_normalize_interrupt,
    translate_resume=_translate_resume,
)
