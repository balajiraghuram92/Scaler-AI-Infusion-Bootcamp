# ADR-001: JSON action protocol instead of native tool calling

- **Status:** Accepted for v1. Revisit in P9.
- **Date:** 26 Nov 2026

## Context

The course uses the OpenAI Responses API with function calling. Repo rules: LLM calls go through LangChain, and tests run offline with a fake model. `FakeListChatModel` cannot bind tools. Native tool calls would need `GenericFakeChatModel` returning `tool_calls`, which couples the tests to LangChain message internals.

## Decision

Each model reply is one JSON object, `{"tool": name, "args": {...}}`, or a JSON list of up to 4 such objects that run in order (added 27 Nov 2026 for the site's "several calls per round"). `schemas.parse_actions()` validates them with a Pydantic discriminated union on `tool`, with `extra="forbid"`. `finish` may only be alone in its reply. A reply that fails validation becomes an `error:` observation and uses one step. Observations come back as `Observation:` with one `<tool>: <result>` line per action, which replaces the site's `call_id` pairing.

## Alternatives

1. **Native tool calling:** `llm.bind_tools([...])`, then read `reply.tool_calls`. The provider enforces the schema.
2. **Structured output on every step:** `with_structured_output(AgentAction)`.
3. **Regex on free text.** Rejected: brittle, and no schema.

## Trade-offs

| Concern | JSON protocol (chosen) | Native tool calling |
|---|---|---|
| Offline tests | Same path with `FakeListChatModel` | Needs `GenericFakeChatModel` with `tool_calls` |
| Provider reach | Any chat model that returns text | Only providers with tool support |
| Reliability | The model must format JSON. A bad reply costs a step | Provider enforces the schema. Parallel calls possible |
| Security | Same guards. The schema rejects extra fields | Same guards. Schema enforced by the provider |
| Actions per step | One | Parallel calls need extra handling |

## Consequences

- One extra round trip for a bad reply. It counts against the 12-reply cap.
- `_strip_fence` tolerates a ```` ```json ```` fence around the object.
- **Revisit:** switch to native tool calling when the chosen model gives at least 98% valid actions over 50 live replies. The tool functions do not change.
