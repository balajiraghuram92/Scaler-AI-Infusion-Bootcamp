"""The eight agentic RAG patterns. Each module exposes answer(...) -> Result; run_pattern gives the harness one call shape."""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel

from app.patterns import corrective, hyde, multihop, naive, planner_checker, rewrite, routing, self_reflective
from app.retrieval.base import Retriever
from app.schemas import Result
from app.web.search import WebSearch

CORRECTIVE = "6-corrective"

PATTERNS: dict[str, Callable[..., Result]] = {
    "1-naive": naive.answer,
    "2-routing": routing.answer,
    "3-rewrite": rewrite.answer,
    "4-multihop": multihop.answer,
    "5-self-reflective": self_reflective.answer,
    CORRECTIVE: corrective.answer,
    "7-hyde": hyde.answer,
    "8-planner-checker": planner_checker.answer,
}


def run_pattern(
    name: str,
    question: str,
    retriever: Retriever,
    model: BaseChatModel,
    web: WebSearch | None = None,
) -> Result:
    if name not in PATTERNS:
        raise KeyError(f"unknown pattern {name!r}; choose from {list(PATTERNS)}")
    if name == CORRECTIVE:  # the only pattern that takes the web tool
        return PATTERNS[name](question, retriever, model, web=web)
    return PATTERNS[name](question, retriever, model)
