"""Ratio registry: the 18 ratios the retriever and the statements know, plus the state helpers.

The formulas live in ratios_core.py (profitability and valuation) and ratios_liquidity.py (leverage and
liquidity). They are re-exported here, so `from bots.finance_agent.finance.ratios import roe` keeps working.
"""

from collections.abc import Callable
from decimal import Decimal

from bots.finance_agent.finance.ratios_core import (  # re-exported
    REPORT_PLACES,
    ebitda,
    enterprise_value,
    ev_ebitda,
    ev_sales,
    gross_margin,
    market_cap,
    net_profit_margin,
    operating_margin,
    p_cash_flow,
    p_free_cash_flow,
    pb,
    pe,
    roa,
    roe,
)
from bots.finance_agent.finance.ratios_liquidity import (  # re-exported
    cash_ratio,
    current_ratio,
    debt_to_equity,
    ocf_ratio,
    ocf_to_sales,
    quick_ratio,
    working_capital,
)
from bots.finance_agent.finance.schemas import Statements, YearStatement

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
