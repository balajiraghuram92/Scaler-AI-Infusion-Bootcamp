"""Narrate node: the model writes a short summary of the verdict lines. It sets and changes no verdict.
Skipped when the wall-clock limit is spent. Its text is labelled as model output in the report."""
from typing import TYPE_CHECKING

from app.budget import STOP_WALL_CLOCK, expired
from app.graph.state import DiligenceState
from app.prompts import build_narrative_prompt
from app.results import Verdict
from app.usage import total_tokens

if TYPE_CHECKING:
    from app.graph.deps import Deps


def verdict_line(verdict: Verdict) -> str:
    current = verdict.current_value if verdict.current_value is not None else "none"
    return (
        f"{verdict.check_id}: asserted {verdict.asserted_value!r}; verdict {verdict.verdict}; "
        f"current {current!r}; reason: {verdict.reason}"
    )


def make_narrate_node(deps: "Deps"):
    async def narrate(state: DiligenceState) -> dict:
        if expired(state["started_at"], deps.clock(), deps.budget.timeout_s):
            return {
                "narrative": None,
                "stop_reasons": [STOP_WALL_CLOCK],
                "budget_notes": ["wall-clock limit reached before the narrative; verdicts are listed without prose"],
            }
        lines = [verdict_line(verdict) for verdict in state.get("verdicts", [])]
        try:
            reply = await deps.llm.ainvoke(build_narrative_prompt(state["brief"], lines))
        except Exception as exc:  # the verdicts stand without the prose
            return {"narrative": None, "errors": [f"narrative: {type(exc).__name__}"]}
        return {"narrative": str(reply.content).strip(), "tokens": [total_tokens(reply)]}

    return narrate
