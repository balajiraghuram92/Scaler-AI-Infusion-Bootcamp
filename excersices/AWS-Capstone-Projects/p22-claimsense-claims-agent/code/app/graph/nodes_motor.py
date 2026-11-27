"""Motor nodes, part 1: read the documents, check the policy, assess the amount line by line in Decimal.

The LLM never sees an amount. The coverage step after policy_check is the shared retrieve, coverage and citation nodes.
A failed policy check skips coverage and the amount (site M3), so the graph goes straight to fraud.
"""

from datetime import date
from decimal import Decimal
from typing import Literal

from langchain_core.runnables import RunnableConfig

from app.domain.audit import append_audit
from app.domain.motor import age_in_months, assess_claim, assess_lines
from app.domain.policy_check import check_policy_facts
from app.domain.readers import read_motor_facts
from app.graph.config import user_id_from
from app.graph.deps import Deps
from app.graph.state import ClaimState
from app.schemas import CoverageVerdict


def make_motor_extract(deps: Deps):
    def motor_extract(state: ClaimState, config: RunnableConfig) -> dict:
        if deps.reader is None:
            raise ValueError("no document reader configured for motor claims")
        facts = read_motor_facts(deps.reader, state["claim"]["documents"])  # raises ExtractionError (422)
        labour = sum((line.amount for line in facts.survey_lines if line.category == "labour"), Decimal("0"))
        parts = sum((line.amount for line in facts.survey_lines if line.category != "labour"), Decimal("0"))
        return {
            "motor": facts.model_dump(mode="json"),
            # The coverage prompt reads these three money facts, so the shared node works unchanged.
            "facts": {"parts_covered": str(parts), "labour": str(labour), "excluded_total": "0.00"},
            "audit": append_audit(
                state.get("audit", []),
                step="motor_extract",
                user_id=user_id_from(config),
                summary=f"read {len(facts.survey_lines)} survey lines",
            ),
        }

    return motor_extract


def make_motor_policy_check(deps: Deps):
    def motor_policy_check(state: ClaimState, config: RunnableConfig) -> dict:
        motor = state["motor"]
        issues = check_policy_facts(
            policy=deps.policies.policy_row(state["claim"]["policy_id"]),
            claim=state["claim"],
            loss_date=motor["loss_date"],
            licence_valid_till=motor["licence_valid_till"],
            claim_reg=motor["claim_reg"],
            own_damage_claimed=motor["own_damage_claimed"],
        )
        update: dict = {"policy_issues": issues}
        if issues:  # no coverage call and no amount: the verdict is a rejection the human must sign
            verdict = CoverageVerdict(
                verdict="not_covered",
                clause_ids=sorted({issue["clause"] for issue in issues if issue["clause"]}),
                reason="; ".join(issue["detail"] for issue in issues)[:400],
            )
            update.update(verdict=verdict.model_dump(), payable="0.00", breakdown={}, excluded_total="0.00", total_loss=False)
        update["audit"] = append_audit(
            state.get("audit", []),
            step="motor_policy_check",
            user_id=user_id_from(config),
            summary=f"policy issues: {[issue['code'] for issue in issues]}",
        )
        return update

    return motor_policy_check


def route_after_motor_policy(state: ClaimState) -> Literal["motor_fraud", "retrieve_clauses"]:
    return "motor_fraud" if state.get("policy_issues") else "retrieve_clauses"


def route_after_citations(state: ClaimState) -> Literal["motor_assess", "calculate_payable"]:
    return "motor_assess" if state.get("motor") else "calculate_payable"


def make_motor_assess(deps: Deps):
    def motor_assess(state: ClaimState, config: RunnableConfig) -> dict:
        verdict = CoverageVerdict.model_validate(state["verdict"])
        update: dict = {"payable": "0.00", "breakdown": {}, "excluded_total": "0.00", "total_loss": False}
        summary = f"verdict {verdict.verdict}: no amount"
        if verdict.verdict == "covered":
            motor = state["motor"]
            policy = deps.policies.policy_row(state["claim"]["policy_id"])
            age = age_in_months(
                date.fromisoformat(policy["registration_date"]), date.fromisoformat(motor["loss_date"])
            )
            lines = assess_lines(
                motor["survey_lines"],  # dicts with description, category and amount (a string)
                age_months=age,
                table=deps.policies.depreciation,
                zero_dep=policy["zero_dep"] == "1",
            )
            result = assess_claim(lines, engine_cc=int(policy["engine_cc"]), idv=Decimal(policy["idv"]))
            update.update(
                payable=str(result["payable"]),
                total_loss=bool(result["total_loss"]),
                breakdown={
                    "gross": str(result["gross"]),
                    "depreciation": str(result["depreciation"]),
                    "deductible": str(result["deductible"]),
                    "payable": str(result["payable"]),
                    "age_months": str(age),
                },
            )
            summary = f"payable {result['payable']} (gross {result['gross']}, depreciation {result['depreciation']})"
        update["audit"] = append_audit(
            state.get("audit", []), step="motor_assess", user_id=user_id_from(config), summary=summary
        )
        return update

    return motor_assess
