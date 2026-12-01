# ADR-001: LangGraph `interrupt()` for Human-in-the-Loop Approval

**Status:** Accepted

## Context
Trip Buddy plans trips autonomously with tools, but committing a booking is an external, state-changing action. Onboarding new users also needs structured preference input when missing (`has_prefs == False`).

## Decision
Use LangGraph's native `interrupt()` / `Command(resume=...)` inside `onboarding` and `approval` nodes in `api/bots/trip_buddy/graph.py`, paired with `/resume` validation (interrupt ID + question kind matching) in `api/bots/trip_buddy/router.py`. Keep all side-effecting writes strictly **below** `interrupt()` so LangGraph node re-execution on resume is safe.

## Consequences
- Checkpoints pause cleanly across HTTP requests and container restarts without custom polling tables.
- Resuming re-runs the interrupted node from the top, requiring strict placement of writes (e.g., `save_user_prefs`, `book_trip`) after `interrupt()`.

## Alternatives Considered
- **Custom pending-actions SQL table + separate confirmation endpoints:** Rejected because it duplicates state-machine branching (`approve` vs `reject` re-plan vs `submit`/`skip` onboarding) already solved cleanly by LangGraph checkpoints.
