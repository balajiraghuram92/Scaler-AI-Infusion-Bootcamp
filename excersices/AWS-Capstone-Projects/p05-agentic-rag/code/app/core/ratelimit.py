"""Client-side rate gate: at most MAX_RPM model calls per minute, shared by every agent in one run.

The gate spaces calls evenly and never drops one. Free tiers reject bursts with HTTP 429, so the gate keeps
a run under the limit before the provider has to refuse. ask() in prompts.py also retries a 429 with backoff.
"""

import time
from collections.abc import Callable


class RateGate:
    def __init__(
        self,
        max_rpm: int,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if max_rpm < 1:
            raise ValueError("MAX_RPM must be at least 1")
        self._gap = 60.0 / max_rpm  # seconds between two calls
        self._clock = clock
        self._sleep = sleep
        self._next_at = 0.0         # earliest time the next call may start

    def wait(self) -> None:
        now = self._clock()
        start = max(now, self._next_at)
        if start > now:
            self._sleep(start - now)
        self._next_at = start + self._gap
