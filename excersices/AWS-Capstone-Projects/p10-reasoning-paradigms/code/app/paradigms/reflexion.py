"""Paradigm 5: reflexion. Attempt, check, write a short lesson, retry with the lessons in the prompt."""

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.parsing import parse_answer
from app.core.prompts import ANSWER_FORMAT, render_task
from app.core.schemas import DeskAnswer, Result, Task
from app.tools.desk_tools import surprise_decimal

NAME = "reflexion"
MAX_ATTEMPTS = 3
MEMORY_SIZE = 2


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    steps: list[str] = []
    memory: list[str] = []
    answer: DeskAnswer | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        reply = meter.ask(_actor_prompt(task, memory))
        answer = parse_answer(reply)
        if answer is None:
            problem = "reply was not a valid answer"
        else:
            problem = check_answer(answer, task)
        if problem is None:
            steps.append(f"attempt {attempt}: pass")
            break
        steps.append(f"attempt {attempt}: fail: {problem}")
        if attempt == MAX_ATTEMPTS:
            break
        lesson = meter.ask(_reflect_prompt(task, reply, problem)).strip()
        memory = (memory + [lesson])[-MEMORY_SIZE:]
        steps.append(f"reflection {attempt}: {lesson[:80]}")
    return meter.finish(answer, steps)


def check_answer(answer: DeskAnswer, task: Task) -> str | None:
    """Deterministic check on shape and arithmetic. It counts call keys, never judges a call word, and never reads the key."""
    ids = [company.company_id for company in task.companies]
    if sorted(answer.ranking) != sorted(ids):
        return "ranking must list every company_id exactly once"
    if sorted(answer.calls) != sorted(ids):
        return "calls must have exactly one entry per company_id"
    surprise = {company.company_id: surprise_decimal(company) for company in task.companies}
    for higher, lower in zip(answer.ranking, answer.ranking[1:]):
        if surprise[higher] < surprise[lower]:
            return f"{higher} is ranked above {lower} but has a lower surprise %"
    return None


def _actor_prompt(task: Task, memory: list[str]) -> str:
    lessons = "\n".join(f"- {lesson}" for lesson in memory) or "- none yet"
    return (
        f"{render_task(task)}\n\nLessons from earlier failed attempts:\n{lessons}\n\n"
        f"{ANSWER_FORMAT}"
    )


def _reflect_prompt(task: Task, reply: str, problem: str) -> str:
    return (
        f"{render_task(task)}\n\nYour last attempt:\n{reply}\n\n"
        f"It failed this check: {problem}.\n"
        "Write one lesson for the next attempt in at most 25 words. Plain text, no JSON."
    )
