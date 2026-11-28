"""Nodes: reviewer interrupt and finish. No database write happens above interrupt().

LangGraph re-runs a node from its first line on resume, so the interrupt is the first effect.
"""

import hmac
from decimal import Decimal

from langchain_core.runnables import RunnableConfig
from langgraph.types import interrupt

from app.domain.audit import append_audit
from app.domain.letter import render_letter
from app.domain.motor_route import approval_blocked_by_policy
from app.graph.config import user_id_from
from app.graph.deps import Deps
from app.graph.state import ClaimState
from app.schemas import ReviewerAction


class PayloadMismatchError(ValueError):
    """The reviewer's payload hash is not the hash of the decision that was shown to them."""


class OwnerReviewError(PermissionError):
    """The claim owner tried to review their own claim. The API refuses it first; the graph refuses it too."""


class PolicyFailedApprovalError(ValueError):
    """A reviewer tried to approve a motor claim that failed the policy check. The API answers 400."""


def reviewer_interrupt(state: ClaimState, config: RunnableConfig) -> dict:
    shown = {
        "claim_id": state["claim_id"],
        "decision": state["decision"],
        "payable": state["payable"],
        "fraud_flags": state.get("fraud_flags", []),
        "queue": state.get("queue", ""),  # motor only; bound into payload_hash
        "clause_ids": state["verdict"].get("clause_ids", []),
        "reason": state["verdict"].get("reason", ""),
        "payload_hash": state["payload_hash"],
    }
    raw = interrupt(shown)  # pauses here; Command(resume=...) returns the reviewer's action
    action = ReviewerAction.model_validate(raw)
    actor = user_id_from(config)
    if actor == state["owner_id"]:
        raise OwnerReviewError("the claim owner cannot review their own claim")
    if not hmac.compare_digest(action.payload_hash, state["payload_hash"]):
        raise PayloadMismatchError("reviewer payload hash does not match the decision shown")
    if approval_blocked_by_policy(state.get("policy_issues", []), action.action):
        raise PolicyFailedApprovalError("a claim that failed the policy check cannot be approved")
    return {
        "reviewer": action.model_dump(),
        "audit": append_audit(
            state.get("audit", []),
            step="reviewer_interrupt",
            user_id=actor,
            summary=f"reviewer: {action.action}",
        ),
    }


def make_finish(deps: Deps):
    def finish(state: ClaimState, config: RunnableConfig) -> dict:
        actor, claim_id, owner_id = user_id_from(config), state["claim_id"], state["owner_id"]
        if state["decision"] == "auto_approve":
            status, payable = "auto_approved", state["payable"]
        elif state["reviewer"]["action"] == "approve":
            status, payable = "approved", state["payable"]
        else:
            status, payable = "rejected", "0.00"
        # The write goes to the owner's row. The actor may be the reviewer, so the config user is not the owner.
        if not deps.repo.update(claim_id, owner_id, status=status, decision=state["decision"], payable=payable):
            raise RuntimeError("claim not found for its owner")
        update: dict = {
            "status": status,
            "audit": append_audit(
                state.get("audit", []), step="finish", user_id=actor, summary=f"status: {status}"
            ),
        }
        if state.get("motor"):  # the letter comes from the template; amounts are the payable calculation's
            approved = status in ("auto_approved", "approved") and bool(state.get("breakdown"))
            update["letter"] = render_letter(
                claim_id=claim_id,
                name=state["motor"]["claimant_name"],
                decision="APPROVED" if approved else "REJECTED",
                payable=Decimal(payable),
                reason=state["verdict"].get("reason", ""),
                breakdown=state.get("breakdown", {}),
            )
        return update

    return finish
