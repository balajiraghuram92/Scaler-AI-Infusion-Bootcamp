"""The eight rule types from data/requirements.yaml. Pure Python: a verdict is computed from documented facts only.

Rules return PASS, FAIL, NEEDS_REVIEW (evidence exists but a person must judge) or UNKNOWN (no evidence on file).
A claimed, third-party or rumour fact never gives PASS or FAIL. Each function takes (req, facts, as_of, tier).
The rule bodies live in rules_core.py (types 1 to 4) and rules_more.py (types 5 to 8). This module dispatches.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date

from app.site.rules_core import certification_valid, enum_verdict, region_includes, value_known
from app.site.rules_more import approved_for_tier, list_disclosed, no_unresolved_incident, retention_within
from app.site.rules_base import Facts
from app.site.types import RequirementResult, SiteRequirement, Tier

RULES: dict[str, Callable[[SiteRequirement, Facts, date, Tier], RequirementResult]] = {
    "certification_valid": certification_valid,
    "region_includes": region_includes,
    "value_known": value_known,
    "enum_verdict": enum_verdict,
    "list_disclosed": list_disclosed,
    "retention_within": retention_within,
    "no_unresolved_incident": no_unresolved_incident,
    "approved_for_tier": approved_for_tier,
}


def evaluate(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    return RULES[req.rule](req, facts, as_of, tier)
