"""Retry policy and circuit breaker for LLM providers. Pure Python, no network.

Transient errors (timeouts, connection drops, HTTP 429 and 5xx) are retried with exponential backoff.
A breaker opens after `failure_threshold` transient failures in a row, rejects calls for
`cooldown_seconds`, then lets one probe through (half-open). See docs/adr/ADR-005.
"""

import threading
import time
from collections.abc import Callable

TRANSIENT_STATUS = frozenset({429, 500, 502, 503, 504})


def is_transient(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, ConnectionError)):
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
        failure_threshold: int = 5,
        cooldown_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if failure_threshold < 1 or cooldown_seconds <= 0:
            raise ValueError("failure_threshold must be >= 1 and cooldown_seconds must be positive")
        self._threshold = failure_threshold
        self._cooldown = cooldown_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._state = self.CLOSED
        self._failures = 0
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
            self._state = self.CLOSED
            self._failures = 0
            self._probe_out = False

    def record_failure(self) -> None:
        with self._lock:
            self._probe_out = False
            if self._state == self.HALF_OPEN:
                self._open()
                return
            self._failures += 1
            if self._failures >= self._threshold:
                self._open()

    def _open(self) -> None:
        self._state = self.OPEN
        self._opened_at = self._clock()
        self._failures = 0
