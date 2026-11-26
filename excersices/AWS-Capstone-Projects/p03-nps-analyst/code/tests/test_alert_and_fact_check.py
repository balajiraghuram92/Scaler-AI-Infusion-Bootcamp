"""Alert thresholds (pure Python) and the fact check that guards the brief's numbers."""

from app.alert import compute_alert
from app.fact_check import expected_numbers, fact_check, route_after_fact_check
from app.tools.survey import get_nps_overview
from tests.fakes import BAD_BRIEF, GOOD_BRIEF

EXPECTED = {
    "overall NPS": "+7.5",
    "latest month NPS": "-30.8",
    "total at risk (lakh)": "29.25",
    "top fix NPS points": "+15.0",
}


# ---- alert thresholds: boundaries are the point of these tests ----

def test_negative_latest_month_is_red():
    assert compute_alert(overall_nps=30.0, change_first_to_last=-5.0, latest_month_nps=-1.0).level == "RED"


def test_latest_month_of_exactly_zero_is_not_red():
    alert = compute_alert(overall_nps=30.0, change_first_to_last=-5.0, latest_month_nps=0.0)
    assert alert.level == "GREEN"


def test_drop_of_exactly_twenty_points_is_red():
    alert = compute_alert(overall_nps=30.0, change_first_to_last=-20.0, latest_month_nps=10.0)
    assert alert.level == "RED"
    assert any("fell 20.0 points" in r for r in alert.reasons)


def test_drop_of_exactly_ten_points_is_amber():
    assert compute_alert(overall_nps=30.0, change_first_to_last=-10.0, latest_month_nps=20.0).level == "AMBER"


def test_drop_just_under_ten_points_is_green():
    assert compute_alert(overall_nps=35.0, change_first_to_last=-9.9, latest_month_nps=30.0).level == "GREEN"


def test_overall_below_twenty_is_amber_and_exactly_twenty_is_green():
    assert compute_alert(overall_nps=19.9, change_first_to_last=0.0, latest_month_nps=19.9).level == "AMBER"
    assert compute_alert(overall_nps=20.0, change_first_to_last=0.0, latest_month_nps=20.0).level == "GREEN"


def test_missing_data_is_red_not_a_crash():
    alert = compute_alert(overall_nps=None, change_first_to_last=None, latest_month_nps=None)
    assert alert.level == "RED"
    assert alert.reasons == ["no survey answers to score"]


def test_fixture_run_is_red_with_the_real_reasons():
    score = get_nps_overview()
    alert = compute_alert(score["nps"], score["change_first_to_last"], score["monthly"][-1]["nps"])
    assert alert.level == "RED"
    assert any("-30.8" in r for r in alert.reasons)
    assert any("70.8" in r for r in alert.reasons)


# ---- fact check ----

def test_correct_brief_passes_every_expected_figure():
    result = fact_check(GOOD_BRIEF, EXPECTED)
    assert result.passed is True
    assert result.failures == []
    assert result.checked == 4


def test_deliberately_wrong_sign_is_caught():
    # The brief says 7.5 instead of +7.5. The sign is part of the fact, so this must fail.
    result = fact_check(BAD_BRIEF, EXPECTED)
    assert result.passed is False
    assert result.failures == ["overall NPS: expected +7.5"]


def test_wrong_latest_month_value_is_caught():
    wrong = GOOD_BRIEF.replace("-30.8", "-30.5")
    result = fact_check(wrong, EXPECTED)
    assert result.passed is False
    assert any("latest month NPS" in f for f in result.failures)


def test_unicode_minus_is_accepted():
    brief = GOOD_BRIEF.replace("-30.8", "−30.8")
    assert fact_check(brief, EXPECTED).passed is True


def test_expected_numbers_are_built_from_state_with_signs():
    state = {
        "score_report": {"overall_nps": 7.5, "monthly": [{"nps": 40.0}, {"nps": 8.3}, {"nps": -30.8}]},
        "churn_report": {"total_at_risk_lakh": 29.25},
        "action_plan": {"fixes_by_nps": [{"nps_points_gained": 15.0}]},
    }
    assert expected_numbers(state) == EXPECTED


def test_retry_route_retries_once_then_gives_up():
    failed = {"fact_check": {"passed": False, "failures": ["x"]}}
    assert route_after_fact_check({**failed, "writer_attempts": 1}) == "retry"
    assert route_after_fact_check({**failed, "writer_attempts": 2}) == "ok"  # limit reached: banner ships


def test_passed_check_goes_forward():
    assert route_after_fact_check({"fact_check": {"passed": True}, "writer_attempts": 1}) == "ok"
