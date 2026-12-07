"""P3 analyst node tests, offline. Verifies tool numbers pass through untouched and bad JSON raises."""

import pytest

from app.nodes.analysts import AnalystNodes
from app.tools.survey import get_nps_overview
from tests.fakes import SCORE_JSON, RoutedFakeChat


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
