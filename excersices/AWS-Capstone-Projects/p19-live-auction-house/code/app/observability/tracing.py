"""Tracing port. NoopTracer is the default. ListTracer records span names for tests.

OpenTelemetry export to Jaeger is an (extra) phase. The core only ever sees the Tracer protocol.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from typing import Protocol


class Tracer(Protocol):
    def span(self, name: str, **attributes: object) -> AbstractContextManager[None]: ...


class NoopTracer:
    def span(self, name: str, **attributes: object) -> AbstractContextManager[None]:
        return nullcontext()


class ListTracer:
    def __init__(self) -> None:
        self.names: list[str] = []
        self.attributes: list[dict[str, object]] = []

    def span(self, name: str, **attributes: object) -> AbstractContextManager[None]:
        return self._record(name, attributes)

    @contextmanager
    def _record(self, name: str, attributes: dict[str, object]) -> Iterator[None]:
        self.names.append(name)
        self.attributes.append({"name": name, **attributes})
        yield
