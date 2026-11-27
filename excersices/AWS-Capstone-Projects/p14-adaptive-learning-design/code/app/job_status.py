"""Job status is derived from batch rows, never stored (see jobs.py). Pure functions and value types."""

from dataclasses import dataclass

from app.domain import BATCH_DEAD, BATCH_DONE, BATCH_RUNNING


@dataclass(frozen=True)
class JobView:
    job_id: str
    status: str  # PENDING | PROCESSING | COMPLETED | PARTIAL | FAILED
    progress: str
    requested: int
    accepted: int


def job_status(counts: dict[str, int]) -> str:
    total = sum(counts.values())
    done = counts.get(BATCH_DONE, 0)
    dead = counts.get(BATCH_DEAD, 0)
    if total and done + dead == total:
        if dead == 0:
            return "COMPLETED"
        return "FAILED" if done == 0 else "PARTIAL"
    if counts.get(BATCH_RUNNING, 0) or done or dead:
        return "PROCESSING"
    return "PENDING"
