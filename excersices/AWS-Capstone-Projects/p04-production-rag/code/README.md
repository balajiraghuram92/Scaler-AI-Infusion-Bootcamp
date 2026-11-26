# Pinecrest Outfitters Q&A: production RAG (code)

A question-answering API for a fictional online store. It ingests policy pages, retrieves them with hybrid search (vector plus BM25, fused with RRF), reranks them with an LLM, and answers with inline citations. Injection lines are stripped, every query is tenant-scoped, and each query logs timings, tokens and cost.

Status: **written, not run.** The offline tests have not been executed. The live parts (PostgreSQL with pgvector, real models) have not been tried.

## Layout

```
code/
  app/
    api.py            FastAPI app: GET /health, POST /ask
    main.py           composition root: env to service; CLI: init-db, ingest
    config.py         env settings and pricing (Decimal)
    schemas.py        Pydantic contracts
    tenant.py         tenant id check
    cost.py           token usage and Decimal cost
    obs.py            JSON event logs and stage timers
    core/llminfo.py   provider-agnostic get_llm / get_embeddings (fail fast)
    ingest/           loader, HTML to Markdown, PDF adapter, OCR interface, chunker, indexer
    security/         injection line filter
    retrieval/        store interface, in-memory and pgvector stores, BM25, RRF, hybrid, reranker
    answer/           prompt, citation extraction, RagService
    evaluation/       Recall@k, MRR, nDCG and the offline runner
  tests/              offline pytest suite; fakes.py has the scripted chat model
    fixtures/         8 fictional pages (pinecrest/) and 20 eval questions
  requirements.txt
  .env.example        variable names only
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

Expected coverage: chunking determinism, BM25 top hits, RRF math, metric math, tenant isolation, injection stripping, OCR failure, citations and refusal, reranker fallback, cost maths, provider fail-fast, and the HTTP contract.

## Live run (later, needs real settings)

1. Copy `.env.example` to `.env` and fill in the names listed there. Never commit `.env`.
2. Start PostgreSQL with pgvector. Set `RAG_DATABASE_URL`.
3. `python -m app.main init-db`
4. `python -m app.main ingest pinecrest tests/fixtures/pinecrest`
5. `uvicorn app.main:get_app --factory --app-dir .`
6. `curl -X POST localhost:8000/ask -H "X-Tenant-Id: pinecrest" -H "Content-Type: application/json" -d '{"question": "How many days do I have to return an item?"}'`
7. Live evaluation: `python -m app.evaluation.runner` (prints the report as JSON).

## Not tested

- The pgvector store's SQL (`retrieval/pgvector_store.py`). Offline tests check only its method signatures and primary key. The queries need a database.
- Real model calls, real embeddings, and any provider's behaviour. Offline tests use `ScriptedChatModel` and `DeterministicFakeEmbedding`.
- Real PDF files and real OCR. The PDF adapter is tested with a fake pypdf reader.
- Timeouts and retries (not built yet).
- Eval numbers. The offline eval tests check structure and maths only, not quality.
- Latency and cost targets (see `docs/DESIGN.md`, sections 2 and 11).
- Any UI. No Gradio, Streamlit or React screen is included.

## Design and phases

- `docs/DESIGN.md` for the 13-section design, `docs/PHASES.md` for the milestones, `docs/adr/` for the trade-offs.

## Review pass (26 Nov 2026)

Static read only. Nothing was run.

- `retrieval/pgvector_store.py`: primary key is (tenant_id, chunk_id), as in the in-memory store. A write can no longer replace another tenant's row.
- `evaluation/metrics.py`: a document counts once, at its first position. nDCG with repeated chunks could exceed 1.0 before this.
- `ingest/pdf_adapter.py`, `ingest/loader.py`: an injected OCR provider now reads scanned PDF pages. It was ignored before. Without a provider the adapter still raises.
- `ingest/loader.py`: a source with no text after parsing or OCR raises, and is not indexed as empty.
- `ingest/indexer.py`: the page title is cleaned like the body, since it is written into the answer prompt.
- `main.py`: loads `code/.env` before app modules are imported, so `RAG_EMBED_DIM` set in `.env` is read. The path is fixed. Image files stop the CLI ingest instead of being skipped.
- Tests added or changed: metrics on repeated chunks (with hand-worked values), PDF and empty-OCR cases (fake pypdf), forged title, store signatures for both stores, pgvector primary key.
- DESIGN.md: NF3 and NF5 wording, section 7 key, section 8 title cleaning, section 9 rows, open issues 7 to 11 in section 12.

Open issues: DESIGN.md section 12, items 7 to 11.
