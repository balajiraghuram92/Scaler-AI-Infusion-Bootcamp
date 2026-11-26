"""Graph state. Parallel workers write only through reducers (operator.add). Every other key has one writer."""
import operator
from typing import Annotated, TypedDict

from app.schemas import SearchHit, Source, Withheld


class WorkerInput(TypedDict):
    """What each Send() passes to one search worker."""

    sub_question: str
    quota: int
    started_at: float


class ResearchState(TypedDict, total=False):
    question: str
    started_at: float
    plan_error: str | None  # plan
    sub_questions: list[str]  # plan
    hits: Annotated[list[SearchHit], operator.add]  # workers
    searched: Annotated[list[str], operator.add]  # workers
    errors: Annotated[list[str], operator.add]  # workers
    budget_notes: Annotated[list[str], operator.add]  # plan, workers, write
    dropped: dict[str, int]  # collect
    sources: list[Source]  # collect
    draft: str | None  # write
    withheld: list[Withheld]  # finalize
    memo: str  # finalize
    status: str  # finalize
