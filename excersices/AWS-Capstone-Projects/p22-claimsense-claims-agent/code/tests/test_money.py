"""Exact payable values. Each expected number is worked out by hand in the comment."""

from decimal import Decimal

from app.domain.money import PolicyTerms, calculate_payable
from app.domain.policy import load_policy
from tests.helpers import POLICY_PATH


def mp1001_terms() -> PolicyTerms:
    return load_policy(POLICY_PATH).terms_for("MP-1001")


def test_clear_approve_payable_is_exact() -> None:
    # CLM-1001: parts 40000, labour 10000, age 2 -> dep 20% = 8000; net 42000; minus 5000 = 37000;
    # co-pay 10% = 3700; payable 33300.
    result = calculate_payable(
        parts_covered=Decimal("40000.00"),
        labour=Decimal("10000.00"),
        vehicle_age_years=2,
        terms=mp1001_terms(),
    )
    assert result.depreciation == Decimal("8000.00")
    assert result.after_deductible == Decimal("37000.00")
    assert result.copay == Decimal("3700.00")
    assert result.payable == Decimal("33300.00")


def test_partial_payable_is_exact() -> None:
    # CLM-1004: parts 30000, labour 15000, age 3 -> dep 30% = 9000; net 36000; minus 5000 = 31000;
    # co-pay 3100; payable 27900. The 8000 accessory is excluded before this calculation.
    result = calculate_payable(
        parts_covered=Decimal("30000.00"),
        labour=Decimal("15000.00"),
        vehicle_age_years=3,
        terms=mp1001_terms(),
    )
    assert result.depreciation == Decimal("9000.00")
    assert result.payable == Decimal("27900.00")


def test_suspicious_claim_payable_is_exact() -> None:
    # CLM-1003: new car (age 0, no depreciation); 180000 + 60000 = 240000; minus 5000 = 235000;
    # co-pay 23500; payable 211500.
    terms = load_policy(POLICY_PATH).terms_for("MP-1002")
    result = calculate_payable(
        parts_covered=Decimal("180000.00"),
        labour=Decimal("60000.00"),
        vehicle_age_years=0,
        terms=terms,
    )
    assert result.payable == Decimal("211500.00")


def test_depreciation_is_capped_at_40_percent() -> None:
    # Age 10 would be 100%, but the policy caps it at 40%: 40000 * 40% = 16000.
    result = calculate_payable(
        parts_covered=Decimal("40000.00"),
        labour=Decimal("0.00"),
        vehicle_age_years=10,
        terms=mp1001_terms(),
    )
    assert result.depreciation_percent == Decimal("40")
    assert result.depreciation == Decimal("16000.00")


def test_rounding_is_half_up_not_bankers() -> None:
    # 0.05 * 10% = 0.005. ROUND_HALF_UP gives 0.01; banker's rounding would give 0.00.
    result = calculate_payable(
        parts_covered=Decimal("0.05"),
        labour=Decimal("0.00"),
        vehicle_age_years=1,
        terms=mp1001_terms(),
    )
    assert result.depreciation == Decimal("0.01")


def test_sum_insured_caps_the_payable() -> None:
    terms = PolicyTerms(
        sum_insured=Decimal("10000.00"),
        deductible=Decimal("5000.00"),
        copay_percent=Decimal("10"),
        depreciation_per_year_percent=Decimal("10"),
        depreciation_cap_percent=Decimal("40"),
    )
    # Before the cap: 33300. The sum insured of 10000 limits the payable.
    result = calculate_payable(
        parts_covered=Decimal("40000.00"),
        labour=Decimal("10000.00"),
        vehicle_age_years=2,
        terms=terms,
    )
    assert result.payable == Decimal("10000.00")


def test_deductible_larger_than_loss_gives_zero_not_negative() -> None:
    result = calculate_payable(
        parts_covered=Decimal("1000.00"),
        labour=Decimal("0.00"),
        vehicle_age_years=0,
        terms=mp1001_terms(),
    )
    assert result.after_deductible == Decimal("0.00")
    assert result.payable == Decimal("0.00")
