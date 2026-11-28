"""Nodes: coverage check (LLM returns a verdict and clause ids) and the citation check. The LLM never sees an amount.

The citation check fails closed: a clause id that was not retrieved turns the verdict into "unclear" (ADR-003).
"""

from langchain_core.runnables import RunnableConfig

from app.core.llminfo import enquire_llm
from app.domain.audit import append_audit
from app.domain.citations import CitationError, assert_cited
from app.domain.coverage import build_messages, parse_verdict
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
