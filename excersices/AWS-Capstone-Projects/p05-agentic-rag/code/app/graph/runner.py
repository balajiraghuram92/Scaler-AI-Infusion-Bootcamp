"""One entry point for a question: validate it, run the graph, return a small result object."""

from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from app.graph.state import initial_state

MAX_QUESTION_CHARS = 500


class AnswerResult(BaseModel):
    reply: str
    route: str
    rounds: int
    citations: list[str]
    trace: list[str]


def answer_question(graph: CompiledStateGraph, question: str) -> AnswerResult:
    text = (question or "").strip()
    if not text:
        raise ValueError("question is empty")
    if len(text) > MAX_QUESTION_CHARS:
        raise ValueError(f"question is longer than {MAX_QUESTION_CHARS} characters")
    final = graph.invoke(initial_state(text))
    return AnswerResult(
        reply=final["reply"],
        route=final.get("route", ""),
        rounds=final.get("rounds", 0),
        citations=final.get("citations", []),
        trace=final.get("trace", []),
    )
