"""ask() paces each attempt at the gate, retries a 429 twice with backoff, and raises any other error."""

import pytest
from langchain_core.messages import AIMessage

from app.core.ratelimit import RateGate
from app.graph.prompts import ask


class RateLimited(Exception):
    status_code = 429


class ScriptedLLM:
    """Each item is either a reply string or an exception to raise, in order."""

    def __init__(self, steps: list) -> None:
        self.steps = list(steps)
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return AIMessage(content=step)


def _no_sleep(_seconds: float) -> None:
    return None


def test_a_429_is_retried_and_the_second_try_wins():
    llm = ScriptedLLM([RateLimited("slow down"), '{"verdict": "yes"}'])
    waits: list[float] = []

    reply = ask(llm, "router", "rules", "payload", sleep=waits.append)

    assert reply == '{"verdict": "yes"}'
    assert llm.calls == 2
    assert waits == [2.0]  # 2 s before the retry


def test_two_429s_in_a_row_then_a_third_try_still_counts():
    llm = ScriptedLLM([RateLimited("a"), RateLimited("b"), "ok"])
    waits: list[float] = []

    assert ask(llm, "router", "rules", "payload", sleep=waits.append) == "ok"
    assert waits == [2.0, 4.0]


def test_three_429s_give_up_and_raise():
    llm = ScriptedLLM([RateLimited("a"), RateLimited("b"), RateLimited("c")])

    with pytest.raises(RateLimited):
        ask(llm, "router", "rules", "payload", sleep=_no_sleep)
    assert llm.calls == 3


def test_other_errors_are_not_retried():
    llm = ScriptedLLM([ConnectionError("provider down"), "never reached"])

    with pytest.raises(ConnectionError):
        ask(llm, "router", "rules", "payload", sleep=_no_sleep)
    assert llm.calls == 1


def test_every_attempt_waits_at_the_gate_first():
    now = [0.0]
    gate_waits: list[float] = []
    gate = RateGate(max_rpm=6, clock=lambda: now[0], sleep=gate_waits.append)
    llm = ScriptedLLM([RateLimited("a"), "ok"])

    ask(llm, "router", "rules", "payload", gate=gate, sleep=_no_sleep)

    assert len(gate_waits) == 1  # the second attempt waited 10 s at the gate (60 / 6)
    assert gate_waits == [10.0]
