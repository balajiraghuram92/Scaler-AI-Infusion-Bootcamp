"""Queries for admin work: generation jobs and batches, review lists and variant detail.

Sync functions. Callers run them through asyncio.to_thread. Batch claims use a conditional UPDATE, so
two workers (or a duplicate queue message) cannot both claim the same batch.
"""

from dataclasses import dataclass

from sqlalchemy import func, select, update
from sqlalchemy.orm import sessionmaker

from app.domain import BATCH_DONE, BATCH_QUEUED, BATCH_RUNNING, VARIANT_APPROVED, VARIANT_PENDING, utc_now
from app.models import Lesson, LessonVariant
from app.models_jobs import GenerationBatch, GenerationJob
from app.schemas import PendingReviewOut


@dataclass(frozen=True)
class BatchClaim:
    batch_id: int
    job_id: str
    level: str
    lesson_ids: list[str]
    attempts: int


@dataclass(frozen=True)
class VariantDetail:
    variant_id: int
    lesson_id: str
    title: str
    level: str
    version: int
    status: str
    body_md: str


def lessons_needing_variant(sf: sessionmaker, level: str, limit: int) -> list[str]:
    """Lessons with no approved and no pending variant at this level, in catalogue order."""
    covered = select(LessonVariant.lesson_id).where(
        LessonVariant.level == level,
        LessonVariant.status.in_((VARIANT_APPROVED, VARIANT_PENDING)),
    )
    with sf() as s:
        return list(
            s.scalars(
                select(Lesson.lesson_id)
                .where(Lesson.lesson_id.not_in(covered))
                .order_by(Lesson.position)
                .limit(limit)
            )
        )


def already_covered(sf: sessionmaker, lesson_id: str, level: str) -> bool:
    """True when an approved or pending variant exists. A retried batch uses this to skip finished work."""
    with sf() as s:
        found = s.scalar(
            select(LessonVariant.variant_id)
            .where(
                LessonVariant.lesson_id == lesson_id,
                LessonVariant.level == level,
                LessonVariant.status.in_((VARIANT_APPROVED, VARIANT_PENDING)),
            )
            .limit(1)
        )
        return found is not None


def create_job_rows(
    sf: sessionmaker, job_id: str, level: str, requested: int, batch_size: int, lesson_ids: list[str]
) -> list[int]:
    """Insert the job and its batches in one transaction. Returns the new batch ids, in order."""
    chunks = [lesson_ids[i : i + batch_size] for i in range(0, len(lesson_ids), batch_size)]
    with sf() as s, s.begin():
        s.add(
            GenerationJob(
                job_id=job_id,
                level=level,
                requested=requested,
                accepted=len(lesson_ids),
                created_at=utc_now(),
            )
        )
        batches = [
            GenerationBatch(job_id=job_id, lesson_ids=",".join(chunk), status=BATCH_QUEUED, attempts=0)
            for chunk in chunks
        ]
        s.add_all(batches)
        s.flush()
        return [b.batch_id for b in batches]


def get_job(sf: sessionmaker, job_id: str) -> GenerationJob | None:
    with sf() as s:
        return s.get(GenerationJob, job_id)


def batch_counts(sf: sessionmaker, job_id: str) -> dict[str, int]:
    with sf() as s:
        rows = s.execute(
            select(GenerationBatch.status, func.count())
            .where(GenerationBatch.job_id == job_id)
            .group_by(GenerationBatch.status)
        ).all()
        return {status: n for status, n in rows}


def claim_batch(sf: sessionmaker, batch_id: int) -> BatchClaim | None:
    """Move a queued batch to running. Returns None when it is not queued (a duplicate or a finished batch)."""
    with sf() as s, s.begin():
        result = s.execute(
            update(GenerationBatch)
            .where(GenerationBatch.batch_id == batch_id, GenerationBatch.status == BATCH_QUEUED)
            .values(status=BATCH_RUNNING, attempts=GenerationBatch.attempts + 1)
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


def pending_variants_for_job(sf: sessionmaker, job_id: str, limit: int) -> list[PendingReviewOut]:
    with sf() as s:
        rows = s.execute(
            select(LessonVariant, Lesson.title)
            .join(Lesson, Lesson.lesson_id == LessonVariant.lesson_id)
            .where(LessonVariant.job_id == job_id, LessonVariant.status == VARIANT_PENDING)
            .order_by(LessonVariant.variant_id)
            .limit(limit)
        ).all()
        return [
            PendingReviewOut(
                variant_id=v.variant_id,
                lesson_id=v.lesson_id,
                title=title,
                level=v.level,
                version=v.version,
                body_md=v.body_md,
                status=v.status,
            )
            for v, title in rows
        ]


def variant_detail(sf: sessionmaker, variant_id: int) -> VariantDetail | None:
    with sf() as s:
        row = s.execute(
            select(LessonVariant, Lesson.title)
            .join(Lesson, Lesson.lesson_id == LessonVariant.lesson_id)
            .where(LessonVariant.variant_id == variant_id)
        ).first()
        if row is None:
            return None
        v, title = row
        return VariantDetail(v.variant_id, v.lesson_id, title, v.level, v.version, v.status, v.body_md)
