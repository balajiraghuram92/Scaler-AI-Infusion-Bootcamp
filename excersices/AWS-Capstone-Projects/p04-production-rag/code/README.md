# Pinecrest Outfitters Q&A: production RAG (code)

A question-answering API for a fictional online store. It ingests policy pages through a job queue (upload, de-duplicate, retry, dead-letter), redacts personal data, retrieves with hybrid search (vector plus BM25, fused with RRF) under access groups, reranks with an LLM, and answers with inline citations. Injection lines are stripped, every query is tenant-scoped, and each query logs a trace id, timings, tokens and cost.

Status: **written, not run.** The offline tests have not been executed. The live parts (PostgreSQL with pgvector, real models, Redis or Azure services) have not been tried.

## Layout

```
code/
  app/
    api.py              FastAPI app: GET /health, POST /ask (X-Tenant-Id, X-Groups)
    api_documents.py    POST /documents, GET and DELETE /documents/{doc_id}
    main.py             composition root: env to service; starts the worker thread; CLI: init-db, ingest
    config.py           env settings, embedding model name, blob folder, pricing (Decimal)
    schemas.py          Pydantic contracts (access and status on documents and chunks, trace_id on answers)
    access.py           access groups: parse_groups (caller), parse_access (document)
    tenant.py           tenant id check
    cost.py             token usage and Decimal cost
    obs.py              JSON event logs and stage timers
    core/llminfo.py     provider-agnostic get_llm / get_embeddings (fail fast)
    ingest/             loader, HTML to Markdown, PDF adapter, OCR interface, page routing, cleaning,
                        chunker, indexer; upload checks, jobs, queue, blobs, intake, worker
    security/           injection line filter, PII redaction, Luhn and Verhoeff checksums
    retrieval/          store interface, in-memory and pgvector stores, ACL rule, BM25, RRF, hybrid, reranker
    answer/             prompt, citation extraction, sanitize, semantic cache, RagService
    evaluation/         Recall@k, precision@k, MRR, nDCG, context precision, refusal accuracy,
                        the offline runner, the cutover gate
  tests/                offline pytest suite; fakes.py has the scripted chat model
    fixtures/           8 fictional pages (pinecrest/), 33 eval questions, 1 attack sample (attacks/)
  requirements.txt
  .env.example          variable names only
  pytest.ini
```

## Setup (learner runs these)

```bash
cd code
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests (no network, no database)

```bash
cd code
pytest
```

Expected coverage: chunking determinism, BM25 top hits, RRF math, metric math (including context precision and refusal accuracy), tenant and group isolation, archived versions, injection stripping, PII with check digits, cleaning, page routing, OCR failure, citations and refusal, prompt escaping, reranker fallback, cost maths, provider fail-fast, upload checks, the job state machine with retries and dead-letter, the document HTTP contract, the semantic cache, and the cutover gate.

Phase-by-phase: see the verify matrix in `docs/STAGES.md`. A phase's test files collect before later phases exist.

## Live run (later, needs real settings)

1. Copy `.env.example` to `.env` and fill in the names listed there. Never commit `.env`.
2. Start PostgreSQL with pgvector. Set `RAG_DATABASE_URL`, `EMBED_MODEL`.
3. `python -m app.main init-db`
4. `python -m app.main ingest pinecrest tests/fixtures/pinecrest`
5. `uvicorn app.main:get_app --factory --app-dir .` (one process only: the job queue is in memory, ADR-005)
6. Upload: `curl -X POST localhost:8000/documents -H "X-Tenant-Id: pinecrest" -F "file=@tests/fixtures/pinecrest/shipping.html" -F "access=public"`
7. Ask: `curl -X POST localhost:8000/ask -H "X-Tenant-Id: pinecrest" -H "Content-Type: application/json" -d '{"question": "How many days do I have to return an item?"}'`
8. Live evaluation: `python -m app.evaluation.runner` (prints the report as JSON).

## Not tested

- The pgvector store's SQL (`retrieval/pgvector_store.py`). Offline tests check only its method signatures and primary key. The queries, the access overlap and the replace transaction need a database.
- Real model calls, real embeddings, and any provider's behaviour. Offline tests use `ScriptedChatModel` and `DeterministicFakeEmbedding`.
- Real PDF files and real OCR. The PDF adapter is tested with a fake pypdf reader.
- Redis, Docker Compose, Azure Blob and Azure Service Bus. None is used; ADR-005 says what replaces what.
- Timeouts and provider retries (not built yet).
- Eval numbers. The offline tests check structure and maths only, not quality.
- Latency and cost targets (see `docs/DESIGN.md`, sections 2 and 11).
- Any UI. No Gradio, Streamlit or React screen is included.

## Reference code not written

These items are design and phase rows with a stage in STAGES.md. No code exists for them yet:

- Semantic, LLM-based, parent-child and late chunking; contextual retrieval with an LLM (P9).
- Multi-query, HyDE, self-query and conversation rewriting (P9).
- Cross-encoder reranker and the token budget with edge ordering (P9).
- Agentic RAG, text-to-SQL, orders-API tools, multimodal captions, GraphRAG (P9).
- The VLM call for escalated pages, and block-level routing of tables and logos (P1 decision exists).
- The CLI scripts from the course (`ingest_samples.py`, `ask.py`), Docker Compose, and the CI gate.
- The embedding backfill and column swap for a model migration (the cutover decision exists in `evaluation/migration.py`).
- Chunk quarantine (open item 12 in DESIGN.md).

## Design and phases

- `docs/DESIGN.md` for the design, the scope table from the site page (60 rows), and the open items.
- `docs/PHASES.md` for the milestones, `docs/STAGES.md` for the tutoring stages, `docs/adr/` for the trade-offs (ADR-001 to ADR-007).

## Review pass (26 Nov 2026)

Static read only. Nothing was run.

- `retrieval/pgvector_store.py`: primary key is (tenant_id, chunk_id), as in the in-memory store.
- `evaluation/metrics.py`: a document counts once, at its first position.
- `ingest/pdf_adapter.py`, `ingest/loader.py`: an injected OCR provider reads scanned PDF pages; a source with no text raises.
- `ingest/indexer.py`: the page title is cleaned like the body.
- `main.py`: loads `code/.env` before app modules are imported.
- DESIGN.md: NF3 and NF5 wording, section 7 key, section 8 title cleaning, section 9 rows, open issues.

## Fix pass (27 Nov 2026)

Static read and write only. Nothing was run.

Scope and design:
- DESIGN.md: scope table from the site page (60 rows), access groups, job queue, PII and the new failure rows. Eval counts are 33 questions with 7 unanswerable.
- ADR-004 (BM25 in Python), ADR-005 (in-process queue and local blobs), ADR-006 (OCR interface, Azure Document Intelligence as the target), ADR-007 (Pinecrest corpus kept, our own 33 questions).
- PHASES.md: rewritten to P0 to P9 so that imports run from the first phase upward.

Code changes:
- `app/access.py`, `app/retrieval/acl.py`: access groups and archived versions, enforced in both stores before scoring. `X-Groups` header on `/ask`. Store reads take `groups` with no default.
- `app/retrieval/memory_store.py`, `pgvector_store.py`: `replace_document` (one transaction) and `delete_document` replace `upsert`. Each vector records its `embedding_model`, and search filters on it. Fixes stale chunks after re-ingest.
- `app/answer/prompt.py`: the source title is escaped with `html.escape`.
- `app/answer/service.py`: takes `embedding_model`, `groups` and `include_archived`; returns `trace_id`. Sanitize moved to `app/answer/sanitize.py`.
- `app/security/pii.py`, `checksums.py`: redaction before chunking, with Luhn for cards and Verhoeff for Aadhaar.
- `app/ingest/cleaning.py`: NFKC, hyphen joins, one rupee form, page footers, repeated-line removal, CSV rows.
- `app/ingest/page_route.py`: page routing and the VLM decision.
- `app/ingest/upload.py`, `jobs.py`, `queue.py`, `blobs.py`, `intake.py`, `worker.py`, and `app/api_documents.py`: upload, status, delete, back-off retries, dead-letter, de-duplication, priorities.
- `app/answer/cache.py`: semantic cache scoped by tenant, groups and index version.
- `app/evaluation/metrics.py`, `runner.py`, `migration.py`: context precision, precision@k, refusal accuracy, unanswerable cases, cutover gate.
- `app/config.py`, `main.py`: embedding model name, blob folder, worker thread, groups.
- Import order: `tests/fakes.py` imports the service and reranker inside `make_service`; `tests/conftest.py` imports later modules inside fixtures.
- `requirements.txt` adds `python-multipart`; `.env.example` adds `RAG_BLOB_DIR`.

Tests:
- New: `test_pii.py`, `test_cleaning.py`, `test_page_route.py`, `test_acl.py`, `test_prompt.py`, `test_upload.py`, `test_worker.py`, `test_documents_api.py`, `test_cache.py`, `test_migration.py`.
- Updated: `test_ingest.py`, `test_injection.py`, `test_tenant_isolation.py`, `test_metrics_and_eval.py` (33 questions), `test_api.py`.
- One strict xfail: the wrapped attack (open item 12).

Verify on first install (from `code/`, in this order):
1. `pip install -r requirements.txt`, then `pytest tests/test_llminfo.py tests/test_cost.py` (P0).
2. `pytest tests/test_chunking.py tests/test_ingest.py tests/test_ocr.py tests/test_injection.py tests/test_pii.py tests/test_cleaning.py tests/test_page_route.py` (P1). Expect one xfail.
3. `pytest tests/test_bm25.py tests/test_rrf.py` (P2).
4. `pytest tests/test_tenant_isolation.py tests/test_acl.py` (P3). Needs `pgvector` and `sqlalchemy` installed, since the pgvector module is imported.
5. `pytest tests/test_citations.py tests/test_reranker.py tests/test_prompt.py` (P4).
6. `pytest tests/test_api.py tests/test_upload.py tests/test_worker.py tests/test_documents_api.py` (P6). Needs `python-multipart`.
7. `pytest tests/test_metrics_and_eval.py tests/test_migration.py` (P7), then `pytest tests/test_cache.py` (P8), then `pytest` for the full run.
8. Check the expected counts: 33 eval cases, 26 answerable, 7 unanswerable.

Remaining open items: DESIGN.md section 12, items 1 to 18.
