"""Payable calculator: exact Decimal cases. No float anywhere in the money path."""

from decimal import Decimal

import pytest

from app.claims.money import compute_payable, money_str, parse_amount, sum_amounts


@pytest.mark.parametrize(
    ("eligible", "remaining", "copay_pct", "cap", "expected", "cap_applied"),
    [
        ("10000.00", "5000.00", "10", "150000.00", "4500.00", False),  # deductible first, then 10% co-pay
        ("1000.00", "0.00", "10", "150000.00", "900.00", False),       # deductible already met
        ("300000.00", "0.00", "10", "150000.00", "150000.00", True),   # cap bites after the co-pay
        ("3000.00", "5000.00", "10", "150000.00", "0.00", False),      # bill smaller than the deductible
        ("1005.55", "0.00", "10", "150000.00", "904.99", False),       # co-pay 100.555 rounds HALF_UP to 100.56
        ("2000.35", "0.00", "0", "150000.00", "2000.35", False),       # zero co-pay
    ],
)
def test_exact_payable_cases(eligible, remaining, copay_pct, cap, expected, cap_applied):
    pay = compute_payable(Decimal(eligible), Decimal(remaining), Decimal(copay_pct), Decimal(cap))
    assert money_str(pay.amount) == expected
    assert pay.cap_applied is cap_applied


def test_sum_is_exact_where_float_is_not():
    total = sum_amounts(["0.10", "0.20"])  # float gives 0.30000000000000004
    assert total == Decimal("0.30")
    assert money_str(total) == "0.30"


def test_amount_with_sub_paise_precision_is_rejected():
    with pytest.raises(ValueError):
        parse_amount("12.345")


def test_negative_amount_is_rejected():
    with pytest.raises(ValueError):
        parse_amount("-1.00")


def test_copay_outside_0_to_100_is_rejected():
    with pytest.raises(ValueError):
        compute_payable(Decimal("100"), Decimal("0"), Decimal("101"), Decimal("1000"))


@pytest.mark.parametrize(("remaining", "cap"), [
    ("0.005", "150000.00"),  # deductible left with a half paisa
    ("0.00", "150000.005"),  # cap with a half paisa
])
def test_sub_paise_policy_or_claim_value_is_rejected(remaining, cap):
    with pytest.raises(ValueError, match="at most 2 decimals"):
        compute_payable(Decimal("1000.00"), Decimal(remaining), Decimal("10"), Decimal(cap))
