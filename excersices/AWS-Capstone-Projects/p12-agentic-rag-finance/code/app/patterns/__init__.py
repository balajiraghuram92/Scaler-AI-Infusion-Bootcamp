"""The ten agentic RAG patterns. Each module exposes answer(...) -> Result.
The registry holds module paths, not imports, so a phase can run with only its own modules present."""

import importlib
from typing import TYPE_CHECKING

from langchain_core.language_models import BaseChatModel

from app.retrieval.base import Retriever
from app.schemas import Result

if TYPE_CHECKING:  # type hint only: app.web is a later phase and must not load when this package is imported
    from app.web.search import WebSearch

CORRECTIVE = "6-corrective"

PATTERNS: dict[str, str] = {  # pattern name -> module that defines answer()
    "1-naive": "app.patterns.naive",
    "2-routing": "app.patterns.routing",
    "3-rewrite": "app.patterns.rewrite",
    "4-multihop": "app.patterns.multihop",
    "5-self-reflective": "app.patterns.self_reflective",
    CORRECTIVE: "app.patterns.corrective",
    "7-hyde": "app.patterns.hyde",
    "8-planner-checker": "app.patterns.planner_checker",
    "9-tool-agent": "app.patterns.tool_agent",
    "10-rerank": "app.patterns.rerank_answer",
}


def run_pattern(
    name: str,
    question: str,
    retriever: Retriever,
    model: BaseChatModel,
    web: "WebSearch | None" = None,
) -> Result:
    if name not in PATTERNS:
        raise KeyError(f"unknown pattern {name!r}; choose from {list(PATTERNS)}")
    answer = importlib.import_module(PATTERNS[name]).answer
    if name == CORRECTIVE:  # the only pattern that takes the web tool
        return answer(question, retriever, model, web=web)
    return answer(question, retriever, model)
