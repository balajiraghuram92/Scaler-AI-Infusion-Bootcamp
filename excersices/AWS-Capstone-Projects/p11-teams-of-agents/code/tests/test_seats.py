"""Technical seat: indicators computed in code from a price list, then the tilt rule."""

import math
import statistics

import pytest

from app.committee.seats import annual_volatility, rsi, sma, technical_tilt


def test_sma_needs_a_full_window():
    assert sma([1.0, 2.0, 3.0], 3) == 2.0
    assert sma([1.0, 2.0], 3) is None


def test_rsi_is_100_on_a_straight_rise_and_50_on_a_flat_line():
    assert rsi([float(i) for i in range(1, 30)]) == pytest.approx(100.0)
    assert rsi([10.0] * 30) == pytest.approx(50.0)


def test_rsi_needs_one_more_price_than_its_window():
    assert rsi([1.0] * 14) is None


def test_flat_prices_have_zero_volatility():
    assert annual_volatility([100.0] * 40) == pytest.approx(0.0)


def test_volatility_matches_the_sample_formula_annualised():
    closes = [100.0 + (i % 5) for i in range(40)]
    returns = [closes[i] / closes[i - 1] - 1.0 for i in range(len(closes) - 30, len(closes))]
    assert annual_volatility(closes) == pytest.approx(statistics.stdev(returns) * math.sqrt(252))


def test_the_tilt_is_bullish_when_price_is_above_both_averages_in_order():
    assert technical_tilt([100.0 + i for i in range(250)])["tilt"] == "BULLISH"


def test_the_tilt_is_bearish_when_price_is_below_both_averages():
    assert technical_tilt([400.0 - i for i in range(250)])["tilt"] == "BEARISH"


def test_a_short_history_is_neutral_not_a_guess():
    assert technical_tilt([100.0 + i for i in range(30)])["tilt"] == "NEUTRAL"
