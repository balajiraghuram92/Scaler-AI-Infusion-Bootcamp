"""Scorecard arithmetic on scripted results. False-approve counts refer and reject expected cases."""
from app.eval.models import CaseResult
from app.eval.scorecard import build_scorecard


def row(expected, predicted, valid=True, error=None) -> CaseResult:
    return CaseResult(case_id="KYC-001", expected=expected, predicted=predicted, rationale_valid=valid, error=error)


def test_false_approve_rate_uses_refer_and_reject_expected_cases():
    results = [
        row("reject", "approve"),   # false approve
        row("refer", "approve"),    # false approve
        row("reject", "reject"),
        row("approve", "approve"),  # not in the denominator
    ]
    assert build_scorecard(results).false_approve_rate == round(2 / 3, 4)


def test_accuracy_by_class_is_per_expected_class():
    results = [row("approve", "approve"), row("approve", "refer"), row("reject", "reject")]
    card = build_scorecard(results)
    assert card.accuracy == round(2 / 3, 4)
    assert card.accuracy_by_class == {"approve": 0.5, "refer": 0.0, "reject": 1.0}


def test_errors_are_left_out_of_schema_validity():
    results = [row("approve", "approve"), row("approve", None, valid=False, error="TimeoutError")]
    card = build_scorecard(results)
    assert card.schema_validity_rate == 1.0
    assert card.accuracy == 0.5


def test_all_errors_gives_zero_schema_validity():
    results = [row("approve", None, valid=False, error="ConnectionError")]
    assert build_scorecard(results).schema_validity_rate == 0.0
