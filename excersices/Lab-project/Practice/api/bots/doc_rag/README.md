# `doc-rag` (Port of P04 Production RAG)

Hybrid retrieval RAG bot using **PostgreSQL + pgvector cosine + Postgres `TSVECTOR` full-text search** fused with **RRF**, LLM reranking, prompt-injection stripping/quarantine, PII redaction (Luhn + Verhoeff), tenant/ACL scoping by authenticated `user_id`, Decimal cost tracking, and `POST /admin/ingest`.

## Patch points
- `PATCH-POINT SA1-a` (`chunking.py`): `DEFAULT_MAX_CHARS` and `DEFAULT_OVERLAP`.
- `PATCH-POINT SA1-b` (`retrieval.py`): `rrf_fuse` scoring function.
- `PATCH-POINT SA1-c` (`service.py`): fail-closed `"no citation -> refuse"` check.
