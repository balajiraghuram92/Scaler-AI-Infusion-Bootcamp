"""In-process job queue with two priorities (interactive before bulk) and a delay per item.

The delay is how retry back-off works: a failed job is pushed again with delay=10, 30 or 60 seconds
and pop() skips it until the clock reaches that time. The clock is injected, so tests use a fake one.
Production replaces this with Redis + RQ or Azure Service Bus (ADR-005).
"""

from collections import deque
from collections.abc import Callable

PRIORITIES = ("interactive", "bulk")
JobKey = tuple[str, str]  # (tenant_id, doc_id)


class JobQueue:
    def __init__(self, clock: Callable[[], float]) -> None:
        self._clock = clock
        self._queues: dict[str, deque[tuple[float, JobKey]]] = {p: deque() for p in PRIORITIES}

    def push(self, key: JobKey, priority: str = "interactive", delay: float = 0.0) -> None:
        if priority not in self._queues:
            raise ValueError(f"priority must be one of {PRIORITIES}")
        if delay < 0:
            raise ValueError("delay cannot be negative")
        self._queues[priority].append((self._clock() + delay, key))

    def pop(self) -> JobKey | None:
        """The first ready job, interactive queue first. Returns None when nothing is ready."""
        now = self._clock()
        for priority in PRIORITIES:
            queue = self._queues[priority]
            for index, (available_at, key) in enumerate(queue):
                if available_at <= now:
                    del queue[index]
                    return key
        return None

    def depth(self) -> int:
        return sum(len(queue) for queue in self._queues.values())
