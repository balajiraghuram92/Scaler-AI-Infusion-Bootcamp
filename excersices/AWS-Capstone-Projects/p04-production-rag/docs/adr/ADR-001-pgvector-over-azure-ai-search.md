# ADR-001: pgvector for chunk vectors, not Azure AI Search

Status: accepted (26 Nov 2026)

## Context

The store needs vector search and keyword search, a tenant filter on every query, and a corpus of a few hundred fictional pages. Trip Buddy already runs PostgreSQL with pgvector. Azure AI Search is the managed option named in AZURE_REPLACEMENTS.md. The course for this project uses a different vector database.

## Decision

Store chunks and vectors in one PostgreSQL table with pgvector (`rag_chunks`). Keyword search runs in Python (BM25), not in the database. Access goes through the `ChunkStore` interface, so a managed search service can replace it later.

## Consequences

- One database for the app and the vectors, same as Trip Buddy. The tenant filter is an ordinary `WHERE tenant_id = ...`.
- The tenant filter comes before the vector order. With a larger corpus this can need a partial index or a tenant-partitioned table, which is an open question (DESIGN.md section 12).
- The keyword side is not in the database, so it is rebuilt per request. This is fine for hundreds of chunks and must be measured before the corpus grows.
- We give up managed ingestion, semantic ranking and built-in hybrid scoring. Azure AI Search becomes the choice when the corpus is large, ingestion is managed, or many teams share one index.
- Azure target: Azure Database for PostgreSQL Flexible Server with pgvector (AZURE_REPLACEMENTS.md, Trip Buddy row).
