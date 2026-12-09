"""Parallel committee analyst seats: technical, fundamental, and risk seats."""

import math
from decimal import Decimal
from typing import Any

from langchain_core.runnables import RunnableConfig

from bots.investment_committee.risk import DEFAULT_LIMITS, RiskLimits, assess_risk
from bots.investment_committee.schemas import Company


def sma(closes: list[float], window: int) -> float | None:
    if len(closes) < window:
        return None
    return sum(closes[-window:]) / window


def rsi(closes: list[float], window: int = 14) -> float | None:
    if len(closes) < window + 1:
        return None
    pairs = list(zip(closes[-window - 1 : -1], closes[-window:]))
    changes = [after - before for before, after in pairs]
    gains = sum(c for c in changes if c > 0) / window
    losses = -sum(c for c in changes if c < 0) / window
    if losses == 0:
        return 100.0 if gains > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + gains / losses)


def annual_volatility(closes: list[float], window: int = 30) -> float | None:
    if len(closes) < window + 1:
        return None
    pairs = list(zip(closes[-window - 1 : -1], closes[-window:]))
    returns = [after / before - 1.0 for before, after in pairs]
    mean = sum(returns) / window
    variance = sum((r - mean) ** 2 for r in returns) / (window - 1)
    return math.sqrt(variance) * math.sqrt(252)


def technical_tilt(closes: list[float]) -> dict[str, object]:
    s50, s200 = sma(closes, 50), sma(closes, 200)
    if s50 is None or s200 is None:
        tilt = "NEUTRAL"
    else:
        up = (closes[-1] > s50) + (s50 > s200)
        tilt = "BULLISH" if up == 2 else "BEARISH" if up == 0 else "NEUTRAL"
    return {"tilt": tilt, "sma_50": s50, "sma_200": s200, "rsi_14": rsi(closes), "vol_30d": annual_volatility(closes)}


def make_technical_seat():
    def seat_technical(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        tilt = "BULLISH" if company.volatility_pct <= Decimal("30") else "CAUTIOUS"
        return {
            "seat_opinions": [
                {
                    "seat": "technical",
                    "stance": tilt,
                    "summary": f"{company.company_id} volatility={company.volatility_pct}% ADV={company.avg_daily_value_cr}cr",
                }
            ],
            "audit": [{"node": "seat_technical", "status": "done"}],
        }

    return seat_technical


def make_fundamental_seat():
    def seat_fundamental(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        fact_ids = [f.fact_id for f in company.facts]
        return {
            "seat_opinions": [
                {
                    "seat": "fundamental",
                    "stance": "REVIEWED",
                    "summary": f"{company.name} ({company.sector}): {len(fact_ids)} verified facts",
                    "fact_ids": fact_ids,
                }
            ],
            "audit": [{"node": "seat_fundamental", "status": "done"}],
        }

    return seat_fundamental


def make_risk_seat(limits: RiskLimits = DEFAULT_LIMITS):
    def seat_risk(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        pct = Decimal(str(state.get("position_pct", "2")))
        report = assess_risk(company, pct, limits)
        return {
            "seat_opinions": [
                {
                    "seat": "risk",
                    "stance": "PASS_PRECHECK" if report.passed else "BREACH",
                    "summary": "No limit breaches" if report.passed else ", ".join(report.breaches),
                }
            ],
            "audit": [{"node": "seat_risk", "status": "done", "passed": report.passed}],
        }

    return seat_risk
