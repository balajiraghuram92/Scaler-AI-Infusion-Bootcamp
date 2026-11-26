# ADR-001: LLM replies are JSON text parsed into Pydantic, not `with_structured_output`

**Status:** accepted, 26 Nov 2026

## Context
The summariser, news evaluator, and trade-call nodes need typed replies (`CallSummary`, `RubricVerdict`, `TradeCall`). LangChain offers `with_structured_output`, which uses provider tool-calling. Our offline tests use `GenericFakeChatModel`, which returns plain `AIMessage` text and cannot run `with_structured_output`. The model is `ChatAnthropic` (Haiku class) behind `core/llminfo.py`.

## Options
1. `with_structured_output(Model)`: clean API, but the offline fake cannot run it, so the tests would take a different code path from live.
2. Tool-calling with `bind_tools`: works with the scripted fake (it can return `tool_calls`), but adds tool-call plumbing to nodes that only need text.
3. **JSON text in the reply, parsed with `Model.model_validate_json`**: works with any chat model, offline and live, one code path.

## Decision
Option 3. Each node prompt ends with the exact JSON shape. The node parses the reply with Pydantic. On a parse error the node retries once with the error text in the prompt. A second failure adds a warning to state.

## Consequences
- One code path: the function that calls the model is the function the tests call.
- Trade-off: we rely on the model following the shape. The retry and the warning path cover that. Quote and number checks are in code (`quotes.py`, `decision.py`).
- The ratio lookup step (`agents/ratio_lookup.py`) applies the same rule to tool use: the model returns a JSON `ToolAction`, Python runs the retriever, and the loop stops after 3 steps. No `bind_tools` is needed, so the offline fake runs the same loop.
- Revisit when a provider's structured output is needed in production and offline tests can use the same path.
