"""The scoring reply, its shape check, and the consistency check the evaluator runs on it."""

from typing import Any

from pydantic import BaseModel, Field

CONSISTENCY_TOLERANCE = 1.5  # the overall score may differ from the metric average by at most this much


class HealthScores(BaseModel):
    scores: dict[str, int]
    overall: int = Field(ge=1, le=10)
    report: str = Field(min_length=1)


def present_metrics(profitability: dict[str, Any], liquidity: dict[str, Any]) -> set[str]:
    """Metrics that have a value. A missing metric must not be scored (site: do not invent it)."""
    rows = {**profitability, **liquidity}
    return {name for name, row in rows.items() if row.get("band") != "missing"}


def check_scores(scores: dict[str, int], expected: set[str]) -> None:
    """Exactly the present metrics, each scored 1 to 10. Anything else is a bad reply and the guard retries it."""
    if set(scores) != expected:
        raise ValueError(f"scores must cover exactly {sorted(expected)}, got {sorted(scores)}")
    for name, value in scores.items():
        if not 1 <= value <= 10:
            raise ValueError(f"score for {name} must be 1 to 10, got {value}")


def score_gap(scores: dict[str, int], overall: int) -> float:
    """How far the overall score sits from the average of the metric scores."""
    average = sum(scores.values()) / len(scores)
    return abs(overall - average)
