"""Human review: approve or reject a pending variant. Each decision writes an audit row."""

from dataclasses import dataclass

from sqlalchemy.orm import sessionmaker

from app.domain import VARIANT_PENDING, ReviewConflict, utc_now
from app.models import LessonVariant, ReviewDecision


@dataclass(frozen=True)
class ReviewResult:
    variant_id: int
    status: str
    changed: bool
    lesson_id: str
    level: str


def decide_variant(
    sf: sessionmaker,
    variant_id: int,
    reviewer_id: str,
    decision: str,
    reason: str,
) -> ReviewResult:
    with sf() as s, s.begin():
        variant = s.get(LessonVariant, variant_id, with_for_update=True)
        if variant is None:
            raise LookupError(f"variant {variant_id} not found")
        if variant.status == decision:  # double click or retry: same answer, no new write
            return ReviewResult(variant_id, decision, False, variant.lesson_id, variant.level)
        if variant.status != VARIANT_PENDING:
            raise ReviewConflict(f"variant {variant_id} is already {variant.status}")
        variant.status = decision
        s.add(
            ReviewDecision(
                variant_id=variant_id,
                reviewer_id=reviewer_id,
                decision=decision,
                reason=reason,
                decided_at=utc_now(),
            )
        )
        return ReviewResult(variant_id, decision, True, variant.lesson_id, variant.level)
