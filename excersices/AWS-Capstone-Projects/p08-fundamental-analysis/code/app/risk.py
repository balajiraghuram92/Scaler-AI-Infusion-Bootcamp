"""Stress test and risk register (site section 4.6, RiskAgent). Python only; the LLM writes words about the rows.

Stress: revenue falls 20% with the cost structure unchanged, so the lost gross profit comes out of EBIT.
Cash runway: months of total costs covered by cash. It matters only when the company burns cash.
"""

from decimal import Decimal

from app.ratios import MONEY_PLACES, RATIO_PLACES, divide, interest_cover, round_to
from app.schemas import CompanyFinancials

STRESS_REVENUE_FALL = Decimal("0.20")
MONTHS_PER_YEAR = Decimal(12)
RiskRow = tuple[str, str, str, str]  # risk, category, severity, evidence


def stress_metrics(f: CompanyFinancials) -> dict[str, Decimal]:
    now = f.latest
    gross_margin = divide(now.revenue - now.cost_of_sales, now.revenue, "revenue")
    stressed_ebit = now.operating_income - STRESS_REVENUE_FALL * now.revenue * gross_margin
    total_costs = now.revenue - now.operating_income
    monthly_costs = divide(total_costs, MONTHS_PER_YEAR, "annual costs")  # refused if costs are not positive
    runway = divide(now.cash, monthly_costs, "monthly costs")
    return {
        "stressed_operating_income": round_to(stressed_ebit, MONEY_PLACES),
        "stressed_interest_cover": round_to(interest_cover(stressed_ebit, now.interest_expense), RATIO_PLACES),
        "cash_runway_months": round_to(runway, RATIO_PLACES),
    }


def register(m: dict[str, Decimal]) -> list[RiskRow]:
    """Four fixed rows. Severity is a threshold on the metric, never a model's opinion."""
    debt_to_equity = m["debt_to_equity"]
    cover = m["stressed_interest_cover"]
    runway = m["cash_runway_months"]
    flags = m.get("risk_flag_count", Decimal(0))
    burning = m["fcf_conversion"] < 0
    runway_severity = ("HIGH" if runway < 3 else "MEDIUM" if runway < 6 else "LOW") if burning else "LOW"
    return [
        (
            "High leverage",
            "FINANCIAL",
            "HIGH" if debt_to_equity >= Decimal("1.5") else "MEDIUM" if debt_to_equity >= Decimal("1.0") else "LOW",
            f"debt/equity {debt_to_equity}",
        ),
        (
            "Interest cover after a 20% revenue fall",
            "FINANCIAL",
            "HIGH" if cover < 3 else "MEDIUM" if cover < 6 else "LOW",
            f"stressed cover {cover}x",
        ),
        (
            "Cash runway" + ("" if burning else " (not burning cash)"),
            "FINANCIAL",
            runway_severity,
            f"{runway} months of costs covered by cash",
        ),
        (
            "Material news flags",
            "REGULATORY",
            "HIGH" if flags >= 2 else "MEDIUM" if flags >= 1 else "LOW",
            f"{flags} risk headline(s)",
        ),
    ]
