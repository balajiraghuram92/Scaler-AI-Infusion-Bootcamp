# Trip Buddy — Observability & Metrics

## Tracked Metrics & Sources

Every SSE stream from `POST /api/bots/trip-buddy/chat` and `/resume` logs a structured INFO event (`trip_stream_done`) via [router.py](file:///c:/Users/Raghuram.Balaji/Documents/GitHub/Scaler-AI-Infusion-Bootcamp/excersices/Lab-project/Practice/api/bots/trip_buddy/router.py) using [observability.py](file:///c:/Users/Raghuram.Balaji/Documents/GitHub/Scaler-AI-Infusion-Bootcamp/excersices/Lab-project/Practice/api/core/observability.py), mapped to Application Insights `customDimensions`. No user prompt text or preferences are logged (PII-free).

| Metric | Log Field (`customDimensions`) | Source |
| :--- | :--- | :--- |
| Time to First Token (TTFT) | `ttft_ms` | Elapsed ms from graph stream start to first emitted `token` SSE event |
| Total Stream Latency | `total_ms` | Total elapsed ms for the `/chat` or `/resume` SSE generator |
| LLM Calls per Turn | `llm_calls` | `UsageCallback.on_llm_end` count |
| Input / Output Tokens | `input_tokens`, `output_tokens` | Aggregated `AIMessage.usage_metadata` per turn |
| Cost per Plan (₹) | `cost_inr` | Plain Python calculation from `LLM_INR_PER_1K_INPUT` & `LLM_INR_PER_1K_OUTPUT` (`None` if unset) |
| Tool Calls | `tool_calls` | Per-tool counts from `UsageCallback.on_tool_end` |
| Outcome / Interrupts | `outcome`, `interrupts` | `done` / `interrupt` / `error` / `cancelled` |
| Retrieval Quality | `Recall@3`, `MRR@3` | `eval_rag.py` offline/live benchmark |
| Generation Quality | `mean_faithfulness`, `citation_validity`, `injection_resistance` | `eval_generation.py` CI gate |

---

## Application Insights KQL Queries

### 1. TTFT & Total Latency (p50 / p95)
```kusto
traces
| where message == "trip_stream_done"
| extend ttft = toint(customDimensions.ttft_ms), total = toint(customDimensions.total_ms)
| summarize
    ttft_p50 = percentile(ttft, 50),
    ttft_p95 = percentile(ttft, 95),
    total_p95 = percentile(total, 95)
  by bin(timestamp, 1h)
```

### 2. Token Usage & Cost per Request (₹)
```kusto
traces
| where message == "trip_stream_done"
| extend
    in_tok = toint(customDimensions.input_tokens),
    out_tok = toint(customDimensions.output_tokens),
    inr = todouble(customDimensions.cost_inr)
| summarize calls = count(), avg_in = avg(in_tok), avg_out = avg(out_tok), avg_inr = avg(inr)
  by tostring(customDimensions.endpoint), bin(timestamp, 1d)
```

### 3. Error & Interrupt Rates
```kusto
traces
| where message == "trip_stream_done"
| extend outcome = tostring(customDimensions.outcome)
| summarize total = count(), errors = countif(outcome == "error"), interrupts = countif(outcome == "interrupt")
  by bin(timestamp, 1h)
```

---

## Measured Values (To Fill After Live Run)

| Date | Corpus / Model | `Recall@3` (RRF) | `MRR@3` | Faithfulness % | TTFT p95 (ms) | ₹ / Plan | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| _TBD_ | _TBD_ | | | | | | Fill from live `eval_rag.py`, `eval_generation.py`, and KQL |
