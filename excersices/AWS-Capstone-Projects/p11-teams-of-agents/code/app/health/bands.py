"""Health bands, decided by code. The same number always gets the same band, so the LLM only explains it.

Thresholds are the site's Section 7.5 values. Percent ratios (ROA, ROE, margins) are written as 26.1 for 26.1%.
"""

from decimal import Decimal

PROFIT_METRICS = ("roa", "roe", "net_margin", "gross_margin")
LIQUIDITY_METRICS = ("current_ratio", "quick_ratio", "debt_to_equity", "interest_coverage")
ALL_METRICS = PROFIT_METRICS + LIQUIDITY_METRICS
BANK_WARNING = (
    "Bank or financial firm: current ratio and debt-to-equity do not fit. "
    "Treat the liquidity scores as low-confidence."
)

# (strong above, weak below) for each percent ratio
PROFIT_LIMITS = {
    "roa": (Decimal("5"), Decimal("2")),
    "roe": (Decimal("15"), Decimal("8")),
    "net_margin": (Decimal("10"), Decimal("5")),
    "gross_margin": (Decimal("40"), Decimal("20")),
}


def profitability_band(name: str, pct: Decimal) -> str:
    strong, weak = PROFIT_LIMITS[name]
    if pct > strong:
        return "strong"
    if pct < weak:
        return "weak"
    return "moderate"


def liquidity_band(name: str, value: Decimal) -> str:
    if name == "current_ratio":
        if value < Decimal("1.0"):
            return "warning (below 1.0)"
        if value < Decimal("1.5"):
            return "moderate"
        if value <= Decimal("3.0"):
            return "healthy"
        return "healthy, but maybe idle cash (above 3.0)"
    if name == "quick_ratio":
        return "healthy" if value > Decimal("1.0") else "caution (below 1.0)"
    if name == "debt_to_equity":
        if value > Decimal("2.0"):
            return "high leverage (above 2.0)"
        if value > Decimal("1.5"):
            return "moderate"
        if value >= Decimal("0.3"):
            return "healthy"
        return "conservative (below 0.3)"
    if name == "interest_coverage":
        if value > Decimal("3.0"):
            return "healthy"
        if value >= Decimal("1.5"):
            return "moderate"
        return "distress risk (below 1.5)"
    raise ValueError(f"no liquidity rule for {name!r}")
