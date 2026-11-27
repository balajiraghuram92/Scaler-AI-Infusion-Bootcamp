"""P3 and P4 analyst nodes, offline. The numbers must come from the tools, and a bad reply must be refused.

Imports only P1 to P4 modules (nodes/analysts.py, tools, tests/fakes.py).
"""

import pytest

from app.nodes.analysts import AnalystNodes
from app.tools.survey import get_nps_overview
from tests.fakes import CHURN_JSON, SCORE_JSON, RoutedFakeChat

HOUSE = {"promoter": 0.03, "passive": 0.10, "detractor": 0.25}


def test_score_report_numbers_equal_the_tool_output():
    node = AnalystNodes(RoutedFakeChat(rules=[("ROLE:score_analyst", SCORE_JSON)]))
    report = node.score_analyst({"message": "Why?"})["score_report"]
    overview = get_nps_overview()
    assert report["overall_nps"] == overview["nps"] == 7.5
    assert report["moe_95"] == overview["moe_95"]
    assert report["worst_month"] == "2026-09"
    assert report["monthly"][-1]["nps"] == -30.8
    assert report["low_sample"] is False
    assert report["summary"] == "NPS is low and falling fast."


def test_bad_reply_raises_no_json_object():
    node = AnalystNodes(RoutedFakeChat(rules=[("ROLE:score_analyst", "not json at all")]))
    with pytest.raises(ValueError, match="no JSON object for ScoreNarrative"):
        node.score_analyst({"message": "Why?"})


def test_churn_report_carries_segment_nps_by_product():
    # Fix pass (27 Nov): the churn analyst reads segment NPS too (the site's tool list), so it can
    # say which product is quiet but costly.
    node = AnalystNodes(RoutedFakeChat(rules=[("ROLE:churn_risk", CHURN_JSON)]))
    report = node.churn_risk({"settings": {"rates": HOUSE}})["churn_report"]
    products = {row["product"] for row in report["nps_by_product"]}
    assert products == {"Savings", "Credit Card", "Home Loan", "Wealth"}
    assert all(row["low_sample"] for row in report["nps_by_product"])  # 40 answers across four products
    assert report["total_at_risk_lakh"] == 29.25
    assert report["risk_verdict"] == "HIGH"  # 29.25 of 223.0 lakh is 13.1%, at or above 10%
