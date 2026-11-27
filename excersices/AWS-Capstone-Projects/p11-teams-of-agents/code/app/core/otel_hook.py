"""Export hook: audit events become span-shaped dicts and go to a sink. No OpenTelemetry package is imported here.

The live OTLP exporter needs a collector, so it is out of scope offline (code/README.md). A real sink wraps the
OpenTelemetry SDK. Attributes carry ids and sequence numbers only, never the event detail (which can hold claim data).
"""

from typing import Any, Protocol


class SpanSink(Protocol):
    def export(self, spans: list[dict[str, Any]]) -> None: ...


def event_to_span(event: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": f"{event['node']}.{event['kind']}",
        "attributes": {
            "run.key": event["run_key"],
            "enduser.id": event["actor"],
            "audit.seq": event["seq"],
            "audit.at": event["at"],
        },
    }


def export_events(events: list[dict[str, Any]], sink: SpanSink) -> int:
    spans = [event_to_span(e) for e in events]
    if spans:
        sink.export(spans)
    return len(spans)
