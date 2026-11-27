"""Agents 3 and 4. The policy matcher (LLM) must cite a clause for every finding. The coverage checker applies clause effects with plain rules."""

from langchain_core.runnables import RunnableConfig
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.claims.citations import validate_citations
from app.claims.prompts import match_prompt
from app.claims.schemas import ClaimInput, MatchReply, Policy
from app.core.llm_json import ask_json


def make_match_policy(llm: BaseChatModel, policy: Policy):
    clause_ids = {c.clause_id for c in policy.clauses}

    def match_policy(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        items = state["doc"]["items"]
        reply = ask_json(llm, match_prompt(policy.clauses, items), MatchReply)
        findings = [finding.model_dump() for finding in reply.findings]
        validate_citations(findings, clause_ids, {item["item_id"] for item in items})
        return {"findings": findings}

    return match_policy


def _row(item_id: str, in_period: bool, covering_id: str | None, excluded: dict[str, str]) -> dict[str, Any]:
    if not in_period:
        return {"item_id": item_id, "covered": False, "clause_id": None, "reason": "outside policy period"}
    if item_id in excluded:
        return {"item_id": item_id, "covered": False, "clause_id": excluded[item_id], "reason": "excluded by clause"}
    if covering_id is None:
        return {"item_id": item_id, "covered": False, "clause_id": None, "reason": "no covering clause for category"}
    return {"item_id": item_id, "covered": True, "clause_id": covering_id, "reason": "covered"}


def make_check_coverage(policy: Policy):
    clauses = {c.clause_id: c for c in policy.clauses}

    def check_coverage(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        claim = ClaimInput.model_validate(state["claim"])
        if claim.policy_id != policy.policy_id:
            raise ValueError(f"claim is for policy {claim.policy_id!r}, not {policy.policy_id!r}")
        in_period = policy.start_date <= claim.incident_date <= policy.end_date
        excluded: dict[str, str] = {}
        for finding in state["findings"]:  # already citation-checked by match_policy
            clause = clauses[finding["clause_id"]]
            if clause.effect == "excludes":
                excluded.setdefault(finding["item_id"], clause.clause_id)
        covering_id = next(
            (c.clause_id for c in policy.clauses if c.effect == "covers" and c.category == state["category"]),
            None,
        )
        rows = [_row(item["item_id"], in_period, covering_id, excluded) for item in state["doc"]["items"]]
        covered = sum(1 for row in rows if row["covered"])
        if covered == len(rows):
            verdict = "covered"
        elif covered == 0:
            verdict = "not_covered"
        else:
            verdict = "partially_covered"
        return {"coverage": {"verdict": verdict, "items": rows}}

    return check_coverage
