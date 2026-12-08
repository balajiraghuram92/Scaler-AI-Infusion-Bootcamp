"""Ratio retriever: one ratio by name and fiscal year. Also exposed as a LangChain tool."""

from decimal import Decimal

from langchain_core.tools import BaseTool, tool

from bots.finance_agent.finance.guards import check_year
from bots.finance_agent.finance.ratios import RATIO_FUNCS


def lookup_ratio(ratios: dict[str, dict[str, str]], name: str, year: str) -> Decimal:
    """Return one ratio value. Raises ValueError for a malformed year and KeyError for an unknown name or year."""
    check_year(year)
    if name not in RATIO_FUNCS:
        raise KeyError(f"unknown ratio '{name}'; choose one of {sorted(RATIO_FUNCS)}")
    if year not in ratios or name not in ratios[year]:
        raise KeyError(f"no value for {name} in {year}")
    return Decimal(ratios[year][name])


def ratios_for_year(ratios: dict[str, dict[str, str]], year: str) -> dict[str, Decimal]:
    """Return every ratio for one year as Decimal values."""
    return {name: Decimal(value) for name, value in ratios[year].items()}


def latest_year(ratios: dict[str, dict[str, str]]) -> str:
    """Return the newest year label. Labels such as FY2025 sort correctly as text."""
    if not ratios:
        raise ValueError("no ratios loaded")
    return max(ratios)


def make_ratio_tool(ratios: dict[str, dict[str, str]]) -> BaseTool:
    """Build a LangChain tool bound to one company's ratios. The model picks name and year only."""

    @tool
    def get_ratio(name: str, year: str) -> str:
        """Return one ratio value. name: one of roe, roa, gross_margin, operating_margin, net_profit_margin, pe, pb, p_cash_flow, p_free_cash_flow, ev_ebitda, ev_sales, debt_to_equity, current_ratio, quick_ratio, cash_ratio, working_capital, ocf_ratio, ocf_to_sales. year: such as FY2025."""
        return str(lookup_ratio(ratios, name, year))

    return get_ratio
