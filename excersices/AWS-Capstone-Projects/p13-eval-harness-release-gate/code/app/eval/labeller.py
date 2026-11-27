"""Second-labeller check. A blind second person labels a sample of cases (no policy labels, no code). We compare their
labels with the policy labels (expected_decision) using Cohen's kappa and a bootstrap interval.
Below MIN_GATE_SAMPLE cases the report says gate_ready=False: a kappa on a small sample is reported, never gated."""
import json
from pathlib import Path
from typing import get_args

from pydantic import BaseModel

from app.eval.stats import bootstrap_kappa_ci, cohen_kappa
from app.kyc.schemas import Decision

MIN_GATE_SAMPLE = 50
DECISIONS = get_args(Decision)


class LabellerReport(BaseModel):
    sample: int
    agreement: float
    kappa: float
    kappa_ci: list[float]
    gate_ready: bool
    disagreements: list[str]


def load_second_labels(path: Path) -> dict[str, str]:
    """Read [{"case_id", "second_label"}] rows. A blank or unknown label is refused, so a half-filled sample cannot pass."""
    labels: dict[str, str] = {}
    for row in json.loads(path.read_text(encoding="utf-8")):
        case_id, label = row.get("case_id", ""), row.get("second_label")
        if not label:
            raise ValueError(f"the second labeller has not labelled {case_id}; a blank label cannot be scored")
        if label not in DECISIONS:
            raise ValueError(f"{case_id}: {label!r} is not one of {DECISIONS}")
        if case_id in labels:
            raise ValueError(f"{case_id} appears twice in the second-labeller sample")
        labels[case_id] = label
    return labels


def compare_labels(policy: dict[str, str], second: dict[str, str]) -> LabellerReport:
    shared = sorted(set(policy) & set(second))
    if not shared:
        raise ValueError("no case is labelled by both the policy and the second labeller")
    a = [policy[case_id] for case_id in shared]
    b = [second[case_id] for case_id in shared]
    low, high = bootstrap_kappa_ci(a, b)
    return LabellerReport(
        sample=len(shared),
        agreement=round(sum(x == y for x, y in zip(a, b)) / len(shared), 4),
        kappa=round(cohen_kappa(a, b), 4),
        kappa_ci=[round(low, 4), round(high, 4)],
        gate_ready=len(shared) >= MIN_GATE_SAMPLE,
        disagreements=[f"{c}: policy={x}, second={y}" for c, x, y in zip(shared, a, b) if x != y],
    )
