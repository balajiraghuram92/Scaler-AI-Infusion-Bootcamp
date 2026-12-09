"""FastAPI router for claimsense with role checks derived strictly from Depends(get_current_user)."""

import uuid
from typing import Any

from fastapi import Depends, Request

from bots.claimsense.auth import require_reviewer, role_for_user
from core.bot_router import ResumeRequest, build_bot_router
from core.users import User, get_current_user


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


def _get_claimsense_graph(request: Request) -> Any:
    existing = getattr(request.app.state, "claimsense_graph", None)
    if existing is not None:
        return existing

    from bots.claimsense.graph import build_claimsense_graph
    from bots.claimsense.store import PostgresClaimStore, create_schema
    from core.llminfo import get_llm
    from core.users import SessionLocal, engine

    create_schema(engine)
    store = PostgresClaimStore(SessionLocal)
    request.app.state.claimsense_store = store
    graph = build_claimsense_graph(get_llm(max_tokens=500), store)
    request.app.state.claimsense_graph = graph
    return graph


router = build_bot_router(
    _get_claimsense_graph,
    normalize_interrupt=_normalize_interrupt,
    translate_resume=_translate_resume,
)


@router.get("/claims/me")
def list_my_claims(request: Request, user: User = Depends(get_current_user)) -> dict[str, Any]:
    """Return authenticated user's own claims and DB-derived role (headers never trusted)."""
    store = getattr(request.app.state, "claimsense_store", None)
    claims = store.list_claims(str(user.user_id)) if store is not None else []
    return {"user_id": str(user.user_id), "role": role_for_user(user), "claims": claims}


@router.get("/claims/review-queue")
def review_queue(
    request: Request,
    reviewer: User = Depends(require_reviewer),
) -> dict[str, Any]:
    """Reviewer-only endpoint gated strictly via Depends(get_current_user) -> role_for_user."""
    return {"reviewer_id": str(reviewer.user_id), "role": role_for_user(reviewer), "status": "ok"}
