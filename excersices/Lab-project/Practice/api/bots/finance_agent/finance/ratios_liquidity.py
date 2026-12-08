"""Leverage and liquidity ratios, in plain Python with Decimal (the debt and cash-flow lines of Lab 2A)."""

from decimal import ROUND_HALF_EVEN, Decimal

from bots.finance_agent.finance.ratios_core import REPORT_PLACES, safe_ratio
from bots.finance_agent.finance.schemas import YearStatement


def debt_to_equity(y: YearStatement) -> Decimal:
    """Debt to equity: total debt divided by year-end shareholders' equity."""
    return safe_ratio(y.total_debt, y.shareholders_equity, "debt_to_equity")


def current_ratio(y: YearStatement) -> Decimal:
    """Current ratio: current assets divided by current liabilities."""
    return safe_ratio(y.current_assets, y.current_liabilities, "current_ratio")


def quick_ratio(y: YearStatement) -> Decimal:
    """Quick ratio: (current assets minus inventory) divided by current liabilities."""
    return safe_ratio(y.current_assets - y.inventory, y.current_liabilities, "quick_ratio")


def cash_ratio(y: YearStatement) -> Decimal:
    """Cash ratio: cash and equivalents divided by current liabilities."""
    return safe_ratio(y.cash_and_equivalents, y.current_liabilities, "cash_ratio")


def working_capital(y: YearStatement) -> Decimal:
    """Working capital is an amount, not a ratio: current assets minus current liabilities (USD millions)."""
    return (y.current_assets - y.current_liabilities).quantize(REPORT_PLACES, rounding=ROUND_HALF_EVEN)


def ocf_ratio(y: YearStatement) -> Decimal:
    """Operating cash flow ratio: operating cash flow divided by current liabilities."""
    return safe_ratio(y.operating_cash_flow, y.current_liabilities, "ocf_ratio")


def ocf_to_sales(y: YearStatement) -> Decimal:
    """Operating cash flow to sales: operating cash flow divided by revenue."""
    return safe_ratio(y.operating_cash_flow, y.revenue, "ocf_to_sales")
