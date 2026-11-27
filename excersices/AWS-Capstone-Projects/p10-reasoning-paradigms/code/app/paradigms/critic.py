"""Paradigm: CRITIC. Draft with claimed surprise %, check every claim against the Python source, correct only what failed."""

import json
from decimal import Decimal, InvalidOperation

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.numbers_check import verify_numbers
from app.core.parsing import find_json_object, parse_answer
from app.core.prompts import ANSWER_FORMAT, render_task
from app.core.schemas import Result, Task
from app.tools.desk_tools import surprise_decimal

NAME = "critic"
MAX_CORRECTIONS = 2
CLAIM_FORMAT = (
    ' The object also needs "surprise_pct": {"company_id": "surprise % as text, two decimals", ...}.'
)


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    steps: list[str] = []
    sources = {company.company_id: surprise_decimal(company) for company in task.companies}
    reply = meter.ask(f"{render_task(task)}\n\n{ANSWER_FORMAT}{CLAIM_FORMAT}")
    steps.append("draft")
    corrections = 0
    while True:
        issues = _issues(reply, task, sources)
        steps.append(f"check {corrections}: {'clean' if not issues else f'{len(issues)} issue(s)'}")
        if not issues:
            break
        if corrections == MAX_CORRECTIONS:
            steps.append(f"gave up after {MAX_CORRECTIONS} corrections; returning the last draft")
            break
        corrections += 1
        reply = meter.ask(_correct_prompt(task, reply, issues))
        steps.append(f"correct {corrections}")
    answer = parse_answer(reply)
    if answer is None:
        steps.append("error: final draft was not a valid answer")
    return meter.finish(answer, steps)


def _issues(reply: str, task: Task, sources: dict[str, Decimal]) -> list[str]:
    issues = verify_numbers(_claims(reply), sources)
    answer = parse_answer(reply)
    if answer is not None:  # the order is a claim too: it must follow the source surprise %
        order = [cid for cid in answer.ranking if cid in sources]
        if [sources[cid] for cid in order] != sorted((sources[cid] for cid in order), reverse=True):
            issues.append("ranking is not sorted by surprise % (highest first)")
    return issues


def _claims(reply: str) -> dict[str, Decimal | None]:
    obj = find_json_object(reply, ("ranking", "calls"))
    raw = obj.get("surprise_pct", {}) if obj is not None else {}
    if not isinstance(raw, dict):
        return {}
    claims: dict[str, Decimal | None] = {}
    for cid, value in raw.items():
        try:
            claims[str(cid)] = Decimal(str(value))
        except (InvalidOperation, ValueError):  # a claim that is not a number is a missing claim
            claims[str(cid)] = None
    return claims


def _correct_prompt(task: Task, draft: str, issues: list[str]) -> str:
    return (
        f"{render_task(task)}\n\nPrevious draft:\n{draft}\n\n"
        f"A checker against the source data found these problems:\n{json.dumps(issues)}\n\n"
        f"Fix only these problems and keep everything else. {ANSWER_FORMAT}{CLAIM_FORMAT}"
    )
