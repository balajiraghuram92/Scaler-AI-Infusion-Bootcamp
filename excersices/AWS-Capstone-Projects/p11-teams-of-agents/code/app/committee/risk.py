"""Risk officer. The limits are Python comparisons, so no prompt can argue a limit away.

Decided 28 Nov (reference default; the learner may change it): the 3% single-name cap and the 60% annualised
volatility ceiling are the site's section 8.1 values. The 60% total-exposure cap is the owner's decision, not a
site number: the sum of all open positions, including the one being decided, may not exceed it.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from langchain_core.runnables import RunnableConfig

from app.committee.schemas import Company, RiskReport


@dataclass(frozen=True)
class RiskLimits:
    max_position_pct: Decimal = Decimal("3")          # single-name cap, % of NAV (site 8.1)
    max_volatility_pct: Decimal = Decimal("60")       # annualised volatility ceiling, % (site 8.1)
    max_total_exposure_pct: Decimal = Decimal("60")   # all positions together, % of NAV (decided 28 Nov)
    min_avg_daily_value_cr: Decimal = Decimal("10")


DEFAULT_LIMITS = RiskLimits()


def assess_risk(company: Company, position_pct: Decimal, limits: RiskLimits = DEFAULT_LIMITS,
                current_exposure_pct: Decimal = Decimal("0")) -> RiskReport:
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
    """The only place a BUY becomes a PASS. The chair and the single-prompt arm both call it."""
    overridden = decision == "BUY" and not passed
    return ("PASS" if overridden else decision), overridden


CONFIDENCE_FLOOR = 50  # site 8.1: a recommendation below this confidence is not acted on without a person


def apply_confidence_floor(decision: str, confidence: int, floor: int = CONFIDENCE_FLOOR) -> tuple[str, bool]:
    """Below the floor the recommendation becomes PASS and is sent to review. A floor of 0 means the gate is off."""
    needs_review = bool(floor) and confidence < floor
    return ("PASS" if needs_review else decision), needs_review


def make_risk_officer(limits: RiskLimits = DEFAULT_LIMITS):
    def risk_officer(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        # The sized position is what the risk officer checks when the sizing node ran; otherwise the request is checked.
        pct = Decimal(str(state.get("sized_pct", state["position_pct"])))
        exposure = Decimal(str(state.get("current_exposure_pct", "0")))
        report = assess_risk(company, pct, limits, exposure)
        return {"risk": report.model_dump()}

    return risk_officer
