"""NPS maths against values counted by hand from tests/fixtures/nps_survey_fictional.csv (40 rows).

Hand counts: Jul 9 promoters, 3 passives, 3 detractors (n=15); Aug 5, 3, 4 (n=12); Sep 3, 3, 7 (n=13).
Overall: 17 promoters, 9 passives, 14 detractors. NPS = (17 - 14) / 40 x 100 = +7.5.
"""

import pytest

from app.tools.risk import find_score_comment_mismatches, get_callback_list, get_revenue_at_risk
from app.tools.survey import get_nps_by_segment, get_nps_overview
from app.tools.themes import get_comment_themes
from app.tools.whatif import estimate_fix_impact


def test_overall_counts_and_nps_match_hand_count():
    overview = get_nps_overview()
    assert overview["n"] == 40
    assert (overview["promoters"], overview["passives"], overview["detractors"]) == (17, 9, 14)
    assert overview["promoter_pct"] == 42.5
    assert overview["detractor_pct"] == 35.0
    assert overview["nps"] == 7.5
    assert overview["low_sample"] is False


def test_overall_margin_of_error_matches_hand_calculation():
    # values: 17 x (+1), 9 x 0, 14 x (-1). mean 0.075; sum of squares 31.
    # sample variance = (31 - 40 x 0.075^2) / 39 = 0.78910; std = 0.88831
    # MOE = 1.96 x 0.88831 / sqrt(40) x 100 = 27.53
    assert get_nps_overview()["moe_95"] == pytest.approx(27.5, abs=0.05)


def test_monthly_nps_matches_hand_values():
    overview = get_nps_overview()
    months = [m["month"] for m in overview["monthly"]]
    nps = [m["nps"] for m in overview["monthly"]]
    counts = [m["n"] for m in overview["monthly"]]
    assert months == ["2026-07", "2026-08", "2026-09"]
    assert nps == [40.0, 8.3, -30.8]          # 6/15, 1/12, -4/13
    assert counts == [15, 12, 13]
    assert overview["change_first_to_last"] == -70.8
    assert all(m["low_sample"] for m in overview["monthly"])  # every month is under 30 answers


def test_september_worst_channel_is_mobile_app():
    result = get_nps_by_segment("channel", month="2026-09")
    first = result["segments"][0]
    assert first["channel"] == "Mobile App"
    assert first["n"] == 7                    # 1 promoter, 1 passive, 5 detractors
    assert first["nps"] == -57.1
    assert first["low_sample"] is True


def test_revenue_at_risk_house_and_pessimistic_match_hand_sums():
    # promoters 9,610,000; passives 3,570,000; detractors 9,120,000 (INR)
    # house: 0.03 x 9.61M + 0.10 x 3.57M + 0.25 x 9.12M = 2,925,300 -> 29.25 lakh
    # pessimistic: 0.05 x 9.61M + 0.15 x 3.57M + 0.35 x 9.12M = 4,208,000 -> 42.08 lakh
    assert get_revenue_at_risk()["total_at_risk_lakh"] == 29.25
    assert get_revenue_at_risk({"promoter": 0.05, "passive": 0.15, "detractor": 0.35})["total_at_risk_lakh"] == 42.08


def test_zero_churn_means_zero_money_at_risk():
    zero = {"promoter": 0.0, "passive": 0.0, "detractor": 0.0}
    assert get_revenue_at_risk(zero)["total_at_risk_lakh"] == 0.0


def test_wealth_is_the_largest_product_at_risk():
    # Wealth: promoters 4.5M x 0.03 + passive 0.8M x 0.10 + detractors 4.5M x 0.25 = 1,340,000 -> 13.4 lakh
    top = get_revenue_at_risk(group_by="product")["by_segment"][0]
    assert top["product"] == "Wealth"
    assert top["at_risk_lakh"] == 13.4


def test_login_fix_impact_matches_hand_count():
    # 6 of 14 detractors mention login/OTP. NPS gain = 6 / 40 x 100 = 15.0.
    # Their revenue 5,550,000 x (0.25 - 0.10) = 832,500 -> 8.325 lakh (Decimal, half-up to 2 places: 8.33)
    result = estimate_fix_impact("login_otp")
    assert result["k"] == 6
    assert result["n"] == 40
    assert result["nps_points_gained"] == 15.0
    assert result["lakh_saved"] == pytest.approx(8.325, abs=0.01)


def test_detractor_theme_counts_match_hand_count():
    themes = get_comment_themes(group="detractor", top_n=5)["themes"]
    assert [t["theme"] for t in themes] == ["login_otp", "fees", "queue_wait", "callback"]
    assert themes[0]["count"] == 6
    assert themes[0]["share_pct"] == 42.9  # 6 / 14


def test_callback_list_is_top_ten_detractors_by_revenue():
    result = get_callback_list()
    ids = [row["response_id"] for row in result["rows"]]
    assert result["count"] == 10
    assert ids[:3] == ["R034", "R035", "R038"]
    assert "R013" not in ids                  # 11th by revenue
    assert result["total_lakh"] == 84.9
    assert result["rows"][0]["reason"] == "login_otp"


def test_mismatch_finds_the_one_positive_comment_with_score_two():
    result = find_score_comment_mismatches()
    assert result["count"] == 1
    assert result["rows"][0]["response_id"] == "R040"
    assert result["rows"][0]["kind"] == "low_score_positive_comment"
    assert result["nps_if_low_scores_meant_10"] == 12.5  # (18 - 13) / 40 x 100


def test_invalid_inputs_return_error_dicts_and_never_raise(monkeypatch, tmp_path):
    assert "error" in get_nps_by_segment("salary")
    assert "error" in get_nps_by_segment("channel", month="2030-01")
    assert "error" in get_comment_themes(group="neutral")
    assert "error" in get_comment_themes(top_n=0)
    assert "error" in get_callback_list(limit=0)
    assert "error" in get_revenue_at_risk({"promoter": 0.1})
    assert "error" in get_revenue_at_risk({"promoter": 1.5, "passive": 0.1, "detractor": 0.2})
    assert "error" in estimate_fix_impact("not_a_theme")
    assert "error" in get_nps_overview(path=str(tmp_path / "missing.csv"))


def test_missing_env_and_bad_scores_return_error_dicts(monkeypatch, tmp_path):
    monkeypatch.delenv("NPS_SURVEY_PATH")
    assert "error" in get_nps_overview()

    bad = tmp_path / "bad.csv"
    bad.write_text(
        "response_id,date,month,product,tenure,channel,score,comment,annual_revenue_inr\n"
        "X1,2026-07-01,2026-07,Savings,3y+,Phone,11,Fine,100000\n",
        encoding="utf-8",
    )
    result = get_nps_overview(path=str(bad))
    assert "error" in result
    assert "outside 0..10" in result["error"]
