# ADR-003: Hybrid RRF Retrieval (`pgvector` + FTS) Inside PostgreSQL

**Status:** Accepted

## Context
Travel queries combine semantic intent (*"quiet honeymoon beach away from crowds"*) with exact entities (*"Atal Tunnel"*, *"IRCTC"*, *"Kalhatti 36"*). Dense vector search alone misses rare keywords; full-text search alone misses paraphrases.

## Decision
Keep retrieval in PostgreSQL (`api/bots/trip_buddy/rag.py`) combining `pgvector` HNSW cosine distance (`<=>`) and PostgreSQL `tsvector` GIN full-text ranking via Reciprocal Rank Fusion (`1 / (60 + rank)`), with SQL `place_id` / `user_id` filtering and batch `FOR UPDATE SKIP LOCKED` ingestion.

## Consequences
- Zero extra search cluster cost (~₹0 extra when Postgres is already running) and ACID consistency with relational tables (`places`, `stays`, `bookings`).
- Must set `hnsw.iterative_scan = relaxed_order` (pgvector 0.8+) or exact scan on small filtered per-user tables so `WHERE user_id = ...` never yields empty results under HNSW `ef_search`.

## Alternatives Considered
- **Azure AI Search / Qdrant:** Stronger for multi-million-doc enterprise SharePoint/PDF pipelines, but overkill and extra cost for Trip Buddy's <100-doc corpus.
