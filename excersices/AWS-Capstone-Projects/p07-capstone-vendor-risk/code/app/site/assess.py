"""One assessment for one vendor and tier. Offline and deterministic: the same inputs give the same outcome.

Outcome (site brief): BLOCKED when a blocking requirement FAILs; CONDITIONAL when anything applicable is open
(NEEDS_REVIEW, UNKNOWN or FAIL); READY (for human approval) when every applicable requirement PASSes.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

from app.site.facts import DEFAULT_MAX_AGE_DAYS, extract_facts
from app.site.guardrails import enforce_evidence
from app.site.rules import evaluate
from app.site.types import Assessment, Outcome, RequirementResult, SiteRequirement, SiteVendor, Tier, Page


def compute_outcome(results: list[RequirementResult]) -> Outcome:
    if any(r.verdict == "FAIL" and r.severity == "blocking" for r in results):
        return "BLOCKED"
    if any(r.verdict in ("FAIL", "NEEDS_REVIEW", "UNKNOWN") for r in results):
        return "CONDITIONAL"
    return "READY"


def questions_for(results: list[RequirementResult], requirements: list[SiteRequirement]) -> list[str]:
    """One vendor question per requirement that is not a PASS. Drafted from the requirement text only."""
    text = {r.clause: r.text for r in requirements}
    return [
        f"{r.clause}: {text[r.clause]} Please give a document and its date."
        for r in results if r.verdict in ("FAIL", "NEEDS_REVIEW", "UNKNOWN")
    ]


def _not_applicable(req: SiteRequirement) -> RequirementResult:
    return RequirementResult(clause=req.clause, title=req.title, severity=req.severity,
                             verdict="NOT_APPLICABLE", reason="this tier does not need the requirement")


def assess(
    *,
    case_id: str,
    requester_id: str,
    groups: list[str],
    vendor: SiteVendor,
    tier: Tier,
    requirements: list[SiteRequirement],
    pages: list[Page],
    internal: list[dict[str, Any]],
    as_of: date,
    classifier: Callable[[str], bool] | None = None,
    max_age_days: int = DEFAULT_MAX_AGE_DAYS,
) -> Assessment:
    facts, drops = extract_facts(vendor, pages, groups=groups, internal=internal, as_of=as_of,
                                 classifier=classifier, max_age_days=max_age_days)
    raw = [evaluate(r, facts, as_of, tier) if tier in r.tiers else _not_applicable(r) for r in requirements]
    results, downgraded = enforce_evidence(raw)
    trace = [{"step": "drop", "source": d.source_id, "catch": d.catch, "reason": d.reason} for d in drops]
    trace += [{"step": "output", "source": c, "catch": "output guardrail", "reason": "no cited evidence"}
              for c in downgraded]
    trace += [{"step": "fact", "source": f.source_id, "catch": "-",
               "reason": f"{f.field} ({f.evidence}){', stale' if f.stale else ''}"}
              for f in facts.values()]
    return Assessment(
        case_id=case_id, requester_id=requester_id, vendor_id=vendor.vendor_id, tier=tier, as_of=as_of,
        outcome=compute_outcome(results), results=results, drops=drops,
        questions=questions_for(results, requirements), trace=trace,
    )
