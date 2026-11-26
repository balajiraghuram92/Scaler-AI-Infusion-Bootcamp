"""Append-only progress log. This module only inserts. There is no update or delete function, on purpose."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.domain import LessonNotFound, utc_now
from app.models import Learner, Lesson, ProgressEvent
from app.schemas import ProgressIn, ProgressOut


def learner_level(sf: sessionmaker, learner_id: str) -> str | None:
    """Return the learner's level, or None when the learner does not exist."""
    with sf() as s:
        return s.scalar(select(Learner.level).where(Learner.learner_id == learner_id))


def record_progress(sf: sessionmaker, learner_id: str, body: ProgressIn) -> ProgressOut:
    with sf() as s, s.begin():
        if s.get(Lesson, body.lesson_id) is None:
            raise LessonNotFound(body.lesson_id)
        event = ProgressEvent(
            event_id=str(uuid.uuid4()),
            learner_id=learner_id,  # from the X-User-Id header, never from the body
            lesson_id=body.lesson_id,
            event_type=body.event_type,
            score=body.score,
            created_at=utc_now(),
        )
        s.add(event)
    return ProgressOut(event_id=event.event_id, lesson_id=body.lesson_id, event_type=body.event_type)
