"""Pydantic contracts for statements, agent replies and the trade call."""

import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Stance = Literal["BUY", "HOLD", "SELL"]


class YearStatement(BaseModel):
    """One fiscal year, in USD millions. Year-end balances for equity and debt."""

    revenue: Decimal
    cost_of_revenue: Decimal
    net_income: Decimal
    shareholders_equity: Decimal
    total_debt: Decimal
    current_assets: Decimal
    current_liabilities: Decimal


class Statements(BaseModel):
    company: str
    ticker: str
    currency: str
    years: dict[str, YearStatement]  # keys such as "FY2024"


class NewsItem(BaseModel):
    id: str
    date: datetime.date
    source: str
    headline: str
    text: str


class CallSummary(BaseModel):
    key_points: list[str] = Field(min_length=3, max_length=5)
    guidance: str
    risks: list[str]
    quotes: list[str]


class NewsDraft(BaseModel):
    bullets: list[str] = Field(min_length=1, max_length=5)


class RubricVerdict(BaseModel):
    accurate: bool
    covers_guidance: bool
    no_invented_numbers: bool
    feedback: str = ""

    @property
    def passed(self) -> bool:
        """A draft passes only when all three rubric checks are true."""
        return self.accurate and self.covers_guidance and self.no_invented_numbers


class ToolAction(BaseModel):
    """One step of the ratio lookup loop: a ratio and year to fetch, or finish. Python runs the tool."""

    action: Literal["get_ratio", "finish"]
    name: str = ""
    year: str = ""


class PMNotes(BaseModel):
    """What the portfolio manager writes. The stance is not a field: Python sets it."""

    rationale: str
    key_risk: str


class TradeCall(BaseModel):
    stance: Stance
    rationale: str
    key_risk: str
