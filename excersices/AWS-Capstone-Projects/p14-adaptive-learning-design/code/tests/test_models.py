"""Phase 1: the seed loads, and the unique version key blocks a duplicate (lesson, level, version)."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Learner, Lesson, LessonVariant
from tests.helpers import BODY, seed_catalogue


def test_seed_and_unique_version_key(sf):
    seed_catalogue(sf)
    with sf() as s:
        assert s.scalar(select(func.count()).select_from(Lesson)) == 3
        assert s.scalar(select(func.count()).select_from(Learner)) == 2
    variant = {
        "lesson_id": "L-001",
        "level": "beginner",
        "version": 1,
        "status": "pending_review",
        "body_md": BODY,
        "model_name": "fake-model",
        "input_tokens": 1,
        "output_tokens": 1,
        "cost_paise": 1,
    }
    with sf() as s, s.begin():
        s.add(LessonVariant(**variant))
    with pytest.raises(IntegrityError):
        with sf() as s, s.begin():
            s.add(LessonVariant(**variant))  # same (lesson_id, level, version) again
