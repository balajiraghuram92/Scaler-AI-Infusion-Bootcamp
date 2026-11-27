"""Fraud debate wired into the claims graph (site 9.4). It runs only for flagged claims and only when the graph is
built with a debate model. The referral goes into state["fraud"]["debate"] for the reviewer. It never changes the
proposal and never clears a rule hit (the same rule as the flagger)."""

from langchain_core.runnables import RunnableConfig
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.claims.fraud_debate import investigate
from app.claims.schemas import ClaimInput
from app.core.audit import audit_event
from app.core.context import actor_from


def debate_case(state: dict[str, Any]) -> dict[str, Any]:
    """Claim facts for the debaters. The policy number is passed in so build_case_text can redact it."""
    claim = ClaimInput.model_validate(state["claim"])
    return {
        "claim_id": claim.claim_id,
        "claim_type": state.get("category", "unknown"),
        "loss_date": claim.incident_date.isoformat(),
        "description": claim.description,
        "red_flags": [hit["code"] for hit in state["fraud"]["rule_hits"]],
        "payout": state["proposal"].get("amount", "unknown"),
        "policy_number": claim.policy_id,
        "policyholder_name": "",
    }


def make_fraud_debate(llm: BaseChatModel):
    def fraud_debate(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        actor = actor_from(config)
        seq = len(state.get("audit", [])) + 1
        result = investigate(llm, debate_case(state), actor)
        if result.get("status") == "escalated":
            return {
                "status": "escalated",
                "escalation": result.get("escalation"),
                "audit": [audit_event(seq, "fraud_debate", "escalated", state["claim_id"], actor)],
            }
        determination = result["determination"]
        return {
            "fraud": {**state["fraud"], "debate": determination},
            "audit": [audit_event(seq, "fraud_debate", "node_done", state["claim_id"], actor,
                                  referral=determination["referral"])],
        }

    return fraud_debate
