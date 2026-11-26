"""Exact-value tests for the Decimal ratio helpers. Offline, no fixtures needed."""

from decimal import Decimal

import pytest

from app import ratios
from app.ratios import RATIO_PLACES, round_to


def test_cagr_is_exact_for_a_perfect_square():
    # 1000 -> 1210 over 2 years: sqrt(1.21) - 1 = 0.1
    assert round_to(ratios.cagr(Decimal("1000"), Decimal("1210"), 2), RATIO_PLACES) == Decimal("0.1000")


def test_cagr_over_three_years_doubling():
    # 100 -> 200 over 3 years: 2 ** (1/3) - 1 = 0.259921...
    assert round_to(ratios.cagr(Decimal("100"), Decimal("200"), 3), RATIO_PLACES) == Decimal("0.2599")


def test_cagr_can_be_negative():
    assert round_to(ratios.cagr(Decimal("100"), Decimal("50"), 1), RATIO_PLACES) == Decimal("-0.5000")


def test_cagr_rejects_zero_or_negative_values():
    with pytest.raises(ValueError):
        ratios.cagr(Decimal("0"), Decimal("10"), 2)
    with pytest.raises(ValueError):
        ratios.cagr(Decimal("10"), Decimal("-5"), 2)


def test_yoy_growth_is_exact():
    # (1210 - 1100) / 1100 = 0.1
    assert round_to(ratios.yoy_growth(Decimal("1100"), Decimal("1210")), RATIO_PLACES) == Decimal("0.1000")


def test_divide_refuses_zero_denominator():
    with pytest.raises(ValueError, match="revenue"):
        ratios.divide(Decimal("1"), Decimal("0"), "revenue")


def test_rounding_is_half_even():
    assert round_to(Decimal("0.12345"), RATIO_PLACES) == Decimal("0.1234")  # 4 is even: stays
    assert round_to(Decimal("0.123456"), RATIO_PLACES) == Decimal("0.1235")


def test_interest_cover_exact_and_capped_when_no_interest():
    assert ratios.interest_cover(Decimal("242"), Decimal("22")) == Decimal("11")
    assert ratios.interest_cover(Decimal("242"), Decimal("0")) == Decimal("10")


def test_fcf_conversion_refuses_a_loss():
    assert round_to(ratios.fcf_conversion(Decimal("130"), Decimal("165")), RATIO_PLACES) == Decimal("0.7879")
    with pytest.raises(ValueError, match="net income"):
        ratios.fcf_conversion(Decimal("130"), Decimal("-5"))
