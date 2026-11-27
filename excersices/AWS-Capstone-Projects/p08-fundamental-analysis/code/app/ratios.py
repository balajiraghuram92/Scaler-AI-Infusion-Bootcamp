"""Decimal ratio maths: pure functions, no I/O, no LLM.

Helpers return unrounded Decimals. Metrics round at the output with round_to.
"""

from decimal import ROUND_HALF_EVEN, Decimal

RATIO_PLACES = Decimal("0.0001")  # 0.0001 = 0.01 percentage points
MULTIPLE_PLACES = Decimal("0.01")  # P/E of 18.18x
MONEY_PLACES = Decimal("0.01")  # USD millions, 2 dp
PERCENT_PLACES = Decimal("0.1")  # upside and premium percentages, 1 dp (added in P8)
CAP_INTEREST_COVER = Decimal("10")  # no interest expense means no burden: use the 10x cap


def round_to(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_EVEN)


def divide(numerator: Decimal, denominator: Decimal, label: str) -> Decimal:
    """numerator / denominator. Refuses a zero or negative denominator."""
    if denominator <= 0:
        raise ValueError(f"{label} must be positive for this ratio, got {denominator}")
    return numerator / denominator


def yoy_growth(previous: Decimal, current: Decimal) -> Decimal:
    """Year-on-year growth: (current - previous) / previous."""
    return divide(current - previous, previous, "previous value")


def cagr(start: Decimal, end: Decimal, years: int) -> Decimal:
    """Compound annual growth rate: (end / start) ** (1 / years) - 1.

    Undefined for a non-positive start or end, so it raises instead of inventing a number.
    """
    if years < 1:
        raise ValueError("CAGR needs at least one year between the two values")
    ratio = divide(end, start, "CAGR start value")
    if ratio <= 0:
        raise ValueError("CAGR needs a positive end value")
    return ratio ** (Decimal(1) / Decimal(years)) - 1


def interest_cover(ebit: Decimal, interest_expense: Decimal) -> Decimal:
    """EBIT / interest expense. With no interest expense, return the cap."""
    if interest_expense == 0:
        return CAP_INTEREST_COVER
    return divide(ebit, interest_expense, "interest expense")


def fcf_conversion(free_cash_flow: Decimal, net_income: Decimal) -> Decimal:
    """Free cash flow / net income: how much profit becomes cash. Undefined for a loss."""
    return divide(free_cash_flow, net_income, "net income")
