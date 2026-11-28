"""Devil's advocate and judge (site 8.4, stage 2 after the committee). The devil names the SINGLE weakest claim in the
bull case, citing facts. The judge reads both sides and returns BUY, HOLD or SELL. Code maps HOLD and SELL to PASS
(the committee's vocabulary) and never lets the judge's BUY beat a failed risk gate: the risk officer always wins."""

import json
from typing import Any, Literal

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

from app.committee.schemas import Company
from app.core.citations import CitationError, check_cited
from app.core.llm_json import ask_json


class Critique(BaseModel):
    weakest_claim: str
    fact_ids: list[str] = Field(default_factory=list)  # empty is allowed by the schema; the check below rejects it


class JudgeReply(BaseModel):
    verdict: Literal["BUY", "HOLD", "SELL"]
    rationale: str
    cited_fact_ids: list[str] = Field(default_factory=list)


def _side(transcript: list[dict[str, Any]], stance: str) -> list[str]:
    return [p["text"] for r in transcript if r["stance"] == stance for p in r["points"]]


def _facts(company: Company) -> str:
    return "\n".join(f"{f.fact_id}: {f.text}" for f in company.facts)


def devil_prompt(company: Company, bull: list[str]) -> str:
    return (
        "You are the Devil's Advocate. Identify the SINGLE weakest claim in the BULL case, and say why it fails.\n"
        'Reply with JSON only: {"weakest_claim": "...", "fact_ids": ["F-01"]}\n'
        "Cite at least one fact_id from the list.\n"
        f"Facts:\n{_facts(company)}\nBULL case: {json.dumps(bull, ensure_ascii=False)}"
    )


def judge_prompt(company: Company, decision: str, bull: list[str], bear: list[str], critique: Critique) -> str:
    return (
        "You are a NEUTRAL Judge. Weigh the bull case, the bear case and the devil's critique. You may disagree with "
        "the committee, but confirm its decision unless one side shows a clear, material flaw.\n"
        'Reply with JSON only: {"verdict": "BUY" | "HOLD" | "SELL", "rationale": "...", "cited_fact_ids": ["F-01"]}\n'
        f"Facts:\n{_facts(company)}\nCommittee decision: {decision}\n"
        f"BULL: {json.dumps(bull, ensure_ascii=False)}\nBEAR: {json.dumps(bear, ensure_ascii=False)}\n"
        f"Devil's critique: {critique.model_dump_json()}"
    )


def review_debate(llm: BaseChatModel, company: Company, decision: str, risk_passed: bool,
                  transcript: list[dict[str, Any]]) -> dict[str, Any]:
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
        final = "PASS"  # the risk officer always wins
    return {"critique": critique.model_dump(), "judge_verdict": judged.verdict, "final_decision": final,
            "rationale": judged.rationale, "changed": final != decision}
