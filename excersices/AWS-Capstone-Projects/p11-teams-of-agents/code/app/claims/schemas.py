"""Claims contracts: policy, claim input, and the structured replies the LLM steps must return."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["hospitalisation", "day_care", "dental", "optical", "maternity", "other"]
_LENIENT = ConfigDict(coerce_numbers_to_str=True)  # 9000.0 from the model becomes "9000.0", then Decimal in Python


class Clause(BaseModel):
    clause_id: str
    category: str  # a Category, or "any" for exclusions that apply to every claim
    effect: Literal["covers", "excludes"]
    text: str


class Policy(BaseModel):
    policy_id: str
    start_date: date
    end_date: date
    deductible: Decimal
    copay_pct: Decimal
    per_claim_cap: Decimal
    typical_amount_by_category: dict[str, Decimal]
    clauses: list[Clause]


class ClaimInput(BaseModel):
    claim_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")  # also keeps file names safe
    policy_id: str
    incident_date: date
    description: str
    document_text: str
    prior_claims_12m: int = Field(default=0, ge=0)
    deductible_met: Decimal = Decimal("0")


class IntakeReply(BaseModel):
    category: Category


class ExtractedLine(BaseModel):
    model_config = _LENIENT
    item_id: str
    description: str
    amount: str


class ExtractedDoc(BaseModel):
    model_config = _LENIENT
    items: list[ExtractedLine] = Field(min_length=1)
    printed_total: str


class Finding(BaseModel):
    item_id: str
    clause_id: str | None = None  # None is allowed here; validate_citations is the gate
    finding: str


class MatchReply(BaseModel):
    findings: list[Finding]


class FraudOpinion(BaseModel):
    verdict: Literal["clear", "suspicious"]
    reason: str
