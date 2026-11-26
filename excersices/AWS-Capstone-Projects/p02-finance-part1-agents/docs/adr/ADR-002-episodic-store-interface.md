# ADR-002: Episodic memory behind a store interface, in-memory for Part 1

**Status:** accepted, 26 Nov 2026

## Context
Episodic notes must be per user (`user_id`). The course design used SQLite and ChromaDB. Trip Buddy uses PostgreSQL with pgvector and LangGraph's `BaseStore`. Part 1 must run and test offline with no database.

## Options
1. In-memory dict inside the graph: simplest, but the graph then knows the storage and tests cannot swap it.
2. Postgres now with pgvector: matches Trip Buddy, but adds a database to the offline tests and a schema to maintain before the memory design is proven.
3. **A small `EpisodicStore` protocol** (`put(user_id, note)`, `recent(user_id, limit)`) with `InMemoryEpisodicStore` now and a Postgres implementation later.

## Decision
Option 3. Every method takes `user_id` as a required argument. There is no method that reads all users. The graph receives the store through its build function, `build_graph(store=...)`, so tests pass the in-memory store and a later phase passes a Postgres one.

## Consequences
- Offline isolation test: two user_ids, one note each, zero leaks.
- Restart loses notes. This is expected for Part 1 and listed in the README.
- Semantic recall (embeddings) is not in Part 1. `recent()` returns the latest notes for the user. Adding `search(user_id, query)` with pgvector is the planned extension, filtered by `user_id` before ranking (the Trip Buddy pattern).
