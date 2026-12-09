"""FastAPI router for localizer exposing the async 3-pass + review graph via core.bot_router."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import Depends, Request
from langgraph.checkpoint.memory import MemorySaver

from core.bot_router import ResumeRequest, build_bot_router
from core.users import User, get_current_user


def _normalize_interrupt(card: Any, intr_id: str | None) -> dict[str, Any]:
    payload = dict(card) if isinstance(card, dict) else {"kind": "approval", "title": str(card)}
    payload.setdefault("kind", "approval")
    payload["id"] = str(payload.get("id") or intr_id or uuid.uuid4().hex)
    return payload


def _translate_resume(req: ResumeRequest) -> dict[str, Any]:
    if "approve" in req.resume or "return" in req.resume:
        return dict(req.resume)
    action = req.resume.get("action")
    if action == "approve":
        return {"action": "approve"}
    if action == "reject":
        return {"return": dict(req.resume.get("return") or {})}
    return dict(req.resume)


def _get_localizer_graph(request: Request) -> Any:
    existing = getattr(request.app.state, "localizer_graph", None)
    if existing is not None:
        return existing

    from bots.localizer.batching import SimulatedBatchQueue
    from bots.localizer.graph import build_async_localizer_graph
    from bots.localizer.judge import LLMBatchScorer, LLMDraftScanner
    from bots.localizer.models import load_glossary
    from bots.localizer.store import PostgresLocalizerStore, create_schema
    from bots.localizer.translator_client import AzureTranslatorClient
    from core.llminfo import get_llm
    from core.users import SessionLocal, engine

    create_schema(engine)
    item_store = PostgresLocalizerStore(SessionLocal)
    request.app.state.localizer_store = item_store

    glossary = load_glossary()
    small_llm = get_llm(max_tokens=500)
    big_llm = get_llm(max_tokens=1500)
    translator = AzureTranslatorClient.from_env()
    scanner = LLMDraftScanner(llm=small_llm, glossary=glossary)
    batch_queue = SimulatedBatchQueue(LLMBatchScorer(llm=big_llm, glossary=glossary))

    checkpointer = getattr(request.app.state, "checkpointer", None) or MemorySaver()
    store = getattr(request.app.state, "store", None)
    graph = build_async_localizer_graph(
        translator,
        scanner,
        batch_queue,
        glossary,
        checkpointer=checkpointer,
        store=store,
        item_store=item_store,
    )
    request.app.state.localizer_graph = graph
    return graph


router = build_bot_router(
    _get_localizer_graph,
    normalize_interrupt=_normalize_interrupt,
    translate_resume=_translate_resume,
)


@router.get("/items/me")
def list_my_items(request: Request, user: User = Depends(get_current_user)) -> dict[str, Any]:
    """Return persisted ItemResult rows scoped strictly to the authenticated user."""
    store = getattr(request.app.state, "localizer_store", None)
    items = store.list_items(str(user.user_id)) if store is not None else []
    return {"user_id": str(user.user_id), "items": [i.model_dump(mode="json") for i in items]}
