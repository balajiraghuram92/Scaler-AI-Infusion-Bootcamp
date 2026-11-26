# ADR-001: ReAct uses a JSON text protocol, not native tool calling

- Status: Accepted (26 Nov 2026)
- Scope: `code/app/paradigms/react.py`, `code/tests/fakes.py`

## Context

ReAct needs the model to pick a tool and its arguments on each turn. Native tool calling (`bind_tools`, then `response.tool_calls`) is the usual route with LangChain. The offline tests use `GenericFakeChatModel`, which returns scripted `AIMessage` objects but does not bind tools. Using native calls would need a second code path for the tests, and the rules say there must be one code path.

## Decision

Each ReAct turn returns one JSON object: `{"thought", "action", "action_input"}` to call a tool, or `{"thought", "final"}` to finish. `find_json_object` reads it and Pydantic validates the final answer. Tool dispatch goes through the closed `TOOLS` dict.

## Alternatives

- `bind_tools` with `tool_calls`. Stronger typing on the wire. Needs a fake that binds tools, or a second path for tests.
- LangGraph `ToolNode`. Adds a graph to the one thing this project wants you to see as a loop.

## Consequences

- Good: the same function runs offline with the fake and live with `get_llm`. It works with any provider that returns text.
- Good: a bad turn becomes an observation ("reply was not a JSON object"). The loop continues.
- Bad: the model can produce malformed JSON, and the wire format has no schema enforcement. Native tool calling would enforce more.
- Bad: each turn repeats the full scratchpad in the prompt, so input tokens grow. Native tool calling would not change that.

Revisit when the Foundry deployment is confirmed to support tool calls through our LangChain version and a fake that binds tools exists. Then the native path can replace this one and the text path stays as a fallback.
