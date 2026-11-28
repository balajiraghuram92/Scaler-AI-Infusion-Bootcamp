"""429 detection without assuming the SDK's status_code attribute, and the run deadline inside ask()."""

import pytest

from app.core.deadline import RunDeadline, RunDeadlineExceeded
from app.graph.prompts import ask, is_rate_limit
from tests.test_ask import RateLimited, ScriptedLLM


class FakeClock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class Response:
    def __init__(self, status_code) -> None:
        self.status_code = status_code


class HttpxStyleError(Exception):
    """Like httpx.HTTPStatusError: no status_code of its own, the response carries it."""

    def __init__(self, status_code) -> None:
        super().__init__("provider said no")
        self.response = Response(status_code)


class RateLimitError(Exception):
    """A client that says nothing about status codes: only the class name marks the 429."""


class TooManyRequests(Exception):
    pass


class ServerError(Exception):
    status_code = 503


@pytest.mark.parametrize(
    "exc",
    [RateLimited("a"), HttpxStyleError(429), RateLimitError("x"), TooManyRequests("x")],
)
def test_each_way_of_saying_429_is_recognised(exc):
    assert is_rate_limit(exc)


@pytest.mark.parametrize(
    "exc",
    [ServerError("down"), HttpxStyleError(503), ConnectionError("reset"), ValueError("bad")],
)
def test_other_failures_are_not_rate_limits(exc):
    assert not is_rate_limit(exc)


def test_an_httpx_style_429_is_retried_and_the_second_try_wins():
    llm = ScriptedLLM([HttpxStyleError(429), "ok"])
    waits: list[float] = []

    assert ask(llm, "router", "rules", "payload", sleep=waits.append) == "ok"
    assert waits == [2.0]


def test_a_class_name_429_with_no_attributes_is_retried():
    llm = ScriptedLLM([RateLimitError("slow"), "ok"])

    assert ask(llm, "router", "rules", "payload", sleep=lambda _s: None) == "ok"
    assert llm.calls == 2


def test_a_deadline_that_has_already_passed_stops_the_call_before_it_is_made():
    clock = FakeClock(now=10.0)
    deadline = RunDeadline(5.0, clock)
    clock.now = 20.0  # the budget ended while earlier nodes ran
    llm = ScriptedLLM(["never reached"])

    with pytest.raises(RunDeadlineExceeded):
        ask(llm, "router", "rules", "payload", sleep=lambda _s: None, deadline=deadline)
    assert llm.calls == 0


def test_a_429_whose_retry_pause_outlasts_the_deadline_is_not_slept_through():
    clock = FakeClock()
    deadline = RunDeadline(1.0, clock)  # the first retry would pause 2 s, more than the 1 s left
    llm = ScriptedLLM([RateLimited("slow"), "never reached"])
    waits: list[float] = []

    with pytest.raises(RunDeadlineExceeded) as info:
        ask(llm, "router", "rules", "payload", sleep=waits.append, deadline=deadline)
    assert waits == [] and llm.calls == 1
    assert isinstance(info.value.__cause__, RateLimited)


def test_a_generous_deadline_changes_nothing():
    deadline = RunDeadline(100.0, FakeClock())
    llm = ScriptedLLM([RateLimited("slow"), "ok"])

    assert ask(llm, "router", "rules", "payload", sleep=lambda _s: None, deadline=deadline) == "ok"


def test_the_deadline_rejects_a_zero_budget():
    with pytest.raises(ValueError, match="RUN_DEADLINE_S"):
        RunDeadline(0, FakeClock())
