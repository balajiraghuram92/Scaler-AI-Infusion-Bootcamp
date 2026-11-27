"""Async generation jobs: 202 at submit, batches on a queue, status derived from batch rows.

Flow: create() writes the job and its batches and queues the batch ids. A worker claims one batch,
generates each lesson in it, then marks the batch done, or requeues it, or marks it dead after
MAX_BATCH_ATTEMPTS. The job status is a query over the batch rows. No shared counter is written,
so two workers finishing at once cannot lose an update.
"""

import asyncio
import logging
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import sessionmaker

from app import repository_admin as ra
from app.cost_cap import DailyCapExceeded
from app.counters import Counters
from app.domain import BATCH_DEAD, BATCH_DONE, BATCH_QUEUED, BATCH_RUNNING, MAX_BATCH_ATTEMPTS, NothingToGenerate
from app.generator import VariantGenerator
from app.job_queue import JobQueue

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class JobCreated:
    job_id: str
    requested: int
    accepted: int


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


class JobService:
    def __init__(
        self,
        sf: sessionmaker,
        generator: VariantGenerator,
        queue: JobQueue,
        batch_size: int,
        counters: Counters | None = None,
    ) -> None:
        self.sf = sf
        self.generator = generator
        self.queue = queue
        self.batch_size = batch_size
        self.counters = counters or Counters()

    async def create(self, level: str, count: int) -> JobCreated:
        lessons = await asyncio.to_thread(ra.lessons_needing_variant, self.sf, level, count)
        if not lessons:
            raise NothingToGenerate(f"every lesson already has an approved or pending {level} variant")
        job_id = str(uuid.uuid4())
        batch_ids = await asyncio.to_thread(
            ra.create_job_rows, self.sf, job_id, level, count, self.batch_size, lessons
        )
        for batch_id in batch_ids:
            self.queue.put(batch_id)
        self.counters.incr("jobs_created")
        return JobCreated(job_id=job_id, requested=count, accepted=len(lessons))

    async def run_claimed(self, batch_id: int) -> str:
        """Process one queue message. Returns the outcome: skipped, done, requeued or dead."""
        claim = await asyncio.to_thread(ra.claim_batch, self.sf, batch_id)
        if claim is None:  # duplicate delivery, or the batch already finished
            self.counters.incr("batches_skipped")
            return "skipped"
        try:
            for lesson_id in claim.lesson_ids:
                if await asyncio.to_thread(ra.already_covered, self.sf, lesson_id, claim.level):
                    continue  # a retry after a crash must not write a second variant for this lesson
                await self.generator.generate(lesson_id, claim.level, job_id=claim.job_id)
        except DailyCapExceeded as exc:
            await asyncio.to_thread(ra.finish_batch, self.sf, batch_id, BATCH_DEAD, f"daily cap: {exc}")
            self.counters.incr("batches_dead")
            return "dead"
        except Exception as exc:
            if claim.attempts < MAX_BATCH_ATTEMPTS:
                await asyncio.to_thread(ra.finish_batch, self.sf, batch_id, BATCH_QUEUED, repr(exc))
                self.queue.put(batch_id)
                self.counters.incr("batches_requeued")
                logger.warning("batch %d failed on attempt %d; requeued", batch_id, claim.attempts)
                return "requeued"
            await asyncio.to_thread(ra.finish_batch, self.sf, batch_id, BATCH_DEAD, repr(exc))
            self.counters.incr("batches_dead")
            logger.error("batch %d gave up after %d attempts", batch_id, claim.attempts)
            return "dead"
        except BaseException:  # cancelled mid-batch (CancelledError is not an Exception): never leave it 'running'
            status = BATCH_QUEUED if claim.attempts < MAX_BATCH_ATTEMPTS else BATCH_DEAD
            await asyncio.to_thread(ra.finish_batch, self.sf, batch_id, status, "interrupted mid-batch")
            if status == BATCH_QUEUED:
                self.queue.put(batch_id)
            raise
        await asyncio.to_thread(ra.finish_batch, self.sf, batch_id, BATCH_DONE)
        self.counters.incr("batches_done")
        return "done"

    async def drain(self, limit: int = 1000) -> int:
        """Process queued batches until the queue is empty or `limit` messages were handled."""
        handled = 0
        while handled < limit:
            batch_id = self.queue.get()
            if batch_id is None:
                break
            await self.run_claimed(batch_id)
            handled += 1
        return handled

    async def status(self, job_id: str) -> JobView | None:
        job = await asyncio.to_thread(ra.get_job, self.sf, job_id)
        if job is None:
            return None
        counts = await asyncio.to_thread(ra.batch_counts, self.sf, job_id)
        total = sum(counts.values())
        done = counts.get(BATCH_DONE, 0)
        return JobView(
            job_id=job_id,
            status=job_status(counts),
            progress=f"{done} of {total} batches done",
            requested=job.requested,
            accepted=job.accepted,
        )


async def worker_loop(service: JobService, idle_seconds: float = 1.0) -> None:
    """Started by the app's lifespan. Sleeps only when the queue is empty."""
    while True:
        handled = await service.drain()
        await asyncio.sleep(0 if handled else idle_seconds)
