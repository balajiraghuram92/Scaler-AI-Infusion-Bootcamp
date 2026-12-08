"""P4 alert thresholds (pure Python). Verifies RED/AMBER/GREEN and churn verdict boundaries."""

from bots.nps_analyst.alert import churn_verdict, compute_alert
from bots.nps_analyst.tools.survey import get_nps_overview


def test_negative_latest_month_is_red() -> None:
    assert compute_alert(overall_nps=30.0, change_first_to_last=-5.0, latest_month_nps=-1.0).level == "RED"


def test_latest_month_of_exactly_zero_is_not_red() -> None:
    alert = compute_alert(overall_nps=30.0, change_first_to_last=-5.0, latest_month_nps=0.0)
    assert alert.level == "GREEN"


def test_drop_of_exactly_twenty_points_is_red() -> None:
    alert = compute_alert(overall_nps=30.0, change_first_to_last=-20.0, latest_month_nps=10.0)
    assert alert.level == "RED"
    assert any("fell 20.0 points" in r for r in alert.reasons)


def test_drop_of_exactly_ten_points_is_amber() -> None:
    assert compute_alert(overall_nps=30.0, change_first_to_last=-10.0, latest_month_nps=20.0).level == "AMBER"


def test_drop_just_under_ten_points_is_green() -> None:
    assert compute_alert(overall_nps=35.0, change_first_to_last=-9.9, latest_month_nps=30.0).level == "GREEN"


def test_overall_below_twenty_is_amber_and_exactly_twenty_is_green() -> None:
    assert compute_alert(overall_nps=19.9, change_first_to_last=0.0, latest_month_nps=19.9).level == "AMBER"
    assert compute_alert(overall_nps=20.0, change_first_to_last=0.0, latest_month_nps=20.0).level == "GREEN"


def test_missing_data_is_red_not_a_crash() -> None:
    alert = compute_alert(overall_nps=None, change_first_to_last=None, latest_month_nps=None)
    assert alert.level == "RED"
    assert alert.reasons == ["no survey answers to score"]


def test_fixture_run_is_red_with_the_real_reasons() -> None:
    score = get_nps_overview()
    alert = compute_alert(score["nps"], score["change_first_to_last"], score["monthly"][-1]["nps"])
    assert alert.level == "RED"
    assert any("-30.8" in r for r in alert.reasons)
    assert any("70.8" in r for r in alert.reasons)


def test_churn_verdict_boundaries_use_the_share_of_revenue() -> None:
    assert churn_verdict(at_risk_lakh=10.0, revenue_lakh=100.0) == "HIGH"     # exactly 10%
    assert churn_verdict(at_risk_lakh=5.0, revenue_lakh=100.0) == "MEDIUM"    # exactly 5%
    assert churn_verdict(at_risk_lakh=4.99, revenue_lakh=100.0) == "LOW"
    assert churn_verdict(at_risk_lakh=29.25, revenue_lakh=223.0) == "HIGH"    # the fixture at house rates
    assert churn_verdict(at_risk_lakh=0.0, revenue_lakh=0.0) == "LOW"         # no revenue: no division
