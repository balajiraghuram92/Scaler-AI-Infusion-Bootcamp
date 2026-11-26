"""Graph state and the fixed reply text. Each node returns only the keys it changes."""

import operator
from typing import Annotated, Literal, TypedDict

from app.graph.schemas import DraftAnswer
from app.retrieval.store import Passage

REFUSAL_TEXT = "I could not find this in the Ardenvale handbook or on the web, so I will not guess."


class AgentState(TypedDict, total=False):
    question: str
    route: Literal["pdf", "web", "direct"]
    query: str                     # what the store and the web search are asked
    passages: list[Passage]        # top k from the handbook store, before grading
    evidence: list[Passage]        # graded handbook passages plus web results
    web_used: bool                 # the widen step runs at most once per question
    rounds: int                    # generation attempts so far; capped by Settings.max_rounds
    feedback: str                  # why the last draft failed; shown to the generator
    draft: DraftAnswer | None
    problems: list[str]            # output of the deterministic citation check
    grounded: bool
    answers_question: bool
    reply: str
    citations: list[str]
    trace: Annotated[list[str], operator.add]  # node names in the order they ran


def initial_state(question: str) -> AgentState:
    return {
        "question": question,
        "query": question,
        "web_used": False,
        "rounds": 0,
        "feedback": "",
        "evidence": [],
        "problems": [],
        "grounded": False,
        "answers_question": False,
        "citations": [],
        "trace": [],
    }
