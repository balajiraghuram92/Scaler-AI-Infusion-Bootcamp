"""Sync database reads and variant writes. Callers run these through asyncio.to_thread.

Every function that reads served content filters on status = 'approved' in SQL.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.domain import VARIANT_APPROVED, VARIANT_PENDING, LessonBrief, utc_now
from app.models import Lesson, LessonVariant, ProgressEvent
from app.schemas import LessonOut, PendingReviewOut


def catalogue_ids(sf: sessionmaker) -> list[str]:
    with sf() as s:
        return list(s.scalars(select(Lesson.lesson_id).order_by(Lesson.position)))


def get_lesson_brief(sf: sessionmaker, lesson_id: str) -> LessonBrief | None:
    with sf() as s:
        row = s.get(Lesson, lesson_id)
        if row is None:
            return None
        return LessonBrief(row.lesson_id, row.title, row.objective, row.position)


def latest_approved_version(sf: sessionmaker, lesson_id: str, level: str) -> int | None:
    with sf() as s:
        return s.scalar(
            select(func.max(LessonVariant.version)).where(
                LessonVariant.lesson_id == lesson_id,
                LessonVariant.level == level,
                LessonVariant.status == VARIANT_APPROVED,
            )
        )


def load_approved(sf: sessionmaker, lesson_id: str, level: str, version: int) -> LessonOut:
    with sf() as s:
        row = s.execute(
            select(LessonVariant, Lesson.title)
            .join(Lesson, Lesson.lesson_id == LessonVariant.lesson_id)
            .where(
                LessonVariant.lesson_id == lesson_id,
                LessonVariant.level == level,
                LessonVariant.version == version,
                LessonVariant.status == VARIANT_APPROVED,
            )
        ).first()
        if row is None:
            raise LookupError(f"no approved variant for {lesson_id}/{level} v{version}")
        variant, title = row
        return LessonOut(
            lesson_id=lesson_id, level=level, version=version, title=title, body_md=variant.body_md
        )


def has_open_variant(sf: sessionmaker, lesson_id: str, level: str) -> bool:
    with sf() as s:
        found = s.scalar(
            select(LessonVariant.variant_id)
            .where(
                LessonVariant.lesson_id == lesson_id,
                LessonVariant.level == level,
                LessonVariant.status == VARIANT_PENDING,
            )
            .limit(1)
        )
        return found is not None


def insert_pending_variant(
    sf: sessionmaker,
    lesson_id: str,
    level: str,
    body_md: str,
    model_name: str,
    input_tokens: int,
    output_tokens: int,
    cost: int,
    job_id: str | None = None,
) -> int:
    """Insert the next version as pending_review. The unique key stops two writers taking one version."""
    with sf() as s, s.begin():
        next_version = s.scalar(
            select(func.coalesce(func.max(LessonVariant.version), 0) + 1).where(
                LessonVariant.lesson_id == lesson_id, LessonVariant.level == level
            )
        )
        variant = LessonVariant(
            lesson_id=lesson_id,
            level=level,
            version=next_version,
            status=VARIANT_PENDING,
            body_md=body_md,
            model_name=model_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_paise=cost,
            job_id=job_id,
            created_at=utc_now(),
        )
        s.add(variant)
        s.flush()
        return variant.variant_id


def pending_variants(sf: sessionmaker, limit: int) -> list[PendingReviewOut]:
    with sf() as s:
        rows = s.execute(
            select(LessonVariant, Lesson.title)
            .join(Lesson, Lesson.lesson_id == LessonVariant.lesson_id)
            .where(LessonVariant.status == VARIANT_PENDING)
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
            )
            for v, title in rows
        ]


def next_candidates(sf: sessionmaker, learner_id: str, limit: int) -> list[LessonBrief]:
    """First uncompleted lessons by catalogue position. Content is checked later by the caller."""
    completed = select(ProgressEvent.lesson_id).where(
        ProgressEvent.learner_id == learner_id,
        ProgressEvent.event_type == "completed",
    )
    with sf() as s:
        rows = s.scalars(
            select(Lesson)
            .where(Lesson.lesson_id.not_in(completed))
            .order_by(Lesson.position)
            .limit(limit)
        ).all()
        return [LessonBrief(r.lesson_id, r.title, r.objective, r.position) for r in rows]
