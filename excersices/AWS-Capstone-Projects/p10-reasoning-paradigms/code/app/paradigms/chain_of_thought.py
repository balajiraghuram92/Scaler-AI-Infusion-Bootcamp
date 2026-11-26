"""Paradigm 2: chain of thought. One call. The model reasons in prose, then writes FINAL: and one JSON object."""

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.parsing import parse_answer
from app.core.prompts import render_task
from app.core.schemas import Result, Task

NAME = "chain_of_thought"
INSTRUCTION = (
    "Think step by step. For each company, compute the surprise % from the numbers, "
    "apply the call rules in order, then order the companies. "
    "End with a line that starts with FINAL: and holds one JSON object shaped like "
    '{"ranking": [...], "calls": {...}}.'
)


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    reply = meter.ask(f"{render_task(task)}\n\n{INSTRUCTION}")
    # Only the text after the last FINAL: is the answer. Earlier braces are working notes.
    tail = reply.rsplit("FINAL:", 1)[-1] if "FINAL:" in reply else reply
    answer = parse_answer(tail)
    steps = ["one call: reasoning, then FINAL: JSON"]
    if answer is None:
        steps.append("error: no valid FINAL: answer")
    return meter.finish(answer, steps)
