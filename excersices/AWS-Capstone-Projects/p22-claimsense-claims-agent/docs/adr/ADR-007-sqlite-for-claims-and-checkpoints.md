# ADR-007: SQLite for claim rows and the graph checkpoint (durable across restarts)

**Status:** Accepted. Supersedes the in-memory choice in DESIGN.md section 12, item 7.

**Context:** The site's M4 test stops the server, restarts it, approves a waiting claim and expects the customer letter. In-memory storage fails that test. The site itself keeps claims in `claims.db` (SQLite) and uses a SQLite checkpointer.

**Decision:** `ClaimRepository` stores claims in SQLite with the same method names, and `create_app` gives `SqliteSaver` the same file. The file path comes from `CLAIMSENSE_DB_PATH`, defaulting to ":memory:" for tests.

**Alternatives rejected:**
- PostgreSQL with `AsyncPostgresSaver`: the production path (the Trip Buddy design). Not needed for one container with one file, and it needs infrastructure this pass cannot run.
- Keep memory and skip the restart test: fails the site's acceptance test.

**Consequences:**
- One SQLite file on one container. Azure Container Apps scale-out gives each replica its own file, so the file must sit on a shared volume or the app stays at one replica. Set `maxReplicas` to 1 until PostgreSQL replaces it (open item).
- The test `test_waiting_claim_survives_a_restart` is a same-machine simulation. A real process restart is a live step.
