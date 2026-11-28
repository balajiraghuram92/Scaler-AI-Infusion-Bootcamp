"""The 20-claim labelled pack through the graph with fakes: the labels, the scorecard numbers and the cost in rupees.

The labels were computed by hand in the pack generator (not read from the app), so a passing run means the graph agrees
with those labels. A changed rule or a changed label will show up here as a named wrong answer.
"""

import json
from decimal import Decimal

import pytest

from app.scorecard import DEFAULT_PACK, by_outcome, main, run_pack
from evals.scorecard import scorecard


@pytest.fixture(scope="module")
def rows() -> list[dict]:
    return run_pack()


def test_the_pack_has_twenty_claims_in_the_four_outcomes() -> None:
    claims = json.loads(DEFAULT_PACK.read_text(encoding="utf-8"))["claims"]
    assert len(claims) == 20
    counts = {name: sum(c["outcome"] == name for c in claims) for name in ("approve", "reject", "escalate", "fraud")}
    assert counts == {"approve": 7, "reject": 5, "escalate": 4, "fraud": 4}


def test_every_labelled_claim_runs_without_error_and_matches_its_label(rows: list[dict]) -> None:
    assert [row["error"] for row in rows] == [None] * 20
    wrong = [row["claim_id"] for row in rows if row["got_route"] != row["expected_route"]]
    assert wrong == []
    assert all(row["got_recommendation"] == row["expected_recommendation"] for row in rows)


def test_scorecard_numbers_for_the_pack(rows: list[dict]) -> None:
    card = scorecard(rows)
    assert card["route_accuracy"] == 100.0
    assert card["recommendation_accuracy"] == 100.0
    assert card["fraud_precision"] == 100.0  # four claims routed to SIU, all four are labelled fraud
    assert card["fraud_recall"] == 100.0
    assert card["payable_accuracy"] == 100.0
    assert card["straight_through_rate"] == 35.0  # 7 of 20 auto-approved


def test_payables_are_exact_and_the_clean_claim_matches_by_hand(rows: list[dict]) -> None:
    by_id = {row["claim_id"]: row for row in rows}
    assert by_id["CLM-2001"]["got_payable"] == Decimal("9025.00")  # 16000 - 5975 depreciation - 1000 deductible
    assert by_id["CLM-2013"]["got_payable"] == Decimal("499000.00")  # total loss: IDV 500000 less 1000
    assert by_id["CLM-2014"]["got_payable"] == Decimal("78000.00")  # zero-dep policy: 80000 less 2000 deductible


def test_cost_is_priced_per_model_call_and_zero_when_no_call_is_made(rows: list[dict]) -> None:
    by_id = {row["claim_id"]: row for row in rows}
    assert by_id["CLM-2001"]["cost_inr"] == Decimal("0.35")  # 2500 in, 300 out at the assumed rates
    assert by_id["CLM-2010"]["cost_inr"] == Decimal("0.00")  # policy check fails first: no model call
    assert by_id["CLM-2011"]["cost_inr"] == Decimal("0.00")
    assert by_id["CLM-2012"]["cost_inr"] == Decimal("0.00")
    assert scorecard(rows)["avg_cost_inr"] == Decimal("0.30")  # 17 calls x 0.35 over 20 claims


def test_accuracy_per_outcome_is_reported(rows: list[dict]) -> None:
    groups = by_outcome(rows)
    assert groups["approve"] == {"claims": 7, "right": 7, "accuracy": 100.0}
    assert groups["fraud"]["claims"] == 4


def test_the_command_prints_the_scorecard(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "Route accuracy: 100.0%" in out
    assert "Wrong answers: none" in out
