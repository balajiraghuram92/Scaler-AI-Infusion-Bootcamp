"""Hard policy checks: plain Python, one code per failure. Dates are the site's worked examples."""

from app.domain.policy_check import check_policy_facts

COMPREHENSIVE = {"policy_type": "COMPREHENSIVE", "start_date": "2026-01-01", "end_date": "2026-12-31", "vehicle_reg": "KA-03-MN-4521"}


def codes(**overrides) -> list[str]:
    args = dict(
        policy=COMPREHENSIVE,
        claim={},
        loss_date="2026-10-21",
        licence_valid_till="2030-01-01",
        claim_reg="KA-03-MN-4521",
        own_damage_claimed=True,
    )
    args.update(overrides)
    return [issue["code"] for issue in check_policy_facts(**args)]


def test_clean_comprehensive_claim_has_no_issues() -> None:
    assert codes() == []


def test_registration_is_compared_without_dashes_and_case() -> None:
    assert codes(claim_reg="ka03mn4521") == []


def test_wrong_vehicle_is_flagged() -> None:
    assert codes(claim_reg="MH-01-AB-0000") == ["WRONG_VEHICLE"]


def test_accident_outside_the_period_is_flagged() -> None:
    assert codes(loss_date="2027-01-02") == ["POLICY_NOT_ACTIVE"]


def test_third_party_policy_cannot_pay_own_damage() -> None:
    tp = dict(COMPREHENSIVE, policy_type="THIRD_PARTY")
    assert codes(policy=tp) == ["NO_OWN_DAMAGE_COVER"]
    assert codes(policy=tp, own_damage_claimed=False) == []


def test_licence_expired_before_the_loss_is_flagged_with_its_clause() -> None:
    assert codes(licence_valid_till="2026-10-20") == ["LICENCE_EXPIRED"]
