"""Compare the current scorecard with a baseline JSON file, metric by metric, within a tolerance. Two-sided by design."""
from pathlib import Path

from pydantic import BaseModel

from app.eval.scorecard import Scorecard

DRIFT_METRICS = ("accuracy", "false_approve_rate", "schema_validity_rate")


class MetricDrift(BaseModel):
    metric: str
    baseline: float
    current: float
    delta: float
    within_tolerance: bool


class DriftReport(BaseModel):
    tolerance: float
    metrics: list[MetricDrift]

    @property
    def drifted(self) -> bool:
        return any(not m.within_tolerance for m in self.metrics)


def load_baseline(path: Path) -> Scorecard:
    return Scorecard.model_validate_json(path.read_text(encoding="utf-8"))


def compare_to_baseline(current: Scorecard, baseline: Scorecard, *, tolerance: float) -> DriftReport:
    now = current.model_dump()
    before = baseline.model_dump()
    rows = []
    for metric in DRIFT_METRICS:
        delta = round(now[metric] - before[metric], 4)
        rows.append(MetricDrift(
            metric=metric,
            baseline=before[metric],
            current=now[metric],
            delta=delta,
            within_tolerance=abs(delta) <= tolerance,
        ))
    return DriftReport(tolerance=tolerance, metrics=rows)
