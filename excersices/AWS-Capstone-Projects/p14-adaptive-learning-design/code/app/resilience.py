"""Retry policy and circuit breaker for LLM providers. Pure Python, no network.

Transient errors (timeouts, connection drops, HTTP 429 and 5xx) are retried with exponential backoff.
A breaker opens when the failure rate over a rolling window reaches `failure_rate` (the site's rule: 20% within
60 seconds), once the window holds at least `min_calls` calls. It then rejects calls for `cooldown_seconds`, and
lets one probe through (half-open). See docs/adr/ADR-005.
"""

import asyncio
import threading
import time
from collections import deque
from collections.abc import Callable

TRANSIENT_STATUS = frozenset({429, 500, 502, 503, 504})


def is_transient(exc: BaseException) -> bool:
    # asyncio.TimeoutError is listed separately: before Python 3.11 it is not the builtin TimeoutError.
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, ConnectionError)):
        return True
    return getattr(exc, "status_code", None) in TRANSIENT_STATUS


def backoff_delays(attempts: int, base_seconds: float) -> list[float]:
    """Delays between attempts: base, 2*base, 4*base ... (one fewer delay than attempts)."""
    if attempts < 1 or base_seconds < 0:
        raise ValueError("attempts must be at least 1 and base_seconds must not be negative")
    return [base_seconds * 2**i for i in range(attempts - 1)]


class CircuitBreaker:
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

    def __init__(
        self,
        failure_rate: float = 0.20,
        window_seconds: float = 60.0,
        min_calls: int = 5,
        cooldown_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not 0 < failure_rate <= 1 or window_seconds <= 0 or min_calls < 1 or cooldown_seconds <= 0:
            raise ValueError(
                "failure_rate must be in (0, 1]; window_seconds, min_calls and cooldown_seconds must be positive"
            )
        self._rate = failure_rate
        self._window = window_seconds
        self._min_calls = min_calls
        self._cooldown = cooldown_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._state = self.CLOSED
        self._events: deque[tuple[float, bool]] = deque()  # (time, failed) for calls inside the window
        self._opened_at = 0.0
        self._probe_out = False

    def _advance(self) -> None:
        """Move open -> half_open once the cooldown has passed. Call with the lock held."""
        if self._state == self.OPEN and self._clock() - self._opened_at >= self._cooldown:
            self._state = self.HALF_OPEN
            self._probe_out = False

    @property
    def state(self) -> str:
        with self._lock:
            self._advance()
            return self._state

    def allow(self) -> bool:
        """True if a call may go out now. In half-open state only one probe is allowed at a time."""
        with self._lock:
            self._advance()
            if self._state == self.CLOSED:
                return True
            if self._state == self.HALF_OPEN and not self._probe_out:
                self._probe_out = True
                return True
            return False

    def record_success(self) -> None:
        with self._lock:
            if self._state == self.HALF_OPEN:
                self._state = self.CLOSED
                self._events.clear()  # a recovered provider starts with a clean window
            else:
                self._record(failed=False)
            self._probe_out = False

    def record_failure(self) -> None:
        with self._lock:
            self._probe_out = False
            if self._state == self.HALF_OPEN:
                self._open()
                return
            self._record(failed=True)
            if self._state == self.CLOSED and self._tripped():
                self._open()

    def release_probe(self) -> None:
        """A probe was cancelled before it gave a verdict: free the slot so the next caller may probe."""
        with self._lock:
            self._probe_out = False

    def _record(self, failed: bool) -> None:
        cutoff = self._clock() - self._window
        while self._events and self._events[0][0] < cutoff:  # drop calls older than the window
            self._events.popleft()
        self._events.append((self._clock(), failed))

    def _tripped(self) -> bool:
        total = len(self._events)
        if total < self._min_calls:
            return False  # too few calls to judge a rate
        failures = sum(1 for _, failed in self._events if failed)
        return failures / total >= self._rate

    def _open(self) -> None:
        self._state = self.OPEN
        self._opened_at = self._clock()
        self._events.clear()
