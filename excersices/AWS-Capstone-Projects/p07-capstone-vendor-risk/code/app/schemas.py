"""Shared contracts for the vendor risk assessor. Owned by the lead. Read-only for the build agents.

Every module imports these models from here. Do not redefine them elsewhere.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    """A quote that a finding or check relies on. The quote must appear verbatim in the source."""

    source_url: str
    source_date: date | None = None  # None means undated; freshness rules decide what happens to it
    quote: str = Field(min_length=1)


class Requirement(BaseModel):
    """One control the vendor must meet, from the company's own requirement list (fictional in tests)."""

    requirement_id: str
    text: str
    category: str
    must_have: bool = True
    controls: list[str] = Field(default_factory=list)  # keywords the rule matcher looks for


class Finding(BaseModel):
    """The verdict on one requirement, from policy evidence or rules."""

    requirement_id: str
    verdict: Literal["met", "not_met", "unknown"]
    citations: list[Citation] = Field(default_factory=list)
    rationale: str = ""


class Vendor(BaseModel):
    vendor_id: str
    name: str
    domain: str  # a fictional domain in tests, for example "cobalt-pay.example.test"
    service_description: str


class SearchHit(BaseModel):
    """One web result, as returned by a search client."""

    url: str
    title: str
    published: date | None = None
    text: str


class VendorCheck(BaseModel):
    """One open-web check on the vendor, with the verdict computed in code."""

    check_id: str
    question: str
    verdict: Literal["verified", "contradicted", "unknown"]
    citations: list[Citation] = Field(default_factory=list)
    as_of: date


class QuestionnaireItem(BaseModel):
    """A drafted answer for the vendor questionnaire. Drafts never go to the vendor without review."""

    requirement_id: str
    question: str
    draft_answer: str
    status: Literal["drafted", "needs_evidence"]


class Budget(BaseModel):
    """Hard limits for one review run. A run that hits a limit stops and says so in its result."""

    max_searches: int = Field(ge=1)
    max_pages: int = Field(ge=1)
    timeout_s: float = Field(gt=0)


class RiskReview(BaseModel):
    """The output of one review. The risk level and approval rules come from code, not from the LLM."""

    review_id: str
    user_id: str  # from the authenticated request; never chosen by the model
    vendor: Vendor
    findings: list[Finding] = Field(default_factory=list)
    checks: list[VendorCheck] = Field(default_factory=list)
    questionnaire: list[QuestionnaireItem] = Field(default_factory=list)
    risk_level: Literal["low", "medium", "high"]
    outcome: Literal["BLOCKED", "CONDITIONAL", "READY"] | None = None  # site brief outcome; None on the v1 path (ADR-005)
    needs_human_approval: bool
    approval_status: Literal["pending", "approved", "rejected"] = "pending"
    reviewer_id: str | None = None
    stopped_reason: str | None = None  # set when a budget or timeout ended the run early
    notes: list[str] = Field(default_factory=list)  # route reason, research errors, grader fallbacks
    generated_at: datetime
