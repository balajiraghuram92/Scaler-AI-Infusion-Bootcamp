# ADR-001: PostgreSQL Flexible Server instead of SQLite on EFS

**Status:** accepted for this project. **Date:** 26 Nov 2026.

## Context

The course keeps the inventory in a SQLite file. In AWS the file sits on EFS, a network file system mounted into the container. SQLite relies on file locks. Over a network file system those locks are unreliable, and a crash mid-write can corrupt the file. Backups are manual. The learner's rule is PostgreSQL, not SQLite (`TRIP_BUDDY_HANDOFF.md`).

The course's inventory tool class (`notes/weekend-sessions-Week-1/section-02-agent-tools/03_advanced_tool_patterns.ipynb`) uses one `inventory` table with `id, name, quantity, price`. This project splits that into `products` (reference data) and `stock_movements` (a ledger), so on-hand stock is derived and cannot drift.

## Decision

Use PostgreSQL 16 on Azure Database for PostgreSQL Flexible Server (Burstable B1ms). Access it with SQLAlchemy 2.0 and psycopg v3 (`postgresql+psycopg://`). `make_engine` refuses any URL that does not start with `postgresql`. The example `DATABASE_URL` in `.env.example` and the p17 `database-url` secret both carry `sslmode=require`. Review pass (27 Nov): `make_engine` now enforces `sslmode` (`require`, `verify-ca` or `verify-full`) and refuses any URL without one. A private endpoint remains open (DESIGN section 12, item 2).

## Alternatives

| Option | Why not |
|---|---|
| SQLite on Azure Files (the course's model, moved to Azure) | SMB file locks and a single-writer assumption. Backups are still manual |
| SQLite inside the container, no volume | Data is lost on every restart. Rejected outright |
| Azure SQL Database | Works, but the learner's stack is PostgreSQL, and Trip Buddy needs pgvector later |

## Consequences

- Idle cost of about US$12.41 a month before storage and backup (pricing page as of 23 Nov 2026; verify).
- Firewall rules and TLS are set up by p17 `03-postgres.sh`. The public endpoint is a known weakness (DESIGN D10).
- The seed test needs an opt-in throwaway database (`TEST_DATABASE_URL`). The offline suite still runs without one.
- The schema is created by `create_all`. Alembic is an extra phase.
- Check the PostgreSQL version your region supports on the day, and set `PG_VERSION` in `01-env.sh` to match.
