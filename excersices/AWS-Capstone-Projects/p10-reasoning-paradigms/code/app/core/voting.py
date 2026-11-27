"""Majority vote over closed answers (self-consistency). A split vote is reported, never hidden (ADR-005)."""

from collections import Counter
from dataclasses import dataclass

REVIEW_THRESHOLD = 0.8  # agreement below this sends the answer to a human (site 6.3: 3-2 is ambiguous)


@dataclass(frozen=True)
class Vote:
    winner: str
    counts: dict[str, int]
    agreement: float
    needs_human_review: bool


def majority(labels: list[str]) -> Vote:
    """Most common label. A tie goes to the label seen first, and a tie always needs review."""
    if not labels:
        raise ValueError("no valid votes to count")
    counts = Counter(labels)
    winner, top = counts.most_common(1)[0]
    agreement = top / len(labels)
    return Vote(
        winner=winner,
        counts=dict(counts),
        agreement=round(agreement, 4),
        needs_human_review=agreement < REVIEW_THRESHOLD,
    )
