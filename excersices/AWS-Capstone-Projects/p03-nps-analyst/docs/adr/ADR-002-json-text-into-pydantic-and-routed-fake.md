# ADR-002: JSON text parsed into Pydantic, and a prompt-routed fake model for tests

- **Status:** accepted (changes learner decision D3's mechanism for this build)
- **Date:** 26 Nov 2026

## Context
Learner D3 uses `.with_structured_output(Schema)` for hand-offs. Two problems for this project:
1. The offline fake, `FakeListChatModel`, cannot run `with_structured_output`. `GenericFakeChatModel` can return tool calls, but structured output still needs a provider path.
2. The three analysts run in parallel. A fake that returns replies in order (FIFO) gives a different reply to whichever analyst calls first. The test then depends on thread timing.

## Decision
- **Transport:** the model returns JSON text. `parse_model` takes the first `{...}` block and validates it with `schema.model_validate`. Bad JSON or a bad shape raises `ValueError` (fail fast; no canned fallback). The same path runs with any provider.
- **Tests:** `tests/fakes.py::RoutedFakeChat` picks a reply by a marker in the prompt (`ROLE:score_analyst`, `FACT CHECK FAILURES`, and so on). Each system prompt carries its own `ROLE:` marker, so parallel calls always get the right reply. The fake raises `AssertionError` on an unmatched prompt, so a missing rule fails loudly.
- **One code path:** `enquire_llm(model, system, user, schema)` is the function the app calls and the tests call. Tests inject the fake as `model`.

## Alternatives
1. `with_structured_output` plus `GenericFakeChatModel` scripted per call. Works in principle, but the parallel order still matters.
2. `FakeListChatModel` with one reply per analyst. Racy under parallel execution.
3. Prompt-routed fake plus JSON text (chosen).

## Consequences
- Good: deterministic offline tests of parallel nodes; the same validation runs live.
- Good: a bad model reply is a test case, not a surprise (`test_unusable_model_output_raises_and_saves_nothing`).
- Cost: the JSON extraction is simple. A reply with two JSON objects takes the outermost braces and may fail validation. That fails loudly, which is intended.
- Cost: the prompt markers are part of the contract. Renaming a `ROLE:` marker breaks the fake; the tests will say so.

## Verify
`python -m pytest tests/test_graph_flow.py` runs the three parallel analysts through the routed fake without network.
