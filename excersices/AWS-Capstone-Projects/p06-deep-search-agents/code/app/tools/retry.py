"""Retries with exponential backoff for transient errors on idempotent GET requests (DESIGN section 8, ADR-011).
Transient means a timeout, a network error, or a 429, 502, 503 or 504 answer. Anything else is raised at once."""
import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

import httpx

T = TypeVar("T")
ATTEMPTS = 3
BASE_DELAY_S = 0.5
RETRY_STATUS = frozenset({429, 502, 503, 504})


class Retryable(Exception):
    """A response that may succeed if the request is sent again."""


def is_transient(exc: BaseException) -> bool:
    return isinstance(exc, (Retryable, httpx.TimeoutException, httpx.NetworkError))


async def with_retries(
    call: Callable[[], Awaitable[T]],
    *,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    attempts: int = ATTEMPTS,
    base_delay: float = BASE_DELAY_S,
) -> T:
    """Call until it succeeds, a non-transient error is raised, or the attempts run out (then the last error is raised)."""
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    for attempt in range(1, attempts + 1):
        try:
            return await call()
        except Exception as exc:
            if attempt == attempts or not is_transient(exc):
                raise
            await sleep(base_delay * 2 ** (attempt - 1))
    raise AssertionError("unreachable: the loop returns or raises")
