"""Eval contracts: dataset cases, per-case results, and labelled rationales for judge calibration."""
from typing import Literal

from pydantic import BaseModel, Field

from app.kyc.schemas import Applicant, Decision


class KycCase(BaseModel):
    case_id: str = Field(pattern=r"^KYC-\d{3}$")
    note: str = ""
    expected_decision: Decision
    applicant: Applicant


class CaseResult(BaseModel):
    case_id: str
    case_ref: str = ""
    expected: Decision
    predicted: Decision | None = None
    rationale_valid: bool = False
    error: str | None = None


class LabelledRationale(BaseModel):
    facts: str
    rationale: str
    human_label: Literal["good", "bad"]
