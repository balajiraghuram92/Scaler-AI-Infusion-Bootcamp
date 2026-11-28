# Pinecrest Outfitters Q&A: production RAG (code)

A question-answering API for a fictional online store. It ingests policy pages through a job queue (upload, de-duplicate, retry, dead-letter), redacts personal data, retrieves with hybrid search (vector plus BM25, fused with RRF) under access groups, reranks with an LLM, and answers with inline citations. Injection lines are stripped, every query is tenant-scoped, and each query logs a trace id, timings, tokens and cost.

Status: **offline suite run (28 Nov): 220 passed.** The live parts (PostgreSQL with pgvector, the job migration on PostgreSQL, real models, Redis or Azure services) have not been tried.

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
                        chunker, indexer; upload checks, jobs (JobRepository and the in-memory fake),
                        pg_jobs (durable PgJobStore), queue, blobs, intake, worker
  migrations/           001_ingest_jobs.sql: the durable job table (run by init-db)
    security/           injection line filter, chunk quarantine, PII redaction, Luhn and Verhoeff checksums
    retrieval/          store interface, in-memory store, pgvector table (pgvector_schema.py) and store
                        (pgvector_store.py), ACL rule, BM25, RRF, hybrid, reranker
    answer/             prompt, citation extraction, sanitize, semantic cache, result builder, HybridRanker
                        (ranking.py), RagService (service.py)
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
- A Redis or Azure Service Bus queue (ADR-005). The job table is built (28 Nov), but the queue is still in process.
- Full names and addresses redaction (DESIGN.md section 12, item 18). A light rule for names after an honorific or a label is built (28 Nov).
- Output guardrails, near-duplicate removal, the token budget and the relevance threshold (DESIGN.md section 5 scope rows 66 and 67).

## Design and phases

- `docs/DESIGN.md` for the design, the scope table from the site page (77 rows), and the open items.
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
- DESIGN.md: scope table from the site page (60 rows, extended to 77 on 27 Nov), access groups, job queue, PII and the new failure rows. Eval counts are 33 questions with 7 unanswerable.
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
- One strict xfail: the wrapped attack (open item 12). *Superseded 27 Nov: the xfail is now a passing test, see "Closed in the 27 Nov open-items pass".*

Verify on first install (from `code/`, in this order):
1. `pip install -r requirements.txt`, then `pytest tests/test_llminfo.py tests/test_cost.py` (P0).
2. `pytest tests/test_chunking.py tests/test_ingest.py tests/test_ocr.py tests/test_injection.py tests/test_pii.py tests/test_cleaning.py tests/test_page_route.py tests/test_quarantine.py` (P1). Expect no xfail (27 Nov; the wrapped attack is quarantined).
3. `pytest tests/test_bm25.py tests/test_rrf.py` (P2).
4. `pytest tests/test_tenant_isolation.py tests/test_acl.py` (P3). Needs `pgvector` and `sqlalchemy` installed, since the pgvector module is imported.
5. `pytest tests/test_citations.py tests/test_reranker.py tests/test_prompt.py` (P4).
6. `pytest tests/test_api.py tests/test_upload.py tests/test_worker.py tests/test_documents_api.py` (P6). Needs `python-multipart`.
7. `pytest tests/test_metrics_and_eval.py tests/test_migration.py` (P7), then `pytest tests/test_cache.py` (P8), then `pytest` for the full run.
8. Check the expected counts: 33 eval cases, 26 answerable, 7 unanswerable.

Remaining open items: DESIGN.md section 12, items 1 to 11 and 14, 17 (partly), 18 (names), 19 to 21.

## Closed in the 27 Nov open-items pass

Static read and write only. Nothing was run. Each item has a test that would fail without the change.

- Chunk quarantine (item 12): `app/security/quarantine.py` marks a chunk with an instruction-like line. `retrievable()` never returns it. The `quarantined` column is in `retrieval/pgvector_store.py`, and `create_schema` adds it to an old table. Tests: `tests/test_quarantine.py`, `tests/test_injection.py` (the xfail is now a passing test).
- Cache wiring (item 13): `app/answer/service.py` checks `SemanticCache` under the index version, and stores grounded answers only. `app/answer/result.py` builds the cached copy (no LLM call, cost 0, `cache_hit: true`). `app/main.py` passes `SemanticCache()`. Tests: `tests/test_answer_cache.py`.
- Document URL (item 15): `doc_url(doc_id)` in `app/ingest/loader.py`, used by `app/ingest/worker.py`. Test: `tests/test_worker.py::test_two_uploads_with_one_file_name_get_their_own_urls`.
- Digit-aware repeated-line removal (item 16): `app/ingest/cleaning.py` blanks only "Page N of M". Test: `tests/test_cleaning.py::test_numbered_lines_that_differ_only_in_a_digit_are_kept`.
- Corrupt files (item 17, partly): `app/ingest/errors.py` (`PermanentIngestError`, a `ValueError`), raised for an unreadable PDF, an unsupported type and an empty file. `IngestWorker(fail_fast_permanent=...)` defaults to False, the site's behaviour. Tests: `tests/test_worker.py` (three), `tests/test_ocr.py` (two).
- Golden set (item 18, count): 33 questions in `tests/fixtures/eval_questions.json` (26 answerable, 7 unanswerable). The names NER is still open.
- Indexer counts: `IndexReport.quarantined_chunks` (in `app/ingest/indexer.py`). Test: `tests/test_ingest.py::test_indexer_reports_counts`.

Verify on first install, the new tests (from `code/`): `pytest tests/test_quarantine.py tests/test_answer_cache.py tests/test_worker.py tests/test_cleaning.py tests/test_ocr.py`. Expect no xfail now. If `tests/test_ingest.py` fails, check that `report.quarantined_chunks` is 1 for the fixture set.

Live step, when the database exists: `ALTER TABLE rag_chunks ADD COLUMN IF NOT EXISTS quarantined BOOLEAN NOT NULL DEFAULT FALSE;` (`create_schema` runs it too).

Test run 27 Nov: 201 passed (was 14 failed, 27 errors). Fixed: missing numpy (langchain_core DeterministicFakeEmbedding needs it; added to requirements.txt), and test_quarantine.py used hit.chunk.doc_id on retrieve() which returns Chunk, so changed to chunk.doc_id.

## Closed in the 28 Nov build pass

Run offline: `pytest` from `code/` gives 220 passed (201 before, plus 19 new). Each item below has a test that would fail without the change.

- Durable job table (DESIGN section 12, item 14): `migrations/001_ingest_jobs.sql` (run by `init-db`), `app/ingest/pg_jobs.py` (`PgJobStore`), and the `JobRepository` interface in `app/ingest/jobs.py`. The in-memory `JobStore` is the test fake. `requeue_unfinished` (in `app/ingest/worker.py`) runs at start-up. Tests: `tests/test_job_store.py` (contract on both stores, the SQL columns against the ORM, and a restart that indexes the job). The SQLite file database stands in for PostgreSQL.
- Split for the 150-line bar: `app/retrieval/pgvector_schema.py` (table, `create_schema`) and `app/retrieval/pgvector_store.py` (store, 122 lines). The old imports still work because `pgvector_store.py` re-exports `ChunkRow` and `create_schema`. `app/answer/ranking.py` (`HybridRanker`) takes the retrieval half out of `app/answer/service.py` (134 lines).
- Names, light rule (item 18): `app/security/pii.py` redacts a capitalised name after Mr, Mrs, Ms, Dr, Shri or Smt, or after Name:, Customer: or Contact:. Tests: `tests/test_pii.py` (three). Full names and addresses still need NER.
- Decisions recorded in DESIGN section 12 (28 Nov, reference default, learner may change): item 17 (corrupt-file fail-fast stays off), item 19 (quarantine hides the whole chunk, golden q17 may miss), item 20 (cache policy as built).

Verify on first install (from `code/`):
1. `pytest tests/test_job_store.py tests/test_pii.py` (no PostgreSQL needed).
2. Live, later: `python -m app.main init-db` runs `migrations/001_ingest_jobs.sql` on PostgreSQL. Then `\d ingest_jobs` in `psql` should list the 12 columns and both keys.
3. Live, later: upload a file, stop the API before the worker indexes it, start it again. The job should be indexed without a second upload.

Remaining open items: DESIGN.md section 12, items 1 to 11, 18 (full names and addresses), 21 (live cache false-hit check). The queue is still in process (ADR-005). The corrupt-file default and the quarantine trade-off are the learner's to change (items 17 and 19).

