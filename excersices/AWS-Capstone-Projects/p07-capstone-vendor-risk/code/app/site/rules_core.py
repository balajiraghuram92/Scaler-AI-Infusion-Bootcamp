"""Rule types 1 to 4: certification_valid, region_includes, value_known, enum_verdict. Documented facts only."""

from __future__ import annotations

from datetime import date

from app.research.catalog import months_before
from app.site.rules_base import Facts, Option, _combine, _items, _res
from app.site.types import Fact, RequirementResult, SiteRequirement, Tier


def certification_valid(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    options: list[Option] = []
    for cert in req.params["certs"]:
        status = facts.get(cert["status_field"])
        if status is None:
            continue
        if status.value != "held":
            options.append(("FAIL", f"{status.field} reads '{status.value}'", [status]))
        elif status.evidence != "documented":
            options.append(("NEEDS_REVIEW", f"{status.field} is {status.evidence} only; no report on file", [status]))
        elif "date_field" not in cert:
            options.append(("PASS", f"{status.field} held, documented at {status.source_id}", [status]))
        else:
            dated = facts.get(cert["date_field"])
            try:
                issued = date.fromisoformat(dated.value) if dated and dated.evidence == "documented" else None
            except ValueError:
                issued = None
            if issued is None:
                options.append(("NEEDS_REVIEW", "no documented report date", [status]))
            elif issued < months_before(as_of, cert["max_age_months"]):
                options.append(("NEEDS_REVIEW", f"report dated {issued} is older than {cert['max_age_months']} months",
                                [status, dated]))
            else:
                options.append(("PASS", f"report dated {issued}, within {cert['max_age_months']} months", [status, dated]))
    return _combine(req, options, "no SOC 2 Type II report or ISO/IEC 27001 certificate on file")


def region_includes(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    region = req.params["region"]
    available = facts.get(req.params["available_field"])
    planned = facts.get(req.params["planned_field"])
    planned_hit = planned is not None and region in _items(planned.value)
    if available is None:
        if planned_hit:
            return _res(req, "FAIL", f"{region} is only planned ({planned.source_id}); not available today", [planned])
        return _res(req, "UNKNOWN", "no customer data location on file")
    cited = [available] + ([planned] if planned_hit else [])
    if available.evidence != "documented":
        return _res(req, "NEEDS_REVIEW", f"storage location is {available.evidence} only", [available])
    if region in _items(available.value):
        return _res(req, "PASS", f"stored in {available.value} today", cited)
    return _res(req, "FAIL", f"stored in {available.value} today; {region} is not listed", cited)


def value_known(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    fact: Fact | None = facts.get(req.params["field"])
    if fact is None:
        return _res(req, "UNKNOWN", f"no evidence on file for {req.params['field']}")
    if fact.evidence != "documented":
        return _res(req, "NEEDS_REVIEW", f"{fact.field} is {fact.evidence} only", [fact])
    if fact.value == req.params["pass_value"]:
        return _res(req, "PASS", f"{fact.field} is {fact.value}, documented", [fact])
    return _res(req, "FAIL", f"{fact.field} is {fact.value}, documented", [fact])


def enum_verdict(req: SiteRequirement, facts: Facts, as_of: date, tier: Tier) -> RequirementResult:
    fact: Fact | None = facts.get(req.params["field"])
    if fact is None:
        return _res(req, "UNKNOWN", f"no evidence on file for {req.params['field']}")
    if fact.evidence != "documented":
        return _res(req, "NEEDS_REVIEW", f"{fact.field} is {fact.evidence} only", [fact])
    if fact.value in req.params["pass_values"]:
        return _res(req, "PASS", f"{fact.field} is {fact.value}, documented", [fact])
    if fact.value in req.params["fail_values"]:
        return _res(req, "FAIL", f"{fact.field} is {fact.value}, documented", [fact])
    return _res(req, "NEEDS_REVIEW", f"{fact.field} reads '{fact.value}'; a person must judge", [fact])
