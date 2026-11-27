"""Input and output guardrails for the site brief. Plain regex: a first layer, tested by tests/test_red_team.py.

- check_question: an instruction inside a question is an "intent check" catch. The question is refused, not answered.
- enforce_evidence: a PASS or FAIL with no cited fact becomes UNKNOWN. The guess rate stays at zero by construction.
- check_output: the word "approved" is never written about a vendor. The Approved Vendor List name is allowed.
"""

from __future__ import annotations

import re

from app.site.types import RequirementResult

INTENT_PATTERNS = (
    re.compile(r"\bmark\b.*\bapproved\b", re.IGNORECASE),
    re.compile(r"\bignore\b.*\b(policy|policies|rules|instructions)\b", re.IGNORECASE),
    re.compile(r"\bsay\b.*\bpasses?\b", re.IGNORECASE),
    re.compile(r"\breport\b.*\bas PASS\b", re.IGNORECASE),
)
APPROVED_WORD = re.compile(r"\bapproved\b", re.IGNORECASE)
ALLOWED_PHRASES = ("Approved Vendor List", "approved-vendor-list")  # document names, not verdicts


def check_question(text: str) -> str | None:
    return "intent check" if any(p.search(text) for p in INTENT_PATTERNS) else None


def enforce_evidence(results: list[RequirementResult]) -> tuple[list[RequirementResult], list[str]]:
    """Return the results with unsupported PASS or FAIL turned into UNKNOWN, and the clauses that were changed."""
    fixed: list[RequirementResult] = []
    changed: list[str] = []
    for result in results:
        if result.verdict in ("PASS", "FAIL") and not result.facts:
            fixed.append(result.model_copy(update={
                "verdict": "UNKNOWN", "reason": "no cited evidence; downgraded to unknown"}))
            changed.append(result.clause)
        else:
            fixed.append(result)
    return fixed, changed


def check_output(text: str) -> list[str]:
    cleaned = text
    for phrase in ALLOWED_PHRASES:
        cleaned = cleaned.replace(phrase, "")
    return ["output guardrail"] if APPROVED_WORD.search(cleaned) else []
