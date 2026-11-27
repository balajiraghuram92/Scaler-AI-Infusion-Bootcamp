"""Retries with exponential backoff, in plain Python. Only transient errors are retried.

A transient error is a RetryPolicy.retry_on class, or an SDK exception whose class name is in SDK_TRANSIENT_NAMES.
The Anthropic SDK raises these under ChatAnthropic. We match by name so this module imports without the SDK."""
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")

# Anthropic SDK classes worth retrying: timeouts, connection drops, HTTP 429 and HTTP 5xx.
# Auth (401/403), bad request (400) and not-found (404) are NOT here: retrying them only wastes budget.
SDK_TRANSIENT_NAMES = frozenset({"APITimeoutError", "APIConnectionError", "RateLimitError", "InternalServerError"})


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


def is_transient(exc: BaseException, policy: RetryPolicy) -> bool:
    """True for the policy's own classes, and for SDK exceptions named in SDK_TRANSIENT_NAMES (checked along the MRO)."""
    if isinstance(exc, policy.retry_on):
        return True
    return any(cls.__name__ in SDK_TRANSIENT_NAMES for cls in type(exc).__mro__)


def call_with_retries(
    fn: Callable[[], T],
    policy: RetryPolicy,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    delays = policy.delays()
    for attempt in range(policy.max_attempts):
        try:
            return fn()
        except Exception as exc:
            if not is_transient(exc, policy) or attempt == policy.max_attempts - 1:
                raise
            sleep(delays[attempt])
    raise AssertionError("unreachable: the loop always returns or raises")
