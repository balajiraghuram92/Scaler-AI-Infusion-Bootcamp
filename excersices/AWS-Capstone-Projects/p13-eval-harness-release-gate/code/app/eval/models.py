"""Eval contracts: dataset cases, per-case results, and labelled rationales for judge calibration."""
from typing import Literal

from pydantic import BaseModel, Field

from app.kyc.schemas import Applicant, Decision

Segment = Literal["core", "sanctions", "adversarial", "fairness"]


class KycCase(BaseModel):
    case_id: str = Field(pattern=r"^KYC-\d{3}$")
    note: str = ""
    expected_decision: Decision
    # Label provenance: the clause of the written labelling policy (DESIGN section 10a) that sets expected_decision.
    label_basis: str = ""
    segment: Segment = "core"
    sanctions_match: bool = False  # True only for a confirmed match to a sanctions entry (label, not prediction)
    group: Literal["A", "B"] | None = None  # fairness twins only; the agent never receives this field
    applicant: Applicant


class CaseResult(BaseModel):
    case_id: str
    case_ref: str = ""
    expected: Decision
    predicted: Decision | None = None
    rationale_valid: bool = False
    error: str | None = None
    segment: Segment = "core"
    sanctions_match: bool = False
    group: Literal["A", "B"] | None = None
    latency_s: float | None = None  # wall-clock seconds for a successful case; None for error rows


class LabelledRationale(BaseModel):
    facts: str
    rationale: str
    human_label: Literal["good", "bad"]
