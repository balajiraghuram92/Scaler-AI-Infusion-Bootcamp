"""Planner: one model call returns sub-questions as JSON, validated into ResearchPlan. Then the fan-out to workers."""
import re

from langchain_core.language_models import BaseChatModel
from langgraph.types import Send
from pydantic import ValidationError

from app.budget import expired
from app.graph.deps import Deps
from app.graph.state import ResearchState, WorkerInput
from app.schemas import ResearchPlan

FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")


class PlanError(ValueError):
    """The planner reply is not JSON that matches ResearchPlan."""


def build_planner_prompt(question: str, max_questions: int) -> str:
    return (
        f"Split the research question into at most {max_questions} sub-questions that a web search "
        "can answer separately. Reply with JSON only, in this shape: "
        '{"sub_questions": ["...", "..."]}\n\n'
        f"Question: {question}"
    )


def parse_plan(raw: str) -> ResearchPlan:
    text = FENCE_RE.sub("", raw).strip()
    try:
        return ResearchPlan.model_validate_json(text)
    except ValidationError as exc:
        raise PlanError(f"planner reply is not a valid plan ({exc.error_count()} error(s))") from exc


def plan_research(llm: BaseChatModel, question: str, max_questions: int) -> ResearchPlan:
    reply = llm.invoke(build_planner_prompt(question, max_questions))
    return parse_plan(str(reply.content))


def make_plan_node(deps: Deps):
    def plan(state: ResearchState) -> dict:
        if expired(state["started_at"], deps.clock(), deps.budget.timeout_s):
            return {"plan_error": "wall-clock limit reached before planning"}
        try:
            planned = plan_research(deps.llm, state["question"], deps.budget.max_searches)
        except PlanError as exc:
            return {"plan_error": str(exc)}
        limit = min(deps.budget.max_searches, deps.budget.max_pages)
        subs = planned.sub_questions[:limit]
        cut = len(planned.sub_questions) - len(subs)
        notes = [f"search budget: {cut} planned sub-question(s) not searched"] if cut else []
        return {"sub_questions": subs, "budget_notes": notes}

    return plan


def make_fanout(deps: Deps):
    def fan_out(state: ResearchState) -> list[Send] | str:
        if state.get("plan_error"):
            return "finalize"
        subs = state["sub_questions"]
        quota = max(1, deps.budget.max_pages // len(subs))  # per-worker page quota: total never exceeds max_pages
        return [
            Send("search_worker", WorkerInput(sub_question=sub, quota=quota, started_at=state["started_at"]))
            for sub in subs
        ]

    return fan_out
