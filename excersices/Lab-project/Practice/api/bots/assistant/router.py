"""FastAPI router for unified assistant supervisor mapped through core.bot_router.build_bot_router."""

import uuid
from typing import Any

from fastapi import Request

from core.bot_router import ResumeRequest, build_bot_router


def _format_detail_row(row: Any) -> dict[str, str]:
    if isinstance(row, dict):
        return {"label": str(row.get("label", "")), "value": str(row.get("value", ""))}
    text = str(row)
    label, sep, rest = text.partition(" · ")
    return {"label": label, "value": rest} if sep else {"label": "Detail", "value": text}


def _normalize_interrupt(card: Any, intr_id: str | None) -> dict[str, Any]:
    """Normalize interrupts from any mounted sub-bot (Trip Buddy, NPS, Investment Committee)."""
    payload = dict(card) if isinstance(card, dict) else {"kind": "input", "title": str(card)}
    if payload.get("kind") == "approval":
        card_payload = payload.get("payload") or {}
        digest = str(card_payload.get("payload_hash") or payload.get("id") or intr_id or uuid.uuid4().hex)
        payload["id"] = digest
        raw_details = payload.get("details") or []
        payload["details"] = [_format_detail_row(row) for row in raw_details]
    else:
        payload["id"] = str(payload.get("id") or intr_id or uuid.uuid4().hex)
    return payload


def _translate_resume(req: ResumeRequest) -> dict[str, Any]:
    """Translate Help Bots UI ResumeValue into sub-bot resume payload."""
    action = req.resume.get("action")
    # Trip Buddy uses {"action": ...}; NPS & Investment Committee approvals use {"decision": ..., "payload_hash": ...}.
    if action == "approve" and len(req.interrupt_id) == 64:
        return {"decision": "approve", "payload_hash": req.interrupt_id}
    if action == "reject" and len(req.interrupt_id) == 64:
        return {"decision": "reject"}
    if action == "submit":
        return {"action": "submit", "values": dict(req.resume.get("values") or {}), **dict(req.resume.get("values") or {})}
    if action == "skip":
        return {"action": "skip"}
    return dict(req.resume)


def _get_assistant_graph(request: Request) -> Any:
    existing = getattr(request.app.state, "assistant_graph", None)
    if existing is not None:
        return existing

    from bots.assistant.graph import build_assistant_graph
    from bots.claimsense.store import PostgresClaimStore
    from bots.claimsense.store import create_schema as create_claims_schema
    from bots.doc_rag.router import build_live_doc_rag_service
    from bots.investment_committee.store import PostgresCommitteeStore
    from bots.investment_committee.store import create_schema as create_committee_schema
    from bots.nps_analyst import config as nps_config
    from bots.nps_analyst.store import PostgresRunStore, create_schema, make_engine, make_session_factory
    from core.llminfo import get_llm
    from core.users import SessionLocal, engine

    nps_engine = make_engine(nps_config.database_url())
    create_schema(nps_engine)
    create_committee_schema(engine)
    create_claims_schema(engine)

    _, rag_service = build_live_doc_rag_service()
    graph = build_assistant_graph(
        llm=get_llm(max_tokens=700),
        nps_store=PostgresRunStore(make_session_factory(nps_engine)),
        rag_service=rag_service,
        committee_store=PostgresCommitteeStore(SessionLocal),
        claim_store=PostgresClaimStore(SessionLocal),
        checkpointer=getattr(request.app.state, "checkpointer", None),
        store=getattr(request.app.state, "store", None),
    )
    request.app.state.assistant_graph = graph
    return graph


router = build_bot_router(
    _get_assistant_graph,
    normalize_interrupt=_normalize_interrupt,
    translate_resume=_translate_resume,
)
