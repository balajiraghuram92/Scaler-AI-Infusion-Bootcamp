# ADR-002: Numbers in Python; narrative from the LLM as JSON text

- Status: Accepted, 26 Nov 2026

## Context

Each analyst must show numbers a reader can trust, and the tests must run offline. An LLM writes fluent text, but it makes arithmetic mistakes and cannot be unit-tested for exact values. A provider's structured-output path (`with_structured_output` or tool calling) needs a model that supports it, and a scripted fake cannot drive it.

## Decision

1. Python computes every metric with `Decimal` (`ratios.py`, `valuation.py`, `quality.py`, `metrics.py`).
2. Python sets each stance and the verdict with fixed thresholds (`stance.py`, `synthesis.py`).
3. The LLM receives the metrics and the stance as text and returns JSON text: `{"narrative": ..., "key_points": [...]}`. `narrative.py` parses it with a strict Pydantic model. A markdown code fence is stripped first.
4. A reply that does not parse becomes an error report for that analyst. The run continues.

## Alternatives considered

| Option | Why not |
|---|---|
| The LLM computes ratios from the statements | Arithmetic cannot be unit-tested, and the numbers drift between runs. |
| `float` maths | Rounding drift breaks exact golden tests. |
| `with_structured_output` or tool calling | Needs provider support for tools. The offline scripted fake cannot drive it. |
| Plain-text reply with regex for numbers | Brittle parsing and no schema. |

## Consequences

- Golden tests check numbers exactly. The offline tests and production use the same graph code; only the `llm` argument differs.
- The model can still write a wrong number in prose. That risk is open (DESIGN §12, item 1). A number check is the next control.
- A malformed reply costs that lens its narrative for this run. There are no retries in v1.
- The `ROLE:` line in the system prompt is a contract between `app/prompts.py` and `tests/fakes.py`. Changing one without the other breaks the routing tests, and that is intended.
- The test double is a small `BaseChatModel` subclass (`tests/fakes.py`), not `FakeListChatModel`. The four analysts run in parallel, so call order is not fixed. The fake must route by role, which a list of canned replies cannot do.

## Update, 27 Nov 2026 (fix pass)

The rule now covers labels and the rating too. Python sets the stance, the valuation and risk labels, the financial health, the sentiment label, the rating and the DCF inputs (ADR-003). The LLM receives them as text and may not change them. The `valuation_analyst` and `news_sentiment_analyst` prompts carry only their own metrics, and a test checks that (`tests/test_graph.py::test_each_lens_prompt_shows_only_its_own_metrics`).

## Revisit when

- Narrative numbers drift in the live runs (measured in P6 and P12).
- A provider's structured output is reliable enough that the same offline tests can run against it. Then compare the two paths on one eval set before switching.
