"""P1 NPS maths against values counted by hand from tests/fixtures/nps_survey_fictional.csv (40 rows, FICTIONAL)."""

import pytest

from bots.nps_analyst.tools.survey import get_nps_overview


def test_overall_counts_and_nps_match_hand_count() -> None:
    overview = get_nps_overview()
    assert overview["n"] == 40
    assert (overview["promoters"], overview["passives"], overview["detractors"]) == (17, 9, 14)
    assert overview["promoter_pct"] == 42.5
    assert overview["detractor_pct"] == 35.0
    assert overview["nps"] == 7.5
    assert overview["low_sample"] is False


def test_overall_margin_of_error_matches_hand_calculation() -> None:
    # values: 17 x (+1), 9 x 0, 14 x (-1). mean 0.075; sum of squares 31.
    # sample variance = (31 - 40 x 0.075^2) / 39 = 0.78910; std = 0.88831
    # MOE = 1.96 x 0.88831 / sqrt(40) x 100 = 27.53
    assert get_nps_overview()["moe_95"] == pytest.approx(27.5, abs=0.05)


def test_monthly_nps_matches_hand_values() -> None:
    overview = get_nps_overview()
    months = [m["month"] for m in overview["monthly"]]
    nps = [m["nps"] for m in overview["monthly"]]
    counts = [m["n"] for m in overview["monthly"]]
    assert months == ["2026-07", "2026-08", "2026-09"]
    assert nps == [40.0, 8.3, -30.8]
    assert counts == [15, 12, 13]
    assert overview["change_first_to_last"] == -70.8
    assert all(m["low_sample"] for m in overview["monthly"])


def test_missing_env_and_bad_scores_return_error_dicts(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv("NPS_SURVEY_PATH")
    assert "error" in get_nps_overview()

    assert "error" in get_nps_overview(path=str(tmp_path / "missing.csv"))

    bad = tmp_path / "bad.csv"
    bad.write_text(
        "response_id,date,month,product,tenure,channel,score,comment,annual_revenue_inr\n"
        "X1,2026-07-01,2026-07,Savings,3y+,Phone,11,Fine,100000\n",
        encoding="utf-8",
    )
    result = get_nps_overview(path=str(bad))
    assert "error" in result
    assert "outside 0..10" in result["error"]
