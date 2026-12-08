"""P2 hands: segments, themes, revenue at risk, mismatches, callbacks, what-if ranking and the error contract."""

import pytest

from bots.nps_analyst.tools.guard import require_ok
from bots.nps_analyst.tools.risk import find_score_comment_mismatches, get_callback_list, get_revenue_at_risk
from bots.nps_analyst.tools.survey import get_nps_by_segment
from bots.nps_analyst.tools.themes import get_comment_themes
from bots.nps_analyst.tools.whatif import estimate_fix_impact, rank_fixes


def test_september_worst_channel_is_mobile_app() -> None:
    result = get_nps_by_segment("channel", month="2026-09")
    first = result["segments"][0]
    assert first["channel"] == "Mobile App"
    assert first["n"] == 7
    assert first["nps"] == -57.1
    assert first["low_sample"] is True


def test_revenue_at_risk_house_and_pessimistic_match_hand_sums() -> None:
    assert get_revenue_at_risk()["total_at_risk_lakh"] == 29.25
    assert (
        get_revenue_at_risk({"promoter": 0.05, "passive": 0.15, "detractor": 0.35})["total_at_risk_lakh"]
        == 42.08
    )


def test_zero_churn_means_zero_money_at_risk() -> None:
    zero = {"promoter": 0.0, "passive": 0.0, "detractor": 0.0}
    assert get_revenue_at_risk(zero)["total_at_risk_lakh"] == 0.0


def test_wealth_is_the_largest_product_at_risk() -> None:
    top = get_revenue_at_risk(group_by="product")["by_segment"][0]
    assert top["product"] == "Wealth"
    assert top["at_risk_lakh"] == 13.4


def test_login_fix_impact_matches_hand_count() -> None:
    result = estimate_fix_impact("login_otp")
    assert result["k"] == 6
    assert result["n"] == 40
    assert result["nps_points_gained"] == 15.0
    assert result["lakh_saved"] == pytest.approx(8.325, abs=0.01)


def test_rank_fixes_puts_login_first_by_nps_points() -> None:
    ranked = rank_fixes()
    assert ranked["fixes_by_nps"][0]["theme"] == "login_otp"
    assert "error" not in ranked


def test_detractor_theme_counts_match_hand_count() -> None:
    themes = get_comment_themes(group="detractor", top_n=5)["themes"]
    assert [t["theme"] for t in themes] == ["login_otp", "fees", "queue_wait", "callback"]
    assert themes[0]["count"] == 6
    assert themes[0]["share_pct"] == 42.9


def test_callback_list_is_top_ten_detractors_by_revenue() -> None:
    result = get_callback_list()
    ids = [row["response_id"] for row in result["rows"]]
    assert result["count"] == 10
    assert ids[:3] == ["R034", "R035", "R038"]
    assert "R013" not in ids
    assert result["total_lakh"] == 84.9
    assert result["rows"][0]["reason"] == "login_otp"


def test_mismatch_finds_the_one_positive_comment_with_score_two() -> None:
    result = find_score_comment_mismatches()
    assert result["count"] == 1
    assert result["rows"][0]["response_id"] == "R040"
    assert result["rows"][0]["kind"] == "low_score_positive_comment"
    assert result["nps_if_low_scores_meant_10"] == 12.5


def test_invalid_inputs_return_error_dicts_and_require_ok_raises() -> None:
    assert "error" in get_nps_by_segment("salary")
    assert "error" in get_nps_by_segment("channel", month="2030-01")
    assert "error" in get_comment_themes(group="neutral")
    assert "error" in get_comment_themes(top_n=0)
    assert "error" in get_callback_list(limit=0)
    assert "error" in get_revenue_at_risk({"promoter": 0.1})
    assert "error" in get_revenue_at_risk({"promoter": 1.5, "passive": 0.1, "detractor": 0.2})
    assert "error" in estimate_fix_impact("not_a_theme")

    with pytest.raises(RuntimeError, match="bad tool"):
        require_ok({"error": "bad tool"})
    assert require_ok({"ok": True}) == {"ok": True}
