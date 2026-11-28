# ADR-005: Retries, circuit breakers, reroutes, and charging for retries

**Status:** accepted (fix pass, 27 Nov 2026). Code in `code/app/resilience.py`, `code/app/llm_gateway.py`, `code/app/model_router.py`, `code/app/generator.py`, `code/app/container.py`.

## Context

The site asks for four things when a provider fails: retry, a breaker, a fallback model, and a router that picks a model by task. The daily cost cap (ADR-003) must still hold when retries multiply the calls.

## Options

1. **Retry in each caller:** every call site invents its own rules. Breakers are missed.
2. **One gateway in front of all chat models (chosen):** it has the same `ainvoke` shape, so the generator and the feedback path do not change.
3. **A managed gateway service:** not available to the learner's stack; cannot run offline.

## Decision

- **Retry:** only transient errors (`TimeoutError`, `ConnectionError`, HTTP 429, 500, 502, 503, 504). Three attempts with exponential backoff from `RETRY_BASE_SECONDS` (0.5 s, then 1 s). Other errors are raised at once.
- **Breaker per provider:** opens after 5 transient failures in a row; stays open 30 s; then one probe call (half-open). A probe that succeeds closes it; one that fails reopens it. A non-transient error counts as a success, because the provider answered.
- **Reroute:** when a provider's attempts are used up or its breaker is open, the next provider in the task's chain is tried (`model_router.py`).
- **Model router, three rules:** simple tasks (feedback) try the small model first; complex tasks (generation, sequencing) use the primary, then the backup; premium explanations use the primary, then the backup, because no top-tier model is configured. Recorded here so the rule can be changed when a top model exists.
- **Charging retries:** the generator reserves `single estimate x retry attempts x number of providers`, the worst case. On success the gateway reports `failed_attempts` in the response metadata and the generator charges each failed attempt at the single-call estimate. On failure the full reservation is settled.

## Consequences

- A slow provider costs up to three calls before reroute. Latency is bounded by the attempts and the backoff, so each provider client needs a request timeout. This build does not set one; add it in `core/llminfo.py` before a live run.
- The worst-case reservation can reject a generation that would have fitted. That is the price of failing closed.
- The breaker counts 5 in a row, not the site's 20% rate in 60 s. The rate rule is an open item (DESIGN section 12, item 9).
- Tests: `test_resilience.py` (backoff, classification, breaker states) and `test_model_router.py` (reroute, skip, non-transient, all down, `failed_attempts == 3`).
