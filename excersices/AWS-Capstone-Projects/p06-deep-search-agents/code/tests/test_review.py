"""Plan reviewer (ADR-013): an accepted plan is planned once; a rejected plan is planned again with the reason; the planner runs
at most three times; an invalid reviewer reply is repaired once, then the plan is used; a reviewer failure never fails a run.
Offline: QueuedModel answers the reviewer's marker from a queue and falls back to the keyed model for everything else."""
import asyncio
import dataclasses
import json

from langchain_core.messages import AIMessage

from app.run import run_research
from tests.fakes import KeyedFakeChatModel, make_deps
from tests.loaders import load_replies

REJECT = json.dumps({"accept": False, "reason": "c3 asks about the wrong company"})
ACCEPT = json.dumps({"accept": True, "reason": "the checks cover the brief"})
BAD = "not json at all"


class QueuedModel:
    """Answers a marker from its queue in order (an Exception in the queue is raised). Records every prompt it sees."""

    def __init__(self, queues: dict[str, list], fallback: KeyedFakeChatModel) -> None:
        self.queues = {marker: list(items) for marker, items in queues.items()}
        self.fallback = fallback
        self.seen: list[str] = []
        self.calls: dict[str, int] = {marker: 0 for marker in queues}

    async def ainvoke(self, prompt: str) -> AIMessage:
        self.seen.append(prompt)
        for marker, queue in self.queues.items():
            if marker in prompt and queue:
                self.calls[marker] += 1
                item = queue.pop(0)
                if isinstance(item, Exception):
                    raise item
                return AIMessage(content=item)
        return await self.fallback.ainvoke(prompt)


def _run(brief: str, queues: dict[str, list]):
    fallback = KeyedFakeChatModel(replies=load_replies())
    llm = QueuedModel(queues, fallback)
    deps = dataclasses.replace(make_deps(), llm=llm)
    result = asyncio.run(run_research(brief, deps))
    planner_prompts = [p for p in fallback.recorded if "[PLAN]" in p]
    return result, llm, planner_prompts


def test_an_accepted_plan_is_planned_once(brief):
    result, llm, planner = _run(brief, {"[PLAN_REVIEW]": [ACCEPT]})
    assert len(planner) == 1 and llm.calls["[PLAN_REVIEW]"] == 1
    assert result.status == "complete"


def test_a_rejected_plan_is_planned_again_with_the_reason(brief):
    result, llm, planner = _run(brief, {"[PLAN_REVIEW]": [REJECT, ACCEPT]})
    assert len(planner) == 2
    assert "c3 asks about the wrong company" not in planner[0]
    assert "c3 asks about the wrong company" in planner[1]
    assert result.status == "complete"


def test_the_planner_runs_at_most_three_times_then_the_last_plan_is_used(brief):
    result, llm, planner = _run(brief, {"[PLAN_REVIEW]": [REJECT, REJECT, REJECT]})
    assert len(planner) == 3 and llm.calls["[PLAN_REVIEW]"] == 3
    assert "plan reviewer still objected after 3 attempts; the last plan is used" in result.budget_notes
    assert result.status == "complete"


def test_an_invalid_review_reply_is_repaired_once_and_then_the_plan_is_used(brief):
    result, llm, planner = _run(brief, {"[PLAN_REVIEW]": [BAD, BAD]})
    assert len(planner) == 1 and llm.calls["[PLAN_REVIEW]"] == 2
    assert "plan review reply invalid; the plan is used as it is" in result.budget_notes


def test_a_reviewer_failure_does_not_fail_the_run(brief):
    result, llm, planner = _run(brief, {"[PLAN_REVIEW]": [RuntimeError("provider down")]})
    assert result.status == "complete"
    assert "plan review skipped: call failed (RuntimeError)" in result.budget_notes


def test_the_reviewer_never_sees_page_text(brief):
    _, llm, _ = _run(brief, {"[PLAN_REVIEW]": [ACCEPT]})
    reviews = [p for p in llm.seen if "[PLAN_REVIEW]" in p]
    assert reviews and all("<page-" not in p for p in reviews)
