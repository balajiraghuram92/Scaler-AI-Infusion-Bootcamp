"""Graph wiring. General claims run the linear pipeline; motor claims branch after intake and rejoin at the reviewer gate.

Every non-auto decision still goes to reviewer_interrupt, so no path finishes a rejection without a human.
"""

from typing import Literal

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from app.graph.deps import Deps
from app.graph.nodes_coverage import check_citations, make_coverage
from app.graph.nodes_decision import make_decide, make_fraud, make_payable
from app.graph.nodes_intake import extract_documents, make_intake, make_retrieve
from app.graph.nodes_motor import (
    make_motor_assess,
    make_motor_extract,
    make_motor_policy_check,
    route_after_citations,
    route_after_motor_policy,
)
from app.graph.nodes_motor_route import make_motor_fraud, make_motor_route
from app.graph.nodes_review import make_finish, reviewer_interrupt
from app.graph.state import ClaimState

# The general path. check_citations is not in the zip below: it branches to motor_assess or calculate_payable.
PIPELINE = [
    "extract_documents",
    "retrieve_clauses",
    "coverage_check",
    "check_citations",
    "calculate_payable",
    "check_fraud",
    "decide",
]


def route_by_claim_type(state: ClaimState) -> Literal["motor_extract", "extract_documents"]:
    return "motor_extract" if state["claim"].get("claim_type") == "motor" else "extract_documents"


def route_after_decide(state: ClaimState) -> Literal["finish", "reviewer_interrupt"]:
    """Only a clean auto_approve skips the reviewer. Reject and review always pause."""
    return "finish" if state["decision"] == "auto_approve" else "reviewer_interrupt"


def build_claim_graph(deps: Deps, checkpointer: BaseCheckpointSaver):
    builder = StateGraph(ClaimState)
    builder.add_node("intake", make_intake(deps))
    builder.add_node("extract_documents", extract_documents)
    builder.add_node("retrieve_clauses", make_retrieve(deps))
    builder.add_node("coverage_check", make_coverage(deps))
    builder.add_node("check_citations", check_citations)
    builder.add_node("calculate_payable", make_payable(deps))
    builder.add_node("check_fraud", make_fraud(deps))
    builder.add_node("decide", make_decide(deps))
    builder.add_node("motor_extract", make_motor_extract(deps))
    builder.add_node("motor_policy_check", make_motor_policy_check(deps))
    builder.add_node("motor_assess", make_motor_assess(deps))
    builder.add_node("motor_fraud", make_motor_fraud(deps))
    builder.add_node("motor_route", make_motor_route(deps))
    builder.add_node("reviewer_interrupt", reviewer_interrupt)
    builder.add_node("finish", make_finish(deps))

    builder.add_edge(START, "intake")
    builder.add_conditional_edges("intake", route_by_claim_type)
    for current, following in zip(PIPELINE, PIPELINE[1:]):
        if current != "check_citations":
            builder.add_edge(current, following)
    builder.add_conditional_edges("check_citations", route_after_citations)
    builder.add_conditional_edges("decide", route_after_decide)

    builder.add_edge("motor_extract", "motor_policy_check")
    builder.add_conditional_edges("motor_policy_check", route_after_motor_policy)
    builder.add_edge("motor_assess", "motor_fraud")
    builder.add_edge("motor_fraud", "motor_route")
    builder.add_conditional_edges("motor_route", route_after_decide)

    builder.add_edge("reviewer_interrupt", "finish")
    builder.add_edge("finish", END)
    return builder.compile(checkpointer=checkpointer)
