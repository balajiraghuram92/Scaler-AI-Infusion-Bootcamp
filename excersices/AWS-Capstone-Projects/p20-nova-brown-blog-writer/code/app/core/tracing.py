"""Tracing sinks behind one Tracer protocol. Attributes carry counts, ids, statuses and URLs, never draft text.

Fixed in the 27 Nov fix pass: AppInsightsTracer.event used to raise NotImplementedError, so setting the
connection string made every run fail. The exporter is still a stage (Phase 7), but events now go to the log.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

_log = logging.getLogger("p20.trace")


class Tracer(Protocol):
    def event(self, name: str, attributes: dict[str, Any]) -> None: ...


class NoopTracer:
    def event(self, name: str, attributes: dict[str, Any]) -> None:
        return None


class JsonlTracer:
    """Appends one JSON line per event to a local file. Offline and vendor-free."""

    def __init__(self, path: str) -> None:
        self._path = Path(path)

    def event(self, name: str, attributes: dict[str, Any]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        line = {"ts": datetime.now(timezone.utc).isoformat(), "event": name, "attrs": attributes}
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(line, default=str) + "\n")


class AppInsightsTracer:
    """Connection string is kept private. Exporter not written yet: events are logged, never raised."""

    def __init__(self, connection_string: str) -> None:
        if not connection_string.strip():
            raise ValueError("APPLICATIONINSIGHTS_CONNECTION_STRING is empty.")
        self._connection_string = connection_string

    def event(self, name: str, attributes: dict[str, Any]) -> None:
        _log.info("%s %s", name, attributes)


class CompositeTracer:
    def __init__(self, sinks: list[Tracer]) -> None:
        self._sinks = sinks

    def event(self, name: str, attributes: dict[str, Any]) -> None:
        for sink in self._sinks:
            sink.event(name, attributes)


def build_tracer(connection_string: str, trace_file: str = "") -> Tracer:
    sinks: list[Tracer] = []
    if trace_file.strip():
        sinks.append(JsonlTracer(trace_file))
    if connection_string.strip():
        sinks.append(AppInsightsTracer(connection_string))
    if not sinks:
        return NoopTracer()
    return sinks[0] if len(sinks) == 1 else CompositeTracer(sinks)
