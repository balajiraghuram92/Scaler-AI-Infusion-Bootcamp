"""Offline tests for reorder/maths.py. The worked examples are the same numbers as in the docstrings."""

from __future__ import annotations

from decimal import Decimal

from reorder.maths import economic_order_quantity, reorder_point, safety_stock


def test_each_reorder_module_is_under_the_150_line_guide():
    """DESIGN D8: no reorder module passes the 150-line guide. Modules that a later phase adds are skipped until then."""
    from pathlib import Path

    import reorder

    folder = Path(reorder.__file__).parent
    for name in ("common.py", "maths.py", "decision.py"):
        if not (folder / name).exists():
            continue
        lines = (folder / name).read_text(encoding="utf-8").splitlines()
        assert len(lines) <= 150, f"{name} has {len(lines)} lines"


def test_reorder_point_worked_example():
    result = reorder_point(12, 5, 20)  # 12 x 5 + 20 = 80
    assert result.ok
    assert result.value == 80


def test_safety_stock_worked_example():
    result = safety_stock(Decimal("1.65"), 4, 9)  # 1.65 x 4 x sqrt(9) = 19.8, rounds up to 20
    assert result.ok
    assert result.value == 20


def test_eoq_worked_example():
    result = economic_order_quantity(1200, 50, 6)  # sqrt(2 x 1200 x 50 / 6) = 141.42..., rounds up to 142
    assert result.ok
    assert result.value == 142


def test_rounds_up_not_to_nearest():
    result = reorder_point(Decimal("10.1"), 3, 0)  # 30.3 rounds up to 31, not 30
    assert result.value == 31


def test_zero_demand_is_refused_like_p15():
    # Decided 28 Nov 2026 (DESIGN section 12, item 4): p15 raises on demand of zero, so this package refuses it too.
    result = reorder_point(0, 5, 0)
    assert not result.ok
    assert result.value is None
    assert "avg_daily_demand must be above zero" in result.error


def test_zero_demand_gives_zero_eoq():
    result = economic_order_quantity(0, 50, 6)
    assert result.ok
    assert result.value == 0


def test_zero_sigma_gives_zero_safety_stock():
    result = safety_stock(Decimal("1.65"), 0, 9)
    assert result.ok
    assert result.value == 0


def test_negative_demand_returns_an_error_value_not_an_exception():
    result = reorder_point(-1, 5, 20)
    assert not result.ok
    assert result.value is None
    assert "avg_daily_demand" in result.error


def test_negative_lead_time_is_an_error_value():
    result = safety_stock(Decimal("1.65"), 4, -9)
    assert not result.ok
    assert "lead_time_days" in result.error


def test_float_input_is_refused():
    result = reorder_point(12.0, 5, 20)
    assert not result.ok
    assert "not float" in result.error


def test_nan_input_is_refused():
    result = reorder_point("NaN", 5, 0)
    assert not result.ok
    assert "finite" in result.error


def test_zero_holding_cost_is_refused():
    result = economic_order_quantity(1200, 50, 0)
    assert not result.ok
    assert "holding_cost_per_unit_year must be above zero" in result.error


def test_zero_order_cost_is_refused():
    result = economic_order_quantity(1200, 0, 6)
    assert not result.ok
    assert "order_cost must be above zero" in result.error


def test_non_numeric_text_is_refused():
    result = reorder_point("twelve", 5, 20)
    assert not result.ok
    assert "must be a number" in result.error
