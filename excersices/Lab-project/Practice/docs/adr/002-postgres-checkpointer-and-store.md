# ADR-002: Single PostgreSQL Pool for `AsyncPostgresSaver` & `AsyncPostgresStore`

**Status:** Accepted

## Context
Trip Buddy runs on Azure Container Apps with `minReplicas: 0` (scale-to-zero) and up to 3 replicas (`infra/main.bicep`). In-memory checkpointers or process-local `_THREAD_OWNERS` dicts lose state or break cross-user isolation whenever a container scales or restarts.

## Decision
Share one `psycopg_pool.AsyncConnectionPool` (with `autocommit=True, prepare_threshold=0` for `CREATE INDEX CONCURRENTLY` and PgBouncer/pool safety) in `api/main.py`'s `lifespan` for both `AsyncPostgresSaver` and `AsyncPostgresStore` (with `index={"dims": 768, "embed": ...}`), and persist thread ownership in PostgreSQL's `thread_owners` table (`api/bots/trip_buddy/store.py`).

## Consequences
- `api` is fully stateless and safe across restarts and multi-replica scaling (`maxReplicas: 3`).
- On Windows local dev, `api/main.py` must set `WindowsSelectorEventLoopPolicy()` for `psycopg` async compatibility.

## Alternatives Considered
- **Redis for checkpoints + Cosmos DB for long-term memory:** Rejected to minimize Azure service sprawl, connection management, and cost on a single B1ms Postgres server.
