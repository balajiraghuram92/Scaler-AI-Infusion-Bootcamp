"""Reorder maths (offline, pure Python). The numbers are the site's worked examples and the rounding rules."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.agent.reorder import calculate


def test_reorder_point_and_quantity_for_a_due_sku():
    result = calculate(on_hand=40, avg_daily_demand=Decimal("8"), lead_time_days=5, safety_stock=15)

    assert result.reorder_point == Decimal("55")
    assert result.reorder_now is True
    assert result.order_quantity == 55  # 55 + 8 x 5 - 40
    assert result.days_to_reorder is None


def test_days_left_is_rounded_half_even_to_one_place():
    result = calculate(on_hand=50, avg_daily_demand=Decimal("8"), lead_time_days=5, safety_stock=0)

    assert result.reorder_now is False
    assert result.days_to_reorder == Decimal("1.2")  # 1.25 rounds to 1.2 (half to even), as the site says "about 1.2"


def test_fractional_demand_rounds_the_quantity_up_to_whole_units():
    result = calculate(on_hand=5, avg_daily_demand=Decimal("2.4"), lead_time_days=3, safety_stock=4)

    assert result.reorder_point == Decimal("11.2")
    assert result.order_quantity == 14  # 11.2 + 7.2 - 5 = 13.4, rounded up to 14 units


@pytest.mark.parametrize(
    ("on_hand", "demand", "lead", "safety", "message"),
    [
        (-1, Decimal("8"), 5, 0, "must not be negative"),
        (10, Decimal("0"), 5, 0, "greater than zero"),
    ],
)
def test_bad_inputs_are_refused(on_hand, demand, lead, safety, message):
    with pytest.raises(ValueError, match=message):
        calculate(on_hand, demand, lead, safety)
