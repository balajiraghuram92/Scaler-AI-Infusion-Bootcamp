"""Agent 7 (human approval, the only interrupt) and the two plain finish nodes: settle (write-once ledger) and escalate (human queue)."""

from langchain_core.runnables import RunnableConfig
import hmac
from typing import Any

from langgraph.types import interrupt

from app.claims.compliance import validate_record
from app.claims.schemas import ClaimInput
from app.claims.store import HumanQueue, Ledger
from app.core.audit import audit_event
from app.core.context import actor_from


def make_human_approval():
    """Not wrapped by the retry guard: interrupt() is a pause, and nothing above it may write."""

    def human_approval(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        actor = actor_from(config)
        proposal = state["proposal"]
        resume = interrupt({
            "kind": "rejection_review",
            "claim_id": state["claim_id"],
            "proposal": proposal,
            "allowed_actions": ["uphold", "overturn"],
        })
        resume = resume if isinstance(resume, dict) else {}
        action = str(resume.get("action", ""))
        supplied = str(resume.get("payload_hash", ""))
        seq = len(state.get("audit", [])) + 1
        bound = action in {"uphold", "overturn"} and hmac.compare_digest(
            supplied.encode(), proposal["hash"].encode()
        )
        if not bound:  # the decision must match the exact proposal the reviewer saw
            return {
                "status": "escalated",
                "escalation": {"node": "human_approval", "attempts": 1,
                               "last_error": "approval action or payload hash did not match"},
                "audit": [audit_event(seq, "human_approval", "escalated", state["claim_id"], actor,
                                      reason="action or payload hash mismatch")],
            }
        approval = {"action": action, "reviewer": actor, "note": str(resume.get("note", ""))[:500]}
        return {
            "approval": approval,
            "audit": [audit_event(seq, "human_approval", "node_done", state["claim_id"], actor, action=action)],
        }

    return human_approval


def make_settle(ledger: Ledger):
    def settle(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        actor = actor_from(config)
        claim = ClaimInput.model_validate(state["claim"])
        proposal = state["proposal"]
        approval = state.get("approval")
        issues = validate_record(state)
        if issues:  # compliance has the last word: a record that fails a check never reaches the ledger
            return {"status": "escalated",
                    "escalation": {"node": "settle", "attempts": 1, "last_error": "; ".join(issues)}}
        if proposal["outcome"] == "reject":
            if approval is None:
                raise RuntimeError("rejected claim reached settle without a human approval")
            decision = "approved_on_review" if approval["action"] == "overturn" else "rejected_upheld"
        else:
            decision = "approved"
        amount = "0.00" if decision == "rejected_upheld" else proposal["amount"]
        record = {
            "claim_id": claim.claim_id,
            "policy_id": claim.policy_id,
            "decision": decision,
            "amount": amount,
            "reasons": proposal["reasons"],
            "proposal_hash": proposal["hash"],
            "approval": approval,
            "settled_by": actor,
        }
        return {"outcome": ledger.settle(actor, claim.claim_id, record), "status": "settled"}

    return settle


def make_escalate(queue: HumanQueue):
    def escalate(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        actor = actor_from(config)
        claim_id = state["claim_id"]
        path = queue.enqueue(actor, claim_id, {
            "claim_id": claim_id,
            "escalation": state.get("escalation"),
            "proposal": state.get("proposal"),
        })
        seq = len(state.get("audit", [])) + 1
        return {"audit": [audit_event(seq, "escalate", "queued", claim_id, actor, path=str(path))]}

    return escalate
