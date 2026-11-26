"""Graph nodes for routing, retrieval, grading, rewriting and refusal.

user_id is read from config only, never from state or model output. The answer and
citation nodes live in answer.py.

No `from __future__ import annotations` here: LangGraph reads the node signatures at runtime.
"""

from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig

from app.graph.state import MAX_SEARCHES, MIN_COVERAGE, REFUSAL_REPLY, TutorState
from app.retrieval.hybrid import QueryEmbedder, hybrid_search
from app.retrieval.store import TutorStore


@dataclass(frozen=True)
class Deps:
    llm: BaseChatModel
    embedder: QueryEmbedder
    store: TutorStore


def user_id_of(config: RunnableConfig) -> str:
    user_id = (config.get("configurable") or {}).get("user_id")
    if not user_id:
        raise RuntimeError("user_id is missing from the graph config")
    return str(user_id)


def text_of(message: Any) -> str:
    """Plain text from a chat message, whether the content is a string or a list of blocks."""
    content = message.content
    if isinstance(content, str):
        return content.strip()
    return "".join(b.get("text", "") for b in content if isinstance(b, dict)).strip()


def with_turn(state: TutorState, reply: str) -> list[dict[str, str]]:
    """History plus this turn. An empty question adds nothing."""
    history = list(state.get("history", []))
    question = state.get("question", "")
    if question:
        history.append({"q": question, "a": reply})
    return history


def route(state: TutorState) -> dict[str, Any]:
    question = (state.get("question") or "").strip()
    return {
        "question": question,
        "query": question,
        "search_count": 0,
        "regen_count": 0,
        "hits": [],
        "verdict": "",
        "cited": False,
        "citations": [],
        "reply": "",
    }


def route_after_route(state: TutorState) -> str:
    return "search" if state.get("question") else "refuse"


def make_search(deps: Deps) -> Callable[[TutorState, RunnableConfig], dict[str, Any]]:
    def search(state: TutorState, config: RunnableConfig) -> dict[str, Any]:
        hits = hybrid_search(
            state["query"],
            user_id=user_id_of(config),
            store=deps.store,
            embedder=deps.embedder,
        )
        return {
            "hits": [asdict(hit) for hit in hits],
            "search_count": state.get("search_count", 0) + 1,
        }

    return search


def grade(state: TutorState) -> dict[str, Any]:
    best = max((hit["coverage"] for hit in state.get("hits", [])), default=0.0)
    return {"verdict": "strong" if best >= MIN_COVERAGE else "weak"}


def route_after_grade(state: TutorState) -> str:
    if state.get("verdict") == "strong":
        return "answer"
    if state.get("search_count", 0) < MAX_SEARCHES:
        return "rewrite"
    return "refuse"


def make_rewrite(deps: Deps) -> Callable[[TutorState], dict[str, Any]]:
    def rewrite(state: TutorState) -> dict[str, Any]:
        prompt = (
            "Rewrite the student's question as a short keyword search for course lessons. "
            "Use 2 to 8 words. Output only the search words.\n"
            f"Question: {state['question']}\n"
            f"Previous search: {state['query']}"
        )
        words = text_of(deps.llm.invoke(prompt)).split()[:12]
        return {"query": " ".join(words) or state["query"]}

    return rewrite


def refuse(state: TutorState) -> dict[str, Any]:
    return {
        "reply": REFUSAL_REPLY,
        "citations": [],
        "history": with_turn(state, REFUSAL_REPLY),
    }
