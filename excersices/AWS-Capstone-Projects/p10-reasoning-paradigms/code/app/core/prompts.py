"""Prompt pieces shared by the seven paradigms. The answer format lives in one place."""

import json

from app.core.schemas import Task

ANSWER_FORMAT = (
    'Reply with one JSON object only, no other text: '
    '{"ranking": ["company_id", ...], "calls": {"company_id": "Overweight" or "Neutral" or "Underweight", ...}}. '
    "ranking lists every company_id, best surprise first. Tied companies may appear in either order. "
    "calls has one entry per company_id."
)


def render_task(task: Task) -> str:
    facts = [company.model_dump(mode="json") for company in task.companies]
    return (
        f"Question: {task.question}\n"
        f"Desk policy: {task.policy}\n"
        f"Company facts (JSON):\n{json.dumps(facts, indent=2)}"
    )
