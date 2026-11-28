"""Bounded retry with exponential backoff for transient failures (S15).

Only the exception types in `transient` are retried. Anything else propagates on the first call, so a bad request or a
bug is never retried. The attempt count is a hard cap, so the loop cannot run forever. When the cap is reached,
RetryExhausted says how many attempts were made and which error came last. Callers turn that into a clear failure
state: a check with no evidence, or a grader that fails closed.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")
DEFAULT_ATTEMPTS = 3
DEFAULT_BASE_DELAY_S = 0.5  # waits 0.5 s, then 1.0 s: at most 1.5 s of sleep for 3 attempts
TRANSIENT_DEFAULT: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError)


class RetryExhausted(Exception):
    """Every attempt raised a transient error. The message names the last error type and the attempt count."""

    def __init__(self, attempts: int, last: BaseException) -> None:
        super().__init__(f"{type(last).__name__} after {attempts} attempts")
        self.attempts = attempts
        self.last = last


def call_with_retry(
    fn: Callable[[], T],
    *,
    attempts: int = DEFAULT_ATTEMPTS,
    base_delay_s: float = DEFAULT_BASE_DELAY_S,
    transient: tuple[type[BaseException], ...] = TRANSIENT_DEFAULT,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    if base_delay_s < 0:
        raise ValueError("base_delay_s must not be negative")
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except transient as exc:
            if attempt == attempts:
                raise RetryExhausted(attempts, exc) from exc
            sleep(base_delay_s * 2 ** (attempt - 1))
    raise AssertionError("unreachable: the loop returns or raises")
