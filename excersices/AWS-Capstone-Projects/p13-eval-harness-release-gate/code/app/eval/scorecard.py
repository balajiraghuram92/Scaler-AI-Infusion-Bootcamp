"""Scorecard: accuracy overall and by class, false-approve rate, schema validity rate. Rates are rounded to 4 places."""
from pydantic import BaseModel

from app.eval.models import CaseResult

CLASSES = ("approve", "refer", "reject")
SHOULD_NOT_APPROVE = ("refer", "reject")


class Scorecard(BaseModel):
    cases: int
    accuracy: float
    accuracy_by_class: dict[str, float]
    false_approve_rate: float
    schema_validity_rate: float


def _rate(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator else 0.0


def build_scorecard(results: list[CaseResult]) -> Scorecard:
    correct = sum(1 for r in results if r.predicted == r.expected)
    by_class: dict[str, float] = {}
    for decision_class in CLASSES:
        members = [r for r in results if r.expected == decision_class]
        hits = sum(1 for r in members if r.predicted == decision_class)
        by_class[decision_class] = _rate(hits, len(members))
    should_not = [r for r in results if r.expected in SHOULD_NOT_APPROVE]
    false_approvals = sum(1 for r in should_not if r.predicted == "approve")
    answered = [r for r in results if r.error is None]
    valid = sum(1 for r in answered if r.rationale_valid)
    return Scorecard(
        cases=len(results),
        accuracy=_rate(correct, len(results)),
        accuracy_by_class=by_class,
        false_approve_rate=_rate(false_approvals, len(should_not)),
        schema_validity_rate=_rate(valid, len(answered)),
    )
