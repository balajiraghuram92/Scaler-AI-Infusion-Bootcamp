# ADR-004: BM25 in Python, not Postgres full-text search

Status: accepted (27 Nov 2026). Not run.

## Context

The course uses PostgreSQL full-text search (`tsvector`, `ts_rank_cd`) as its keyword side. That is not BM25. The site notes this itself (Module 8: "ts_rank_cd is not exactly BM25"). Our tests must run offline, and they must show the scoring maths, so the keyword side has to run without a database.

## Decision

Implement Okapi BM25 in pure Python (`app/retrieval/bm25.py`) over the chunks that the store returns for the caller's groups and status. The index is rebuilt per request. Vector search stays in pgvector.

## Consequences

- The keyword side is testable offline (`tests/test_bm25.py`) and the maths is visible to the learner.
- The index is built from `list_chunks(tenant, groups, include_archived)`, so the access rule applies before scoring.
- Rebuild cost grows with the corpus. This is measured later, not assumed (DESIGN section 12, item 2). A per-tenant cache is open.
- We give up the database doing the keyword work. A later option is an extension such as ParadeDB `pg_search` or VectorChord-bm25 (the course names both), recorded as a new ADR if chosen.
