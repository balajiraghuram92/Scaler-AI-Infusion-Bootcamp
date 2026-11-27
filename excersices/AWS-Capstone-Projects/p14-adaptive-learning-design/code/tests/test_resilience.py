"""Phase 8: retry delays, transient classification, and the circuit breaker states."""

import pytest

from app.resilience import CircuitBreaker, backoff_delays, is_transient


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_backoff_doubles_and_has_one_fewer_delay_than_attempts():
    assert backoff_delays(3, 0.5) == [0.5, 1.0]
    assert backoff_delays(1, 0.5) == []


def test_only_transient_errors_are_retried():
    class Limited(Exception):
        status_code = 429

    class BadRequest(Exception):
        status_code = 400

    assert is_transient(TimeoutError()) and is_transient(ConnectionError())
    assert is_transient(Limited()) and not is_transient(BadRequest())
    assert not is_transient(ValueError("our bug"))


def test_breaker_opens_after_threshold_failures_in_a_row():
    breaker = CircuitBreaker(failure_threshold=5, cooldown_seconds=30, clock=FakeClock())
    for _ in range(4):
        breaker.record_failure()
    assert breaker.state == CircuitBreaker.CLOSED
    breaker.record_failure()
    assert breaker.state == CircuitBreaker.OPEN
    assert breaker.allow() is False


def test_success_resets_the_failure_count():
    breaker = CircuitBreaker(failure_threshold=3, clock=FakeClock())
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_success()
    breaker.record_failure()
    assert breaker.state == CircuitBreaker.CLOSED


def test_half_open_lets_one_probe_through_then_closes_on_success():
    clock = FakeClock()
    breaker = CircuitBreaker(failure_threshold=1, cooldown_seconds=30, clock=clock)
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
    breaker = CircuitBreaker(failure_threshold=1, cooldown_seconds=10, clock=clock)
    breaker.record_failure()
    clock.now = 10.0
    assert breaker.allow() is True
    breaker.record_failure()
    assert breaker.state == CircuitBreaker.OPEN


@pytest.mark.parametrize("threshold,cooldown", [(0, 30), (5, 0)])
def test_bad_breaker_settings_are_rejected(threshold, cooldown):
    with pytest.raises(ValueError):
        CircuitBreaker(failure_threshold=threshold, cooldown_seconds=cooldown)
