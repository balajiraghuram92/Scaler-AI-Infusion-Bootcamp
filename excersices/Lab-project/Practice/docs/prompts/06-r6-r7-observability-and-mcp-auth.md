# Prompt 6: Observability you can quote numbers from (R6) + MCP server authentication (R7)

> **When to run:** after 04 and 05 (it touches `router.py` again; running it last avoids merge pain).
> **Source:** enterprise review of 30 Nov 2026 (`TRIP_BUDDY_PLANNER_HANDOFF.md` §10, R6, R7). Senior bar in `AGENTS.md`: every feature needs "a number to quote".
> **Line numbers** were checked against `24ca949` on 1 Dec 2026. Re-read before editing.

```markdown
You are working in the repo `Scaler-AI-Infusion-Bootcamp`, project folder `excersices/Lab-project/Practice/` ("Trip Buddy").
Read `AGENTS.md` at the repo root first and follow it, with ONE explicit exception granted by the learner for this task:
**"edit it for me" applies to:** `api/main.py`, `api/core/observability.py` (new), `api/bots/trip_buddy/router.py`, `api/mcp_tools/server.py`,
`api/booking_agent/main.py` (logging setup only), `requirements.txt`, `infra/main.bicep`, `.github/workflows/trip-buddy-azure.yml` (repo root),
`infra/README.md`, `api/README.md`, `docs/metrics.md` (new).
Never read/print/commit `.env`. Do NOT commit. LLM calls stay LangChain-only (AGENTS.md); do not add raw HTTP calls to model endpoints.
Never hardcode model prices or secrets.

## Context
- Three Container Apps from `infra/main.bicep`: `api` (external via web/nginx), `booking-agent` (internal), `mcp-tools` (internal, streamable HTTP on 8002, path `/mcp`).
  Bicep already creates Application Insights and sets `APPLICATIONINSIGHTS_CONNECTION_STRING` on all three apps (lines ~307, ~399, ~487), and LangSmith env vars on `api` (`LANGSMITH_TRACING`, `LANGSMITH_PROJECT`, secret `LANGSMITH_API_KEY`).
- The code has NO OpenTelemetry SDK, NO `logging.basicConfig` in `api/main.py`, no request id, and logs nothing about tokens, latency or cost.
- `router.py:133-141` creates a random 8-char `ref` per error; it is not correlated with any request or trace.
- MCP: `api/main.py:34-44` sends `Authorization: Bearer $MCP_API_KEY` to the MCP server, but `api/mcp_tools/server.py:144-151` runs `mcp.run(transport="streamable-http")` with no auth check, and `MCP_API_KEY` is set nowhere in Bicep or the workflow. Internal ingress limits who can reach it, but any app in the Container Apps environment can call the tools (and the tools read the DB).

## R6: observability

### 1. `api/core/observability.py` (new)
- `configure_logging()`: `logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s [req=%(request_id)s] %(message)s")`
  plus a `logging.Filter` that injects `request_id` from a `contextvars.ContextVar("request_id", default="-")` into every record. Idempotent (safe if called twice).
- `configure_tracing(service_name: str)`: if `APPLICATIONINSIGHTS_CONNECTION_STRING` is set, call `azure.monitor.opentelemetry.configure_azure_monitor(logger_name=..., )`
  with `OTEL_SERVICE_NAME`/resource `service.name=service_name`; otherwise do nothing (local dev works with no Azure). Log one INFO line saying which mode is active.
  Add `opentelemetry-instrumentation-fastapi` and call `FastAPIInstrumentor.instrument_app(app)` from main.py after app creation (only when tracing is configured).
- `RequestIdMiddleware` (Starlette `BaseHTTPMiddleware` or pure ASGI): read `X-Request-Id` if it is a safe token (`^[A-Za-z0-9-]{8,64}$`), else generate `uuid4().hex[:12]`;
  set the ContextVar; add `X-Request-Id` to the response headers. NOTE: for `StreamingResponse` the contextvar must still be set while the generator runs — verify this
  (if `BaseHTTPMiddleware` loses it for streams, use a pure ASGI middleware instead, and say which you chose and why).
- `UsageCallback(langchain_core.callbacks.AsyncCallbackHandler)`:
  - `on_llm_end`: read `usage_metadata` from each generation's message (`input_tokens`, `output_tokens`); accumulate per-request totals on the instance.
  - Cost in ₹ only if BOTH env vars `LLM_INR_PER_1K_INPUT` and `LLM_INR_PER_1K_OUTPUT` are set (floats); else `cost_inr=None`. Money maths in plain Python.
  - `summary() -> dict` with `llm_calls, input_tokens, output_tokens, cost_inr`.
  - Also record each tool call count via `on_tool_end` (name -> count).

### 2. `api/main.py`
Call `configure_logging()` at import, `configure_tracing("trip-buddy-api")` in `lifespan` before building the graph, `app.add_middleware(RequestIdMiddleware)`.
Do not change routes, the lifespan pool setup, or MCP loading logic beyond R7 below.

### 3. `router.py` `_stream_graph`
- Create `usage = UsageCallback()` per stream and pass it via `config["callbacks"] = [usage]` (LangGraph propagates config callbacks to nodes' LLM calls).
- Measure with `time.perf_counter()`: `ttft_ms` (time to first emitted `token` event), `total_ms`, and count interrupts.
- On completion (and in the error path) log ONE structured line at INFO, e.g. `logger.info("trip_stream_done", extra={"custom_dimensions": {...}})`
  with: `thread_id`, `endpoint` (`chat`/`resume`), `ttft_ms`, `total_ms`, `outcome` (`done`/`interrupt`/`error`/`cancelled`), plus `usage.summary()`.
  Use `extra={"custom_dimensions": ...}` because the Azure Monitor exporter maps it to App Insights `customDimensions`. Never log message text or user prefs (PII).
- Replace the random `req_id` in the error event with the current request id from the ContextVar so a user-reported ref matches logs and traces.
- Keep the SSE contract unchanged.

### 4. `booking_agent/main.py` and `mcp_tools/server.py`
Call `configure_logging()` and `configure_tracing("trip-buddy-booking-agent")` / `("trip-buddy-mcp")`.
IMPORTANT for MCP stdio mode: logs must go to stderr only (`server.py:13-14` already does `logging.basicConfig(stream=sys.stderr)`); make `configure_logging` accept `stream=sys.stderr` and keep that behaviour, or stdio JSON-RPC breaks.

### 5. `requirements.txt`
Add `azure-monitor-opentelemetry` and `opentelemetry-instrumentation-fastapi` (unpinned, matching the file's style).

### 6. `docs/metrics.md` (new)
A short page with: the metric list (TTFT p50/p95, total latency p95, tokens per plan, ₹ per plan, tool calls per plan, error rate, re-plan rate),
where each comes from (log field names above), and ready-to-paste KQL for App Insights, e.g.
`traces | where message == "trip_stream_done" | extend ttft=toint(customDimensions.ttft_ms) | summarize p50=percentile(ttft,50), p95=percentile(ttft,95) by bin(timestamp, 1h)`.
Leave a "Measured values" table with empty cells and a date column for the learner to fill after a real run. Do NOT invent numbers.

## R7: MCP HTTP auth

### `api/mcp_tools/server.py`
- In the `streamable-http` branch only: require `MCP_API_KEY` (fail fast with `RuntimeError` at startup if empty).
- Build the ASGI app with FastMCP's `mcp.streamable_http_app()` (first check the installed `mcp` version exposes it: `python -c "from mcp.server.fastmcp import FastMCP; print(hasattr(FastMCP, 'streamable_http_app'))"`; if not, use the documented equivalent for that version and say so),
  wrap it in a small pure-ASGI middleware that checks `Authorization: Bearer <key>` with `secrets.compare_digest` and returns 401 JSON otherwise,
  and run it with `uvicorn.run(app, host=MCP_HOST, port=MCP_PORT)`. Leave stdio mode unchanged (local subprocess, no network surface).
- Add an unauthenticated `GET /healthz` on the wrapper for Container Apps probes, if a probe is configured (check Bicep); otherwise skip it.

### `infra/main.bicep` + workflow
- Add `@secure() @description('Bearer key between api and mcp-tools (streamable HTTP).') param mcpApiKey string = ''` next to `bookingAgentSecret` (line ~59).
- Mirror EXACTLY how `bookingAgentSecret` is wired (secret entry with `!empty(...)` guard, env var with `secretRef`) on BOTH the `mcp-tools` app and the `api` app, env name `MCP_API_KEY`.
- Workflow `.github/workflows/trip-buddy-azure.yml`: next to `BOOKING_AGENT_SECRET: ${{ secrets.BOOKING_AGENT_SECRET }}` (~line 225) add `MCP_API_KEY: ${{ secrets.MCP_API_KEY }}`,
  and next to `bookingAgentSecret="$BOOKING_AGENT_SECRET"` (~line 263) add `mcpApiKey="$MCP_API_KEY"`.
- `infra/README.md`: add `MCP_API_KEY` to the list of required GitHub secrets.
- Because the MCP server fails fast without the key, an empty secret would crash-loop `mcp-tools`: either make the Bicep param required for deploy (no default) or document the failure loudly. Pick one and explain.

## Tests (agents may author)
New `api/tests/test_observability_and_mcp_auth.py`, offline:
- `UsageCallback`: feed a fake `LLMResult` whose generation message has `usage_metadata={"input_tokens":1000,"output_tokens":500,...}`; with env prices set via `monkeypatch.setenv` assert cost; without them `cost_inr is None`.
- `RequestIdMiddleware`: TestClient on a tiny app; incoming valid `X-Request-Id` is echoed; invalid value (`"bad id!"`) is replaced; a streaming endpoint can read the contextvar inside its generator.
- MCP auth wrapper: wrap a dummy ASGI app; no header -> 401, wrong key -> 401, right key -> 200. (Test the middleware function directly; don't start uvicorn.)

## Verify
1. `pip install -r requirements.txt`; `cd api && DATABASE_URL=postgresql+psycopg://u:p@localhost:5433/x pytest -q tests/`.
2. Local run without App Insights: start api, send one chat, confirm a single `trip_stream_done` log line with ttft/total/tokens and an `X-Request-Id` response header (`curl -i`).
3. `MCP_TRANSPORT=streamable-http MCP_API_KEY=test python api/mcp_tools/server.py` then `curl -i localhost:8002/mcp` -> 401; with `-H "Authorization: Bearer test"` -> not 401.
4. If `az` is installed: `az bicep build --file infra/main.bicep` (0 errors). Otherwise list it as Untested.
5. `ruby -ryaml -e 'YAML.load_file(".github/workflows/trip-buddy-azure.yml")'` from the repo root (YAML parses).

## Deliverable
Files changed with reasons, test output, Evidence Ledger (*Ran & Passed* / *Read statically* / *Untested*), and 2 senior interview questions
(e.g. "how would you compute ₹ per plan in production when prices change?" and "what does internal ingress protect against, and what doesn't it?").
```
