"""Phase 8: retry delays, transient classification, and the circuit breaker's rolling-window rule (20% in 60 s)."""

import asyncio

import pytest

from app.resilience import CircuitBreaker, backoff_delays, is_transient


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _calls(breaker: CircuitBreaker, *outcomes: str) -> None:
    for outcome in outcomes:
        breaker.record_failure() if outcome == "F" else breaker.record_success()


def test_backoff_doubles_and_has_one_fewer_delay_than_attempts():
    assert backoff_delays(3, 0.5) == [0.5, 1.0]
    assert backoff_delays(1, 0.5) == []


def test_only_transient_errors_are_retried():
    class Limited(Exception):
        status_code = 429

    class BadRequest(Exception):
        status_code = 400

    assert is_transient(TimeoutError()) and is_transient(ConnectionError())
    assert is_transient(asyncio.TimeoutError())  # the wait_for timeout the gateway raises
    assert is_transient(Limited()) and not is_transient(BadRequest())
    assert not is_transient(ValueError("our bug"))


def test_five_failures_in_a_row_open_the_breaker():
    breaker = CircuitBreaker(clock=FakeClock())  # defaults: 20% over 60 s, at least 5 calls
    _calls(breaker, "F", "F", "F", "F")
    assert breaker.state == CircuitBreaker.CLOSED  # 4 calls: too few to judge
    _calls(breaker, "F")
    assert breaker.state == CircuitBreaker.OPEN
    assert breaker.allow() is False


def test_twenty_percent_failures_in_the_window_open_the_breaker():
    breaker = CircuitBreaker(clock=FakeClock())
    _calls(breaker, "S", "S", "S", "S", "S", "S", "S", "S", "F")  # 1 of 9: 11%
    assert breaker.state == CircuitBreaker.CLOSED
    _calls(breaker, "F")  # 2 of 10: 20%
    assert breaker.state == CircuitBreaker.OPEN


def test_ten_percent_failures_never_open_the_breaker():
    breaker = CircuitBreaker(clock=FakeClock())
    _calls(breaker, "S", "S", "S", "S", "S", "S", "S", "S", "S", "F")  # 1 of 10
    assert breaker.state == CircuitBreaker.CLOSED


def test_failures_older_than_the_window_do_not_count():
    clock = FakeClock()
    breaker = CircuitBreaker(clock=clock)
    _calls(breaker, "F", "S", "S", "S", "S", "S", "S", "S", "S", "S")  # 1 of 10 at t = 0
    clock.now = 61.0  # the failure has left the 60 s window
    _calls(breaker, "F", "F")  # 2 failures in 2 calls: too few to judge
    assert breaker.state == CircuitBreaker.CLOSED
    # Without the window, 3 failures in 12 calls (25%) would have opened it.


def test_half_open_lets_one_probe_through_then_closes_on_success():
    clock = FakeClock()
    breaker = CircuitBreaker(min_calls=1, cooldown_seconds=30, clock=clock)
    breaker.record_failure()
    clock.now = 29.9
    assert breaker.allow() is False  # still cooling down
    clock.now = 30.0
    assert breaker.state == CircuitBreaker.HALF_OPEN
    assert breaker.allow() is True  # the probe
    assert breaker.allow() is False  # a second caller waits for the probe
    breaker.record_success()
    assert breaker.state == CircuitBreaker.CLOSED


def test_failed_probe_reopens_the_breaker():
    clock = FakeClock()
    breaker = CircuitBreaker(min_calls=1, cooldown_seconds=10, clock=clock)
    breaker.record_failure()
    clock.now = 10.0
    assert breaker.allow() is True
    breaker.record_failure()
    assert breaker.state == CircuitBreaker.OPEN


@pytest.mark.parametrize(
    "rate,window,min_calls,cooldown",
    [(0.0, 60, 5, 30), (1.5, 60, 5, 30), (0.2, 0, 5, 30), (0.2, 60, 0, 30), (0.2, 60, 5, 0)],
)
def test_bad_breaker_settings_are_rejected(rate, window, min_calls, cooldown):
    with pytest.raises(ValueError):
        CircuitBreaker(failure_rate=rate, window_seconds=window, min_calls=min_calls, cooldown_seconds=cooldown)
