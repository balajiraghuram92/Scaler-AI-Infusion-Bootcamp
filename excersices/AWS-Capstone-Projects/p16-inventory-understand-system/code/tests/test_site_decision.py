"""Offline tests for reorder_decision in reorder/decision.py, using the site's worked numbers.

Source: the "reorder maths, with every number shown" table on the site's Understand page (Project 16).
Kept in its own file so that the Phase 1 to 4 tests collect before this function exists.
"""

from __future__ import annotations

from decimal import Decimal

from reorder.decision import reorder_decision


def test_site_sku001_is_not_reordered_and_has_one_day_left():
    result = reorder_decision(100, 10, 7, 20)  # ROP 10 x 7 + 20 = 90; 100 > 90; (100 - 90) / 10 = 1.0
    assert result.ok
    assert result.value.reorder_point == 90
    assert result.value.reorder_now is False
    assert result.value.days_left == Decimal("1.0")
    assert result.value.quantity == 0


def test_site_sku002_reorders_55_units():
    result = reorder_decision(40, 8, 5, 15)  # ROP 8 x 5 + 15 = 55; 40 <= 55; quantity 55 + 40 - 40 = 55
    assert result.ok
    assert result.value.reorder_point == 55
    assert result.value.reorder_now is True
    assert result.value.quantity == 55
    assert result.value.days_left == 0


def test_site_sku003_has_28_days_left():
    result = reorder_decision(200, 5, 10, 10)  # ROP 5 x 10 + 10 = 60; 200 > 60; (200 - 60) / 5 = 28.0
    assert result.ok
    assert result.value.reorder_point == 60
    assert result.value.reorder_now is False
    assert result.value.days_left == Decimal("28.0")


def test_site_inline_example_gives_1_25_days_exact():
    # The site's chat example: stock 50, demand 8, lead 5, no safety stock. ROP 40, (50 - 40) / 8 = 1.25.
    # The site says "about 1.2 days" for display; the function keeps the exact value.
    result = reorder_decision(50, 8, 5, 0)
    assert result.ok
    assert result.value.reorder_point == 40
    assert result.value.days_left == Decimal("1.25")


def test_stock_equal_to_reorder_point_triggers_an_order():
    result = reorder_decision(90, 10, 7, 20)  # 90 <= 90, so reorder; quantity 90 + 70 - 90 = 70
    assert result.ok
    assert result.value.reorder_now is True
    assert result.value.quantity == 70


def test_decision_quantity_rounds_up_to_a_whole_unit():
    result = reorder_decision(0, Decimal("10.1"), 3, 0)  # ROP ceil(30.3) = 31; quantity 31 + 30.3 - 0 = 61.3 -> 62
    assert result.ok
    assert result.value.reorder_point == 31
    assert result.value.quantity == 62


def test_zero_demand_is_refused_whatever_the_stock_level():
    # Decided 28 Nov 2026, same rule as p15 (DESIGN section 12, item 4). Stock above the ROP and stock
    # below it are both refused, so no caller gets days left or a quantity from a demand of zero.
    above = reorder_decision(50, 0, 5, 0)  # would divide by zero for days left
    below = reorder_decision(0, 0, 5, 20)  # ROP 20; 0 <= 20 would be a reorder
    for result in (above, below):
        assert not result.ok
        assert "avg_daily_demand must be above zero" in result.error


def test_negative_current_stock_is_an_error_value():
    result = reorder_decision(-5, 10, 7, 20)
    assert not result.ok
    assert "current_stock" in result.error


def test_float_current_stock_is_refused():
    result = reorder_decision(100.0, 10, 7, 20)
    assert not result.ok
    assert "not float" in result.error


def test_numeric_string_current_stock_is_refused_strict_rule():
    # Decided 28 Nov 2026: strict. "100" from a CSV row or a form is text, so the decision refuses it.
    result = reorder_decision("100", 10, 7, 20)
    assert not result.ok
    assert result.value is None
    assert "current_stock must be a number, not text" in result.error


def test_bool_current_stock_is_refused():
    result = reorder_decision(True, 10, 7, 20)
    assert not result.ok
    assert "current_stock must be a Decimal or int, not bool" in result.error
