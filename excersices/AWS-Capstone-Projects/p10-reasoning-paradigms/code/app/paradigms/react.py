"""Paradigm 4: ReAct. Thought, Action, Observation in a loop. The two tools are plain Python over the fixture."""

import json
from typing import Any

from langchain_core.language_models import BaseChatModel
from pydantic import ValidationError

from app.core.meter import Meter
from app.core.parsing import find_json_object
from app.core.schemas import DeskAnswer, Result, Task
from app.tools.desk_tools import TOOLS

NAME = "react"
MAX_STEPS = 12
HEADER = (
    "Solve the task with tools. Each turn reply with one JSON object only, either "
    '{"thought": "...", "action": "<tool name>", "action_input": {"company_id": "..."}} '
    'or {"thought": "...", "final": {"ranking": [...], "calls": {...}}}. '
    "Tools: lookup_company (facts for one company), "
    "surprise_pct (surprise % for one company, computed in Python)."
)


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    steps: list[str] = []
    scratchpad: list[str] = []
    answer: DeskAnswer | None = None
    for step_no in range(1, MAX_STEPS + 1):
        reply = meter.ask(_prompt(task, scratchpad))
        obj = find_json_object(reply, ("thought",))
        if obj is None:
            scratchpad.append("Observation: reply was not a JSON object with a thought. Try again.")
            steps.append(f"{step_no}: unreadable reply")
            continue
        if "final" in obj:
            answer = _as_answer(obj["final"])
            if answer is not None:
                steps.append(f"{step_no}: final")
                break
            scratchpad.append("Observation: final was not a valid answer (ranking and calls). Try again.")
            steps.append(f"{step_no}: invalid final")
            continue
        action = str(obj.get("action", ""))
        action_input = obj.get("action_input")
        observation = _call_tool(action, action_input, task)
        scratchpad.append(
            f"Thought: {obj['thought']}\nAction: {action} {json.dumps(action_input)}\n"
            f"Observation: {observation}"
        )
        steps.append(f"{step_no}: {action}")
    if answer is None:
        steps.append("error: no valid final answer")
    return meter.finish(answer, steps)


def _prompt(task: Task, scratchpad: list[str]) -> str:
    ids = ", ".join(company.company_id for company in task.companies)
    history = "\n".join(scratchpad) if scratchpad else "(no steps yet)"
    return (
        f"{HEADER}\n\nQuestion: {task.question}\nDesk policy: {task.policy}\n"
        f"Company ids: {ids}\n\nSteps so far:\n{history}"
    )


def _as_answer(raw: Any) -> DeskAnswer | None:
    try:
        return DeskAnswer.model_validate(raw)
    except ValidationError:
        return None


def _call_tool(name: str, action_input: Any, task: Task) -> str:
    tool = TOOLS.get(name)
    if tool is None:
        return f"error: unknown tool {name!r}; use one of {sorted(TOOLS)}"
    company_id = action_input.get("company_id", "") if isinstance(action_input, dict) else ""
    try:
        return tool(str(company_id), task.companies)
    except ValueError as exc:
        return f"error: {exc}"
