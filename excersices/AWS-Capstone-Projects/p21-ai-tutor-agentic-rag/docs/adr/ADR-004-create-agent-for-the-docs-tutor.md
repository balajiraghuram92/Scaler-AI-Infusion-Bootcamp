# ADR-004: LangChain 1.x create_agent for the docs tutor (site scope)

Status: accepted (27 Nov 2026). The lesson extension keeps its own LangGraph StateGraph (ADR-002 wiring).

## Context

The site asks for one chat model with two tools, parallel tool calls, a per-question cap on
KB commands, memory per thread, and a system prompt that changes with the selected sources
(LangChain 1.x `create_agent`, `@dynamic_prompt`, `ToolCallLimitMiddleware`, `ToolRuntime`).
The lesson extension needs explicit route, grade and citation-check nodes, which a fixed
agent loop does not express.

## Decision

- Docs tutor: `create_agent` (app/agent/agent.py) with two middleware: `dynamic_prompt`
  (app/agent/prompts.py) and `ToolCallLimitMiddleware(tool_name="run_kb_command", run_limit=8)`.
- Tools return `(content, artifact)`: the model reads the text, the UI reads the citations.
- `InMemorySaver` in v1. The Postgres checkpointer is extension phase E9.
- Lesson extension: unchanged, `StateGraph` in app/graph/tutor.py.

## Alternatives

| Option | Why not |
|---|---|
| One StateGraph for both | The docs tutor has no grade or citation gate; the graph would be mostly empty. |
| A fixed RAG chain | The site's acceptance tests need several searches and KB reads per question (site section 2). |
| OpenAI Agents SDK | The site's stack is LangChain; the learner's Azure path uses LangChain classes (AGENTS.md). |

## Consequences

- Good: the loop, parallel calls and call limits come from the library; tests script the model.
- Cost: the middleware names come from the site's code, not from a verified install. Verify on first install (code/README.md).
- Cost: `create_agent` gives no explicit citation gate. Citations come from tool artifacts; the
  answer text is trusted for wording, not for which URL it cites (a later check can compare them).

## When to revisit

- The installed LangChain renames the middleware or the `context` argument.
- Citation checks are needed on the docs tutor. Then add a node after the agent, as in the extension.
