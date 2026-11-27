"""One entry point for a question: validate it, run the graph, return a small result object."""

import time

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
    relevant: bool = False   # the answer grader said yes on the last draft
    grounded: bool = False   # the grounding grader said yes on the last draft
    seconds: float = 0.0


def answer_question(graph: CompiledStateGraph, question: str) -> AnswerResult:
    text = (question or "").strip()
    if not text:
        raise ValueError("question is empty")
    if len(text) > MAX_QUESTION_CHARS:
        raise ValueError(f"question is longer than {MAX_QUESTION_CHARS} characters")
    started = time.perf_counter()
    final = graph.invoke(initial_state(text))
    return AnswerResult(
        reply=final["reply"],
        route=final.get("route", ""),
        rounds=final.get("rounds", 0),
        citations=final.get("citations", []),
        trace=final.get("trace", []),
        relevant=final.get("answers_question", False),
        grounded=final.get("grounded", False),
        seconds=round(time.perf_counter() - started, 2),
    )


def journey_line(result: AnswerResult) -> str:
    """The one-line summary, like a ticket that lists the stations passed (site: JOURNEY)."""
    if result.route == "direct":
        checks = "relevant=n/a grounded=n/a"  # the direct route has no checks
    else:
        checks = f"relevant={_yes_no(result.relevant)} grounded={_yes_no(result.grounded)}"
    return f"route={result.route} {checks} rounds={result.rounds} time={result.seconds:.1f}s"


def _yes_no(flag: bool) -> str:
    return "yes" if flag else "no"
