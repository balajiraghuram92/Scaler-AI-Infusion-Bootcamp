"""Planner node: one model call turns the brief into at most MAX_CHECKS checks (JSON, validated by Pydantic).
Code then drops any check whose asserted value is not in the brief, cuts to the cap, and numbers the checks by position.
Then the fan-out: one Send per check, so each check gets its own search worker (ADR-001)."""
import re
from typing import TYPE_CHECKING

from langgraph.types import Send
from pydantic import ValidationError

from app.budget import MAX_CHECKS, STOP_SEARCH_CAP, STOP_WALL_CLOCK, expired, page_quota, token_quota
from app.graph.repair import ask_structured
from app.graph.state import DiligenceState, WorkerInput
from app.prompts import build_planner_prompt
from app.schemas import CheckSpec, DiligencePlan
from app.text import normalize_value

if TYPE_CHECKING:
    from app.graph.deps import Deps

FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


class PlanError(ValueError):
    """The planner reply is not JSON that matches DiligencePlan."""


def parse_plan(raw: str) -> DiligencePlan:
    text = FENCE_RE.sub("", raw).strip()
    try:
        return DiligencePlan.model_validate_json(text)
    except ValidationError as exc:
        raise PlanError(f"planner reply is not a valid plan ({exc.error_count()} error(s))") from exc


def value_in_brief(value: str, brief: str) -> bool:
    """Whole-word match after normalisation, so 'none' does not match 'nonetheless'."""
    pattern = r"(?<!\w)" + re.escape(normalize_value(value)) + r"(?!\w)"
    return re.search(pattern, normalize_value(brief)) is not None


def ground_checks(checks: list[CheckSpec], brief: str) -> tuple[list[CheckSpec], list[str]]:
    """Drop every check whose asserted value does not appear in the brief. The model cannot invent the value under test."""
    kept: list[CheckSpec] = []
    notes: list[str] = []
    for check in checks:
        if value_in_brief(check.asserted_value, brief):
            kept.append(check)
        else:
            notes.append(f"planner check dropped: asserted value not in the brief ({check.id})")
    return kept, notes


def cap_checks(checks: list[CheckSpec], limit: int) -> tuple[list[CheckSpec], list[str]]:
    """Keep the `limit` checks with the highest priority. Ties keep the model's order. Returns a note when anything was cut."""
    ranked = sorted(checks, key=lambda c: PRIORITY_RANK[c.priority])
    kept = ranked[:limit]
    if len(kept) == len(checks):
        return kept, []
    return kept, [f"planner proposed {len(checks)} checks; kept the {len(kept)} with the highest priority"]


def renumber(checks: list[CheckSpec]) -> list[CheckSpec]:
    """Code sets the check ids by position. The model's ids are not kept (the LLM never chooses ids)."""
    return [check.model_copy(update={"id": f"c{index}"}) for index, check in enumerate(checks, start=1)]


def make_plan_node(deps: "Deps"):
    async def plan(state: DiligenceState) -> dict:
        if expired(state["started_at"], deps.clock(), deps.budget.timeout_s):
            return {
                "plan_error": "wall-clock limit reached before planning",
                "stop_reasons": [STOP_WALL_CLOCK],
                "trace": [{"step": "plan", "result": "wall-clock limit"}],
            }
        checks_cap = min(deps.budget.max_searches, MAX_CHECKS)
        try:
            parsed, tokens, error = await ask_structured(deps.llm, build_planner_prompt(state["brief"], checks_cap, state.get("review_notes", "")), parse_plan)
        except Exception as exc:  # provider error: fail cleanly, record the type name only
            return {"plan_error": f"planner call failed ({type(exc).__name__})", "round": 1}
        if parsed is None:
            return {"plan_error": error, "tokens": tokens, "round": 1}
        grounded, notes = ground_checks(parsed.checks, state["brief"])
        if not grounded:
            return {
                "plan_error": "no check's asserted value appears in the brief",
                "budget_notes": notes,
                "tokens": tokens,
                "round": 1,
            }
        checks, cut_notes = cap_checks(grounded, checks_cap)
        checks = renumber(checks)
        update: dict = {
            "checks": checks,
            "round": 1,
            "budget_notes": notes + cut_notes,
            "tokens": tokens,
            "trace": [{"step": "plan", "checks": [c.key for c in checks]}],
        }
        if cut_notes:
            update["stop_reasons"] = [STOP_SEARCH_CAP]
        return update

    return plan


def make_fanout(deps: "Deps"):
    def fan_out(state: DiligenceState) -> list[Send] | str:
        if state.get("plan_error"):
            return "report"
        checks = state["checks"]
        workers = len(checks) * deps.budget.max_rounds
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
                    round=1,
                    seen=[],
                ),
            )
            for check in checks
        ]

    return fan_out
