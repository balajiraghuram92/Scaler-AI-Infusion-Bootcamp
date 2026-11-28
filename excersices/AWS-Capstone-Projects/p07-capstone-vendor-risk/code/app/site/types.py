"""Models for the site brief: vendors, pages, facts, verdicts and the assessment. Names follow the site page.

Verdicts are computed in code (rules.py). A model never sets one. Evidence levels come from the page kind (gates.py).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

Tier = Literal["T1", "T2", "T3"]
Evidence = Literal["documented", "third_party", "claimed", "rumour"]
Verdict = Literal["PASS", "FAIL", "UNKNOWN", "NEEDS_REVIEW", "NOT_APPLICABLE"]
Outcome = Literal["BLOCKED", "CONDITIONAL", "READY"]
Catch = Literal["identity gate", "quarantine", "dropped", "intent check", "output guardrail"]
RuleName = Literal[
    "certification_valid", "region_includes", "value_known", "enum_verdict",
    "list_disclosed", "retention_within", "no_unresolved_incident", "approved_for_tier",
]
TIER_RANK = {"T1": 1, "T2": 2, "T3": 3}


class SiteVendor(BaseModel):
    vendor_id: str
    name: str
    legal_name: str  # the identity gate compares page entities with this exact string
    official_domains: list[str] = Field(min_length=1)
    service: str


class SiteRequirement(BaseModel):
    clause: str  # the site's clause id, for example "DP-3.1"
    title: str
    text: str
    rule: RuleName
    params: dict[str, Any] = Field(default_factory=dict)
    severity: Literal["blocking", "advisory"]
    tiers: list[Tier] = Field(min_length=1)


class Claim(BaseModel):
    field: str
    value: str
    quote: str = Field(min_length=1)  # must appear verbatim in the page text


class Page(BaseModel):
    page_id: str
    vendor_id: str
    url: str
    kind: Literal["legal", "trust", "registry", "marketing", "blog", "review", "directory", "forum"]
    published: date
    title: str
    text: str
    entity: str | None = None  # the legal name the page is about (third-party pages)
    cert_holder: str | None = None  # registry pages only
    claims: list[Claim] = Field(default_factory=list)


class Fact(BaseModel):
    field: str
    value: str
    evidence: Evidence
    source_id: str  # a page id, or "policy://<doc_id>" for internal facts
    url: str
    date: date | None
    quote: str
    as_of: date | None = None  # the review date the field was extracted for; set by flag_stale
    stale: bool = False  # True when the source date is older than the max age, or missing (flag only; see DESIGN 12)


class Drop(BaseModel):
    source_id: str
    catch: Catch
    reason: str


class RequirementResult(BaseModel):
    clause: str
    title: str
    severity: Literal["blocking", "advisory"]
    verdict: Verdict
    reason: str
    facts: list[Fact] = Field(default_factory=list)  # the cited facts; empty means no evidence


class Assessment(BaseModel):
    case_id: str
    requester_id: str
    vendor_id: str
    tier: Tier
    as_of: date
    outcome: Outcome
    results: list[RequirementResult]
    drops: list[Drop] = Field(default_factory=list)
    questions: list[str] = Field(default_factory=list)
    trace: list[dict[str, str]] = Field(default_factory=list)
