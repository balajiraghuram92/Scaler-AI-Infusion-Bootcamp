"""Build and run the review graph. The thread id is the review id. user_id travels in the run config, never in the output."""

from datetime import date
from typing import Any

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from app.graph.approval import approval, route_after_approval
from app.graph.finish import finish, questionnaire
from app.graph.nodes import intake, make_policy_node, rule_match
from app.graph.research import make_research_node
from app.graph.risk import risk_level
from app.graph.router import route_after_rules
from app.graph.state import ReviewState
from app.schemas import Budget, Requirement, RiskReview, Vendor


def build_review_graph(
    *,
    model: BaseChatModel,
    policy_store: Any,
    search_client: Any,
    budget: Budget,
    as_of: date,
    checkpointer: BaseCheckpointSaver | None,
):
    if checkpointer is None:
        raise ValueError("a checkpointer is required: the approval gate pauses with interrupt() and resumes from it")
    builder = StateGraph(ReviewState)
    builder.add_node("intake", intake)
    builder.add_node("policy_answers", make_policy_node(model, policy_store))
    builder.add_node("rule_match", rule_match)
    builder.add_node("vendor_checks", make_research_node(model, search_client, budget=budget, as_of=as_of))
    builder.add_node("risk_level", risk_level)
    builder.add_node("questionnaire", questionnaire)
    builder.add_node("approval", approval)
    builder.add_node("finish", finish)

    builder.add_edge(START, "intake")
    builder.add_edge("intake", "policy_answers")
    builder.add_edge("policy_answers", "rule_match")
    builder.add_conditional_edges("rule_match", route_after_rules, ["vendor_checks", "risk_level"])
    builder.add_edge("vendor_checks", "risk_level")
    builder.add_edge("risk_level", "questionnaire")
    builder.add_edge("questionnaire", "approval")
    builder.add_conditional_edges("approval", route_after_approval, ["approval", "finish"])
    builder.add_edge("finish", END)
    return builder.compile(checkpointer=checkpointer)


def _config(user_id: str, thread_id: str) -> dict:
    if not user_id.strip() or not thread_id.strip():
        raise ValueError("user_id and thread_id are required")
    return {"configurable": {"user_id": user_id, "thread_id": thread_id}}


def _outcome(result: dict) -> RiskReview | dict:
    """A finished review, or the interrupt payload when the run is paused for a human."""
    pending = result.get("__interrupt__")
    if pending:
        return pending[0].value
    return RiskReview.model_validate(result["review"])


def run_review(
    graph: Any,
    *,
    user_id: str,
    thread_id: str,
    vendor: Vendor,
    requirements: list[Requirement],
    answers: dict[str, dict[str, str]],
) -> RiskReview | dict:
    request = {
        "vendor": vendor.model_dump(mode="json"),
        "requirements": [r.model_dump(mode="json") for r in requirements],
        "answers": answers,
    }
    return _outcome(graph.invoke(request, _config(user_id, thread_id)))


def resume_review(
    graph: Any,
    *,
    user_id: str,
    thread_id: str,
    reviewer_id: str,
    decision: str,
    payload_hash: str,
) -> RiskReview | dict:
    """Answer the paused approval. A refusal returns the payload again, with 'refused' set, and the run stays paused."""
    answer = {"reviewer_id": reviewer_id, "decision": decision, "payload_hash": payload_hash}
    return _outcome(graph.invoke(Command(resume=answer), _config(user_id, thread_id)))
