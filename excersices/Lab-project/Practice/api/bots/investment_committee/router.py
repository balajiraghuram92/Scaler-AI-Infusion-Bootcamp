"""FastAPI router for investment-committee mapped through core.bot_router.build_bot_router."""

import uuid
from typing import Any

from fastapi import Request

from core.bot_router import ResumeRequest, build_bot_router


def _normalize_interrupt(card: Any, intr_id: str | None) -> dict[str, Any]:
    payload = dict(card) if isinstance(card, dict) else {"kind": "approval", "title": str(card)}
    card_payload = payload.get("payload") or {}
    payload["id"] = str(card_payload.get("payload_hash") or intr_id or uuid.uuid4().hex)
    return payload


def _translate_resume(req: ResumeRequest) -> dict[str, Any]:
    action = req.resume.get("action")
    if action == "approve":
        return {"decision": "approve", "payload_hash": req.interrupt_id}
    if action == "reject":
        return {"decision": "reject"}
    return dict(req.resume)


def _get_committee_graph(request: Request) -> Any:
    existing = getattr(request.app.state, "committee_graph", None)
    if existing is not None:
        return existing

    from bots.investment_committee.graph import build_committee_graph
    from bots.investment_committee.store import PostgresCommitteeStore, create_schema
    from core.llminfo import get_llm
    from core.users import SessionLocal, engine

    create_schema(engine)
    store = PostgresCommitteeStore(SessionLocal)
    graph = build_committee_graph(get_llm(max_tokens=700), store)
    request.app.state.committee_graph = graph
    return graph


router = build_bot_router(
    _get_committee_graph,
    normalize_interrupt=_normalize_interrupt,
    translate_resume=_translate_resume,
)
