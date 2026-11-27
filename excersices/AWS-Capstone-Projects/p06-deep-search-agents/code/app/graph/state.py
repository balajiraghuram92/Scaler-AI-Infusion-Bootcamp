"""Graph state. Parallel workers write only through reducers (operator.add). Every other key has one writer."""
import operator
from typing import Annotated, TypedDict

from app.results import RunResult, SourceRecord, Verdict
from app.schemas import CheckSpec, Claim, PageRecord


class WorkerInput(TypedDict):
    """What each Send() passes to one check worker."""

    check: CheckSpec
    quota: int  # pages this worker may read in this round
    token_quota: int  # tokens this worker may spend on extraction in this round
    started_at: float
    round: int  # 1 for the first pass, 2 for the second pass over unknown checks
    seen: list[str]  # URLs this check already read in earlier rounds; never read twice


class DiligenceState(TypedDict, total=False):
    brief: str
    started_at: float
    plan_error: str | None  # plan
    checks: list[CheckSpec]  # plan
    plan_attempts: int  # review: planner calls reviewed so far (at most MAX_PLAN_ATTEMPTS)
    plan_accepted: bool  # review: False sends the plan back once more with review_notes
    review_notes: str  # review: the reviewer's one-sentence reason, given to the planner
    round: int  # plan sets 1; evaluate raises it to 2 when it reopens unknown checks
    open_checks: list[str]  # evaluate: check ids sent to a second round
    tokens: Annotated[list[int], operator.add]  # tokens per model call (plan, workers, narrate)
    searched: Annotated[list[str], operator.add]  # check ids, one entry per search call
    pages: Annotated[list[PageRecord], operator.add]  # workers: one record per page read
    claims: Annotated[list[Claim], operator.add]  # workers: grounded claims, source_id still empty
    errors: Annotated[list[str], operator.add]  # workers: error type names only
    drops: Annotated[list[str], operator.add]  # workers: one entry per dropped claim
    stop_reasons: Annotated[list[str], operator.add]  # fixed vocabulary from budget.py
    budget_notes: Annotated[list[str], operator.add]  # human text
    trace: Annotated[list[dict], operator.add]  # one event per step, written to trace.jsonl
    sources: list[SourceRecord]  # merge
    resolved: list[Claim]  # merge: claims with source ids, origins, freshness and supersession set
    verdicts: list[Verdict]  # merge
    narrative: str | None  # narrate: None when the wall-clock limit is spent or the model fails
    result: RunResult  # report
