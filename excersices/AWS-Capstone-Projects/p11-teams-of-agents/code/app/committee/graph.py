"""Investment committee graph: research -> bull/bear debate (max 2 rounds) -> risk officer -> chair -> record."""

from langchain_core.runnables import RunnableConfig
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from app.committee.chair import make_chair
from app.committee.debate import MAX_DEBATE_ROUNDS, make_debater
from app.committee.record import make_record
from app.committee.risk import DEFAULT_LIMITS, RiskLimits, make_risk_officer
from app.committee.schemas import Company
from app.committee.state import CommitteeState
from app.core.resilience import guarded, route_unless_escalated


def make_research(companies: dict[str, Company]):
    def research(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = companies.get(state["company_id"])
        if company is None:
            raise ValueError(f"unknown company_id {state['company_id']!r}")
        return {"company": company.model_dump(mode="json")}

    return research


def route_after_bear(state: dict[str, Any]) -> str:
    if state.get("status") == "escalated":
        return "write_record"
    return "bull" if state.get("rounds", 0) < MAX_DEBATE_ROUNDS else "risk_officer"


def build_committee_graph(
    llm: BaseChatModel,
    companies: dict[str, Company],
    records_dir: Path,
    model_name: str = "unknown",
    limits: RiskLimits = DEFAULT_LIMITS,
):
    def agent(name: str, fn: Any):
        return guarded(name, fn, key_field="case_id")

    b = StateGraph(CommitteeState)
    b.add_node("research", agent("research", make_research(companies)))
    b.add_node("bull", agent("bull", make_debater(llm, "bull")))
    b.add_node("bear", agent("bear", make_debater(llm, "bear")))
    b.add_node("risk_officer", agent("risk_officer", make_risk_officer(limits)))
    b.add_node("chair", agent("chair", make_chair(llm)))
    b.add_node("write_record", make_record(records_dir, model_name))

    b.add_edge(START, "research")
    b.add_conditional_edges("research", route_unless_escalated("bull", "write_record"),
                            {"bull": "bull", "write_record": "write_record"})
    b.add_conditional_edges("bull", route_unless_escalated("bear", "write_record"),
                            {"bear": "bear", "write_record": "write_record"})
    b.add_conditional_edges("bear", route_after_bear,
                            {"bull": "bull", "risk_officer": "risk_officer", "write_record": "write_record"})
    b.add_conditional_edges("risk_officer", route_unless_escalated("chair", "write_record"),
                            {"chair": "chair", "write_record": "write_record"})
    b.add_edge("chair", "write_record")
    b.add_edge("write_record", END)
    return b.compile()


def run_committee(graph: Any, case_id: str, company_id: str, position_pct: str, actor: str) -> dict[str, Any]:
    config = {"configurable": {"user_id": actor}}
    initial = {
        "case_id": case_id,
        "company_id": company_id,
        "position_pct": position_pct,
        "transcript": [],
        "rounds": 0,
        "audit": [],
    }
    return graph.invoke(initial, config)
