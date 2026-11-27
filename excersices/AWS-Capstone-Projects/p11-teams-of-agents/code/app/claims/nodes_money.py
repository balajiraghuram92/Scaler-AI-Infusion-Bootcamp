"""Agents 5 and 6. The payable calculator is plain Decimal code. The fraud flagger runs rules first and asks the LLM only for claims that would otherwise be paid."""

from langchain_core.runnables import RunnableConfig
from decimal import Decimal
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.claims.fraud_rules import fraud_rule_hits
from app.claims.money import as_json, compute_payable, money_str, sum_amounts
from app.claims.prompts import fraud_prompt
from app.claims.schemas import ClaimInput, FraudOpinion, Policy
from app.core.audit import canonical_sha256
from app.core.llm_json import ask_json


def make_calculate_payable(policy: Policy):
    def calculate_payable(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        claim = ClaimInput.model_validate(state["claim"])
        coverage = state["coverage"]
        covered_ids = {row["item_id"] for row in coverage["items"] if row["covered"]}
        eligible = sum_amounts([i["amount"] for i in state["doc"]["items"] if i["item_id"] in covered_ids])
        remaining = max(policy.deductible - claim.deductible_met, Decimal("0"))
        pay = compute_payable(eligible, remaining, policy.copay_pct, policy.per_claim_cap)
        outcome = "reject" if coverage["verdict"] == "not_covered" else "approve"
        proposal = {
            "outcome": outcome,
            "amount": money_str(pay.amount),
            "reasons": [f"{row['item_id']}: {row['reason']}" for row in coverage["items"]],
        }
        return {"payable": as_json(pay), "proposal": proposal}

    return calculate_payable


def make_flag_fraud(llm: BaseChatModel, policy: Policy):
    def flag_fraud(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        claim = ClaimInput.model_validate(state["claim"])
        items = state["doc"]["items"]
        billed = sum_amounts([i["amount"] for i in items])
        hits = fraud_rule_hits(claim, policy, state["category"], billed)
        proposal = dict(state["proposal"])
        opinion = None
        if not hits and proposal["outcome"] == "approve":  # LLM second, only where money would move
            opinion = ask_json(llm, fraud_prompt(claim.description, items), FraudOpinion).model_dump()
        codes = [hit.code for hit in hits]
        if opinion and opinion["verdict"] == "suspicious":
            codes.append("LLM_SUSPICIOUS")
        if codes:  # the LLM can add a referral, never clear a rule hit
            proposal["outcome"] = "reject"
            proposal["reasons"] = [*proposal["reasons"], *(f"FRAUD:{code}" for code in codes)]
        proposal["hash"] = canonical_sha256(proposal)  # approval must echo this exact hash
        fraud = {
            "rule_hits": [{"code": h.code, "detail": h.detail} for h in hits],
            "llm_opinion": opinion,
            "flagged": bool(codes),
        }
        return {"fraud": fraud, "proposal": proposal}

    return flag_fraud
