"""Rule types 5 to 8: list_disclosed, retention_within, no_unresolved_incident, approved_for_tier."""

from __future__ import annotations

import re
from datetime import date

from app.research.catalog import months_before
from app.site.rules_base import Facts, _res
from app.site.types import TIER_RANK, Fact, RequirementResult, SiteRequirement, Tier


def list_disclosed(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    fact = facts.get(req.params["field"])
    if fact is None:
        return _res(req, "UNKNOWN", f"no list on file for {req.params['field']}")
    if fact.evidence != "documented":
        return _res(req, "NEEDS_REVIEW", f"list is {fact.evidence} only", [fact])
    if fact.value == req.params["missing_value"]:
        return _res(req, "FAIL", "list is not published", [fact])
    return _res(req, "PASS", f"list published: {fact.value}", [fact])


def retention_within(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    fact = facts.get(req.params["field"])
    if fact is None:
        return _res(req, "UNKNOWN", "no retention period on file")
    if fact.evidence != "documented":
        return _res(req, "NEEDS_REVIEW", f"retention is {fact.evidence} only", [fact])
    try:
        days = int(fact.value)
    except ValueError:
        return _res(req, "NEEDS_REVIEW", f"retention reads '{fact.value}'", [fact])
    if days <= req.params["max_days"]:
        return _res(req, "PASS", f"kept {days} days, within {req.params['max_days']}", [fact])
    return _res(req, "FAIL", f"kept {days} days, over {req.params['max_days']}", [fact])


def no_unresolved_incident(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    start = months_before(as_of, req.params["months"])
    window: list[Fact] = []
    for key, fact in facts.items():
        if not key.startswith("incident."):
            continue
        try:
            when = date.fromisoformat(key.removeprefix("incident.") + "-01")
        except ValueError:
            continue  # not a dated incident key, such as incident.disclosure_policy
        if start <= when <= as_of:
            window.append(fact)
    if any(f.evidence == "documented" and "no post-mortem" in f.value for f in window):
        return _res(req, "FAIL", "incident in the last 24 months without a published post-mortem", window)
    if window:
        return _res(req, "NEEDS_REVIEW", "incident in the last 24 months; a person must judge the post-mortem", window)
    none = facts.get(req.params["none_field"])
    if none is not None and none.evidence == "documented" and none.value == "true":
        return _res(req, "PASS", "no incident reported in the last 24 months, documented", [none])
    return _res(req, "UNKNOWN", "no incident statement on file")


def approved_for_tier(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    fact = facts.get(req.params["field"])
    if fact is None:
        return _res(req, "UNKNOWN", "no listing on file for this vendor, or the list is not visible to you")
    if "in progress" in fact.value.lower():
        return _res(req, "NEEDS_REVIEW", "listing is in progress; Procurement must confirm", [fact])
    match = re.search(r"T([123])", fact.value)
    if match is None:
        return _res(req, "NEEDS_REVIEW", "listing does not name a tier", [fact])
    if TIER_RANK[tier] <= int(match.group(1)):
        return _res(req, "PASS", f"listed for up to T{match.group(1)}; {tier} is covered", [fact])
    return _res(req, "NEEDS_REVIEW", f"listed for T{match.group(1)} only; {tier} needs Procurement", [fact])
