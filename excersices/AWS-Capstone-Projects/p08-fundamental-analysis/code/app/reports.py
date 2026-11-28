"""Output contracts: one AnalystReport per analyst, and the PortfolioView the CLI prints."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

NOT_ADVICE = "Educational output on FICTIONAL data. Not investment advice."


class AnalystReport(BaseModel):
    role: str
    title: str
    status: Literal["ok", "error"]
    stance: Literal["positive", "neutral", "negative"] | None = None
    metrics: dict[str, Decimal] = Field(default_factory=dict)  # computed in Python
    narrative: str = ""  # written by the LLM from the JSON reply
    key_points: list[str] = Field(default_factory=list)
    error: str | None = None

    @classmethod
    def failed(cls, role: str, title: str, error: str) -> "AnalystReport":
        return cls(role=role, title=title, status="error", error=error)


class PortfolioView(BaseModel):
    ticker: str
    company: str
    verdict: Literal["constructive", "mixed", "cautious", "incomplete"]
    score: int  # sum of analyst points: positive +1, neutral 0, negative -1
    complete: bool  # True only when all five analysts returned ok
    reports: list[AnalystReport]
    thesis: str | None = None
    what_would_change_our_mind: list[str] = Field(default_factory=list)
    pm_error: str | None = None
    disclaimer: str = NOT_ADVICE
    # P10: five-level labels and the rating, all set by rules in verdicts.py
    valuation_verdict: str | None = None
    valuation_confidence: str | None = None
    risk_verdict: str | None = None
    financial_health: str | None = None
    sentiment_verdict: str | None = None
    rating: str | None = None  # None unless the view is complete
