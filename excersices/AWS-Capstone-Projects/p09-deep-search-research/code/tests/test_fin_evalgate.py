"""Golden-set checks: the regression gate (5 points, absolute) and the metric match against the site's NVIDIA numbers."""
from decimal import Decimal

from app.fin.evalgate import MAX_DROP, metric_matches, regression_gate, score_metrics
from tests.fin_fakes import nvda_metrics


def test_a_drop_of_four_points_may_ship_and_six_points_may_not():
    assert regression_gate(0.92, 0.88) is True
    assert regression_gate(0.92, 0.86) is False
    assert MAX_DROP == 0.05


def test_a_rise_always_passes_the_gate():
    assert regression_gate(0.80, 0.95) is True


def test_an_unknown_value_never_matches():
    assert metric_matches(None, Decimal("68.5")) is False
    assert metric_matches(Decimal("68.5"), Decimal("68.5")) is True
    assert metric_matches(Decimal("68.7"), Decimal("68.5")) is False  # outside the 0.1 tolerance


def test_nvidia_worked_numbers_score_full_marks():
    expected = {
        "revenue": Decimal("60922.0"),
        "revenue_growth": Decimal("125.9"),
        "gross_margin": Decimal("72.7"),
        "operating_margin": Decimal("54.1"),
        "pe_ratio": Decimal("68.5"),
    }
    assert score_metrics(nvda_metrics(), expected) == 1.0


def test_a_wrong_field_lowers_the_score_and_an_empty_expectation_scores_zero():
    expected = {"pe_ratio": Decimal("20.0"), "gross_margin": Decimal("72.7")}
    assert score_metrics(nvda_metrics(), expected) == 0.5
    assert score_metrics(nvda_metrics(), {}) == 0.0
