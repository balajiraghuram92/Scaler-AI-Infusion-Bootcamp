"""Investment committee graph: research -> [allocate] -> bull/bear debate (max 2 rounds) -> [size] -> risk officer
-> chair -> [review] -> record -> [retention] -> [export]. Bracketed nodes exist only when their flag is on.

Field-level read scoping: each node receives only the state fields listed in READS for it. user_id is never in state;
it comes from the run config, which the scoping does not touch.
"""

from langchain_core.runnables import RunnableConfig
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from app.committee.chair import make_chair
from app.committee.debate import MAX_DEBATE_ROUNDS, make_debater
from app.committee.flags import NO_FLAGS, CommitteeFlags
from app.committee.nodes_extra import make_allocate, make_export, make_retention, make_review, make_size
from app.committee.record import make_record
from app.committee.risk import DEFAULT_LIMITS, RiskLimits, make_risk_officer
from app.committee.schemas import Company
from app.committee.state import CommitteeState
from app.core.resilience import guarded, route_unless_escalated

READS: dict[str, tuple[str, ...]] = {
    "research": ("company_id",),
    "allocate": ("company",),
    "bull": ("company", "transcript", "rounds"),
    "bear": ("company", "transcript", "rounds"),
    "size": ("company", "position_pct", "conviction", "current_exposure_pct"),
    "risk_officer": ("company", "position_pct", "sized_pct", "current_exposure_pct"),
    "chair": ("company", "transcript", "risk"),
    "review": ("company", "verdict", "transcript", "risk"),
    "write_record": ("case_id", "company_id", "position_pct", "company", "transcript", "risk", "verdict",
                     "escalation", "audit"),
    "retention": (),
    "export": ("audit",),
}


def scoped_view(state: dict[str, Any], name: str) -> dict[str, Any]:
    """The only part of the state that node `name` may read."""
    return {k: state[k] for k in READS[name] if k in state}


def scope(name: str, fn: Any):
    def scoped(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        return fn(scoped_view(state, name), config)

    return scoped


def make_research(companies: dict[str, Company]):
    def research(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = companies.get(state["company_id"])
        if company is None:
            raise ValueError(f"unknown company_id {state['company_id']!r}")
        return {"company": company.model_dump(mode="json")}

    return research


def route_after_bear(after_debate: str):
    def route(state: dict[str, Any]) -> str:
        if state.get("status") == "escalated":
            return "write_record"
        return "bull" if state.get("rounds", 0) < MAX_DEBATE_ROUNDS else after_debate

    return route


def build_committee_graph(
    llm: BaseChatModel,
    companies: dict[str, Company],
    records_dir: Path,
    model_name: str = "unknown",
    limits: RiskLimits = DEFAULT_LIMITS,
    flags: CommitteeFlags = NO_FLAGS,
):
    after_research = "allocate" if flags.contract_net else "bull"
    after_debate = "size" if flags.sizing else "risk_officer"
    after_chair = "review" if flags.devil_judge else "write_record"

    def guard(name: str, fn: Any):
        return guarded(name, scope(name, fn), key_field="case_id")

    b = StateGraph(CommitteeState)
    b.add_node("research", guard("research", make_research(companies)))
    b.add_node("bull", guard("bull", make_debater(llm, "bull")))
    b.add_node("bear", guard("bear", make_debater(llm, "bear")))
    b.add_node("risk_officer", guard("risk_officer", make_risk_officer(limits)))
    b.add_node("chair", guard("chair", make_chair(llm, flags.confidence_floor)))
    b.add_node("write_record", scope("write_record", make_record(records_dir, model_name)))
    if flags.contract_net:
        b.add_node("allocate", guard("allocate", make_allocate()))
        b.add_conditional_edges("allocate", route_unless_escalated("bull", "write_record"),
                                {"bull": "bull", "write_record": "write_record"})
    if flags.sizing:
        b.add_node("size", guard("size", make_size(limits, flags.negotiation)))
        b.add_conditional_edges("size", route_unless_escalated("risk_officer", "write_record"),
                                {"risk_officer": "risk_officer", "write_record": "write_record"})
    if flags.devil_judge:
        b.add_node("review", guard("review", make_review(llm)))
        b.add_edge("review", "write_record")

    b.add_edge(START, "research")
    b.add_conditional_edges("research", route_unless_escalated(after_research, "write_record"),
                            {after_research: after_research, "write_record": "write_record"})
    b.add_conditional_edges("bull", route_unless_escalated("bear", "write_record"),
                            {"bear": "bear", "write_record": "write_record"})
    b.add_conditional_edges("bear", route_after_bear(after_debate),
                            {"bull": "bull", after_debate: after_debate, "write_record": "write_record"})
    b.add_conditional_edges("risk_officer", route_unless_escalated("chair", "write_record"),
                            {"chair": "chair", "write_record": "write_record"})
    if flags.devil_judge:
        b.add_conditional_edges("chair", route_unless_escalated(after_chair, "write_record"),
                                {after_chair: after_chair, "write_record": "write_record"})
    else:
        b.add_edge("chair", "write_record")

    tail: list[str] = []
    if flags.retention_days:
        b.add_node("retention", scope("retention", make_retention(records_dir, flags.retention_days)))
        tail.append("retention")
    if flags.span_sink is not None:
        b.add_node("export", scope("export", make_export(flags.span_sink)))
        tail.append("export")
    prev = "write_record"
    for name in tail:
        b.add_edge(prev, name)
        prev = name
    b.add_edge(prev, END)
    return b.compile()


def run_committee(graph: Any, case_id: str, company_id: str, position_pct: str, actor: str,
                  conviction: str = "1", current_exposure_pct: str = "0") -> dict[str, Any]:
    config = {"configurable": {"user_id": actor}}
    initial = {
        "case_id": case_id,
        "company_id": company_id,
        "position_pct": position_pct,
        "conviction": conviction,
        "current_exposure_pct": current_exposure_pct,
        "transcript": [],
        "rounds": 0,
        "audit": [],
    }
    return graph.invoke(initial, config)
