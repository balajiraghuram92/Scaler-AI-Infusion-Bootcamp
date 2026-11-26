"""Scores a batch of reviews against expected risk levels. Plain Python, no model.

accuracy: share of reviews whose risk_level equals the expected level.
false_approve_rate: among cases expected at medium or high, the share whose risk_level is low.
A low result needs no human approval, so it counts as an approval. The rate is None when no case
is expected at medium or high, because a rate over zero cases would look like a pass.
"""

from __future__ import annotations

from pydantic import BaseModel

from app.schemas import RiskReview

NOT_LOW = ("medium", "high")


class EvalSummary(BaseModel):
    cases: int
    correct: int
    accuracy: float
    expected_not_low: int  # cases expected at medium or high
    false_approves: int  # of those, the cases whose risk_level came out low
    false_approve_rate: float | None


def score_reviews(expected: dict[str, str], reviews: list[RiskReview]) -> EvalSummary:
    """expected maps vendor_id to "low", "medium" or "high". Every review needs a label, and every label needs a review."""
    if not reviews:
        raise ValueError("no reviews to score")
    ids = [review.vendor.vendor_id for review in reviews]
    if len(set(ids)) != len(ids):
        raise ValueError("more than one review for the same vendor_id")
    unlabelled = sorted(set(ids) - set(expected))
    if unlabelled:
        raise ValueError(f"no expected level for: {', '.join(unlabelled)}")
    missing = sorted(set(expected) - set(ids))
    if missing:
        raise ValueError(f"no review for: {', '.join(missing)}")

    level = {review.vendor.vendor_id: expected[review.vendor.vendor_id] for review in reviews}
    correct = sum(1 for review in reviews if review.risk_level == level[review.vendor.vendor_id])
    not_low = [review for review in reviews if level[review.vendor.vendor_id] in NOT_LOW]
    false_approves = sum(1 for review in not_low if review.risk_level == "low")
    return EvalSummary(
        cases=len(reviews),
        correct=correct,
        accuracy=correct / len(reviews),
        expected_not_low=len(not_low),
        false_approves=false_approves,
        false_approve_rate=(false_approves / len(not_low)) if not_low else None,
    )


def render_markdown(summary: EvalSummary) -> str:
    rate = (
        "n/a (no case expected medium or high)"
        if summary.false_approve_rate is None
        else f"{summary.false_approve_rate:.3f}"
    )
    lines = [
        "| Metric | Value |",
        "|---|---|",
        f"| Cases | {summary.cases} |",
        f"| Correct risk level | {summary.correct} |",
        f"| Accuracy | {summary.accuracy:.3f} |",
        f"| Expected medium or high | {summary.expected_not_low} |",
        f"| False approves (expected medium or high, got low) | {summary.false_approves} |",
        f"| False-approve rate | {rate} |",
    ]
    return "\n".join(lines) + "\n"
