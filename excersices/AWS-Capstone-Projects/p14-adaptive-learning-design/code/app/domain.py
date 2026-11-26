"""Shared constants, small value types and domain exceptions."""

from dataclasses import dataclass
from datetime import datetime, timezone

LEVELS = ("beginner", "intermediate", "advanced")
VARIANT_PENDING = "pending_review"
VARIANT_APPROVED = "approved"
VARIANT_REJECTED = "rejected"
DECISIONS = (VARIANT_APPROVED, VARIANT_REJECTED)
EVENT_TYPES = ("started", "completed", "quiz_passed", "quiz_failed")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class LessonBrief:
    lesson_id: str
    title: str
    objective: str
    position: int


class LessonNotFound(LookupError):
    """The lesson_id is not in the catalogue (maps to 404)."""


class ReviewConflict(RuntimeError):
    """The variant was already decided the other way (maps to 409)."""
