"""Structured JSON logs and per-stage timers."""

import json
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter

LOGGER = logging.getLogger("rag.events")


def log_event(event: str, log_level: int = logging.INFO, **fields: object) -> None:
    LOGGER.log(log_level, json.dumps({"event": event, **fields}, default=str, sort_keys=True))


class StageTimer:
    """Collects wall-clock milliseconds per named stage."""

    def __init__(self) -> None:
        self.ms: dict[str, float] = {}

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        started = perf_counter()
        try:
            yield
        finally:
            self.ms[name] = round((perf_counter() - started) * 1000, 3)
