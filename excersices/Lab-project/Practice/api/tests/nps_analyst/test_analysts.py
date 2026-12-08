"""P3 and P4 analyst node tests, offline. Verifies tool numbers pass through, HITL preflight, and bad JSON raises."""

from pathlib import Path

import pytest

from bots.nps_analyst.nodes.analysts import AnalystNodes, parse_settings
from bots.nps_analyst.tools.survey import get_nps_overview
from bots.nps_analyst.tools.themes import get_comment_themes
from tests.nps_analyst.fakes import CHURN_JSON, SCORE_JSON, VOC_JSON, RoutedFakeChat

HOUSE = {"promoter": 0.03, "passive": 0.10, "detractor": 0.25}


def test_score_report_numbers_equal_the_tool_output() -> None:
    node = AnalystNodes(RoutedFakeChat(rules=[("ROLE:score_analyst", SCORE_JSON)]))
    report = node.score_analyst({"message": "Why?"})["score_report"]
    overview = get_nps_overview()
    assert report["overall_nps"] == overview["nps"] == 7.5
    assert report["moe_95"] == overview["moe_95"]
    assert report["worst_month"] == "2026-09"
    assert report["monthly"][-1]["nps"] == -30.8
    assert report["low_sample"] is False
    assert report["summary"] == "NPS is low and falling fast."


def test_bad_reply_raises_no_json_object() -> None:
    node = AnalystNodes(RoutedFakeChat(rules=[("ROLE:score_analyst", "not json at all")]))
    with pytest.raises(ValueError, match="no JSON object for ScoreNarrative"):
        node.score_analyst({"message": "Why?"})


def test_churn_report_carries_segment_nps_by_product() -> None:
    node = AnalystNodes(RoutedFakeChat(rules=[("ROLE:churn_risk", CHURN_JSON)]))
    report = node.churn_risk({"settings": {"rates": HOUSE}})["churn_report"]
    products = {row["product"] for row in report["nps_by_product"]}
    assert products == {"Savings", "Credit Card", "Home Loan", "Wealth"}
    assert all(row["low_sample"] for row in report["nps_by_product"])
    assert report["total_at_risk_lakh"] == 29.25
    assert report["risk_verdict"] == "HIGH"


def test_voice_of_customer_preserves_tool_themes() -> None:
    node = AnalystNodes(RoutedFakeChat(rules=[("ROLE:voice_of_customer", VOC_JSON)]))
    report = node.voice_of_customer({"message": "Why?"})["voc_report"]
    voc = get_comment_themes(group="detractor", top_n=5)
    assert report["group"] == "detractor"
    assert report["n"] > 0
    assert report["themes"] == voc["themes"]
    assert report["root_causes"] == ["login and OTP failures"]
    assert report["summary"] == "Detractors cannot log in."


def test_parse_settings_skip_valid_and_invalid() -> None:
    skipped, warn_skip = parse_settings({"action": "skip"})
    assert skipped.scenario == "house"
    assert skipped.focus == ""
    assert warn_skip is None

    non_dict, warn_none = parse_settings(None)
    assert non_dict.scenario == "house"
    assert warn_none is None

    valid, warn_valid = parse_settings({"scenario": "pessimistic", "focus": "Wealth"})
    assert valid.scenario == "pessimistic"
    assert valid.focus == "Wealth"
    assert warn_valid is None

    fallback, warn_invalid = parse_settings({"scenario": "bogus"})
    assert fallback.scenario == "house"
    assert fallback.focus == ""
    assert warn_invalid is not None
    assert warn_invalid.startswith("invalid settings, house defaults used:")


def test_settings_preflight_short_circuits_before_interrupt(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NPS_SURVEY_PATH", str(tmp_path / "does_not_exist.csv"))
    node = AnalystNodes(RoutedFakeChat(rules=[]))
    out = node.settings({"message": "Why?"})
    assert "run_error" in out
    assert out["reply"].startswith("I cannot run the NPS analysis:")
