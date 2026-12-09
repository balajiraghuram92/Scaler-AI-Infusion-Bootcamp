"""Portfolio chair: confidence-gated synthesis + routing after verdict."""

import json
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig

from bots.investment_committee.risk import CONFIDENCE_FLOOR, apply_confidence_floor, apply_risk_gate
from bots.investment_committee.schemas import (
    CitationError,
    CommitteeChairVerdict,
    Company,
    ask_json,
    check_cited,
)


def chair_prompt(
    company: Company,
    seat_opinions: list[dict[str, Any]],
    transcript: list[dict[str, Any]],
    risk: dict[str, Any],
) -> str:
    facts = "\n".join(f"{f.fact_id}: {f.text}" for f in company.facts)
    return (
        "ROLE:portfolio_chair\n"
        f"You are the portfolio chair. Decide BUY or PASS for {company.name}.\n"
        'Reply with JSON only: {"decision": "BUY" or "PASS", "confidence": 0 to 100, "rationale": "...", '
        '"cited_fact_ids": ["F-01"]}\n'
        "Cite at least one fact_id from the list.\n"
        f"Facts:\n{facts}\nSeats: {json.dumps(seat_opinions)}\n"
        f"Risk report: {json.dumps(risk)}\nDebate: {json.dumps(transcript, ensure_ascii=False)}"
    )


def make_chair(llm: BaseChatModel, confidence_floor: int = CONFIDENCE_FLOOR):
    def chair(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        risk = state["risk"]
        verdict = ask_json(
            llm,
            chair_prompt(company, state.get("seat_opinions", []), state.get("transcript", []), risk),
            CommitteeChairVerdict,
        )
        if not verdict.cited_fact_ids:
            raise CitationError("chair: no fact id cited")
        known = {f.fact_id for f in company.facts}
        for fact_id in verdict.cited_fact_ids:
            check_cited("chair", fact_id, known)
        gated, overridden = apply_risk_gate(verdict.decision, bool(risk["passed"]))
        final, needs_review = apply_confidence_floor(gated, verdict.confidence, confidence_floor)
        return {
            "verdict": {
                "llm_decision": verdict.decision,
                "final_decision": final,
                "overridden_by_risk": overridden,
                "confidence": verdict.confidence,
                "needs_review": needs_review,
                "rationale": verdict.rationale,
                "cited_fact_ids": verdict.cited_fact_ids,
            },
            "audit": [{"node": "chair", "status": "done", "final_decision": final, "confidence": verdict.confidence}],
        }

    return chair


# PATCH-POINT SA2-a: Chair's routing function after verdict synthesis.
# Routes BUY or low-confidence (`needs_review`) cases through devil_judge (+ HITL gate);
# clean high-confidence PASS goes straight to write_audit.
def route_after_chair(state: dict[str, Any]) -> str:
    verdict = state.get("verdict") or {}
    if verdict.get("final_decision") == "BUY" or verdict.get("needs_review"):
        return "devil_judge"
    return "write_audit"
