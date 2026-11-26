"""Ratio retriever: one ratio by name and fiscal year. Also exposed as a LangChain tool."""

from decimal import Decimal

from langchain_core.tools import BaseTool, tool

from app.finance.ratios import RATIO_FUNCS


def lookup_ratio(ratios: dict[str, dict[str, str]], name: str, year: str) -> Decimal:
    """Return one ratio value. Raises KeyError for an unknown name or year."""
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
        """Return one ratio value. name: roe, gross_margin, debt_to_equity or current_ratio. year: such as FY2025."""
        return str(lookup_ratio(ratios, name, year))

    return get_ratio
