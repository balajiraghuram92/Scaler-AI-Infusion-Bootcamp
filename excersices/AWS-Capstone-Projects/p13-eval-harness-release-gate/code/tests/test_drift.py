"""Drift detection against the baseline JSON. The check is two-sided: a jump up needs an explanation too."""
import pytest

from app.eval.drift import compare_to_baseline, load_baseline
from app.eval.scorecard import Scorecard


def card(**overrides) -> Scorecard:
    base = {
        "cases": 30,
        "accuracy": 1.0,
        "accuracy_by_class": {"approve": 1.0, "refer": 1.0, "reject": 1.0},
        "false_approve_rate": 0.0,
        "schema_validity_rate": 1.0,
    }
    base.update(overrides)
    return Scorecard.model_validate(base)


def test_metric_outside_tolerance_is_flagged():
    report = compare_to_baseline(card(accuracy=0.92), card(), tolerance=0.05)
    accuracy = next(m for m in report.metrics if m.metric == "accuracy")
    assert accuracy.within_tolerance is False
    assert accuracy.delta == -0.08
    assert report.drifted is True


def test_tolerance_boundary_is_inclusive():
    report = compare_to_baseline(card(accuracy=0.95), card(), tolerance=0.05)
    assert report.drifted is False


def test_drift_is_two_sided():
    report = compare_to_baseline(card(accuracy=1.0), card(accuracy=0.9), tolerance=0.05)
    assert report.drifted is True


def test_no_movement_means_no_drift():
    assert compare_to_baseline(card(), card(), tolerance=0.05).drifted is False


def test_shipped_baseline_loads_with_its_hand_derived_numbers():
    from app.eval.gate import DEFAULT_CONFIG  # Phase 6 module, imported here on purpose

    baseline = load_baseline(DEFAULT_CONFIG.parent / "baseline_scorecard.json")
    assert baseline.cases == 49
    assert baseline.accuracy == 1.0
    assert baseline.false_approve_rate == 0.0
    assert baseline.schema_validity_rate == 1.0


def test_missing_baseline_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_baseline(tmp_path / "no_such_baseline.json")
