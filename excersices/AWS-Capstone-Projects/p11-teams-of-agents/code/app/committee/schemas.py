"""Committee contracts: company facts, debate points, chair verdict and risk report."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class Fact(BaseModel):
    fact_id: str
    text: str


class Company(BaseModel):
    company_id: str
    name: str
    sector: str
    volatility_pct: Decimal
    avg_daily_value_cr: Decimal
    facts: list[Fact] = Field(min_length=1)


class CommitteeCase(BaseModel):
    case_id: str
    company_id: str
    position_pct: Decimal
    gold: Literal["BUY", "PASS"]


class Point(BaseModel):
    text: str
    fact_ids: list[str] = Field(default_factory=list)  # empty is allowed by the schema; the citation check rejects it


class Argument(BaseModel):
    points: list[Point] = Field(min_length=1)


class ChairVerdict(BaseModel):
    decision: Literal["BUY", "PASS"]
    rationale: str
    cited_fact_ids: list[str] = Field(default_factory=list)


class CommitteeChairVerdict(ChairVerdict):
    """The committee chair must also state its confidence (0 to 100). The single-prompt baseline keeps ChairVerdict."""

    confidence: int = Field(ge=0, le=100)


class RiskReport(BaseModel):
    passed: bool
    breaches: list[str]
