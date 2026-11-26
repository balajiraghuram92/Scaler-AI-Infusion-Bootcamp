"""Paradigm 3: self-refine. The same model drafts, critiques its own draft, and revises. At most 2 critique rounds."""

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.parsing import find_json_object, parse_answer
from app.core.prompts import ANSWER_FORMAT, render_task
from app.core.schemas import Result, Task

NAME = "self_refine"
MAX_ROUNDS = 2


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    steps: list[str] = []
    draft = meter.ask(f"{render_task(task)}\n\n{ANSWER_FORMAT}")
    steps.append("draft")
    for round_no in range(1, MAX_ROUNDS + 1):
        verdict, problems = _critique(meter, task, draft)
        steps.append(f"critique {round_no}: {verdict}")
        if verdict == "accept":
            break
        draft = meter.ask(_refine_prompt(task, draft, problems))
        steps.append(f"refine {round_no}")
    answer = parse_answer(draft)
    if answer is None:
        steps.append("error: final draft was not a valid answer")
    return meter.finish(answer, steps)


def _critique(meter: Meter, task: Task, draft: str) -> tuple[str, str]:
    reply = meter.ask(
        f"{render_task(task)}\n\nDraft answer:\n{draft}\n\n"
        "Check the draft: each surprise % is computed from the numbers, the ranking is sorted by "
        "surprise %, and each call follows the policy rules in order. "
        'Reply with one JSON object only: {"verdict": "accept" or "revise", "problems": "short text"}.'
    )
    obj = find_json_object(reply, ("verdict",))
    if obj is None:
        return "revise", "critic reply was not valid JSON"
    verdict = "accept" if str(obj["verdict"]).strip().lower() == "accept" else "revise"
    return verdict, str(obj.get("problems", ""))


def _refine_prompt(task: Task, draft: str, problems: str) -> str:
    return (
        f"{render_task(task)}\n\nPrevious draft:\n{draft}\n\nProblems found: {problems}\n\n"
        f"Write a corrected answer. {ANSWER_FORMAT}"
    )
