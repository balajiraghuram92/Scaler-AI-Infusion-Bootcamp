"""Ratio helpers, profitability and valuation, in plain Python with Decimal.

Every ratio is a pure function of one YearStatement. Valuation ratios use the year's share price and
share count, so no live data enters the maths. Leverage and liquidity live in ratios_liquidity.py.
"""

from decimal import ROUND_HALF_EVEN, Decimal

from bots.finance_agent.finance.schemas import YearStatement

REPORT_PLACES = Decimal("0.0001")


def safe_ratio(numerator: Decimal, denominator: Decimal, name: str) -> Decimal:
    """Divide and round to 4 places. A zero denominator raises ValueError (the ratio is undefined)."""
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
    return safe_ratio(y.net_income, y.shareholders_equity, "roe")


def roa(y: YearStatement) -> Decimal:
    """Return on assets: net income divided by total assets."""
    return safe_ratio(y.net_income, y.total_assets, "roa")


def gross_margin(y: YearStatement) -> Decimal:
    """Gross margin: (revenue minus cost of revenue) divided by revenue."""
    return safe_ratio(y.revenue - y.cost_of_revenue, y.revenue, "gross_margin")


def operating_margin(y: YearStatement) -> Decimal:
    """Operating margin: operating income divided by revenue."""
    return safe_ratio(y.operating_income, y.revenue, "operating_margin")


def net_profit_margin(y: YearStatement) -> Decimal:
    """Net profit margin: net income divided by revenue."""
    return safe_ratio(y.net_income, y.revenue, "net_profit_margin")


# Valuation (market cap based; P/E equals price divided by EPS)
def pe(y: YearStatement) -> Decimal:
    """Price to earnings: market cap divided by net income."""
    return safe_ratio(market_cap(y), y.net_income, "pe")


def pb(y: YearStatement) -> Decimal:
    """Price to book: market cap divided by shareholders' equity."""
    return safe_ratio(market_cap(y), y.shareholders_equity, "pb")


def p_cash_flow(y: YearStatement) -> Decimal:
    """Price to operating cash flow."""
    return safe_ratio(market_cap(y), y.operating_cash_flow, "p_cash_flow")


def p_free_cash_flow(y: YearStatement) -> Decimal:
    """Price to free cash flow."""
    return safe_ratio(market_cap(y), y.free_cash_flow, "p_free_cash_flow")


def ev_ebitda(y: YearStatement) -> Decimal:
    """Enterprise value divided by EBITDA."""
    return safe_ratio(enterprise_value(y), ebitda(y), "ev_ebitda")


def ev_sales(y: YearStatement) -> Decimal:
    """Enterprise value divided by revenue."""
    return safe_ratio(enterprise_value(y), y.revenue, "ev_sales")
