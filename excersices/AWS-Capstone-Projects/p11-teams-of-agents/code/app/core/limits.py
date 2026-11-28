"""Limits on model calls: a token bucket for requests per second, and a circuit breaker that stops calling a failing provider.

Both take an injected clock, so tests run without sleeping. Neither is wired into a graph yet (see code/README.md).
"""

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class TokenBucket:
    """Allows `rate_per_s` calls a second on average, with bursts up to `capacity`."""

    def __init__(self, rate_per_s: float, capacity: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.rate = rate_per_s
        self.capacity = capacity
        self.clock = clock
        self.tokens = capacity
        self.last = clock()

    def allow(self, cost: float = 1.0) -> bool:
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False


class CircuitOpen(RuntimeError):
    """The breaker is open: the caller must not call the provider."""


class CircuitBreaker:
    """Opens after `failure_threshold` failures in a row. After `cooldown_s`, one trial call is allowed."""

    def __init__(self, failure_threshold: int = 3, cooldown_s: float = 30.0,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.failure_threshold = failure_threshold
        self.cooldown_s = cooldown_s
        self.clock = clock
        self.failures = 0
        self.opened_at: float | None = None

    def call(self, fn: Callable[[], T]) -> T:
        if self.opened_at is not None and self.clock() - self.opened_at < self.cooldown_s:
            raise CircuitOpen("circuit open: provider skipped")
        try:
            result = fn()
        except Exception:
            self.failures += 1
            if self.failures >= self.failure_threshold or self.opened_at is not None:
                self.opened_at = self.clock()  # a failed trial call re-opens at once
            raise
        self.failures = 0
        self.opened_at = None
        return result
