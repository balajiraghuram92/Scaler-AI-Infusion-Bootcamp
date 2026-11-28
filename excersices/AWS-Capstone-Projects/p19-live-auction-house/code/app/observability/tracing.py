"""Tracing port. NoopTracer is the default. ListTracer records span names for tests.

OpenTelemetry export to Jaeger is an (extra) phase. The core only ever sees the Tracer protocol.
"""

from __future__ import annotations

import secrets
import threading
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from typing import Protocol

from app.observability.traceparent import format_traceparent


class Tracer(Protocol):
    def span(self, name: str, **attributes: object) -> AbstractContextManager[None]: ...

    def current_traceparent(self) -> str | None: ...


class NoopTracer:
    def span(self, name: str, **attributes: object) -> AbstractContextManager[None]:
        return nullcontext()

    def current_traceparent(self) -> str | None:
        return None


class ListTracer:
    """Records span names and makes W3C traceparents. The open-span stack is per thread."""

    def __init__(self) -> None:
        self.names: list[str] = []
        self.attributes: list[dict[str, object]] = []
        self._local = threading.local()

    def _stack(self) -> list[str]:
        if not hasattr(self._local, "stack"):
            self._local.stack = []
        return self._local.stack

    def span(self, name: str, **attributes: object) -> AbstractContextManager[None]:
        return self._record(name, attributes)

    def current_traceparent(self) -> str | None:
        stack = self._stack()
        return stack[-1] if stack else None

    @contextmanager
    def _record(self, name: str, attributes: dict[str, object]) -> Iterator[None]:
        self.names.append(name)
        self.attributes.append({"name": name, **attributes})
        parent = self.current_traceparent()
        trace_id = parent[3:35] if parent else secrets.token_hex(16)  # child keeps the trace id
        self._stack().append(format_traceparent(trace_id, secrets.token_hex(8)))
        try:
            yield
        finally:
            self._stack().pop()
