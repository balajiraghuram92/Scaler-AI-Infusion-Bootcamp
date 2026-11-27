"""Batch claims and worker leases: a batch that its worker never finishes goes back to the queue.

claim_batch moves a queued batch to running and stamps lease_expires_at = now + lease_seconds. A worker that
dies (kill -9, OOM) never writes a finish, so the batch would stay 'running' and the job PROCESSING forever.
reap_expired runs at the start of each drain: it requeues running batches whose lease ran out, or marks them
dead after MAX_BATCH_ATTEMPTS. Every write is conditional on the state it read, so a live worker and the
sweeper cannot both move the same batch. The clock is a parameter, so tests use a fake clock and never sleep.
"""

from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.orm import sessionmaker

from app.counters import Counters
from app.domain import BATCH_DEAD, BATCH_QUEUED, BATCH_RUNNING, MAX_BATCH_ATTEMPTS
from app.job_queue import JobQueue
from app.models_jobs import GenerationBatch, GenerationJob


@dataclass(frozen=True)
class BatchClaim:
    batch_id: int
    job_id: str
    level: str
    lesson_ids: list[str]
    attempts: int


def claim_batch(sf: sessionmaker, batch_id: int, now: float, lease_seconds: float) -> BatchClaim | None:
    """Move a queued batch to running with a lease. None when it is not queued (duplicate or finished)."""
    with sf() as s, s.begin():
        result = s.execute(
            update(GenerationBatch)
            .where(GenerationBatch.batch_id == batch_id, GenerationBatch.status == BATCH_QUEUED)
            .values(
                status=BATCH_RUNNING,
                attempts=GenerationBatch.attempts + 1,
                lease_expires_at=now + lease_seconds,
            )
        )
        if result.rowcount != 1:
            return None
        batch = s.get(GenerationBatch, batch_id)
        job = s.get(GenerationJob, batch.job_id)
        return BatchClaim(
            batch_id=batch_id,
            job_id=job.job_id,
            level=job.level,
            lesson_ids=batch.lesson_ids.split(","),
            attempts=batch.attempts,
        )


def finish_batch(sf: sessionmaker, batch_id: int, status: str, error: str = "") -> None:
    with sf() as s, s.begin():
        s.execute(
            update(GenerationBatch)
            .where(GenerationBatch.batch_id == batch_id)
            .values(status=status, last_error=error[:500])
        )


def reclaim_expired(sf: sessionmaker, now: float) -> list[tuple[int, str]]:
    """Requeue or kill running batches whose lease has run out. Returns (batch_id, new_status) per batch moved."""
    moved: list[tuple[int, str]] = []
    with sf() as s, s.begin():
        expired = s.execute(
            select(GenerationBatch.batch_id, GenerationBatch.attempts).where(
                GenerationBatch.status == BATCH_RUNNING, GenerationBatch.lease_expires_at <= now
            )
        ).all()
        for batch_id, attempts in expired:
            new_status = BATCH_QUEUED if attempts < MAX_BATCH_ATTEMPTS else BATCH_DEAD
            result = s.execute(
                update(GenerationBatch)
                .where(
                    GenerationBatch.batch_id == batch_id,
                    GenerationBatch.status == BATCH_RUNNING,  # re-checked, so a finish that just landed wins
                    GenerationBatch.lease_expires_at <= now,
                )
                .values(status=new_status, last_error="lease expired: worker presumed dead")
            )
            if result.rowcount == 1:
                moved.append((batch_id, new_status))
    return moved


def reap_expired(sf: sessionmaker, queue: JobQueue, counters: Counters, now: float) -> int:
    """Sweep expired leases and put the requeued batch ids back on the queue. Returns how many were requeued."""
    requeued = 0
    for batch_id, status in reclaim_expired(sf, now):
        counters.incr("leases_expired")
        if status == BATCH_QUEUED:
            queue.put(batch_id)
            requeued += 1
    return requeued

