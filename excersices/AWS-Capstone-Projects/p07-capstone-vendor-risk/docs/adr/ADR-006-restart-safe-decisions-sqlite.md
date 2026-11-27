# ADR-006: Restart-safe decisions in SQLite

Status: accepted, 27 Nov 2026 (fix pass).

**Context.** The site brief (M5) says a decision must survive a server restart. v1 keeps reviews and the LangGraph pause in memory (`MemorySaver`), so a restart loses both.

**Decision.** `app/site/decisions.py` stores the pending assessment and the decision in a SQLite file (standard library, no service). A decision is checked against the stored assessment, never against memory: not the requester, a configured reviewer, the same payload hash (`hmac.compare_digest`), and never "approved" for BLOCKED. The status update runs only while the row is pending, so a decision is recorded once.

**Consequences.** The decision flow survives a restart. The LangGraph pause does not: a site review that paused and was restarted must be re-assessed from storage, and a graph checkpointer (for example `SqliteSaver`) is a stage. Concurrency is handled by the conditional update, not by a lock.

**Alternatives.** Postgres (the site's M5 target; a stage, because it needs a running server). Rely on the LangGraph checkpointer alone (rejected: lost on restart with `MemorySaver`).
