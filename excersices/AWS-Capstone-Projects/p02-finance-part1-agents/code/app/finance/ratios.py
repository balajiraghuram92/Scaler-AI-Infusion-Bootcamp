"""Ratio maths in plain Python with Decimal. Results are rounded to 4 places for reporting.

Every ratio is a pure function of one YearStatement. Valuation ratios use the year's share price and
share count, so no live data enters the maths.
"""

from collections.abc import Callable
from decimal import ROUND_HALF_EVEN, Decimal

from app.finance.schemas import Statements, YearStatement

REPORT_PLACES = Decimal("0.0001")


def _ratio(numerator: Decimal, denominator: Decimal, name: str) -> Decimal:
    if denominator == 0:
        raise ValueError(f"{name}: denominator is zero, so the ratio is undefined")
    return (numerator / denominator).quantize(REPORT_PLACES, rounding=ROUND_HALF_EVEN)


def market_cap(y: YearStatement) -> Decimal:
    """Share price times shares outstanding (USD millions)."""
    return y.share_price * y.shares_outstanding


def enterprise_value(y: YearStatement) -> Decimal:
    """Market cap plus total debt, minus cash (USD millions)."""
    return market_cap(y) + y.total_debt - y.cash_and_equivalents


def ebitda(y: YearStatement) -> Decimal:
    """Operating income plus depreciation and amortisation."""
    return y.operating_income + y.depreciation_amortisation


# Profitability
def roe(y: YearStatement) -> Decimal:
    """Return on equity: net income divided by year-end shareholders' equity."""
    return _ratio(y.net_income, y.shareholders_equity, "roe")


def roa(y: YearStatement) -> Decimal:
    """Return on assets: net income divided by total assets."""
    return _ratio(y.net_income, y.total_assets, "roa")


def gross_margin(y: YearStatement) -> Decimal:
    """Gross margin: (revenue minus cost of revenue) divided by revenue."""
    return _ratio(y.revenue - y.cost_of_revenue, y.revenue, "gross_margin")


def operating_margin(y: YearStatement) -> Decimal:
    """Operating margin: operating income divided by revenue."""
    return _ratio(y.operating_income, y.revenue, "operating_margin")


def net_profit_margin(y: YearStatement) -> Decimal:
    """Net profit margin: net income divided by revenue."""
    return _ratio(y.net_income, y.revenue, "net_profit_margin")


# Valuation (market cap based; P/E equals price divided by EPS)
def pe(y: YearStatement) -> Decimal:
    """Price to earnings: market cap divided by net income."""
    return _ratio(market_cap(y), y.net_income, "pe")


def pb(y: YearStatement) -> Decimal:
    """Price to book: market cap divided by shareholders' equity."""
    return _ratio(market_cap(y), y.shareholders_equity, "pb")


def p_cash_flow(y: YearStatement) -> Decimal:
    """Price to operating cash flow."""
    return _ratio(market_cap(y), y.operating_cash_flow, "p_cash_flow")


def p_free_cash_flow(y: YearStatement) -> Decimal:
    """Price to free cash flow."""
    return _ratio(market_cap(y), y.free_cash_flow, "p_free_cash_flow")


def ev_ebitda(y: YearStatement) -> Decimal:
    """Enterprise value divided by EBITDA."""
    return _ratio(enterprise_value(y), ebitda(y), "ev_ebitda")


def ev_sales(y: YearStatement) -> Decimal:
    """Enterprise value divided by revenue."""
    return _ratio(enterprise_value(y), y.revenue, "ev_sales")


# Leverage and liquidity
def debt_to_equity(y: YearStatement) -> Decimal:
    """Debt to equity: total debt divided by year-end shareholders' equity."""
    return _ratio(y.total_debt, y.shareholders_equity, "debt_to_equity")


def current_ratio(y: YearStatement) -> Decimal:
    """Current ratio: current assets divided by current liabilities."""
    return _ratio(y.current_assets, y.current_liabilities, "current_ratio")


def quick_ratio(y: YearStatement) -> Decimal:
    """Quick ratio: (current assets minus inventory) divided by current liabilities."""
    return _ratio(y.current_assets - y.inventory, y.current_liabilities, "quick_ratio")


def cash_ratio(y: YearStatement) -> Decimal:
    """Cash ratio: cash and equivalents divided by current liabilities."""
    return _ratio(y.cash_and_equivalents, y.current_liabilities, "cash_ratio")


def working_capital(y: YearStatement) -> Decimal:
    """Working capital is an amount, not a ratio: current assets minus current liabilities (USD millions)."""
    return (y.current_assets - y.current_liabilities).quantize(REPORT_PLACES, rounding=ROUND_HALF_EVEN)


def ocf_ratio(y: YearStatement) -> Decimal:
    """Operating cash flow ratio: operating cash flow divided by current liabilities."""
    return _ratio(y.operating_cash_flow, y.current_liabilities, "ocf_ratio")


def ocf_to_sales(y: YearStatement) -> Decimal:
    """Operating cash flow to sales: operating cash flow divided by revenue."""
    return _ratio(y.operating_cash_flow, y.revenue, "ocf_to_sales")


RATIO_FUNCS: dict[str, Callable[[YearStatement], Decimal]] = {
    "roe": roe,
    "roa": roa,
    "gross_margin": gross_margin,
    "operating_margin": operating_margin,
    "net_profit_margin": net_profit_margin,
    "pe": pe,
    "pb": pb,
    "p_cash_flow": p_cash_flow,
    "p_free_cash_flow": p_free_cash_flow,
    "ev_ebitda": ev_ebitda,
    "ev_sales": ev_sales,
    "debt_to_equity": debt_to_equity,
    "current_ratio": current_ratio,
    "quick_ratio": quick_ratio,
    "cash_ratio": cash_ratio,
    "working_capital": working_capital,
    "ocf_ratio": ocf_ratio,
    "ocf_to_sales": ocf_to_sales,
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
