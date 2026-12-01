# Architecture Decision Records (Trip Buddy)

Concise ADRs capturing key design decisions, trade-offs, and alternatives rejected in Trip Buddy (`Practice/`).

| # | Decision | Status | File |
| :--- | :--- | :--- | :--- |
| 001 | LangGraph `interrupt()` for Human-in-the-Loop Approval | Accepted | [001-langgraph-interrupt-for-human-approval.md](./001-langgraph-interrupt-for-human-approval.md) |
| 002 | Single PostgreSQL Pool for `AsyncPostgresSaver` & `AsyncPostgresStore` | Accepted | [002-postgres-checkpointer-and-store.md](./002-postgres-checkpointer-and-store.md) |
| 003 | Hybrid RRF Retrieval (`pgvector` + FTS) Inside PostgreSQL | Accepted | [003-hybrid-rrf-retrieval-in-pgvector.md](./003-hybrid-rrf-retrieval-in-pgvector.md) |
| 004 | Deterministic Python Cost Maths (`trip_cost`) Outside the LLM | Accepted | [004-deterministic-money-maths.md](./004-deterministic-money-maths.md) |
| 005 | Separate A2A Booking Agent + DB-Enforced Idempotency (`payload_hash`) | Accepted | [005-a2a-booking-agent-and-idempotency.md](./005-a2a-booking-agent-and-idempotency.md) |
| 006 | MCP Tool Server with Client Allow-List & Streamable HTTP Bearer Auth | Accepted | [006-mcp-tool-server-and-allow-list.md](./006-mcp-tool-server-and-allow-list.md) |
