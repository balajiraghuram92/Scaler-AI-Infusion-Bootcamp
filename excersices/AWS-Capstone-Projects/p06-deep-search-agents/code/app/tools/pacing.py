"""Per-host politeness: a minimum gap between two requests to the same host (DESIGN section 12, item 9).
Each request reserves its start time when it is asked for, so parallel workers queue behind each other without a lock.
Every request is paced, including robots.txt and retries. A gap of 0 turns pacing off, which the offline tests use."""
import asyncio
import time
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit


class HostPacer:
    def __init__(
        self,
        gap_s: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if gap_s < 0:
            raise ValueError("the per-host gap must be zero or more seconds")
        self._gap = gap_s
        self._clock = clock
        self._sleep = sleep
        self._next_start: dict[str, float] = {}

    async def wait_turn(self, url: str) -> float:
        """Wait until this host may be asked again. Returns the seconds waited (0.0 when no wait was needed)."""
        host = (urlsplit(url).hostname or "").lower()
        now = self._clock()
        start = max(now, self._next_start.get(host, now))
        self._next_start[host] = start + self._gap
        waited = start - now
        if waited > 0:
            await self._sleep(waited)
        return waited
