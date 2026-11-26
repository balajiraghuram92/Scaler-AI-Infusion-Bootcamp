"""Graph state. Parallel workers write only through reducers (operator.add). Every other key has one writer."""
import operator
from typing import Annotated, TypedDict

from app.results import RunResult, SourceRecord, Verdict
from app.schemas import CheckSpec, Claim, PageRecord


class WorkerInput(TypedDict):
    """What each Send() passes to one check worker."""

    check: CheckSpec
    quota: int  # pages this worker may fetch
    started_at: float


class DiligenceState(TypedDict, total=False):
    brief: str
    started_at: float
    plan_error: str | None  # plan
    checks: list[CheckSpec]  # plan
    searched: Annotated[list[str], operator.add]  # workers: check ids that were searched
    pages: Annotated[list[PageRecord], operator.add]  # workers
    claims: Annotated[list[Claim], operator.add]  # workers: grounded claims, source_id still empty
    errors: Annotated[list[str], operator.add]  # workers: error type names only
    drops: Annotated[list[str], operator.add]  # workers: one entry per dropped claim
    stop_reasons: Annotated[list[str], operator.add]  # plan, workers, narrate: fixed vocabulary from budget.py
    budget_notes: Annotated[list[str], operator.add]  # plan, workers, narrate: human text
    sources: list[SourceRecord]  # merge
    resolved: list[Claim]  # merge: claims with source ids, freshness and supersession set
    verdicts: list[Verdict]  # merge
    narrative: str | None  # narrate: None when the wall-clock limit is spent
    result: RunResult  # report
