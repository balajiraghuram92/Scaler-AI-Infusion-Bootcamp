"""Tracing interface. NoopTracer is the default; the App Insights adapter is a stub until Phase 7.

Attributes carry counts, ids, statuses and URLs. Never full draft text.
"""

from __future__ import annotations

from typing import Any, Protocol


class Tracer(Protocol):
    def event(self, name: str, attributes: dict[str, Any]) -> None: ...


class NoopTracer:
    def event(self, name: str, attributes: dict[str, Any]) -> None:
        return None


class AppInsightsTracer:
    """STUB. Keeps the connection string private and fails loudly instead of pretending to export."""

    def __init__(self, connection_string: str) -> None:
        if not connection_string.strip():
            raise ValueError("APPLICATIONINSIGHTS_CONNECTION_STRING is empty.")
        self._connection_string = connection_string

    def event(self, name: str, attributes: dict[str, Any]) -> None:
        raise NotImplementedError("AppInsightsTracer exporter arrives in Phase 7. Use NoopTracer until then.")


def build_tracer(connection_string: str) -> Tracer:
    return AppInsightsTracer(connection_string) if connection_string.strip() else NoopTracer()
