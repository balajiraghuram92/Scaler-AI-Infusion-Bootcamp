"""Each fraud rule triggers on its own case, and clean claims raise no flags."""

from datetime import date, timedelta
from typing import Any

from app.domain.fraud import (
    FLAG_BEFORE_START,
    FLAG_DUPLICATE,
    FLAG_NEW_POLICY,
    FLAG_OVER_MEDIAN,
    fraud_flags,
    is_new_policy_claim,
)
from app.domain.policy import load_policy
from tests.helpers import POLICY_PATH, claim_by_id, claim_input


def flags_for(claim: dict[str, Any], prior: list[dict[str, Any]] | None = None) -> list[str]:
    policy = load_policy(POLICY_PATH)
    return fraud_flags(
        claim=claim_input(claim),
        start=policy.start_for(claim["policy_id"]),
        median=policy.class_medians[claim["vehicle_class"]],
        new_policy_days=policy.new_policy_days,
        median_multiple=policy.median_multiple,
        prior_claims=prior or [],
    )


def test_suspicious_fixture_triggers_new_policy_and_amount_rules() -> None:
    # CLM-1003: incident 11 days after the policy started; 240000 > 3 * 30000 median.
    assert flags_for(claim_by_id("CLM-1003")) == [FLAG_NEW_POLICY, FLAG_OVER_MEDIAN]


def test_new_policy_window_is_day_bounded() -> None:
    start = date(2026, 10, 1)
    assert is_new_policy_claim(start, start, 30) is True  # day 0 counts
    assert is_new_policy_claim(start + timedelta(days=30), start, 30) is True
    assert is_new_policy_claim(start + timedelta(days=31), start, 30) is False


def test_incident_before_policy_start_is_flagged() -> None:
    claim = dict(claim_by_id("CLM-1001"), incident_date="2025-12-31")
    flags = flags_for(claim)
    assert FLAG_BEFORE_START in flags
    assert FLAG_NEW_POLICY not in flags


def test_median_rule_is_strictly_above_three_times_the_median() -> None:
    # 3 * 30000.00 = 90000.00. Equal is not above; one cent above is.
    at_limit = dict(claim_by_id("CLM-1001"), claimed_amount="90000.00")
    above_limit = dict(claim_by_id("CLM-1001"), claimed_amount="90000.01")
    assert FLAG_OVER_MEDIAN not in flags_for(at_limit)
    assert FLAG_OVER_MEDIAN in flags_for(above_limit)


def test_duplicate_rule_triggers_on_same_policy_date_and_amount() -> None:
    original = claim_by_id("CLM-1001")
    prior = [{"policy_id": original["policy_id"], "incident_date": original["incident_date"], "claimed_amount": "50000.00"}]
    assert FLAG_DUPLICATE in flags_for(original, prior)


def test_duplicate_rule_ignores_a_different_amount() -> None:
    original = claim_by_id("CLM-1001")
    prior = [{"policy_id": original["policy_id"], "incident_date": original["incident_date"], "claimed_amount": "50000.01"}]
    assert FLAG_DUPLICATE not in flags_for(original, prior)


def test_clear_claims_raise_no_flags() -> None:
    for claim_id in ("CLM-1001", "CLM-1002", "CLM-1004"):
        assert flags_for(claim_by_id(claim_id)) == [], claim_id
