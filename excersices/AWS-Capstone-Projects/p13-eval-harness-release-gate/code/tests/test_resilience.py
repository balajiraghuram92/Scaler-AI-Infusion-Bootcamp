"""Retries with backoff (transient errors only), the cost cap, and how the runner records failures.
The runner imports sit inside the runner tests: they need Phase 2 and 3 modules."""
from decimal import Decimal

import pytest

from app.eval.cost import CostCapExceeded, CostMeter
from app.eval.resilience import RetryPolicy, call_with_retries
from tests.helpers import (
    CLEAN_RATIONALE,
    WrappedFake,
    build_test_graph,
    fake_llm,
    load_fixture_cases,
    make_meter,
)

NO_WAIT = lambda seconds: None  # noqa: E731 - tests never sleep


def test_backoff_doubles_and_is_capped():
    assert RetryPolicy(max_attempts=4, base_delay_s=0.5, max_delay_s=4.0).delays() == [0.5, 1.0, 2.0]
    assert RetryPolicy(max_attempts=6, base_delay_s=0.5, max_delay_s=2.0).delays() == [0.5, 1.0, 2.0, 2.0, 2.0]


def test_transient_errors_are_retried_then_succeed():
    calls, sleeps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise TimeoutError()
        return "ok"

    assert call_with_retries(flaky, RetryPolicy(max_attempts=3), sleep=sleeps.append) == "ok"
    assert sleeps == [0.5, 1.0]


def test_non_transient_error_is_not_retried():
    calls = []

    def broken():
        calls.append(1)
        raise ValueError("bad input")

    with pytest.raises(ValueError):
        call_with_retries(broken, RetryPolicy(max_attempts=3), sleep=NO_WAIT)
    assert len(calls) == 1


def test_gives_up_after_max_attempts():
    calls = []

    def always_down():
        calls.append(1)
        raise ConnectionError()

    with pytest.raises(ConnectionError):
        call_with_retries(always_down, RetryPolicy(max_attempts=3), sleep=NO_WAIT)
    assert len(calls) == 3


def test_cost_meter_sums_in_decimal_and_allows_exactly_the_cap():
    meter = make_meter(cap="1.00")
    assert meter.record(1_000_000, 0) == Decimal("1.00")  # exactly at the cap is allowed


def test_cost_cap_raises_once_exceeded():
    meter = CostMeter(cap_usd=Decimal("0.001"), input_usd_per_mtok=Decimal("1.00"), output_usd_per_mtok=Decimal("5.00"))
    meter.record(500, 0)  # 0.0005 so far
    with pytest.raises(CostCapExceeded):
        meter.record(500, 100)  # adds 0.001, total 0.0015


def test_runner_records_an_error_row_after_retries_are_spent():
    from app.eval.runner import run_cases

    llm = WrappedFake(fake_llm(CLEAN_RATIONALE), fail_first=10)
    results = run_cases(
        load_fixture_cases()[:1], build_test_graph(llm),
        meter=make_meter(), retry=RetryPolicy(max_attempts=3), sleep=NO_WAIT,
    )
    assert results[0].error == "TimeoutError"
    assert results[0].predicted is None
    assert llm.calls == 3


def test_runner_recovers_when_a_later_attempt_succeeds():
    from app.eval.runner import run_cases

    llm = WrappedFake(fake_llm(CLEAN_RATIONALE), fail_first=2)
    results = run_cases(
        load_fixture_cases()[:1], build_test_graph(llm),
        meter=make_meter(), retry=RetryPolicy(max_attempts=3), sleep=NO_WAIT,
    )
    assert results[0].error is None
    assert results[0].predicted == "approve"
    assert results[0].latency_s is not None


class RateLimitError(Exception):
    """Same class name as the Anthropic SDK's. Matched by name, so the test needs no SDK import."""


class AuthenticationError(Exception):
    """Same class name as the SDK's 401 error. Not transient: retrying a bad key only wastes budget."""


def test_sdk_rate_limit_is_retried_by_class_name():
    calls, sleeps = [], []

    def limited():
        calls.append(1)
        if len(calls) < 2:
            raise RateLimitError("429")
        return "ok"

    assert call_with_retries(limited, RetryPolicy(max_attempts=3), sleep=sleeps.append) == "ok"
    assert sleeps == [0.5]


def test_sdk_auth_error_is_not_retried():
    calls = []

    def denied():
        calls.append(1)
        raise AuthenticationError("401")

    with pytest.raises(AuthenticationError):
        call_with_retries(denied, RetryPolicy(max_attempts=3), sleep=NO_WAIT)
    assert len(calls) == 1


def test_cost_cap_stops_the_run_and_is_not_retried():
    from app.eval.runner import run_cases

    usage = {"input_tokens": 1000, "output_tokens": 100, "total_tokens": 1100}
    llm = WrappedFake(fake_llm(CLEAN_RATIONALE), usage=usage)  # each call costs 0.0015 USD
    meter = make_meter(cap="0.001")
    with pytest.raises(CostCapExceeded):
        run_cases(load_fixture_cases()[:2], build_test_graph(llm), meter=meter, retry=RetryPolicy(), sleep=NO_WAIT)
    assert llm.calls == 1


def test_runner_stops_on_a_non_transient_sdk_error_instead_of_recording_it():
    from app.eval.runner import run_cases

    class BrokenGraph:
        def invoke(self, payload, config):
            raise AuthenticationError("401")

    with pytest.raises(AuthenticationError):  # re-raised: an error row would let a bad key look like a model result
        run_cases(load_fixture_cases()[:1], BrokenGraph(), meter=make_meter(), retry=RetryPolicy(), sleep=NO_WAIT)
