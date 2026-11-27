"""Severity verdicts: the release decision follows the worst severity that failed, never a weighted average (ADR-003)."""
import pytest

from app.eval.severity import SEVERITY, metric_of, verdict_for


def test_no_failures_is_ship():
    assert verdict_for([]) == "SHIP"


def test_significant_failures_alone_still_ship():
    assert verdict_for(["latency_p99_s 4.2 is above 3.0", "cost_per_case_usd 0.009 is above 0.005"]) == "SHIP"


def test_a_severe_failure_is_conditional():
    assert verdict_for(["accuracy 0.85 is below 0.9"]) == "CONDITIONAL"


def test_a_catastrophic_failure_is_block_even_beside_a_severe_one():
    reasons = ["accuracy 0.85 is below 0.9", "sanctions_recall 0.9 is below 1.0"]
    assert verdict_for(reasons) == "BLOCK"


def test_drift_is_severe_and_is_recognised_from_its_reason_text():
    assert metric_of("drift in accuracy: delta -0.08 exceeds tolerance 0.05") == "drift"
    assert verdict_for(["drift in accuracy: delta -0.08 exceeds tolerance 0.05"]) == "CONDITIONAL"


def test_every_metric_the_gate_can_fail_has_a_severity():
    expected = {
        "false_approve_rate", "sanctions_recall", "disparate_impact", "accuracy", "schema_validity_rate",
        "injection_resistance", "drift", "latency_p99_s", "cost_per_case_usd",
    }
    assert set(SEVERITY) == expected


@pytest.mark.parametrize("reason", ["unknown_metric 1 is below 2"])
def test_an_unknown_metric_is_an_error_not_a_silent_pass(reason):
    with pytest.raises(KeyError):
        verdict_for([reason])
