"""LangGraph wiring: prepare -> four analysts in parallel -> portfolio manager.

Fan-out: four edges leave prepare, so the analysts run in the same superstep.
Fan-in: four edges enter the portfolio manager, so it runs once, after all four finish.
"""

from typing import Any

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from app.analysts import ANALYSTS, analyst_node
from app.budget import RunBudget
from app.schemas import CompanyFinancials
from app.state import AnalysisState
from app.synthesis import PM_ROLE, portfolio_manager_node


async def prepare(state: AnalysisState) -> dict[str, Any]:
    """Validate the raw payload once. Bad input becomes input_error, never an exception."""
    try:
        financials = CompanyFinancials.model_validate(state.get("company") or {})
    except ValidationError as exc:
        return {
            "financials": None,
            "input_error": f"invalid company input: {exc.error_count()} field error(s)",
        }
    return {"financials": financials, "input_error": None}


def build_graph(llm: BaseChatModel, budget: RunBudget | None = None):
    """Same graph for the CLI (real LLM) and the tests (scripted fake). Only the llm argument differs.

    `budget` is the per-run USD cap (default: RunBudget() at 0.05 USD). Build one graph per run; a reused graph shares it.
    """
    budget = budget or RunBudget()
    builder = StateGraph(AnalysisState)
    builder.add_node("prepare", prepare)
    builder.add_node(PM_ROLE, portfolio_manager_node(llm, budget))
    builder.add_edge(START, "prepare")
    for spec in ANALYSTS:
        builder.add_node(spec.role, analyst_node(spec, llm, budget))
        builder.add_edge("prepare", spec.role)  # fan-out
        builder.add_edge(spec.role, PM_ROLE)  # fan-in
    builder.add_edge(PM_ROLE, END)
    return builder.compile()
