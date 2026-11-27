"""Ratio lookup loop: the model asks for one ratio at a time through the retriever tool, and each result goes back to it.

The model names a ratio and a year in JSON (ADR-001). Python runs the tool, so every number comes from the
retriever, not from model memory. The loop stops on "finish" or after MAX_TOOL_STEPS model calls.
"""

from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool

from app.core.llm_calls import InvalidReply, ask_json
from app.finance.prompts import ratio_step_prompt
from app.finance.retriever import make_ratio_tool
from app.finance.schemas import ToolAction
from app.state import CallState

MAX_TOOL_STEPS = 3


def ratio_lookups(state: CallState, *, llm: Runnable) -> dict:
    tool = make_ratio_tool(state["ratios"])
    observations: list[str] = []
    for _ in range(MAX_TOOL_STEPS):
        try:
            action = ask_json(llm, ratio_step_prompt(state["ratios"], observations), ToolAction)
        except InvalidReply as exc:
            return {"lookups": observations, "warnings": [f"ratio lookups stopped: {exc}"]}
        if action.action == "finish":
            return {"lookups": observations}
        observations.append(_run_tool(tool, action))
    return {"lookups": observations, "warnings": [f"ratio lookups stopped after {MAX_TOOL_STEPS} steps"]}


def _run_tool(tool: BaseTool, action: ToolAction) -> str:
    """Run the retriever. A bad name or year becomes an observation the model can read and correct."""
    try:
        value = tool.invoke({"name": action.name, "year": action.year})
    except (KeyError, ValueError) as exc:  # KeyError: unknown name or year; ValueError: malformed year (guards.py)
        return f"error: {exc.args[0]}"
    return f"{action.name} {action.year} = {value}"
