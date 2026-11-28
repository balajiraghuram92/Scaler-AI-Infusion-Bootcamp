# ADR-004: Tracing interface with JSONL and App Insights sinks (replaces Opik)

**Status:** Accepted (26 Nov 2026, amended 27 Nov fix pass). The App Insights exporter is still a stage (Phase 7.1). Not run.

## Context
The course traces agents with Opik. The learner's observability priority is Foundry evaluation, tracing and Application Insights (`AZURE_REPLACEMENTS.md`). Tests must stay offline, and the graph must not depend on a vendor SDK. The site asks for a trace of every run, including each LLM call.

## Decision
`app/core/tracing.py` defines a `Tracer` protocol with one method, `event(name, attributes)`. Implementations:
- `NoopTracer`: the default. Does nothing.
- `JsonlTracer`: appends one JSON line per event to `TRACE_FILE`. Offline and vendor-free.
- `AppInsightsTracer`: takes `APPLICATIONINSIGHTS_CONNECTION_STRING`, raises `ValueError` if it is empty. Until the exporter is written, `event()` logs the event with the standard `logging` module. It never raises.
- `CompositeTracer`: fans one event out to several sinks. `build_tracer` picks the sinks from the two variables.

`TraceCallback` (`app/core/callbacks.py`) is a LangChain callback that sends one `llm.call` event per model call, with the reply length only.

Attributes carry counts, ids, status and URLs, never full draft text. A test checks this (`test_tracing.py`).

## Alternatives
- Opik: the course tool, but a second vendor for the learner's Azure project (ADR-008).
- OpenTelemetry direct in the graph: possible, but the graph would import SDK types everywhere.
- Log lines only: no structure for counting events in tests.

## Consequences
- Every node calls `deps.tracer.event(...)`. Changing the backend changes one file.
- Fix pass: the old stub raised `NotImplementedError` from `event()`, so setting the connection string made every run fail (audit bug, P20). It now logs instead.

## Evidence
Offline: `test_tracing.py` (no raise on the App Insights sink, JSONL line count, fan-out, one event per LLM call, no draft text in events). Live: one App Insights trace in Phase 7 (not run).
