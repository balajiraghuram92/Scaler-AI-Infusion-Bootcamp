"""Paradigm 1: direct answer. One call, no reasoning written out."""

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.parsing import parse_answer
from app.core.prompts import ANSWER_FORMAT, render_task
from app.core.schemas import Result, Task

NAME = "direct"


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    reply = meter.ask(f"{render_task(task)}\n\n{ANSWER_FORMAT}")
    answer = parse_answer(reply)
    steps = ["asked once for the answer"]
    if answer is None:
        steps.append("error: reply was not a valid answer")
    return meter.finish(answer, steps)
