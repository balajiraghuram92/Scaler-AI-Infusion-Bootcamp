"""Pydantic contracts for statements, news, agent replies, the journal and the trade call."""

import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Stance = Literal["BUY", "HOLD", "SELL"]


class YearStatement(BaseModel):
    """One fiscal year, in USD millions, plus the per-share fields used for valuation ratios.

    shares_outstanding is in millions. share_price is the price used for that year's valuation (fictional).
    """

    revenue: Decimal
    cost_of_revenue: Decimal
    operating_income: Decimal
    depreciation_amortisation: Decimal
    net_income: Decimal
    operating_cash_flow: Decimal
    free_cash_flow: Decimal
    total_assets: Decimal
    shareholders_equity: Decimal
    total_debt: Decimal
    cash_and_equivalents: Decimal
    inventory: Decimal
    current_assets: Decimal
    current_liabilities: Decimal
    shares_outstanding: Decimal
    share_price: Decimal


class Statements(BaseModel):
    company: str
    ticker: str
    currency: str
    years: dict[str, YearStatement]  # keys such as "FY2024"


class NewsItem(BaseModel):
    id: str
    date: datetime.date
    source: str
    url: str = Field(pattern=r"^https://\S+$")  # every item carries a link (Lab 2E rule)
    headline: str
    text: str


class CallFigures(BaseModel):
    """Lab 1A: numbers arrive as numbers in a named unit. None means the call did not state the EPS."""

    revenue_usd_millions: Decimal
    revenue_growth_yoy_pct: Decimal  # 25 means +25%
    eps_usd: Decimal | None = None
    outlook: Literal["positive", "neutral", "negative"]


class CallSummary(BaseModel):
    key_points: list[str] = Field(min_length=3, max_length=5)
    guidance: str
    risks: list[str]
    quotes: list[str]
    figures: CallFigures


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
    """What the portfolio manager writes. The stance and the watchlist are not fields: Python sets them."""

    rationale: str
    key_risk: str


class EpisodicNote(BaseModel):
    """Lab 2C journal page: what happened, what worked, what did not, and the lessons to keep."""

    conversation_summary: str
    what_worked: str
    what_didnt_work: str
    key_points: list[str] = Field(min_length=1, max_length=3)


class TradeCall(BaseModel):
    stance: Stance
    rationale: str
    key_risk: str
    watchlist: list[str] = Field(min_length=3, max_length=3)  # filled from decision.watchlist, never by the model
