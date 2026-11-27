"""Nodes: coverage check, citation check, payable, fraud, decision. Money here is Decimal only."""

from decimal import Decimal

from langchain_core.runnables import RunnableConfig

from app.core.llminfo import enquire_llm
from app.domain import money
from app.domain.audit import append_audit
from app.domain.citations import CitationError, assert_cited
from app.domain.coverage import build_messages, parse_verdict
from app.domain.decision import choose_decision, decision_hash
from app.domain.fraud import fraud_flags
from app.graph.config import user_id_from
from app.graph.deps import Deps
from app.graph.state import ClaimState
from app.schemas import CoverageVerdict


def _ask_model(deps: Deps, state: ClaimState, strict: bool) -> tuple[str, int]:
    system, user = build_messages(
        description=state["claim"]["incident_description"],
        facts=state["facts"],
        clauses=state["clauses"],
        strict=strict,
    )
    return enquire_llm(deps.llm, system, user)


def _verdict_or_unclear(deps: Deps, state: ClaimState) -> tuple[CoverageVerdict, int]:
    """Try once, retry once with a stricter prompt, then fail closed to review."""
    total_tokens = 0
    for strict in (False, True):
        text, tokens = _ask_model(deps, state, strict)
        total_tokens += tokens
        try:
            return parse_verdict(text), total_tokens
        except ValueError:
            continue
    unclear = CoverageVerdict(verdict="unclear", reason="model output could not be parsed")
    return unclear, total_tokens


def make_coverage(deps: Deps):
    def coverage_check(state: ClaimState, config: RunnableConfig) -> dict:
        verdict, tokens = _verdict_or_unclear(deps, state)
        return {
            "verdict": verdict.model_dump(),
            "audit": append_audit(
                state.get("audit", []),
                step="coverage_check",
                user_id=user_id_from(config),
                summary=f"verdict: {verdict.verdict}",
                tokens=tokens,
            ),
        }

    return coverage_check


def check_citations(state: ClaimState, config: RunnableConfig) -> dict:
    verdict = CoverageVerdict.model_validate(state["verdict"])
    summary = "no citation check needed"
    if verdict.verdict != "unclear":
        retrieved = {row["clause_id"] for row in state["clauses"]}
        try:
            assert_cited(verdict.clause_ids, retrieved)
            summary = "citations valid"
        except CitationError as exc:
            verdict = CoverageVerdict(verdict="unclear", reason="citation check failed")
            summary = f"citation rejected: {exc}"
    return {
        "verdict": verdict.model_dump(),
        "audit": append_audit(
            state.get("audit", []), step="check_citations", user_id=user_id_from(config), summary=summary
        ),
    }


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
