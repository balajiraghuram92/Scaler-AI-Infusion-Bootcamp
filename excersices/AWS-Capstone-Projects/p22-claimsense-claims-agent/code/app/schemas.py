"""Pydantic v2 contracts. Request models forbid extra fields, so a client cannot send user_id in the body."""

from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class DocumentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    doc_id: str = Field(min_length=1, max_length=40)
    kind: Literal["invoice", "estimate", "police_report", "claim_form", "survey_report", "fir"]
    text: str = Field(min_length=1, max_length=4000)


class ClaimIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # "motor" claims need a claim_form, a survey_report and optionally a fir; the reader supplies their facts.
    claim_type: Literal["general", "motor"] = "general"
    policy_id: str = Field(pattern=r"^MP-\d{4}$")
    incident_date: date
    incident_description: str = Field(min_length=1, max_length=500)
    vehicle_class: str = Field(min_length=1, max_length=40)
    vehicle_age_years: int = Field(ge=0, le=40)
    claimed_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    documents: list[DocumentIn] = Field(min_length=1, max_length=10)


class CoverageVerdict(BaseModel):
    verdict: Literal["covered", "not_covered", "unclear"]
    clause_ids: list[str] = Field(default_factory=list, max_length=10)
    reason: str = Field(default="", max_length=400)


class ReviewerAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["approve", "reject"]
    note: str = Field(default="", max_length=500)
    payload_hash: str = Field(min_length=64, max_length=64)


class ClaimOut(BaseModel):
    claim_id: str
    status: str
    decision: str | None = None
    payable: str | None = None


class ClaimDetail(ClaimOut):
    audit: list[dict[str, Any]]
    review: dict[str, Any] | None = None  # what the reviewer sees, incl. payload_hash, while awaiting review
    letter: str | None = None             # customer letter, set when the claim finishes (motor claims)
