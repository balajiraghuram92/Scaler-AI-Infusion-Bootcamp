"""The agent's calculate tool. The model names the calculation and the figures; code does the Decimal maths.
The result becomes an evidence chunk (calc:n), so the answer must cite it like any other source."""

from app.llm.outputs import AgentAction
from app.schemas import Chunk
from app.tools.finance_math import current_ratio, quick_ratio

CALC_NAMES = ("quick_ratio", "current_ratio")


def calculation_chunk(action: AgentAction, number: int) -> tuple[Chunk | None, str]:
    """Run one allowed calculation. Returns (evidence chunk, "") on success or (None, reason) on failure."""
    if action.name == "quick_ratio":
        if action.current_assets is None or action.inventories is None or action.current_liabilities is None:
            return None, "quick_ratio needs current_assets, inventories and current_liabilities"
        try:
            value = quick_ratio(action.current_assets, action.inventories, action.current_liabilities)
        except ValueError as exc:
            return None, str(exc)
        expression = f"quick ratio = ({action.current_assets} - {action.inventories}) / {action.current_liabilities}"
    elif action.name == "current_ratio":
        if action.current_assets is None or action.current_liabilities is None:
            return None, "current_ratio needs current_assets and current_liabilities"
        try:
            value = current_ratio(action.current_assets, action.current_liabilities)
        except ValueError as exc:
            return None, str(exc)
        expression = f"current ratio = {action.current_assets} / {action.current_liabilities}"
    else:
        return None, f"unknown calculation {action.name!r}; allowed: {', '.join(CALC_NAMES)}"
    chunk = Chunk(
        chunk_id=f"calc:{number}",
        doc_id="calculator",
        title="Calculator",
        domain="calc",
        text=f"{expression} = {value}",
    )
    return chunk, ""
