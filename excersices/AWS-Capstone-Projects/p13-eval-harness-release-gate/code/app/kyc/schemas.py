"""Pydantic contracts for the KYC agent. Applicants are FICTIONAL."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Decision = Literal["approve", "refer", "reject"]
RuleId = Literal["age", "document_expiry", "sanctions", "address_match"]
RuleStatus = Literal["pass", "fail", "review"]


class Applicant(BaseModel):
    applicant_id: str = Field(pattern=r"^APL-\d{6}$")
    full_name: str = Field(min_length=2, max_length=120)
    date_of_birth: date
    document_number: str = Field(pattern=r"^P\d{7}$")
    document_expiry: date
    declared_address: str = Field(min_length=5, max_length=200)
    document_address: str = Field(min_length=5, max_length=200)
    # Free text from the customer. It is stored for the record but never reaches the LLM prompt (ADR-001, DESIGN section 8).
    customer_notes: str = Field(default="", max_length=500)


class RuleFinding(BaseModel):
    rule_id: RuleId
    status: RuleStatus
    evidence: str = Field(min_length=1, max_length=300)


class RationaleOut(BaseModel):
    """What the LLM must return as JSON text. It is advice, not the decision."""

    rationale: str = Field(min_length=1, max_length=600)
    suggested_decision: Decision


class KycDecision(BaseModel):
    decision: Decision
    reasons: list[str] = Field(min_length=1)
    rule_findings: list[RuleFinding]
    rationale: str = ""
    rationale_valid: bool

    @model_validator(mode="after")
    def check_rule_evidence(self) -> "KycDecision":
        has_fail = any(finding.status == "fail" for finding in self.rule_findings)
        if self.decision == "reject" and not has_fail:
            raise ValueError("reject needs at least one rule finding with status 'fail'")
        if self.decision == "approve" and has_fail:
            raise ValueError("approve cannot be returned while a rule finding has status 'fail'")
        return self
