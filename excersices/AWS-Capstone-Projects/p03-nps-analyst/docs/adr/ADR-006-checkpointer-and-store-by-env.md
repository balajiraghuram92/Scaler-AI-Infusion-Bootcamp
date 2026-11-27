# ADR-006: Checkpointer and memory store chosen by environment

**Status:** Accepted (28 Nov 2026). Offline tests written and run; the live Postgres restart is not run.

## Context
DESIGN section 9 says a restart loses an open approval, because the graph used `MemorySaver`. The learner also wants follow-up questions on a finished brief (N7), which need a store that outlives one request. The offline suite must run without a database.

## Decision
- `app/core/checkpoint.py` `build_checkpointer` picks the saver from `CHECKPOINTER`: `memory` (default), `sqlite` (path in `CHECKPOINT_PATH`) or `postgres` (URL in `CHECKPOINT_URL`).
- A missing path or URL raises `ValueError` before any import or connection. The Postgres and SQLite modules are imported only in their branch.
- `app/memory.py` `build_store` returns an `InMemoryStore` without a URL and a `PostgresStore` with one. Keys are `("briefs", user_id)` and the thread id. The brief is saved in `save_run`, after approval.

## Alternatives
- Postgres only: durable, but every offline test then needs a database. Rejected for the suite.
- Store the brief inside the checkpoint state only: no extra store, but the state is not addressable by user for a later question. Rejected.
- Save the brief in `report_writer`: runs above the approval interrupt, so it repeats on resume and stores an unapproved brief. Rejected.

## Consequences
- `CHECKPOINTER=sqlite` keeps approvals but the store stays in memory, so follow-ups do not survive a restart on that setting. Documented in `code/README.md`.
- The Postgres path is checked for its fail-fast message only. A live restart is the remaining evidence.

## Evidence
Offline: `tests/test_checkpoint.py` (selection, fail-fast, sqlite file, resumed thread on a new graph and saver), `tests/test_followup.py` (per-user isolation, nothing before approval). Live: not run.
