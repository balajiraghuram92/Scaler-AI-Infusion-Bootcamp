"""Exact-value tests for multiples, enterprise value and the quality score. Offline."""

from decimal import Decimal

import pytest

from app import quality, valuation


def test_pe_ratio_exact():
    # price 50 / EPS 5 = 10.00x
    assert valuation.multiple(Decimal("50"), Decimal("5"), "EPS") == Decimal("10.00")


def test_ev_to_ebitda_exact():
    # EV 12000 / EBITDA 2000 = 6.00x
    assert valuation.multiple(Decimal("12000"), Decimal("2000"), "EBITDA") == Decimal("6.00")


def test_price_to_book_and_sales_exact():
    assert valuation.multiple(Decimal("10000"), Decimal("8000"), "equity") == Decimal("1.25")
    assert valuation.multiple(Decimal("10000"), Decimal("20000"), "revenue") == Decimal("0.50")


def test_market_cap_and_enterprise_value_exact():
    cap = valuation.market_cap(Decimal("50"), Decimal("200"))
    assert cap == Decimal("10000")
    assert valuation.enterprise_value(cap, Decimal("3000"), Decimal("1000")) == Decimal("12000")


def test_multiple_refuses_negative_earnings():
    with pytest.raises(ValueError, match="EPS"):
        valuation.multiple(Decimal("50"), Decimal("-1"), "EPS")


def test_quality_score_exact_on_hand_worked_inputs():
    # components: roe 0.10/0.20 = 0.5; leverage 1 - 1.0/2 = 0.5; cover 5/10 = 0.5; conversion 0.6
    # average = 2.1 / 4 = 0.525 -> score 52.5
    score = quality.quality_score(Decimal("0.10"), Decimal("1.0"), Decimal("5"), Decimal("0.6"))
    assert score == Decimal("52.5")


def test_quality_components_are_clamped_to_zero_and_one():
    full = quality.quality_score(Decimal("0.5"), Decimal("0"), Decimal("50"), Decimal("2"))
    assert full == Decimal("100")
    parts = quality.component_scores(Decimal("0.2"), Decimal("3"), Decimal("5"), Decimal("0.5"))
    assert parts["leverage"] == 0  # 1 - 3/2 is negative, so it clamps to 0
