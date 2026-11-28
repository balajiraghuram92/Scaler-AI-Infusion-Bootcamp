"""Plan evaluator and round router. After each merge, the evaluator decides whether to stop or to open a second round for
checks whose verdict is still unknown. It stops when the round limit, the search cap, the token cap or the clock says so.
The router turns the decision into Send payloads (ADR-001). Rules are plain Python, not a model call."""
from typing import TYPE_CHECKING

from langgraph.types import Send

from app.budget import STOP_SEARCH_CAP, STOP_TOKEN_CAP, STOP_WALL_CLOCK, expired, page_quota, token_quota
from app.graph.state import DiligenceState, WorkerInput

if TYPE_CHECKING:
    from app.graph.deps import Deps


def make_evaluate_node(deps: "Deps"):
    def evaluate(state: DiligenceState) -> dict:
        round_no = state.get("round", 1)
        unknown = [v.check_id for v in state.get("verdicts", []) if v.verdict == "unknown"]
        notes: list[str] = []
        stops: list[str] = []
        reopen = unknown if round_no < deps.budget.max_rounds else []
        if reopen and len(state.get("searched", [])) + len(reopen) > deps.budget.max_searches:
            notes.append(f"search cap: round {round_no + 1} not run for unknown checks")
            stops.append(STOP_SEARCH_CAP)
            reopen = []
        if reopen and sum(state.get("tokens", [])) >= deps.budget.max_tokens:
            notes.append("token cap: round not run")
            stops.append(STOP_TOKEN_CAP)
            reopen = []
        if reopen and expired(state["started_at"], deps.clock(), deps.budget.timeout_s):
            notes.append("wall-clock limit: round not run")
            stops.append(STOP_WALL_CLOCK)
            reopen = []
        update: dict = {
            "open_checks": reopen,
            "trace": [{"step": "evaluate", "round": round_no, "reopen": reopen}],
        }
        if reopen:
            update["round"] = round_no + 1
        if notes:
            update["budget_notes"] = notes
        if stops:
            update["stop_reasons"] = stops
        return update

    return evaluate


def make_round_router(deps: "Deps"):
    def route(state: DiligenceState) -> list[Send] | str:
        if not state.get("open_checks"):
            return "narrate"
        round_no = state["round"]
        wanted = set(state["open_checks"])
        seen: dict[str, list[str]] = {}
        for page in state.get("pages", []):
            seen.setdefault(page.check_id, []).append(page.url)
        workers = len(state["checks"]) * deps.budget.max_rounds
        quota = page_quota(deps.budget.max_pages, workers)
        tokens_each = token_quota(deps.budget.max_tokens, workers)
        return [
            Send(
                "check_worker",
                WorkerInput(
                    check=check,
                    quota=quota,
                    token_quota=tokens_each,
                    started_at=state["started_at"],
                    round=round_no,
                    seen=seen.get(check.id, []),
                ),
            )
            for check in state["checks"]
            if check.id in wanted
        ]

    return route
