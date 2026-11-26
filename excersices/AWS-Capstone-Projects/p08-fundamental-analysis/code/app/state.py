"""Graph state. reports uses a list reducer so each parallel analyst can append its one report."""

import operator
from typing import Annotated, Any, TypedDict

from app.reports import AnalystReport, PortfolioView
from app.schemas import CompanyFinancials


class AnalysisState(TypedDict, total=False):
    company: dict[str, Any]  # raw payload from the caller (untrusted until validated)
    financials: CompanyFinancials | None
    input_error: str | None
    reports: Annotated[list[AnalystReport], operator.add]
    portfolio: PortfolioView
