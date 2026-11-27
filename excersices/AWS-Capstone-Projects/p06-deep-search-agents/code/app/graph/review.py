"""Plan reviewer (course Module 3, prompt chaining: Plan Creator -> Plan Reviewer). After the planner, the small model reads the
brief and the checks, and accepts the plan or asks for one more planner attempt with its reason. At most MAX_PLAN_ATTEMPTS
planner calls in all. The reviewer sees the brief and the checks, never page text. A reviewer failure never fails a run: the
structural rules in plan.py still apply and the report says the review was skipped (ADR-013)."""
import re
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.graph.plan import make_fanout
from app.graph.repair import ask_structured
from app.graph.state import DiligenceState
from app.prompts import build_review_prompt

if TYPE_CHECKING:
    from app.graph.deps import Deps

MAX_PLAN_ATTEMPTS = 3
FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")


class ReviewError(ValueError):
    """The reviewer reply is not JSON that matches ReviewReply."""


class ReviewReply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accept: bool
    reason: str = Field(default="", max_length=300)


def parse_review(raw: str) -> ReviewReply:
    text = FENCE_RE.sub("", raw).strip()
    try:
        return ReviewReply.model_validate_json(text)
    except ValidationError as exc:
        raise ReviewError(f"review reply is not valid ({exc.error_count()} error(s))") from exc


def make_review_node(deps: "Deps"):
    async def review(state: DiligenceState) -> dict:
        if state.get("plan_error"):
            return {}
        done = state.get("plan_attempts", 0) + 1
        prompt = build_review_prompt(state["brief"], state["checks"])
        try:
            reply, tokens, _ = await ask_structured(deps.extraction_model(), prompt, parse_review)
        except Exception as exc:  # fail open: the plan rules still hold, the report says so
            return {
                "plan_accepted": True,
                "plan_attempts": done,
                "budget_notes": [f"plan review skipped: call failed ({type(exc).__name__})"],
            }
        base = {"plan_attempts": done, "tokens": tokens, "trace": [{"step": "review", "attempt": done}]}
        if reply is None:
            return {**base, "plan_accepted": True, "budget_notes": ["plan review reply invalid; the plan is used as it is"]}
        if reply.accept:
            return {**base, "plan_accepted": True}
        if done >= MAX_PLAN_ATTEMPTS:
            note = f"plan reviewer still objected after {done} attempts; the last plan is used"
            return {**base, "plan_accepted": True, "budget_notes": [note]}
        return {**base, "plan_accepted": False, "review_notes": reply.reason}

    return review


def make_review_router(deps: "Deps"):
    fan_out = make_fanout(deps)

    def route(state: DiligenceState):
        if state.get("plan_error"):
            return "report"
        if not state.get("plan_accepted", True):
            return "plan"
        return fan_out(state)

    return route
