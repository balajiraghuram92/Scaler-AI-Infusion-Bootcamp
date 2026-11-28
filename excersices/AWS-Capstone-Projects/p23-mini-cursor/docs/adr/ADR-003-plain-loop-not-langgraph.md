# ADR-003: Plain Python loop instead of LangGraph

- **Status:** Accepted for v1. The approval gate was added in the 27 Nov fix pass without a graph: `write_file` and `run_tests` call the approver directly (DESIGN D10). Revisit only if approvals must survive a restart.
- **Date:** 26 Nov 2026

## Context

Trip Buddy uses LangGraph with `interrupt()`, `Command(resume=...)` and a Postgres checkpointer, because approval and resume are needed there. Mini Cursor v1 runs once, from start to finish, for at most 12 steps, with no approval pause. Its state fits in memory.

## Decision

`agent.run_agent()` is a `for` loop. The chat model is injected, so tests pass a fake. State is an in-memory `RunLog`.

## Alternatives

1. **LangGraph `StateGraph`** with a tools node and a checkpointer.
2. **LangChain's prebuilt agent helpers.** Hides the loop, which is what the course asks you to learn.

## Consequences

- Less code, no database to run, and the loop is short enough to explain in an interview.
- Retry, tracing and state are ours to build. Acceptable for 12 steps.
- A crash loses the run. Applied diffs stay on disk, so keep the workspace in git.
- An approval gate (show each diff, wait for yes or no) is where LangGraph `interrupt()` earns its place. When that gate is added, the rule "no side-effecting writes above an interrupt" applies, and this ADR is revised.
