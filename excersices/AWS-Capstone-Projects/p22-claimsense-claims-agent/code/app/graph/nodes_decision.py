"""Nodes: payable, fraud, decision for general claims. Money here is Decimal only (no LLM call on this path)."""

from decimal import Decimal

from langchain_core.runnables import RunnableConfig

from app.domain import money
from app.domain.audit import append_audit
from app.domain.decision import choose_decision, decision_hash
from app.domain.fraud import fraud_flags
from app.graph.config import user_id_from
from app.graph.deps import Deps
from app.graph.state import ClaimState
from app.schemas import CoverageVerdict


def make_payable(deps: Deps):
    def calculate_payable(state: ClaimState, config: RunnableConfig) -> dict:
        claim, facts = state["claim"], state["facts"]
        if state["verdict"]["verdict"] == "covered":
            breakdown = money.calculate_payable(
                parts_covered=Decimal(facts["parts_covered"]),
                labour=Decimal(facts["labour"]),
                vehicle_age_years=claim["vehicle_age_years"],
                terms=deps.policies.terms_for(claim["policy_id"]),
            )
            payable, steps = breakdown.payable, breakdown.as_strings()
        else:
            payable, steps = money.ZERO, {}
        return {
            "payable": str(payable),
            "breakdown": steps,
            "excluded_total": facts["excluded_total"],
            "audit": append_audit(
                state.get("audit", []),
                step="calculate_payable",
                user_id=user_id_from(config),
                summary=f"payable {payable}",
            ),
        }

    return calculate_payable


def make_fraud(deps: Deps):
    def check_fraud(state: ClaimState, config: RunnableConfig) -> dict:
        claim, user_id = state["claim"], user_id_from(config)
        prior = [
            row["claim"]
            for row in deps.repo.list_for_user(user_id)
            if row["claim_id"] != state["claim_id"]  # never compare a claim with itself
        ]
        flags = fraud_flags(
            claim=claim,
            start=deps.policies.start_for(claim["policy_id"]),
            median=deps.policies.class_medians[claim["vehicle_class"]],
            new_policy_days=deps.policies.new_policy_days,
            median_multiple=deps.policies.median_multiple,
            prior_claims=prior,
        )
        return {
            "fraud_flags": flags,
            "audit": append_audit(
                state.get("audit", []),
                step="check_fraud",
                user_id=user_id,
                summary=f"flags: {flags}",
            ),
        }

    return check_fraud


def make_decide(deps: Deps):
    def decide(state: ClaimState, config: RunnableConfig) -> dict:
        verdict = CoverageVerdict.model_validate(state["verdict"])
        flags = state.get("fraud_flags", [])
        decision = choose_decision(
            verdict=verdict.verdict,
            payable=Decimal(state["payable"]),
            excluded_total=Decimal(state["excluded_total"]),
            fraud_flags=flags,
            auto_limit=deps.policies.auto_approve_limit,
        )
        payload_hash = decision_hash(
            claim_id=state["claim_id"],
            decision=decision,
            payable=state["payable"],
            fraud_flags=flags,
            clause_ids=verdict.clause_ids,
        )
        return {
            "decision": decision,
            "payload_hash": payload_hash,
            "ai_recommendation": "APPROVE" if verdict.verdict == "covered" else "REJECT",
            "audit": append_audit(
                state.get("audit", []),
                step="decide",
                user_id=user_id_from(config),
                summary=f"decision: {decision}",
            ),
        }

    return decide
