"""Health analyzer graph (site Section 7.5): load, band profitability, band liquidity, score, evaluate.

Sequential pipeline with shared state. The evaluator checks the overall score against the metric scores and sends the
reply back once. A second mismatch ends the run as needs_review. Node names differ from state keys on purpose.
"""

from langchain_core.runnables import RunnableConfig
import operator
from decimal import Decimal
from typing import Annotated, Any, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from app.core.llm_json import ask_json
from app.core.resilience import guarded, route_unless_escalated
from app.health.bands import (
    BANK_WARNING,
    LIQUIDITY_METRICS,
    PROFIT_METRICS,
    liquidity_band,
    profitability_band,
)
from app.health.prompts import scoring_prompt
from app.health.scoring import CONSISTENCY_TOLERANCE, HealthScores, check_scores, present_metrics, score_gap

MAX_REVISIONS = 1


class HealthState(TypedDict, total=False):
    ticker: str
    company: dict[str, Any]        # name, sector and ratios as text
    rubric_warning: str            # set for banks only
    profitability: dict[str, Any]  # value and band per metric
    liquidity: dict[str, Any]
    scores: dict[str, Any]         # the last scoring reply (HealthScores as a dict)
    revisions: int
    consistency: dict[str, Any]
    status: str                    # complete | needs_review | escalated
    escalation: dict[str, Any]
    audit: Annotated[list[dict[str, Any]], operator.add]


def make_load(companies: dict[str, dict[str, Any]]):
    def load_company(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        ticker = str(state["ticker"]).upper()
        row = companies.get(ticker)
        if row is None:
            raise ValueError(f"unknown ticker {ticker!r}")  # the guard retries, then the run escalates
        update: dict[str, Any] = {"ticker": ticker, "company": row}
        if row["sector"] == "Financial Services":
            update["rubric_warning"] = BANK_WARNING
        return update

    return load_company


def _band_rows(state: dict[str, Any], names: tuple[str, ...], band) -> dict[str, Any]:
    """A missing value stays missing: its band is 'missing' and the scorer is told not to score it."""
    rows: dict[str, Any] = {}
    for name in names:
        value = state["company"]["ratios"].get(name)
        rows[name] = {"value": value, "band": band(name, Decimal(value)) if value is not None else "missing"}
    return rows


def make_profit_bands():
    def band_profitability(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        return {"profitability": _band_rows(state, PROFIT_METRICS, profitability_band)}

    return band_profitability


def make_liquidity_bands():
    def band_liquidity(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        return {"liquidity": _band_rows(state, LIQUIDITY_METRICS, liquidity_band)}

    return band_liquidity


def make_score(llm: BaseChatModel):
    def score_report(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        expected = present_metrics(state["profitability"], state["liquidity"])
        note = ""
        if state.get("consistency") and not state["consistency"]["consistent"]:
            note = (f"Your last overall score was {state['scores']['overall']}, which is {state['consistency']['gap']} "
                    "away from the metric average. Revise the overall score so it agrees with the metric scores.")
        reply = ask_json(llm, scoring_prompt(state, expected, note), HealthScores)
        check_scores(reply.scores, expected)
        return {"scores": reply.model_dump()}

    return score_report


def make_evaluate():
    def evaluate_scores(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        gap = score_gap(state["scores"]["scores"], state["scores"]["overall"])
        consistent = gap <= CONSISTENCY_TOLERANCE
        check = {"gap": round(gap, 2), "consistent": consistent}
        if consistent:
            return {"consistency": check, "status": "complete"}
        if state.get("revisions", 0) < MAX_REVISIONS:
            return {"consistency": check, "revisions": state.get("revisions", 0) + 1}  # back to scoring
        return {"consistency": check, "status": "needs_review"}

    return evaluate_scores


def route_after_evaluate(state: dict[str, Any]) -> str:
    return "end" if state.get("status") else "score_report"


def build_health_graph(llm: BaseChatModel, companies: dict[str, dict[str, Any]]):
    def agent(name: str, fn: Any):
        return guarded(name, fn, key_field="ticker")

    b = StateGraph(HealthState)
    b.add_node("load_company", agent("load_company", make_load(companies)))
    b.add_node("band_profitability", agent("band_profitability", make_profit_bands()))
    b.add_node("band_liquidity", agent("band_liquidity", make_liquidity_bands()))
    b.add_node("score_report", agent("score_report", make_score(llm)))
    b.add_node("evaluate_scores", agent("evaluate_scores", make_evaluate()))
    b.add_edge(START, "load_company")
    b.add_conditional_edges("load_company", route_unless_escalated("band_profitability", "end"),
                            {"band_profitability": "band_profitability", "end": END})
    b.add_conditional_edges("band_profitability", route_unless_escalated("band_liquidity", "end"),
                            {"band_liquidity": "band_liquidity", "end": END})
    b.add_conditional_edges("band_liquidity", route_unless_escalated("score_report", "end"),
                            {"score_report": "score_report", "end": END})
    b.add_conditional_edges("score_report", route_unless_escalated("evaluate_scores", "end"),
                            {"evaluate_scores": "evaluate_scores", "end": END})
    b.add_conditional_edges("evaluate_scores", route_after_evaluate,
                            {"score_report": "score_report", "end": END})
    return b.compile()
