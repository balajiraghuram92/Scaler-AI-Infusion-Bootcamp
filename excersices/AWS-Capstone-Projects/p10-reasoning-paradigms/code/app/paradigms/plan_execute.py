"""Paradigm 7: plan and execute. One call plans a step per company, one call per step executes it, one call synthesises."""

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, ValidationError

from app.core.meter import Meter
from app.core.parsing import find_json_object, parse_answer
from app.core.prompts import ANSWER_FORMAT, render_task
from app.core.schemas import Company, Result, Task

NAME = "plan_execute"


class PlanStep(BaseModel):
    company_id: str
    goal: str = "assess the surprise and the call"


class Plan(BaseModel):
    steps: list[PlanStep]


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    steps: list[str] = []
    plan = _make_plan(meter, task, steps)
    by_id = {company.company_id: company for company in task.companies}
    notes: list[str] = []
    for step in plan:
        company = by_id[step.company_id]
        reply = meter.ask(_step_prompt(task, company, step.goal))
        notes.append(f"[{company.company_id}] {reply.strip()}")
        steps.append(f"executed {company.company_id}")
    answer = parse_answer(meter.ask(_synth_prompt(task, notes)))
    steps.append("synthesis")
    if answer is None:
        steps.append("error: synthesis was not a valid answer")
    return meter.finish(answer, steps)


def _make_plan(meter: Meter, task: Task, steps: list[str]) -> list[PlanStep]:
    reply = meter.ask(
        f"{render_task(task)}\n\nPlan one step per company. "
        'Reply with one JSON object only: {"steps": [{"company_id": "...", "goal": "..."}]}.'
    )
    proposed = _parse_plan(reply)
    if proposed is None:
        steps.append("plan unreadable; using company order")
        proposed = []
    return _clean_plan(proposed, task.companies, steps)


def _parse_plan(reply: str) -> list[PlanStep] | None:
    obj = find_json_object(reply, ("steps",))
    if obj is None:
        return None
    try:
        return Plan.model_validate(obj).steps
    except ValidationError:
        return None


def _clean_plan(proposed: list[PlanStep], companies: list[Company], steps: list[str]) -> list[PlanStep]:
    """Drop unknown and duplicate steps, then add any missing company. The plan always has one step per company."""
    known = {company.company_id for company in companies}
    kept: list[PlanStep] = []
    for step in proposed:
        if step.company_id not in known:
            steps.append(f"skipped unknown company {step.company_id!r}")
        elif any(item.company_id == step.company_id for item in kept):
            steps.append(f"skipped duplicate {step.company_id!r}")
        else:
            kept.append(step)
    for company in companies:
        if not any(item.company_id == company.company_id for item in kept):
            kept.append(PlanStep(company_id=company.company_id))
            steps.append(f"plan missed {company.company_id}; added it")
    return kept


def _step_prompt(task: Task, company: Company, goal: str) -> str:
    return (
        f"Question: {task.question}\nDesk policy: {task.policy}\n"
        f"Company facts (JSON): {company.model_dump_json()}\nStep goal: {goal}\n\n"
        'Reply with one JSON object only: {"company_id": "...", "surprise_pct": "...", '
        '"call": "Overweight" or "Neutral" or "Underweight"}.'
    )


def _synth_prompt(task: Task, notes: list[str]) -> str:
    notes_block = "\n".join(notes)
    return (
        f"{render_task(task)}\n\nExecutor notes, one per company:\n{notes_block}\n\n"
        f"Using the notes and the facts, write the final ranking and calls. {ANSWER_FORMAT}"
    )
