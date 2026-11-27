"""Stance rules: fixed thresholds on the Python metrics. The LLM never sets or changes a stance.

Thresholds are illustrative teaching values, not a recommendation.
"""

from decimal import Decimal

POSITIVE, NEUTRAL, NEGATIVE = "positive", "neutral", "negative"


def ratio_stance(m: dict[str, Decimal]) -> str:
    if m["operating_margin"] < Decimal("0.05"):
        return NEGATIVE
    if m["operating_margin"] >= Decimal("0.15") and m["roe"] >= Decimal("0.12"):
        return POSITIVE
    return NEUTRAL


def growth_stance(m: dict[str, Decimal]) -> str:
    if m["revenue_cagr"] < 0 or m["eps_cagr"] < 0:
        return NEGATIVE
    if m["revenue_cagr"] >= Decimal("0.05") and m["eps_cagr"] >= Decimal("0.05"):
        return POSITIVE
    return NEUTRAL


def valuation_stance(m: dict[str, Decimal]) -> str:
    if m["pe"] >= Decimal("30"):
        return NEGATIVE
    if m["pe"] <= Decimal("15") and m["fcf_yield"] >= Decimal("0.05"):
        return POSITIVE
    return NEUTRAL


def risk_stance(m: dict[str, Decimal]) -> str:
    if m["debt_to_equity"] >= Decimal("1.5") or m["quality_score"] < Decimal("40"):
        return NEGATIVE
    if m["debt_to_equity"] <= Decimal("0.5") and m["quality_score"] >= Decimal("60"):
        return POSITIVE
    return NEUTRAL


def sentiment_stance(m: dict[str, Decimal]) -> str:
    """Added in P9. Reads the average headline score from news.summarise (between -1 and +1)."""
    if m["avg_score"] > Decimal("0.15"):
        return POSITIVE
    if m["avg_score"] < Decimal("-0.15"):
        return NEGATIVE
    return NEUTRAL
