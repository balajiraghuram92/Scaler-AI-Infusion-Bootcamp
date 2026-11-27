"""Paradigm: self-consistency. Five independent samples of the same prompt, then a majority vote on the ranking and on each call (ADR-005)."""

import json

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.parsing import parse_answer
from app.core.prompts import ANSWER_FORMAT, render_task
from app.core.schemas import DeskAnswer, Result, Task
from app.core.voting import majority

NAME = "self_consistency"
N_PATHS = 5
REASON = (
    "Work through each company's surprise % and call in a few sentences, one company at a time. "
    "Then end with the JSON object."
)


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    steps: list[str] = []
    prompt = f"{render_task(task)}\n\n{REASON}\n\n{ANSWER_FORMAT}"
    answers: list[DeskAnswer] = []
    for path in range(1, N_PATHS + 1):  # the same prompt, sampled N times; the model's temperature makes them differ
        answer = parse_answer(meter.ask(prompt))
        steps.append(f"path {path}: {'unreadable' if answer is None else 'valid'}")
        if answer is not None:
            answers.append(answer)
    if not answers:
        steps.append("error: no path gave a valid answer")
        return meter.finish(None, steps)
    ranking_vote = majority([json.dumps(answer.ranking) for answer in answers])
    steps.append(f"vote ranking: {ranking_vote.counts}")
    if ranking_vote.needs_human_review:
        steps.append(f"review: ranking split {ranking_vote.counts}")
    calls: dict[str, str] = {}
    for company in task.companies:
        labels = [answer.calls[company.company_id] for answer in answers if company.company_id in answer.calls]
        if not labels:
            steps.append(f"error: no path called {company.company_id}")
            return meter.finish(None, steps)
        call_vote = majority(labels)
        calls[company.company_id] = call_vote.winner
        steps.append(f"vote {company.company_id}: {call_vote.counts}")
        if call_vote.needs_human_review:
            steps.append(f"review: {company.company_id} split {call_vote.counts}")
    answer = DeskAnswer(ranking=json.loads(ranking_vote.winner), calls=calls)
    return meter.finish(answer, steps)
