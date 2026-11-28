"""P5 fact check: the brief's numbers, label-aware, and the retry route. Imports only P5 and earlier modules."""

from app.fact_check import expected_numbers, fact_check, route_after_fact_check
from tests.fakes import BAD_BRIEF, GOOD_BRIEF

EXPECTED = {
    "overall NPS": "+7.5",
    "latest month NPS": "-30.8",
    "total at risk (lakh)": "29.25",
    "top fix NPS points": "+15.0",
}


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


def test_same_figure_on_another_line_does_not_rescue_a_wrong_overall_nps():
    # Fix pass (27 Nov): the old check searched the whole brief, so a correct +7.5 elsewhere passed.
    brief = GOOD_BRIEF.replace("overall NPS is +7.5 on 40 answers.", "overall NPS is +7.0 on 40 answers.")
    brief += "\nNOTE: an earlier draft said +7.5."
    result = fact_check(brief, EXPECTED)
    assert result.passed is False
    assert result.failures == ["overall NPS: expected +7.5"]


def test_a_missing_labelled_line_fails_even_if_the_number_is_in_the_brief():
    brief = GOOD_BRIEF.replace("MONEY AT RISK: 29.25 lakh at house rates.", "MONEY AT RISK: see the table.")
    brief += "\nAPPENDIX: 29.25 lakh was the first estimate."
    result = fact_check(brief, EXPECTED)
    assert result.failures == ["total at risk (lakh): expected 29.25"]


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
