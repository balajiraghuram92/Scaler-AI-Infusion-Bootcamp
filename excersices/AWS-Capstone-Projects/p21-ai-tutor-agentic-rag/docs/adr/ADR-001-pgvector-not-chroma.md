# ADR-001: PostgreSQL with pgvector instead of ChromaDB

Status: accepted (26 Nov 2026). Course step replaced.

Site scope (27 Nov 2026): the site's ChromaDB step is replaced the same way. The docs tutor stores its vectors in a `doc_chunks` table (search/pg_docs.py); its keyword side is BM25 in memory (ADR-006), not Postgres full-text.

## Context

The course uses ChromaDB as a local vector store. This tutor needs three kinds of data in one place: lesson chunks (shared), per-user notes (private, filtered by `owner_id`), and chat threads (checkpointed by LangGraph). The learner already runs PostgreSQL with pgvector for Trip Buddy, and the learner's Azure path is Azure Database for PostgreSQL Flexible Server.

## Decision

Store chunks and notes in one PostgreSQL table, `tutor_chunks`, with a `vector(768)` column and a generated `tsvector` column. Keyword and vector search are both SQL queries. Every query filters on `owner_id`.

## Alternatives

| Option | Why not |
|---|---|
| ChromaDB (course) | A second database to run and back up. Per-user filtering is a metadata filter that the app must remember to apply. Not on the learner's Azure path. |
| Azure AI Search | Managed hybrid search, but a second service to pay for and secure. Worth it for enterprise scale or managed ingestion (AZURE_REPLACEMENTS.md). Not needed for a corpus of this size. |
| FAISS in memory | No persistence and no owner filter. Fine for a notebook, not for a service. |

## Consequences

- Good: one backup, one connection string, one place to test the owner filter (`WHERE owner_id IS NULL OR owner_id = :user_id`).
- Good: the same SQL works on local PostgreSQL 18 with pgvector and on Azure.
- Cost: the learner owns the index tuning. Exact search is fine at this size; an HNSW index (`USING hnsw (embedding vector_cosine_ops)`) is the next step when the corpus grows.
- Cost: the keyword side uses PostgreSQL full-text search (`english` config), so the stemming rules differ from the Python tokenizer used for grading. The grade uses the Python tokenizer on purpose (ADR-003).
- Cost (v1): chat threads are not in this database yet. They use LangGraph's in-memory `MemorySaver`, so the one-database claim covers chunks and notes until phase 9 adds the Postgres checkpointer (DESIGN section 12, item 1).

## When to revisit

- The corpus passes about 50,000 chunks, or p95 vector search passes 100 ms with an index.
- Managed ingestion from SharePoint or Blob Storage becomes a requirement. Then move to Azure AI Search and keep the `TutorStore` protocol as the seam.
