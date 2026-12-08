"""Trend detector (site 2.5): moving averages and the five-day comparison, in Decimal. Offline, no LLM."""

from decimal import Decimal

import pytest

from bots.finance_agent.finance.trend import moving_average, trend_label


def prices(values) -> list[Decimal]:
    return [Decimal(str(value)) for value in values]


def test_the_first_moving_average_is_the_mean_of_the_first_window():
    assert moving_average(prices(range(1, 21))) == [Decimal("10.50")]  # (1 + ... + 20) / 20


def test_the_window_slides_one_day_at_a_time():
    assert moving_average(prices([1, 2, 3, 4]), window=2) == [Decimal("1.50"), Decimal("2.50"), Decimal("3.50")]


def test_rising_prices_are_an_uptrend():
    assert trend_label(prices(range(1, 31))) == "Uptrend"


def test_falling_prices_are_a_downtrend():
    assert trend_label(prices(range(30, 0, -1))) == "Downtrend"


def test_flat_prices_are_a_downtrend_by_the_site_rule():
    assert trend_label(prices([5] * 25)) == "Downtrend"


def test_too_few_prices_fail_fast():
    with pytest.raises(ValueError, match="need at least 20"):
        moving_average(prices(range(1, 10)))
    with pytest.raises(ValueError, match="need 25 prices"):
        trend_label(prices(range(1, 21)))  # 20 prices give one average, so there is no five-day lookback


def test_floats_are_refused_so_the_averages_stay_exact():
    with pytest.raises(ValueError, match="Decimal"):
        moving_average([1.0] * 20)
