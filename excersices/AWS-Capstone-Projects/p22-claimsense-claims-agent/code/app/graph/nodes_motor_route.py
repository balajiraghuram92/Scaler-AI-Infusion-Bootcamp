"""Motor nodes, part 2: scored fraud points, then the three queues. The routing is code; the LLM only supplied the verdict.

The queue becomes the graph decision: AUTO_APPROVE finishes, the other two queues wait at reviewer_interrupt.
"""

from datetime import date
from decimal import Decimal
from typing import Any

from langchain_core.runnables import RunnableConfig

from app.domain.audit import append_audit
from app.domain.decision import decision_hash
from app.domain.fraud import is_new_policy_claim
from app.domain.motor_fraud import (
    estimate_inflated,
    late_intimation,
    repeat_claimant,
    score_signals,
    unwitnessed_night,
)
from app.domain.motor_route import AUTO_APPROVE, choose_queue
from app.graph.config import user_id_from
from app.graph.deps import Deps
from app.graph.state import ClaimState
from app.schemas import CoverageVerdict


def _signal_codes(
    motor: dict[str, Any], *, start: date, days: int, watchlist: frozenset[str], prior: list[date]
) -> list[str]:
    """The rule codes that fired. Each test is one rule from the site's list (solution section 8)."""
    loss = date.fromisoformat(motor["loss_date"])
    surveyed = sum((Decimal(line["amount"]) for line in motor["survey_lines"]), Decimal("0"))
    codes: list[str] = []
    if is_new_policy_claim(loss, start, days):
        codes.append("EARLY_CLAIM")
    if late_intimation(loss, date.fromisoformat(motor["intimation_date"])):
        codes.append("LATE_INTIMATION")
    if motor["garage_id"] in watchlist:
        codes.append("WATCHLIST_GARAGE")
    if estimate_inflated(Decimal(motor["garage_estimate"]), surveyed):
        codes.append("ESTIMATE_INFLATED")
    if repeat_claimant(prior, loss):
        codes.append("REPEAT_CLAIMANT")
    if not motor["surveyor_cause_consistent"]:
        codes.append("SURVEYOR_DOUBTS_CAUSE")
    if unwitnessed_night(motor["loss_time"], motor["fir_filed"], motor["witness_available"]):
        codes.append("UNWITNESSED_NIGHT_ACCIDENT")
    if motor["fir_date"] is not None and motor["fir_date"] != motor["loss_date"]:
        codes.append("FIR_DATE_MISMATCH")
    return codes


def make_motor_fraud(deps: Deps):
    def motor_fraud(state: ClaimState, config: RunnableConfig) -> dict:
        user_id, claim, motor = user_id_from(config), state["claim"], state["motor"]
        policy = deps.policies.policy_row(claim["policy_id"])
        # Earlier claims on the same policy, from this user's rows only. The current claim is never its own prior.
        prior = [
            date.fromisoformat(row["claim"]["incident_date"])
            for row in deps.repo.list_for_user(user_id)
            if row["claim_id"] != state["claim_id"] and row["claim"]["policy_id"] == claim["policy_id"]
        ]
        codes = _signal_codes(
            motor,
            start=date.fromisoformat(policy["start_date"]),
            days=deps.policies.new_policy_days,
            watchlist=deps.policies.garage_watchlist,
            prior=prior,
        )
        scored = score_signals(codes, motor["inconsistency"])  # raises on an unknown code
        flags = sorted({signal["code"] for signal in scored["signals"]})
        return {
            "fraud_score": scored["score"],
            "fraud_flags": flags,
            "audit": append_audit(
                state.get("audit", []),
                step="motor_fraud",
                user_id=user_id,
                summary=f"score {scored['score']}: {flags}",
            ),
        }

    return motor_fraud


def make_motor_route(deps: Deps):
    def motor_route(state: ClaimState, config: RunnableConfig) -> dict:
        verdict = CoverageVerdict.model_validate(state["verdict"])
        ai_recommendation = "APPROVE" if verdict.verdict == "covered" else "REJECT"
        queue = choose_queue(
            fraud_score=state["fraud_score"],
            recommendation=ai_recommendation,
            total_loss=state.get("total_loss", False),
            payable=Decimal(state["payable"]),
            auto_limit=deps.policies.auto_approve_limit,
            coverage_confident=verdict.verdict == "covered",
        )
        decision = "auto_approve" if queue == AUTO_APPROVE else "review"
        flags = state.get("fraud_flags", [])
        payload_hash = decision_hash(
            claim_id=state["claim_id"],
            decision=decision,
            payable=state["payable"],
            fraud_flags=flags,
            clause_ids=verdict.clause_ids,
            queue=queue,
        )
        return {
            "queue": queue,
            "decision": decision,
            "ai_recommendation": ai_recommendation,
            "payload_hash": payload_hash,
            "audit": append_audit(
                state.get("audit", []),
                step="motor_route",
                user_id=user_id_from(config),
                summary=f"queue: {queue}",
            ),
        }

    return motor_route
