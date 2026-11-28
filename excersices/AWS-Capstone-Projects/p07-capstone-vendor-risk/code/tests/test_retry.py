"""Bounded retry with backoff (S15): transient failures are retried a fixed number of times, then reported as a clear
failure. Other errors are not retried. Offline: no network, and the sleeps are recorded instead of taken.

All vendors and domains here are FICTIONAL (*.example.test).
"""

from __future__ import annotations

from datetime import date

import pytest
from anthropic import RateLimitError
from langchain_core.messages import AIMessage

from app.core.llminfo import LLM_TRANSIENT
from app.core.retry import RetryExhausted, call_with_retry
from app.graph.research import _SafeSearch
from app.graph.router import _ask, grade_check
from app.schemas import Citation, SearchHit, VendorCheck
from tests.fakes import SUPPORTED

AS_OF = date(2026, 11, 26)


class ScriptedCall:
    """Each call takes the next item: an exception is raised, anything else is returned."""

    def __init__(self, script: list) -> None:
        self._script = list(script)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        item = self._script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


class ScriptedSearch:
    """A search client whose search() follows the same script rule."""

    def __init__(self, script: list) -> None:
        self._call = ScriptedCall(script)

    @property
    def calls(self) -> int:
        return self._call.calls

    def search(self, query: str, max_results: int) -> list[SearchHit]:
        return self._call()


class ScriptedModel:
    """A chat model stub with invoke(), which is all the graders call."""

    def __init__(self, script: list) -> None:
        self._call = ScriptedCall(script)

    @property
    def calls(self) -> int:
        return self._call.calls

    def invoke(self, prompt: str) -> AIMessage:
        reply = self._call()
        return reply if isinstance(reply, AIMessage) else AIMessage(content=str(reply))


def test_a_transient_failure_then_success_returns_the_value():
    delays: list[float] = []
    fn = ScriptedCall([TimeoutError("slow"), 42])
    assert call_with_retry(fn, sleep=delays.append) == 42
    assert fn.calls == 2
    assert delays == [0.5]  # one backoff step before the second attempt


def test_gives_up_after_the_attempt_cap_and_names_the_error():
    delays: list[float] = []
    fn = ScriptedCall([TimeoutError("slow")] * 3)
    with pytest.raises(RetryExhausted) as caught:
        call_with_retry(fn, attempts=3, sleep=delays.append)
    assert str(caught.value) == "TimeoutError after 3 attempts"
    assert fn.calls == 3  # the cap is a hard stop, never an infinite loop
    assert delays == [0.5, 1.0]  # exponential: 0.5 s, then 1.0 s


def test_a_non_transient_error_is_not_retried():
    delays: list[float] = []
    fn = ScriptedCall([ValueError("bad reply")])
    with pytest.raises(ValueError):
        call_with_retry(fn, sleep=delays.append)
    assert fn.calls == 1
    assert delays == []


def test_attempts_below_one_are_refused():
    with pytest.raises(ValueError):
        call_with_retry(lambda: 1, attempts=0)


def test_search_retries_a_timeout_then_records_the_attempts():
    delays: list[float] = []
    client = ScriptedSearch([TimeoutError("slow")] * 3)
    safe = _SafeSearch(client, sleep=delays.append)
    assert safe.search("cobalt pay security report", 5) == []
    assert safe.errors == ["TimeoutError after 3 attempts"]  # a clear failure state, with no message text
    assert client.calls == 3


def test_search_recovers_when_a_retry_succeeds():
    hit = SearchHit(url="https://security-watch.example.test/x", title="FICTIONAL", published=AS_OF, text="t")
    client = ScriptedSearch([ConnectionError("reset"), [hit]])
    safe = _SafeSearch(client, sleep=lambda _s: None)
    assert safe.search("q", 5) == [hit]
    assert safe.errors == []


def test_search_does_not_retry_a_bad_reply():
    client = ScriptedSearch([ValueError("unexpected search reply type: str")])
    safe = _SafeSearch(client, sleep=lambda _s: None)
    assert safe.search("q", 5) == []
    assert safe.errors == ["ValueError"]
    assert client.calls == 1


def test_grader_retries_a_provider_timeout_then_reads_the_reply():
    delays: list[float] = []
    model = ScriptedModel([TimeoutError("slow"), SUPPORTED])
    grade = _ask(model, "prompt", sleep=delays.append)
    assert grade.supported is True
    assert model.calls == 2


def test_grader_fails_closed_after_the_attempt_cap():
    model = ScriptedModel([TimeoutError("slow")] * 3)
    grade = _ask(model, "prompt", sleep=lambda _s: None)
    assert grade.supported is False
    assert grade.reason == "grader call failed (TimeoutError after 3 attempts)"
    assert model.calls == 3


def test_grader_does_not_retry_a_non_transient_error():
    model = ScriptedModel([ValueError("boom")])
    grade = _ask(model, "prompt", sleep=lambda _s: None)
    assert grade.supported is False
    assert grade.reason == "grader call failed (ValueError)"
    assert model.calls == 1


def test_provider_rate_limits_count_as_transient():
    assert RateLimitError in LLM_TRANSIENT


def test_a_check_whose_grader_keeps_failing_stays_unknown():
    check = VendorCheck(
        check_id="security_report", question="Does the vendor publish a security report?", verdict="verified",
        citations=[Citation(source_url="https://security-watch.example.test/x", quote="publishes a report.")],
        as_of=AS_OF,
    )
    model = ScriptedModel([ValueError("boom")])
    assert grade_check(model, check).verdict == "unknown"
