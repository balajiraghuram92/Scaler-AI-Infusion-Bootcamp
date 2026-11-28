"""Claims pipeline: seven agents plus two plain finish nodes. interrupt() is used for rejections and for approvals a gate holds."""

from typing import Any

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from app.claims.access import enforce_writes
from app.claims.fraud_wiring import make_fraud_debate
from app.claims.gates import Gates, gate_reasons
from app.claims.nodes_final import make_escalate, make_human_approval, make_settle
from app.claims.nodes_intake import make_extract, make_intake
from app.claims.nodes_money import make_calculate_payable, make_flag_fraud
from app.claims.nodes_policy import make_check_coverage, make_match_policy
from app.claims.schemas import Policy
from app.claims.state import ClaimState
from app.claims.store import HumanQueue, Ledger
from app.core.resilience import guarded, route_unless_escalated


def make_route_after_fraud(gates: Gates):
    def route_after_fraud(state: dict[str, Any]) -> str:
        if state.get("status") == "escalated":
            return "escalate"
        if state["proposal"]["outcome"] == "reject" or gate_reasons(state, gates):
            return "human_approval"  # a rejection, or an approval that a configured gate holds for a person
        return "settle"

    return route_after_fraud


def make_route_debate_or_decide(gates: Gates):
    """Flagged claims go to the fraud debate first (only when the graph was built with a debate model)."""
    decide = make_route_after_fraud(gates)

    def route_debate_or_decide(state: dict[str, Any]) -> str:
        if state.get("status") != "escalated" and (state.get("fraud") or {}).get("flagged"):
            return "fraud_debate"
        return decide(state)

    return route_debate_or_decide


def route_after_review(state: dict[str, Any]) -> str:
    return "escalate" if state.get("status") == "escalated" else "settle"


def claim_config(claim_id: str, actor: str) -> dict[str, Any]:
    """The thread is namespaced by user, so a pause belongs to the user who started it (no cross-user reads)."""
    return {"configurable": {"thread_id": f"{actor}:{claim_id}", "user_id": actor}}


def resume_claim(graph: Any, claim_id: str, actor: str, resume: dict[str, Any]) -> dict[str, Any]:
    """Answer the approval pause of the actor's own claim. Another user's pause is invisible, so this raises."""
    config = claim_config(claim_id, actor)
    if graph.get_state(config).next != ("human_approval",):
        raise LookupError("no pending review for this user and claim")
    graph.invoke(Command(resume=resume), config)
    return config


def start_claim(graph: Any, claim: dict[str, Any], actor: str) -> dict[str, Any]:
    """Run until the graph finishes or pauses at human_approval. Read the result with graph.get_state(config)."""
    config = claim_config(claim["claim_id"], actor)
    graph.invoke({"claim_id": claim["claim_id"], "claim": claim, "audit": []}, config)
    return config


def build_claims_graph(
    llm: BaseChatModel,
    policy: Policy,
    ledger: Ledger,
    queue: HumanQueue,
    checkpointer: BaseCheckpointSaver | None = None,
    gates: Gates = Gates(),
    debate_llm: BaseChatModel | None = None,
):
    def agent(name: str, fn: Any):
        return guarded(name, enforce_writes(name, fn), key_field="claim_id")

    after_fraud = {"human_approval": "human_approval", "settle": "settle", "escalate": "escalate"}

    b = StateGraph(ClaimState)
    b.add_node("intake", agent("intake", make_intake(llm)))
    b.add_node("extract", agent("extract", make_extract(llm)))
    b.add_node("match_policy", agent("match_policy", make_match_policy(llm, policy)))
    b.add_node("check_coverage", agent("check_coverage", make_check_coverage(policy)))
    b.add_node("calculate_payable", agent("calculate_payable", make_calculate_payable(policy)))
    b.add_node("flag_fraud", agent("flag_fraud", make_flag_fraud(llm, policy)))
    b.add_node("human_approval", make_human_approval())
    b.add_node("settle", agent("settle", make_settle(ledger)))
    b.add_node("escalate", make_escalate(queue))

    b.add_edge(START, "intake")
    chain = [
        ("intake", "extract"),
        ("extract", "match_policy"),
        ("match_policy", "check_coverage"),
        ("check_coverage", "calculate_payable"),
        ("calculate_payable", "flag_fraud"),
    ]
    for src, dst in chain:
        b.add_conditional_edges(src, route_unless_escalated(dst), {dst: dst, "escalate": "escalate"})
    if debate_llm is None:
        b.add_conditional_edges("flag_fraud", make_route_after_fraud(gates), after_fraud)
    else:
        b.add_node("fraud_debate", agent("fraud_debate", make_fraud_debate(debate_llm)))
        b.add_conditional_edges(
            "flag_fraud", make_route_debate_or_decide(gates),
            {"fraud_debate": "fraud_debate", **after_fraud},
        )
        b.add_conditional_edges("fraud_debate", make_route_after_fraud(gates), after_fraud)
    b.add_conditional_edges("human_approval", route_after_review, {"settle": "settle", "escalate": "escalate"})
    b.add_conditional_edges("settle", route_unless_escalated(END), {END: END, "escalate": "escalate"})
    b.add_edge("escalate", END)
    return b.compile(checkpointer=checkpointer if checkpointer is not None else InMemorySaver())
