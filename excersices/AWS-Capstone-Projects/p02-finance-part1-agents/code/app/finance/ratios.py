"""Ratio maths in plain Python with Decimal. Results are rounded to 4 places for reporting."""

from collections.abc import Callable
from decimal import ROUND_HALF_EVEN, Decimal

from app.finance.schemas import Statements, YearStatement

REPORT_PLACES = Decimal("0.0001")


def _ratio(numerator: Decimal, denominator: Decimal, name: str) -> Decimal:
    if denominator == 0:
        raise ValueError(f"{name}: denominator is zero, so the ratio is undefined")
    return (numerator / denominator).quantize(REPORT_PLACES, rounding=ROUND_HALF_EVEN)


def roe(y: YearStatement) -> Decimal:
    """Return on equity: net income divided by year-end shareholders' equity."""
    return _ratio(y.net_income, y.shareholders_equity, "roe")


def gross_margin(y: YearStatement) -> Decimal:
    """Gross margin: (revenue minus cost of revenue) divided by revenue."""
    return _ratio(y.revenue - y.cost_of_revenue, y.revenue, "gross_margin")


def debt_to_equity(y: YearStatement) -> Decimal:
    """Debt to equity: total debt divided by year-end shareholders' equity."""
    return _ratio(y.total_debt, y.shareholders_equity, "debt_to_equity")


def current_ratio(y: YearStatement) -> Decimal:
    """Current ratio: current assets divided by current liabilities."""
    return _ratio(y.current_assets, y.current_liabilities, "current_ratio")


RATIO_FUNCS: dict[str, Callable[[YearStatement], Decimal]] = {
    "roe": roe,
    "gross_margin": gross_margin,
    "debt_to_equity": debt_to_equity,
    "current_ratio": current_ratio,
}


def compute_all(statements: Statements) -> dict[str, dict[str, Decimal]]:
    """Return {year: {ratio name: Decimal}} for every year in the statements."""
    return {
        year: {name: func(stmt) for name, func in RATIO_FUNCS.items()}
        for year, stmt in statements.years.items()
    }


def to_state_form(ratios: dict[str, dict[str, Decimal]]) -> dict[str, dict[str, str]]:
    """Convert to strings so the LangGraph state stays plain, serialisable data."""
    return {year: {name: str(value) for name, value in values.items()} for year, values in ratios.items()}
