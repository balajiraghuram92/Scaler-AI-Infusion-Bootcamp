"""Devil's advocate critique and neutral judge review (risk officer always wins)."""

import json
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig

from bots.investment_committee.schemas import (
    CitationError,
    Company,
    Critique,
    JudgeReply,
    ask_json,
    check_cited,
)


def _side(transcript: list[dict[str, Any]], stance: str) -> list[str]:
    return [p["text"] for r in transcript if r["stance"] == stance for p in r["points"]]


def _facts(company: Company) -> str:
    return "\n".join(f"{f.fact_id}: {f.text}" for f in company.facts)


def devil_prompt(company: Company, bull: list[str]) -> str:
    return (
        "ROLE:devil_advocate\n"
        "Identify the SINGLE weakest claim in the BULL case, and explain why it fails.\n"
        'Reply with JSON only: {"weakest_claim": "...", "fact_ids": ["F-01"]}\n'
        f"Facts:\n{_facts(company)}\nBULL case: {json.dumps(bull, ensure_ascii=False)}"
    )


def judge_prompt(company: Company, decision: str, bull: list[str], bear: list[str], critique: Critique) -> str:
    return (
        "ROLE:committee_judge\n"
        "Weigh the bull case, bear case, and devil's critique. Return BUY, HOLD, or SELL.\n"
        'Reply with JSON only: {"verdict": "BUY" | "HOLD" | "SELL", "rationale": "...", "cited_fact_ids": ["F-01"]}\n'
        f"Facts:\n{_facts(company)}\nCommittee decision: {decision}\n"
        f"BULL: {json.dumps(bull, ensure_ascii=False)}\nBEAR: {json.dumps(bear, ensure_ascii=False)}\n"
        f"Devil's critique: {critique.model_dump_json()}"
    )


def review_debate(
    llm: BaseChatModel,
    company: Company,
    decision: str,
    risk_passed: bool,
    transcript: list[dict[str, Any]],
) -> dict[str, Any]:
    known = {f.fact_id for f in company.facts}
    bull, bear = _side(transcript, "bull"), _side(transcript, "bear")
    critique = ask_json(llm, devil_prompt(company, bull), Critique)
    if not critique.fact_ids:
        raise CitationError("devil: no fact id")
    for fact_id in critique.fact_ids:
        check_cited("devil", fact_id, known)
    judged = ask_json(llm, judge_prompt(company, decision, bull, bear, critique), JudgeReply)
    if not judged.cited_fact_ids:
        raise CitationError("judge: no fact id")
    for fact_id in judged.cited_fact_ids:
        check_cited("judge", fact_id, known)
    final = "BUY" if judged.verdict == "BUY" else "PASS"
    if final == "BUY" and not risk_passed:
        final = "PASS"
    return {
        "critique": critique.model_dump(),
        "judge_verdict": judged.verdict,
        "final_decision": final,
        "rationale": judged.rationale,
        "changed": final != decision,
    }


def make_devil_judge_node(llm: BaseChatModel):
    def devil_judge(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        verdict = dict(state["verdict"])
        out = review_debate(
            llm,
            company,
            verdict["final_decision"],
            bool(state["risk"]["passed"]),
            state.get("transcript", []),
        )
        # Judge can downgrade BUY -> PASS (or keep PASS on low confidence); never upgrade a risk-blocked PASS.
        final = out["final_decision"] if verdict["final_decision"] == "BUY" else "PASS"
        verdict["final_decision"] = final
        return {
            "verdict": verdict,
            "review": {**out, "final_decision": final},
            "audit": [{"node": "devil_judge", "status": "done", "judge_verdict": out["judge_verdict"]}],
        }

    return devil_judge
