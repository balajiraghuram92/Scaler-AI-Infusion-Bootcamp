"""Customer letter template and the scorecard metrics, on a 4-row FICTIONAL result set."""

from decimal import Decimal

import pytest

from app.domain.letter import render_letter
from evals.scorecard import scorecard, wrong_answers


def test_approval_letter_states_the_exact_payable_and_breakdown() -> None:
    text = render_letter(
        claim_id="CLM-1001", name="Ananya Rao", decision="APPROVED", payable=Decimal("12050"), reason="",
        breakdown={"gross": "20700.00", "depreciation": "7650.00", "deductible": "1000.00"},
    )
    assert "Rs. 12,050.00" in text
    assert "less depreciation Rs. 7650.00" in text


def test_rejection_letter_gives_the_reason_and_the_review_route() -> None:
    text = render_letter(claim_id="CLM-1014", name="Varun Khanna", decision="REJECTED", payable=Decimal("0"),
                         reason="EXC-4 excludes damage under the influence.", breakdown={})
    assert "unable to approve claim CLM-1014" in text
    assert "senior claims officer" in text


def row(**overrides) -> dict:
    base = dict(claim_id="X", expected_route="AUTO_APPROVE", got_route="AUTO_APPROVE",
                expected_recommendation="APPROVE", got_recommendation="APPROVE", is_fraud=False,
                flagged_siu=False, expected_payable=Decimal("100"), got_payable=Decimal("100"),
                cost_inr=Decimal("0.40"), seconds=10.0, error=None)
    base.update(overrides)
    return base


ROWS = [
    row(claim_id="A"),
    row(claim_id="B", got_route="ADJUSTER_REVIEW", got_payable=Decimal("90")),  # wrong route and payable
    row(claim_id="C", expected_route="SIU_INVESTIGATION", got_route="SIU_INVESTIGATION", is_fraud=True,
        flagged_siu=True, expected_recommendation="APPROVE", got_recommendation="APPROVE"),
    row(claim_id="D", expected_route="SIU_INVESTIGATION", got_route="AUTO_APPROVE", is_fraud=True,
        expected_payable=None, got_payable=None, cost_inr=Decimal("0.60"), seconds=20.0),
]


def test_scorecard_metrics_on_four_rows() -> None:
    card = scorecard(ROWS)
    assert card["route_accuracy"] == 50.0           # A and C right
    assert card["recommendation_accuracy"] == 100.0
    assert card["fraud_precision"] == 100.0         # 1 flagged SIU, which was fraud
    assert card["fraud_recall"] == 50.0             # 2 frauds, 1 caught
    assert card["payable_accuracy"] == 66.7        # 2 of 3 payable rows match
    assert card["straight_through_rate"] == 50.0
    assert card["avg_cost_inr"] == Decimal("0.45")  # (0.40 + 0.40 + 0.40 + 0.60) / 4


def test_wrong_answers_name_the_claims_that_missed() -> None:
    assert wrong_answers(ROWS) == ["B", "D"]


def test_empty_result_set_is_refused() -> None:
    with pytest.raises(ValueError):
        scorecard([])
