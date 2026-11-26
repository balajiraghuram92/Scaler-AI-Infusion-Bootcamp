"""Tracer interface. No-op by default. The Application Insights adapter is a stub: it validates config and records spans in memory."""
from contextlib import AbstractContextManager, nullcontext
from typing import Any, Protocol


class Tracer(Protocol):
    def start_span(self, name: str, attributes: dict[str, Any]) -> AbstractContextManager[Any]: ...


class NoOpTracer:
    """Default. Spans cost nothing and record nothing."""

    def start_span(self, name: str, attributes: dict[str, Any]) -> AbstractContextManager[Any]:
        return nullcontext()


class AppInsightsTracer:
    """Stub adapter. Replace the in-memory list with an Azure Monitor OpenTelemetry exporter."""

    def __init__(self, connection_string: str) -> None:
        if not connection_string.strip():
            raise ValueError(
                "APPLICATIONINSIGHTS_CONNECTION_STRING is missing. Set it in .env (see .env.example)."
            )
        self.connection_string = connection_string
        self.spans: list[dict[str, Any]] = []

    def start_span(self, name: str, attributes: dict[str, Any]) -> AbstractContextManager[Any]:
        self.spans.append({"name": name, "attributes": dict(attributes)})
        return nullcontext()

    def export(self) -> None:
        raise NotImplementedError("Wire the Azure Monitor exporter here before calling export().")
