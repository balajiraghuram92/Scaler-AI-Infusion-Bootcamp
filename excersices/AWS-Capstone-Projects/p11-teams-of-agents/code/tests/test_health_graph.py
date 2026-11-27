"""Health analyzer: bands in code, one scoring reply, at most one revision, and a portfolio run where one failure is one row."""

import asyncio

from app.health.data import load_health
from app.health.graph import build_health_graph
from app.health.portfolio import analyze_portfolio
from helpers import FIXTURES, RecordingFakeChat, reply

COMPANIES = load_health(FIXTURES / "health_companies.json")
CONFIG = {"configurable": {"user_id": "analyst-01"}}
METRICS = ["roa", "roe", "net_margin", "gross_margin", "current_ratio", "quick_ratio", "debt_to_equity",
           "interest_coverage"]


def scored(overall, metric_score=7):
    return reply({"scores": {name: metric_score for name in METRICS}, "overall": overall, "report": "scripted"})


def run(llm, ticker):
    graph = build_health_graph(llm, COMPANIES)
    return graph.invoke({"ticker": ticker, "revisions": 0, "audit": []}, CONFIG)


def test_a_consistent_score_completes_in_one_model_call():
    llm = RecordingFakeChat(responses=[scored(7)])
    state = run(llm, "astr")
    assert state["status"] == "complete"
    assert state["profitability"]["roa"]["band"] == "strong"
    assert state["liquidity"]["interest_coverage"]["band"] == "healthy"
    assert len(llm.seen) == 1
    done = [event["node"] for event in state["audit"] if event["kind"] == "node_done"]
    assert done == ["load_company", "band_profitability", "band_liquidity", "score_report", "evaluate_scores"]


def test_a_bank_gets_the_rubric_warning_and_the_prompt_carries_it():
    llm = RecordingFakeChat(responses=[scored(6)])
    state = run(llm, "KLP")
    assert "Bank or financial firm" in state["rubric_warning"]
    assert "Bank or financial firm" in llm.seen[0]


def test_an_inconsistent_overall_gets_one_revision_then_passes():
    llm = RecordingFakeChat(responses=[scored(2), scored(7)])  # metric average 7, first overall 2: gap 5
    state = run(llm, "ASTR")
    assert state["status"] == "complete"
    assert state["revisions"] == 1
    assert len(llm.seen) == 2
    assert "Revise the overall score" in llm.seen[1]


def test_a_second_mismatch_ends_as_needs_review_not_as_a_pass():
    llm = RecordingFakeChat(responses=[scored(2), scored(3)])
    state = run(llm, "ASTR")
    assert state["status"] == "needs_review"
    assert state["revisions"] == 1
    assert len(llm.seen) == 2


def test_an_unknown_ticker_escalates_before_any_model_call():
    llm = RecordingFakeChat(responses=[])
    state = run(llm, "ZZZZ")
    assert state["status"] == "escalated"
    assert state["escalation"]["node"] == "load_company"
    assert llm.seen == []


def test_the_portfolio_runs_every_company_and_keeps_a_failure_as_one_row():
    llm = RecordingFakeChat(responses=[scored(7), scored(7), scored(7)])
    graph = build_health_graph(llm, COMPANIES)
    results = asyncio.run(analyze_portfolio(graph, ["ASTR", "ZZZZ", "NIMB"], actor="analyst-01"))
    statuses = [r["status"] if isinstance(r, dict) else "exception" for r in results]
    assert statuses == ["complete", "escalated", "complete"]
    assert len(llm.seen) == 2
