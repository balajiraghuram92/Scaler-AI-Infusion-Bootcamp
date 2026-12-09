"""FastAPI router for agentic-rag mapped through core.bot_router.build_bot_router."""

from typing import Any

from fastapi import Request

from core.bot_router import build_bot_router


def _get_agentic_rag_graph(request: Request) -> Any:
    existing = getattr(request.app.state, "agentic_rag_graph", None)
    if existing is not None:
        return existing

    from bots.agentic_rag.graph import build_agentic_rag_graph
    from bots.doc_rag.router import build_live_doc_rag_service
    from core.llminfo import get_llm

    _, rag_service = build_live_doc_rag_service()
    graph = build_agentic_rag_graph(rag_service=rag_service, llm=get_llm(max_tokens=600))
    request.app.state.agentic_rag_graph = graph
    return graph


router = build_bot_router(_get_agentic_rag_graph)
