"""FastAPI router for issue-intel exposing the async supervisor graph via core.bot_router."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import Request
from langgraph.checkpoint.memory import MemorySaver

from core.bot_router import ResumeRequest, build_bot_router


def _normalize_interrupt(card: Any, intr_id: str | None) -> dict[str, Any]:
    payload = dict(card) if isinstance(card, dict) else {"kind": "approval", "title": str(card)}
    payload.setdefault("kind", "approval")
    payload["id"] = str(payload.get("id") or intr_id or uuid.uuid4().hex)
    return payload


def _translate_resume(req: ResumeRequest) -> dict[str, Any]:
    action = req.resume.get("action")
    if action == "approve":
        return {"approved": True}
    if action == "reject":
        return {"approved": False}
    return dict(req.resume)


def _get_issue_intel_graph(request: Request) -> Any:
    existing = getattr(request.app.state, "issue_intel_graph", None)
    if existing is not None:
        return existing

    from bots.issue_intel.adapter import LLMHunkAdapter
    from bots.issue_intel.rag.retriever import IssueIntelRetriever
    from bots.issue_intel.rag.schemas import load_corpus
    from bots.issue_intel.rag.store import EMBED_DIM, HashEmbeddings, InMemoryCorpusStore
    from bots.issue_intel.supervisor_graph import build_async_supervisor_graph
    from core.llminfo import get_llm

    corpus = load_corpus()
    embedder = HashEmbeddings(dim=EMBED_DIM)
    rag_store = InMemoryCorpusStore(dim=EMBED_DIM)
    rag_store.ingest(corpus, embedder.embed_documents([f"{r.title}\n{r.text}" for r in corpus]), "hash-embed-768")
    retriever = IssueIntelRetriever(rag_store, embedder, embedding_model="hash-embed-768")

    llm = get_llm(max_tokens=1000)
    checkpointer = getattr(request.app.state, "checkpointer", None) or MemorySaver()
    store = getattr(request.app.state, "store", None)
    graph = build_async_supervisor_graph(
        triage_llm=llm,
        fix_llm=llm,
        adapter=LLMHunkAdapter(llm=llm),
        retriever=retriever,
        checkpointer=checkpointer,
        store=store,
    )
    request.app.state.issue_intel_graph = graph
    return graph


router = build_bot_router(
    _get_issue_intel_graph,
    normalize_interrupt=_normalize_interrupt,
    translate_resume=_translate_resume,
)
