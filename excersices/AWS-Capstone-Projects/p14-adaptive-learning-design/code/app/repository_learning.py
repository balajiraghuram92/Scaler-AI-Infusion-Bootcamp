"""Learner-side queries: candidate pools for playlists and the cold path, history, and quiz items.

Every query that serves content filters on approved variants in SQL, as repository.py does. Every
query about a learner filters on learner_id, which the caller takes from the request header.
"""

import json
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.domain import EVENT_TYPES, VARIANT_APPROVED, LessonBrief
from app.models import Lesson, LessonVariant, ProgressEvent, QuizQuestion


@dataclass(frozen=True)
class QuizItem:
    question_id: str
    lesson_id: str
    level: str
    prompt: str
    choices: list[str]
    answer: str  # server side only: never copied into a response that reaches the learner


def _approved_at_level(level: str):
    return select(LessonVariant.lesson_id).where(
        LessonVariant.level == level, LessonVariant.status == VARIANT_APPROVED
    )


def _completed_by(learner_id: str):
    return select(ProgressEvent.lesson_id).where(
        ProgressEvent.learner_id == learner_id, ProgressEvent.event_type == "completed"
    )


def cold_candidates(
    sf: sessionmaker, learner_id: str, level: str, recent_limit: int, limit: int
) -> list[str]:
    """Approved lessons at this level, not completed, not in the learner's last `recent_limit` events.

    Random order, so two new learners do not get the same first lesson. Used only on the cold path.
    """
    recent = (
        select(ProgressEvent.lesson_id)
        .where(ProgressEvent.learner_id == learner_id)
        .order_by(ProgressEvent.created_at.desc())
        .limit(recent_limit)
    )
    with sf() as s:
        return list(
            s.scalars(
                select(Lesson.lesson_id)
                .where(
                    Lesson.lesson_id.in_(_approved_at_level(level)),
                    Lesson.lesson_id.not_in(_completed_by(learner_id)),
                    Lesson.lesson_id.not_in(recent),
                )
                .order_by(func.random())
                .limit(limit)
            )
        )


def refill_candidates(sf: sessionmaker, learner_id: str, level: str, pool: int) -> list[LessonBrief]:
    """The pool a playlist is ordered from: approved at this level, not completed, catalogue order."""
    with sf() as s:
        rows = s.scalars(
            select(Lesson)
            .where(
                Lesson.lesson_id.in_(_approved_at_level(level)),
                Lesson.lesson_id.not_in(_completed_by(learner_id)),
            )
            .order_by(Lesson.position)
            .limit(pool)
        ).all()
        return [LessonBrief(r.lesson_id, r.title, r.objective, r.position) for r in rows]


def recent_lesson_ids(sf: sessionmaker, learner_id: str, limit: int) -> list[str]:
    """Lesson ids in the learner's most recent events, newest first. Input for the sequencing prompt."""
    with sf() as s:
        return list(
            s.scalars(
                select(ProgressEvent.lesson_id)
                .where(ProgressEvent.learner_id == learner_id, ProgressEvent.event_type.in_(EVENT_TYPES))
                .order_by(ProgressEvent.created_at.desc())
                .limit(limit)
            )
        )


def quiz_for_lesson(sf: sessionmaker, lesson_id: str, level: str) -> list[QuizItem]:
    with sf() as s:
        rows = s.scalars(
            select(QuizQuestion)
            .where(QuizQuestion.lesson_id == lesson_id, QuizQuestion.level == level)
            .order_by(QuizQuestion.question_id)
        ).all()
        return [_item(r) for r in rows]


def quiz_item(sf: sessionmaker, question_id: str) -> QuizItem | None:
    with sf() as s:
        row = s.get(QuizQuestion, question_id)
        return _item(row) if row is not None else None


def _item(row: QuizQuestion) -> QuizItem:
    return QuizItem(
        question_id=row.question_id,
        lesson_id=row.lesson_id,
        level=row.level,
        prompt=row.prompt,
        choices=json.loads(row.choices_json),
        answer=row.answer,
    )
