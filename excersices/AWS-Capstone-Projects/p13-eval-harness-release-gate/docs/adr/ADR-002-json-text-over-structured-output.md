# ADR-002: JSON text parsed into Pydantic, not `with_structured_output`

Status: Accepted (design only, not run). Project: P13 KYC eval harness.

## Context

The rationale call and the judge call both need a typed answer. LangChain offers `with_structured_output`, but `FakeListChatModel` cannot run it. Offline tests must use the same code path as live runs (AGENTS.md: one code path).

## Decision

- Both prompts ask for JSON text. `app/core/structured.py::parse_json_model` strips code fences, runs `json.loads`, and validates with Pydantic.
- A parse failure returns `None`. We never raise on bad model output, and we never invent a fallback answer.
- Schema validity is a metric: valid rationales divided by answered cases. The gate has a minimum for it.
- `FakeListChatModel` gives scripted text offline. The same function calls `llm.invoke` live.

## Consequences

- Positive: the offline tests exercise the real parser, and schema validity is measurable.
- Positive: works with any chat provider that returns text.
- Negative: no provider-side schema enforcement. A model can return valid JSON with the wrong values. The Pydantic `Literal` types and the `KycDecision` invariants catch the cases that matter.
- Negative: JSON text can carry extra prose around it. The parser rejects that and counts it as invalid. This is intended, because prose-wrapped output is the failure we want to see.

## Alternatives considered

- `with_structured_output` on a live model: rejected for offline tests. It would need a tool-calling fake (`GenericFakeChatModel`) for every test, and the parsing path would differ between offline and live runs.
- Regex extraction of fields: rejected. Brittle and hard to validate.
