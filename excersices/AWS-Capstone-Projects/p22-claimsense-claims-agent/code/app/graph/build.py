"""Graph wiring: a linear pipeline, then one conditional edge that sends every non-auto decision to a human."""

from typing import Literal

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from app.graph.deps import Deps
from app.graph.nodes_decision import (
    check_citations,
    make_coverage,
    make_decide,
    make_fraud,
    make_payable,
)
from app.graph.nodes_intake import extract_documents, make_intake, make_retrieve
from app.graph.nodes_review import make_finish, reviewer_interrupt
from app.graph.state import ClaimState

PIPELINE = [
    "intake",
    "extract_documents",
    "retrieve_clauses",
    "coverage_check",
    "check_citations",
    "calculate_payable",
    "check_fraud",
    "decide",
]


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
    builder.add_node("reviewer_interrupt", reviewer_interrupt)
    builder.add_node("finish", make_finish(deps))

    builder.add_edge(START, PIPELINE[0])
    for current, following in zip(PIPELINE, PIPELINE[1:]):
        builder.add_edge(current, following)
    builder.add_conditional_edges("decide", route_after_decide)
    builder.add_edge("reviewer_interrupt", "finish")
    builder.add_edge("finish", END)
    return builder.compile(checkpointer=checkpointer)
