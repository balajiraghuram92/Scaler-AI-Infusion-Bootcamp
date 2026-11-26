"""Planner node: one model call turns the brief into at most MAX_CHECKS checks (JSON, validated by Pydantic).
Then the fan-out: one Send per check, so each check gets its own search worker (ADR-001)."""
import re

from langgraph.types import Send
from pydantic import ValidationError

from app.budget import MAX_CHECKS, STOP_SEARCH_CAP, STOP_WALL_CLOCK, expired, page_quota
from app.graph.deps import Deps
from app.graph.state import DiligenceState, WorkerInput
from app.prompts import build_planner_prompt
from app.schemas import CheckSpec, DiligencePlan

FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")


class PlanError(ValueError):
    """The planner reply is not JSON that matches DiligencePlan."""


def parse_plan(raw: str) -> DiligencePlan:
    text = FENCE_RE.sub("", raw).strip()
    try:
        return DiligencePlan.model_validate_json(text)
    except ValidationError as exc:
        raise PlanError(f"planner reply is not a valid plan ({exc.error_count()} error(s))") from exc


def cap_checks(checks: list[CheckSpec], limit: int) -> tuple[list[CheckSpec], list[str]]:
    """Keep the first `limit` checks. Returns the kept checks and a note when anything was cut."""
    kept = checks[:limit]
    if len(kept) == len(checks):
        return kept, []
    return kept, [f"planner proposed {len(checks)} checks; kept the first {len(kept)}"]


def make_plan_node(deps: Deps):
    async def plan(state: DiligenceState) -> dict:
        if expired(state["started_at"], deps.clock(), deps.budget.timeout_s):
            return {"plan_error": "wall-clock limit reached before planning", "stop_reasons": [STOP_WALL_CLOCK]}
        try:
            reply = await deps.llm.ainvoke(build_planner_prompt(state["brief"], deps.budget.max_searches))
        except Exception as exc:  # provider error: fail cleanly, record the type name only
            return {"plan_error": f"planner call failed ({type(exc).__name__})"}
        try:
            parsed = parse_plan(str(reply.content))
        except PlanError as exc:
            return {"plan_error": str(exc)}
        checks, notes = cap_checks(parsed.checks, min(deps.budget.max_searches, MAX_CHECKS))
        update: dict = {"checks": checks, "budget_notes": notes}
        if notes:
            update["stop_reasons"] = [STOP_SEARCH_CAP]
        return update

    return plan


def make_fanout(deps: Deps):
    def fan_out(state: DiligenceState) -> list[Send] | str:
        if state.get("plan_error"):
            return "report"
        checks = state["checks"]
        quota = page_quota(deps.budget.max_pages, len(checks))
        return [
            Send("check_worker", WorkerInput(check=check, quota=quota, started_at=state["started_at"]))
            for check in checks
        ]

    return fan_out
