"""Health bands and scoring checks: the site's boundaries, decided by code."""

from decimal import Decimal

import pytest

from app.health.bands import liquidity_band, profitability_band
from app.health.scoring import check_scores, score_gap

D = Decimal


@pytest.mark.parametrize(("name", "pct", "band"), [
    ("roa", D("26.13"), "strong"),
    ("roa", D("5"), "moderate"),
    ("roa", D("5.01"), "strong"),
    ("roa", D("2"), "moderate"),
    ("roa", D("1.99"), "weak"),
    ("roe", D("8"), "moderate"),
    ("gross_margin", D("20"), "moderate"),
    ("net_margin", D("4.9"), "weak"),
])
def test_profitability_boundaries(name, pct, band):
    assert profitability_band(name, pct) == band


@pytest.mark.parametrize(("name", "value", "band"), [
    ("current_ratio", D("0.9"), "warning (below 1.0)"),
    ("current_ratio", D("1.0"), "moderate"),
    ("current_ratio", D("1.5"), "healthy"),
    ("current_ratio", D("3.0"), "healthy"),
    ("current_ratio", D("3.1"), "healthy, but maybe idle cash (above 3.0)"),
    ("quick_ratio", D("1.0"), "caution (below 1.0)"),
    ("quick_ratio", D("1.01"), "healthy"),
    ("debt_to_equity", D("2.0"), "moderate"),
    ("debt_to_equity", D("2.01"), "high leverage (above 2.0)"),
    ("debt_to_equity", D("1.5"), "healthy"),
    ("debt_to_equity", D("0.3"), "healthy"),
    ("debt_to_equity", D("0.29"), "conservative (below 0.3)"),
    ("interest_coverage", D("3.0"), "moderate"),
    ("interest_coverage", D("1.5"), "moderate"),
    ("interest_coverage", D("1.4"), "distress risk (below 1.5)"),
    ("interest_coverage", D("3.01"), "healthy"),
])
def test_liquidity_boundaries(name, value, band):
    assert liquidity_band(name, value) == band


def test_a_reply_must_score_exactly_the_present_metrics():
    with pytest.raises(ValueError, match="cover exactly"):
        check_scores({"roa": 7}, {"roa", "roe"})
    check_scores({"roa": 7, "roe": 6}, {"roa", "roe"})


def test_scores_must_be_between_1_and_10():
    with pytest.raises(ValueError, match="1 to 10"):
        check_scores({"roa": 11}, {"roa"})


def test_the_gap_is_the_distance_from_the_metric_average():
    assert score_gap({"roa": 8, "roe": 6}, 7) == 0.0
    assert score_gap({"roa": 8, "roe": 6}, 3) == 4.0
