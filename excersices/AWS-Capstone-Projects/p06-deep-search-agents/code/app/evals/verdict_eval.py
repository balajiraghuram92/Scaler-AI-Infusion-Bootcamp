"""Offline verdict evaluation. Compares the agent's verdicts with expected labels.

Precision is measured over the answered checks only (verified or contradicted). Coverage is the share of checks answered.
Accuracy counts unknown as a miss when the label is a real verdict. Live labelling is a separate step (PHASES.md).
"""
from dataclasses import dataclass

from app.results import RunResult

ANSWERED = frozenset({"verified", "contradicted"})


@dataclass(frozen=True)
class EvalReport:
    total: int
    answered: int
    correct: int
    precision: float
    accuracy: float
    coverage: float
    misses: tuple[str, ...]


def verdicts_by_check(result: RunResult) -> dict[str, str]:
    return {verdict.check_id: verdict.verdict for verdict in result.verdicts}


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 3) if denominator else 0.0


def score_verdicts(predicted: dict[str, str], expected: dict[str, str]) -> EvalReport:
    if set(predicted) != set(expected):
        raise ValueError("predicted and expected must cover the same check ids")
    answered = [cid for cid in expected if predicted[cid] in ANSWERED]
    correct_answered = [cid for cid in answered if predicted[cid] == expected[cid]]
    correct_all = [cid for cid in expected if predicted[cid] == expected[cid]]
    misses = tuple(sorted(cid for cid in expected if predicted[cid] != expected[cid]))
    return EvalReport(
        total=len(expected),
        answered=len(answered),
        correct=len(correct_answered),
        precision=_ratio(len(correct_answered), len(answered)),
        accuracy=_ratio(len(correct_all), len(expected)),
        coverage=_ratio(len(answered), len(expected)),
        misses=misses,
    )
