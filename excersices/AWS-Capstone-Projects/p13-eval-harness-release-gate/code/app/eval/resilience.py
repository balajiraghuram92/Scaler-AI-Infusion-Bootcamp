"""Retries with exponential backoff, in plain Python. Only transient errors are retried."""
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay_s: float = 0.5
    max_delay_s: float = 4.0
    retry_on: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError)

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")

    def delays(self) -> list[float]:
        """Sleep before each retry: base, 2x base, 4x base, ... capped at max_delay_s."""
        return [min(self.max_delay_s, self.base_delay_s * 2**n) for n in range(self.max_attempts - 1)]


def call_with_retries(
    fn: Callable[[], T],
    policy: RetryPolicy,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    delays = policy.delays()
    for attempt in range(policy.max_attempts):
        try:
            return fn()
        except policy.retry_on:
            if attempt == policy.max_attempts - 1:
                raise
            sleep(delays[attempt])
    raise AssertionError("unreachable: the loop always returns or raises")
