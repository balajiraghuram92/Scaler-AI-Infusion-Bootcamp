# ADR-004: Tracing interface with an App Insights adapter stub (replaces Opik)

**Status:** Accepted (26 Nov 2026). Stub only. Phase 7 implements the exporter.

## Context
The course traces agents with Opik. The learner's observability priority is Foundry evaluation, tracing and Application Insights (`AZURE_REPLACEMENTS.md`). Tests must stay offline, and the graph must not depend on a vendor SDK.

## Decision
`app/core/tracing.py` defines a `Tracer` protocol with one method, `event(name, attributes)`. Two implementations:
- `NoopTracer`: the default. Does nothing.
- `AppInsightsTracer`: takes `APPLICATIONINSIGHTS_CONNECTION_STRING`, raises `ValueError` if it is empty, and raises `NotImplementedError` from `event()` until Phase 7. It fails loudly rather than pretending to export.

Attributes carry counts, ids, status and URLs, never full draft text.

`RecordingTracer` in `tests/fakes.py` stores events, so tests can count rounds and edits.

## Alternatives
- Opik: the course tool, but a second vendor for the learner's Azure project.
- OpenTelemetry direct in the graph: possible, but the graph would import SDK types everywhere.
- Log lines only: no structure for counting events in tests.

## Consequences
- Every node calls `deps.tracer.event(...)`. Changing the backend changes one file.
- The stub makes a configured-but-unfinished run fail on the first event. That is intended.

## Evidence
Offline: tests count `nova.round` and `brown.write` events with `RecordingTracer`. Live: one App Insights trace in Phase 7 (not run).
