"""Risk officer. The limits are Python comparisons, so no prompt can argue a limit away."""

from langchain_core.runnables import RunnableConfig
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from app.committee.schemas import Company, RiskReport


@dataclass(frozen=True)
class RiskLimits:
    max_position_pct: Decimal = Decimal("5")
    max_volatility_pct: Decimal = Decimal("45")
    min_avg_daily_value_cr: Decimal = Decimal("10")


DEFAULT_LIMITS = RiskLimits()


def assess_risk(company: Company, position_pct: Decimal, limits: RiskLimits = DEFAULT_LIMITS) -> RiskReport:
    breaches: list[str] = []
    if position_pct > limits.max_position_pct:
        breaches.append(f"POSITION_ABOVE_{limits.max_position_pct}_PCT")
    if company.volatility_pct > limits.max_volatility_pct:
        breaches.append(f"VOLATILITY_ABOVE_{limits.max_volatility_pct}_PCT")
    if company.avg_daily_value_cr < limits.min_avg_daily_value_cr:
        breaches.append(f"ILLIQUID_BELOW_{limits.min_avg_daily_value_cr}_CR")
    return RiskReport(passed=not breaches, breaches=breaches)


def apply_risk_gate(decision: str, passed: bool) -> tuple[str, bool]:
    """The only place a BUY becomes a PASS. The chair and the single-prompt arm both call it."""
    overridden = decision == "BUY" and not passed
    return ("PASS" if overridden else decision), overridden


def make_risk_officer(limits: RiskLimits = DEFAULT_LIMITS):
    def risk_officer(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        report = assess_risk(company, Decimal(str(state["position_pct"])), limits)
        return {"risk": report.model_dump()}

    return risk_officer
