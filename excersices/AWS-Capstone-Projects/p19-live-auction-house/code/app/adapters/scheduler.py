"""Scheduler port. InMemoryScheduler runs due jobs when run_due(now) is called (tests and local dev).

A failed close is put back in the queue and retried on the next run. Close is idempotent, so
a retry or a duplicate job is safe.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

CloseHandler = Callable[[int, datetime], object]


class Scheduler(Protocol):
    def schedule_close(self, auction_id: int, run_at: datetime) -> None: ...

    def run_due(self, now: datetime) -> int: ...


@dataclass
class InMemoryScheduler:
    on_close: CloseHandler
    _jobs: list[tuple[datetime, int]] = field(default_factory=list)

    def schedule_close(self, auction_id: int, run_at: datetime) -> None:
        self._jobs.append((run_at, auction_id))

    def run_due(self, now: datetime) -> int:
        due = [job for job in self._jobs if job[0] <= now]
        self._jobs = [job for job in self._jobs if job[0] > now]
        done = 0
        for run_at, auction_id in due:
            try:
                self.on_close(auction_id, now)
                done += 1
            except Exception:  # noqa: BLE001 - re-queue any failure and keep going
                self._jobs.append((run_at, auction_id))
        return done
