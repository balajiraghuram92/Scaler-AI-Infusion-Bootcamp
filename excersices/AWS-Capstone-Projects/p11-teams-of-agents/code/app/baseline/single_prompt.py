"""Baseline arm A for ADR-001: one prompt per case, the same reply schema and the same Python risk gate.

`answer_case` returns the committee's state keys for a decided run (case_id, company, transcript, rounds, risk,
verdict, audit). It writes no decision record, so `record` and `record_path` are absent. Read the decision from
`verdict`. A failing call uses the committee's guard: two retries, then `status` is `escalated`.
"""

from langchain_core.runnables import RunnableConfig
from decimal import Decimal
from typing import Any

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.committee.debate import validate_points
from app.committee.risk import DEFAULT_LIMITS, RiskLimits, apply_risk_gate, assess_risk
from app.committee.schemas import Argument, ChairVerdict, Company
from app.core.citations import CitationError, check_cited
from app.core.llm_json import ask_json
from app.core.resilience import guarded


class SingleReply(BaseModel):
    """The two outputs the committee makes in five calls, in one reply: the points and the verdict."""

    argument: Argument
    verdict: ChairVerdict


def single_prompt(company: Company) -> str:
    facts = "\n".join(f"{f.fact_id}: {f.text}" for f in company.facts)
    return (
        f"You are the portfolio committee. Decide BUY or PASS for the proposed position in {company.name}.\n"
        'Reply with JSON only: {"argument": {"points": [{"text": "...", "fact_ids": ["F-01"]}]}, '
        '"verdict": {"decision": "BUY" or "PASS", "rationale": "...", "cited_fact_ids": ["F-01"]}}\n'
        "Put the case for and against in the points, then decide. Every point and the verdict must cite "
        "fact_ids from the list. Do not use facts that are not listed.\n"
        f"Facts:\n{facts}"
    )


def answer_case(
    llm: BaseChatModel,
    companies: dict[str, Company],
    case_id: str,
    company_id: str,
    position_pct: str,
    actor: str,
    limits: RiskLimits = DEFAULT_LIMITS,
) -> dict[str, Any]:
    if company_id not in companies:
        raise ValueError(f"unknown company_id {company_id!r}")

    def single(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        position = Decimal(str(state["position_pct"]))
        reply = ask_json(llm, single_prompt(company), SingleReply)
        known = {f.fact_id for f in company.facts}
        validate_points(reply.argument.points, known)
        if not reply.verdict.cited_fact_ids:
            raise CitationError("single prompt: no fact id cited")
        for fact_id in reply.verdict.cited_fact_ids:
            check_cited("single prompt", fact_id, known)
        risk = assess_risk(company, position, limits)
        final, overridden = apply_risk_gate(reply.verdict.decision, risk.passed)
        points = [p.model_dump() for p in reply.argument.points]
        return {
            "risk": risk.model_dump(),
            "transcript": [{"round": 1, "stance": "single", "points": points}],
            "verdict": {
                "llm_decision": reply.verdict.decision,
                "final_decision": final,
                "overridden_by_risk": overridden,
                "rationale": reply.verdict.rationale,
                "cited_fact_ids": reply.verdict.cited_fact_ids,
            },
        }

    state: dict[str, Any] = {
        "case_id": case_id,
        "company_id": company_id,
        "position_pct": position_pct,
        "company": companies[company_id].model_dump(mode="json"),
        "transcript": [],
        "rounds": 0,
        "audit": [],
    }
    node = guarded("single_prompt", single, key_field="case_id")
    return {**state, **node(state, {"configurable": {"user_id": actor}})}
