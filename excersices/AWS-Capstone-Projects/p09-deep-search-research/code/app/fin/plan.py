"""Finance planner: one model call returns a dependency graph of tasks as JSON. Code validates it and resets every status."""
import re

from langchain_core.language_models import BaseChatModel
from pydantic import ValidationError

from app.fin.models import MAX_TASKS, FinancePlan, PlanReply, TaskStatus

FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")

PLANNER_RULES = (
    "You are a financial research planner. Split the question into tasks that tools can run.\n"
    "Rules:\n"
    "1. Each task has a measurable outcome, for example 'Fetch AMD revenue, growth, margins and P/E'.\n"
    "2. Name the data_sources each task uses: financial_api (metrics), sec_filing (risk factors), web_search (news).\n"
    "   For a task about one company, set its ticker to the exchange symbol (for example AMD); otherwise ticker is null.\n"
    "3. Mark dependencies by task id. A task waits only for the tasks it lists.\n"
    "4. Tasks with no dependencies run in parallel.\n"
    f"5. Use at most {MAX_TASKS} tasks.\n"
    "6. For a multi-company comparison, one metrics task per company.\n"
    "7. End with one synthesis task that depends on the data tasks, with an empty data_sources list.\n"
    'Reply with JSON only: {"sub_tasks": [{"id": 1, "description": "...", "data_sources": [...], '
    '"dependencies": [...], "ticker": null}]}'
)


class PlanError(ValueError):
    """The planner reply is empty, or it is not JSON that matches the plan rules. The text holds no model output."""


def reply_text(message) -> str:
    """The text of a chat reply. Some providers return a list of content blocks; keep only the text blocks."""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(block.get("text", "") for block in content if isinstance(block, dict))


def build_finance_plan_prompt(question: str, problems: list[str]) -> str:
    fix = ""
    if problems:
        fix = "\nAn earlier plan had these problems. Fix them in the new plan:\n" + "\n".join(f"- {p}" for p in problems)
    return f"{PLANNER_RULES}\n\nQuestion: {question}{fix}"


def parse_finance_plan(raw: str, question: str) -> FinancePlan:
    text = FENCE_RE.sub("", raw or "").strip()
    if not text:
        raise PlanError("planner reply is empty")
    try:
        reply = PlanReply.model_validate_json(text)
    except ValidationError as exc:
        raise PlanError(f"planner reply is not a valid plan ({exc.error_count()} error(s))") from exc
    tasks = [task.model_copy(update={"status": TaskStatus.PENDING}) for task in reply.sub_tasks]
    return FinancePlan(question=question, sub_tasks=tasks)


def plan_finance(llm: BaseChatModel, question: str, problems: list[str] | None = None) -> FinancePlan:
    reply = llm.invoke(build_finance_plan_prompt(question, problems or []))
    return parse_finance_plan(reply_text(reply), question)
