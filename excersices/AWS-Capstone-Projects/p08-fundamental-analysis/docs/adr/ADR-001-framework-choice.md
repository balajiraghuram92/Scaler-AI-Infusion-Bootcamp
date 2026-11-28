# ADR-001: Agent framework for the five-lens analyst

- Status: Accepted, 26 Nov 2026 (updated 27 Nov 2026)
- Scope: p08 fundamental analysis. Five lenses and one portfolio manager, one run per company.

## Context

The job has four independent lenses that run in parallel, one synthesis step that waits for all four, structured output from each step, offline tests for every step, and traces that a reader can follow. The stack is already set: Claude Haiku on Azure AI Foundry through `ChatAnthropic`, LangChain, and LangGraph (Trip Buddy).

## Options compared

| Criterion | LangGraph | CrewAI | OpenAI Agents SDK | AutoGen |
|---|---|---|---|---|
| Core abstraction | Graph of nodes over typed state | Role-based agents, tasks and a crew | Agents, handoffs, guardrails, runner | Conversations between agents (group chat, messages) |
| State | Explicit TypedDict or Pydantic, with reducers | Implicit: task outputs passed along | Context and conversation items | Message history; you save and load it yourself |
| Parallelism and fan-in | Parallel edges, or `Send`; a fan-in node runs once after its inputs | Sequential or hierarchical process; async kickoff exists, but the shape is less explicit | You write `asyncio.gather` around runs yourself | Turn-based group chat by default; concurrent agents need extra design |
| Tracing | LangSmith, or OpenTelemetry through callbacks | Built-in telemetry and integrations | Traces go to the OpenAI platform by default; can be disabled or exported | OpenTelemetry support |
| Human input and persistence | `interrupt()` with a checkpointer (Postgres, SQLite, memory) | Human input per task | No checkpointer; sessions for conversation memory | Save and load state |
| Lock-in | Low: any LangChain chat model | Medium: its own agent abstractions | Medium to high: OpenAI-first; other providers through adapters | Medium: the project's direction is moving toward Microsoft Agent Framework |
| Fit with our stack | Native: LangChain, `ChatAnthropic`, Trip Buddy's graph | A separate stack; no LangChain requirement | Works with an OpenAI-compatible client, not LangChain | Works with Azure OpenAI clients, not LangChain |
| Offline testing | Fake chat models from `langchain_core`; scripted routing | Needs a mocked LLM layer | Needs a mocked client | Needs a mocked model client |

Framework details change quickly. Re-check version-specific claims before you rely on them in a decision or an interview.

## Decision

Use **LangGraph**.

Why:
1. The job is a fixed graph with fan-out and fan-in, not an open conversation. LangGraph models that directly and keeps the state explicit.
2. Trip Buddy already uses LangChain and LangGraph, so one set of model classes serves both projects.
3. Offline tests are cheap: one scripted chat model and one compiled graph.

## Consequences

- More code than CrewAI would need for the same crew. We accept that for explicit state and reducers.
- We depend on LangGraph's graph semantics. Keep lower bounds in `requirements.txt` and read the changelog on each upgrade.
- Tracing (LangSmith or OpenTelemetry) is not wired in this batch. It becomes a later step.

## Update, 27 Nov 2026 (fix pass)

The site's version of this job uses the OpenAI Agents SDK: five specialist agents, an orchestrator, and `.as_tool()` to wrap each agent as a tool. We keep LangGraph and map the site's pieces as follows:

| Site (OpenAI Agents SDK) | Here (LangGraph) |
|---|---|
| `orchestrator` with `.as_tool()` per specialist | Five parallel edges out of `prepare`, one node per lens (`app/graph.py`) |
| Specialist agents with their own tools | Pure functions in `metrics.py`, `dcf.py`, `peers.py`, `news.py`, `risk.py`; the LLM writes words only |
| `ReportWriterAgent` with no tools | `portfolio_manager` node, one LLM call, no tools bound |
| Parallel tool calls checked with `--trace` | `--trace` prints the finish order (`app/cli.py`) |
| Final output copied verbatim by the orchestrator | The brief is rendered by code, so no copy step exists (`app/brief.py`) |

The OpenAI SDK is not used because the learner's stack is LangChain and Azure (`AGENTS.md`). The decision above stands.

## Revisit when

- The job becomes a role-play crew with no branching. CrewAI may then be faster to build.
- The team standardises on the OpenAI Agents SDK, or Microsoft Agent Framework becomes the Azure default. Re-run this comparison.
- Managed hosting becomes a requirement. That is the Foundry Agent Service stretch goal in Trip Buddy's design (§4).
