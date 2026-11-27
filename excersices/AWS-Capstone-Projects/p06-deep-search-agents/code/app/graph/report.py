"""Report node: builds the RunResult from run data. Status, verdicts, conflicts, security notes, sources and budget lines are
written by code. Only the narrative section comes from the model, and it is labelled as such (graph/render.py)."""
from typing import TYPE_CHECKING

from app.budget import STOP_WALL_CLOCK
from app.graph.render import render_report
from app.graph.state import DiligenceState
from app.results import RunResult, SourceRecord

if TYPE_CHECKING:
    from app.graph.deps import Deps


def _status(state: DiligenceState) -> str:
    if state.get("plan_error"):
        return "stopped_early" if STOP_WALL_CLOCK in state.get("stop_reasons", []) else "failed"
    return "stopped_early" if state.get("stop_reasons") else "complete"


def make_report_node(deps: "Deps"):
    def report(state: DiligenceState) -> dict:
        sources: list[SourceRecord] = state.get("sources", [])
        tokens = sum(state.get("tokens", []))
        errors = sorted(set(state.get("errors", [])))
        result = RunResult(
            status=_status(state),
            report_md="",
            verdicts=state.get("verdicts", []),
            claims=state.get("resolved", []),
            sources=sources,
            stop_reasons=sorted(set(state.get("stop_reasons", []))),
            budget_notes=sorted(set(state.get("budget_notes", []))) + [f"error: {e}" for e in errors],
            searches=len(state.get("searched", [])),
            pages=len(sources),
            injected_lines=sum(s.stripped for s in sources),
            dropped_claims=len(state.get("drops", [])),
            tokens=tokens,
            usd=round(tokens * deps.usd_per_mtok / 1_000_000, 6),
            trace=state.get("trace", []),
        )
        markdown = render_report(
            result,
            brief=state["brief"],
            narrative=state.get("narrative"),
            plan_error=state.get("plan_error"),
            as_of=deps.as_of,
            priced=deps.usd_per_mtok > 0,
            rounds=state.get("round", 1),
        )
        return {"result": result.model_copy(update={"report_md": markdown})}

    return report
