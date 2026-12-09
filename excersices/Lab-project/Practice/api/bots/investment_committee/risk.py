"""Deterministic Decimal risk limits, BUY->PASS gate, and confidence floor."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from langchain_core.runnables import RunnableConfig

from bots.investment_committee.schemas import Company, RiskReport


@dataclass(frozen=True)
class RiskLimits:
    max_position_pct: Decimal = Decimal("3")
    max_volatility_pct: Decimal = Decimal("60")
    max_total_exposure_pct: Decimal = Decimal("60")
    min_avg_daily_value_cr: Decimal = Decimal("10")


DEFAULT_LIMITS = RiskLimits()

# PATCH-POINT SA2-c: Confidence gate threshold (0-100).
# Below this floor, even a risk-passing BUY is downgraded/flagged `needs_review=True` for HITL review.
CONFIDENCE_FLOOR = 50


def assess_risk(
    company: Company,
    position_pct: Decimal,
    limits: RiskLimits = DEFAULT_LIMITS,
    current_exposure_pct: Decimal = Decimal("0"),
) -> RiskReport:
    breaches: list[str] = []
    if position_pct > limits.max_position_pct:
        breaches.append(f"POSITION_ABOVE_{limits.max_position_pct}_PCT")
    if current_exposure_pct + position_pct > limits.max_total_exposure_pct:
        breaches.append(f"TOTAL_EXPOSURE_ABOVE_{limits.max_total_exposure_pct}_PCT")
    if company.volatility_pct > limits.max_volatility_pct:
        breaches.append(f"VOLATILITY_ABOVE_{limits.max_volatility_pct}_PCT")
    if company.avg_daily_value_cr < limits.min_avg_daily_value_cr:
        breaches.append(f"ILLIQUID_BELOW_{limits.min_avg_daily_value_cr}_CR")
    return RiskReport(passed=not breaches, breaches=breaches)


def apply_risk_gate(decision: str, passed: bool) -> tuple[str, bool]:
    overridden = decision == "BUY" and not passed
    return ("PASS" if overridden else decision), overridden


def apply_confidence_floor(
    decision: str,
    confidence: int,
    floor: int = CONFIDENCE_FLOOR,
) -> tuple[str, bool]:
    needs_review = bool(floor) and confidence < floor
    return ("PASS" if needs_review else decision), needs_review


def make_risk_officer(limits: RiskLimits = DEFAULT_LIMITS):
    def risk_officer(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        pct = Decimal(str(state.get("position_pct", "2")))
        exposure = Decimal(str(state.get("current_exposure_pct", "0")))
        report = assess_risk(company, pct, limits, exposure)
        return {
            "risk": report.model_dump(),
            "audit": [{"node": "risk_officer", "status": "done", "passed": report.passed}],
        }

    return risk_officer
