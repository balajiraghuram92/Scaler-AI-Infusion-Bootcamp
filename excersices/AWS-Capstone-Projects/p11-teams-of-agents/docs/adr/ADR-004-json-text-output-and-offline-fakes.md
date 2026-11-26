# ADR-004: Structured output as JSON text parsed by Pydantic, with offline tests on a scripted fake

- **Status:** Accepted for the code as written. Not yet run.
- **Date:** 26 Nov 2026
- **Code:** `app/core/llm_json.py`, `app/core/llminfo.py`, `tests/helpers.py`

## Context

Both packages need structured replies from the model: a category, line items, findings, an argument, a verdict. Tests must run offline and must not depend on a provider.

Two things change between the course and this repo:

- The course uses OpenAI and AWS-era tooling. The learner's stack is **Azure AI Foundry through `ChatAnthropic`**, the same as Trip Buddy. This is recorded here as a deliberate swap.
- `FakeListChatModel` cannot bind tools or run `with_structured_output`, so a provider-specific structured-output feature would need a different fake offline.

## Decision

1. **Every LLM step asks for JSON text** and parses it with `parse_model` into a Pydantic model. Parse and validation errors become `LLMOutputError`, which the node guard treats as a failure.
2. **Schemas carry the rules that can be checked by type.** The `Category` enum and the `Literal` decisions are enforced by Pydantic. Rules that need the source text (a clause id that exists, a fact id that exists) are checked by a validator afterwards. This is intentional: an uncited finding must reach the validator and be rejected there, not vanish in parsing.
3. **One code path.** Nodes call `ask_json(llm, prompt, Model)`. Tests pass `RecordingFakeChat`. The CLI passes `get_llm()`. No test-only branch exists.
4. **The offline fake is scripted and strict.** `RecordingFakeChat` is a `FakeListChatModel` subclass. It fails the test if the code asks for more replies than were scripted, so the call counts are tested too.
5. **Provider settings are fail-fast.** `get_llm()` raises `ValueError` when any of the three settings is missing, and never returns a canned answer.
6. **Amounts may arrive as numbers.** `coerce_numbers_to_str` lets `9000.0` through; Python then parses it as Decimal.

## Alternatives considered

- **`with_structured_output` or tool calls.** Richer on some providers, but it differs by provider, and the offline fake would need a `GenericFakeChatModel` with tool-call messages. Kept for a later phase when a tool loop is needed; Trip Buddy Phase 3 covers it.
- **Regex parsing of free text.** Brittle, and it fails silently on a changed word.
- **A JSON mode flag per provider.** Ties the code to one provider.

## Consequences

- Output quality depends on the prompt and on the schema. A bad reply costs a retry, which is one more LLM call. Phase 6 counts these calls.
- The offline tests prove the parsing and the routing. They do not prove the model's answers. The live run in Phase 7 covers that gap, using the fixtures' `expected` blocks.
- A provider change needs only `get_llm()` to change, and nothing else in the graph.
- The fence stripper handles a model that wraps JSON in a code fence. It does not repair broken JSON; a broken reply is a failure by design.
