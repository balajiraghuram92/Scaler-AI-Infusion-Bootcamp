"""Shared helpers for the rule functions: build a RequirementResult, read list values, combine options.

The rule modules import these helpers with their leading underscore kept, so the rule bodies stay the same.
"""

from __future__ import annotations

from app.site.types import Fact, RequirementResult, SiteRequirement, Verdict

Option = tuple[Verdict, str, list[Fact]]
Facts = dict[str, Fact]


def _res(req: SiteRequirement, verdict: Verdict, reason: str, facts: list[Fact] | None = None) -> RequirementResult:
    return RequirementResult(clause=req.clause, title=req.title, severity=req.severity,
                             verdict=verdict, reason=reason, facts=facts or [])


def _items(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


def _combine(req: SiteRequirement, options: list[Option], empty: str) -> RequirementResult:
    """A PASS from any option wins; otherwise NEEDS_REVIEW, then FAIL. No option at all means UNKNOWN."""
    for verdict in ("PASS", "NEEDS_REVIEW", "FAIL"):
        for opt_verdict, reason, facts in options:
            if opt_verdict == verdict:
                return _res(req, verdict, reason, facts)
    return _res(req, "UNKNOWN", empty)
