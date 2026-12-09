"""LangGraph wrapper for doc_rag so it mounts into Help Bots and can be composed by assistant."""

from typing import Any, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from bots.doc_rag.schemas import AnswerResult
from bots.doc_rag.security import PUBLIC, parse_groups
from bots.doc_rag.service import RagService


class DocRagState(TypedDict, total=False):
    message: str
    reply: str
    citations: list[dict[str, Any]]
    grounded: bool
    cost_usd: str
    trace_id: str
    candidates: int
    cache_hit: bool


def format_reply(result: AnswerResult) -> str:
    if not result.grounded or not result.citations:
        return result.answer
    sources = "\n".join(
        f"- [{c.source_label}] {c.title} ({c.url})" for c in result.citations
    )
    return f"{result.answer}\n\nSources:\n{sources}"


def build_doc_rag_graph(service: RagService, checkpointer: Any = None) -> Any:
    """Build compiled doc_rag LangGraph. `user_id` comes strictly from RunnableConfig."""

    def answer_node(state: DocRagState, config: RunnableConfig) -> dict[str, Any]:
        configurable = config.get("configurable") or {}
        user_id = str(configurable.get("user_id") or "").strip().lower()
        if not user_id:
            raise ValueError("user_id is required in RunnableConfig['configurable']")
        raw_groups = configurable.get("groups")
        groups = (
            frozenset(raw_groups) | {PUBLIC}
            if isinstance(raw_groups, (set, frozenset, list, tuple))
            else parse_groups(raw_groups if isinstance(raw_groups, str) else None)
        )
        question = str(state.get("message") or "").strip()
        result = service.ask(tenant_id=user_id, question=question, groups=groups)
        return {
            "reply": format_reply(result),
            "citations": [c.model_dump() for c in result.citations],
            "grounded": result.grounded,
            "cost_usd": str(result.cost_usd),
            "trace_id": result.trace_id,
            "candidates": result.candidates,
            "cache_hit": result.cache_hit,
        }

    builder = StateGraph(DocRagState)
    builder.add_node("doc_rag_answer", answer_node)
    builder.add_edge(START, "doc_rag_answer")
    builder.add_edge("doc_rag_answer", END)
    return builder.compile(checkpointer=checkpointer)
