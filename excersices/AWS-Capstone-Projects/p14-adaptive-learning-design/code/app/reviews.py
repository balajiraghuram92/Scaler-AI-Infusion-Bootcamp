"""Human review: approve or reject a pending variant, approve or reject many, or edit into a new version.

Every decision writes an audit row. Variants are immutable: an edit rejects the old pending variant
and inserts a new pending version, so approved text never changes in place.
"""

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.domain import VARIANT_PENDING, VARIANT_REJECTED, ReviewConflict, utc_now
from app.models import LessonVariant, ReviewDecision


@dataclass(frozen=True)
class ReviewResult:
    variant_id: int
    status: str
    changed: bool
    lesson_id: str
    level: str


@dataclass(frozen=True)
class EditResult:
    new_variant_id: int
    superseded_id: int
    lesson_id: str
    level: str


@dataclass
class BatchResult:
    changed: list[ReviewResult] = field(default_factory=list)
    unchanged: list[int] = field(default_factory=list)
    conflicts: list[int] = field(default_factory=list)
    missing: list[int] = field(default_factory=list)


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


def decide_many(
    sf: sessionmaker, variant_ids: list[int], reviewer_id: str, decision: str, reason: str
) -> BatchResult:
    """One decision per variant. Each variant commits on its own, so one conflict does not undo the rest."""
    result = BatchResult()
    for variant_id in variant_ids:
        try:
            outcome = decide_variant(sf, variant_id, reviewer_id, decision, reason)
        except LookupError:
            result.missing.append(variant_id)
        except ReviewConflict:
            result.conflicts.append(variant_id)
        else:
            if outcome.changed:
                result.changed.append(outcome)
            else:
                result.unchanged.append(variant_id)
    return result


def edit_variant(sf: sessionmaker, variant_id: int, reviewer_id: str, body_md: str, reason: str) -> EditResult:
    """Only a pending variant can be edited. Its replacement is a new pending version."""
    with sf() as s, s.begin():
        old = s.get(LessonVariant, variant_id, with_for_update=True)
        if old is None:
            raise LookupError(f"variant {variant_id} not found")
        if old.status != VARIANT_PENDING:
            raise ReviewConflict(f"variant {variant_id} is {old.status}; only a pending variant can be edited")
        next_version = s.scalar(
            select(func.max(LessonVariant.version)).where(
                LessonVariant.lesson_id == old.lesson_id, LessonVariant.level == old.level
            )
        ) + 1
        old.status = VARIANT_REJECTED
        s.add(
            ReviewDecision(
                variant_id=variant_id,
                reviewer_id=reviewer_id,
                decision=VARIANT_REJECTED,
                reason=f"superseded by an edit: {reason}"[:500],
                decided_at=utc_now(),
            )
        )
        new = LessonVariant(
            lesson_id=old.lesson_id,
            level=old.level,
            version=next_version,
            status=VARIANT_PENDING,
            body_md=body_md,
            model_name=old.model_name,
            input_tokens=0,  # a human edit has no LLM usage
            output_tokens=0,
            cost_paise=0,
            job_id=old.job_id,
            created_at=utc_now(),
        )
        s.add(new)
        s.flush()
        return EditResult(new.variant_id, variant_id, old.lesson_id, old.level)
