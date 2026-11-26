# Phases: Production RAG (Pinecrest Outfitters)

Each phase ends with something runnable and covered by offline tests. Rows marked **(extra)** are not in Trip Buddy. Commands are run by the learner, not by the code writer.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| P0 Scaffold and contracts | Package layout, Pydantic models (`schemas.py`), settings (`config.py`), fail-fast provider factories (`core/llminfo.py`), test harness (`conftest.py`, `fakes.py`, `pytest.ini`) | `pytest tests/test_llminfo.py tests/test_cost.py` passes offline. Missing provider settings raise `ValueError` that names the variable. | Pydantic v2 contracts, fail-fast config, fakes that keep the real code path | 4 h |
| P1 Ingestion and chunking **(extra: OCR interface, heading chunker)** | `loader.py`, `html_markdown.py`, `pdf_adapter.py`, `ocr.py`, `chunking.py`, `indexer.py` | `pytest tests/test_chunking.py tests/test_ingest.py tests/test_ocr.py` passes. Chunk ids are the same on every run. A scanned file with no OCR raises `OcrNotConfiguredError`. | Heading-aware splitting, overlap, deterministic hashing, interface default that fails loudly | 6 h |
| P2 Keyword search **(extra: pure-Python BM25)** | `bm25.py`, `rrf.py` | `pytest tests/test_bm25.py tests/test_rrf.py` passes. The right page ranks first for 8 fixed queries. RRF arithmetic matches the hand-worked values. | BM25 terms (TF, IDF, length norm), RRF with `k = 60`, deterministic ties | 4 h |
| P3 Hybrid retrieval and tenant store | `store.py`, `memory_store.py`, `pgvector_store.py`, `hybrid.py`, `RagService.retrieve` | `pytest tests/test_tenant_isolation.py` passes with the in-memory store. A live check with pgvector returns the same top hit for 3 questions (live, later). | Protocol interfaces, tenant as a required argument, pgvector cosine distance | 5 h |
| P4 Reranker and cited answers **(extra)** | `reranker.py`, `prompt.py`, `citations.py`, `service.py` (`ask`) | `pytest tests/test_citations.py tests/test_reranker.py` passes. A bad reranker reply falls back and logs. An answer with no valid `[S#]` is refused. | LLM-as-reranker with JSON output, citation checking, refusal as a valid answer | 6 h |
| P5 Security **(extra: injection, untrusted sources)** | `security/injection.py`, sanitize in ingest and in `ask` | `pytest tests/test_injection.py` passes. The planted injection line is absent from every reranker and answer prompt. The log has `injection_line_stripped`. | Prompt injection, defence in depth, untrusted-data labelling | 4 h |
| P6 API and observability **(extra: JSON logs, Decimal cost)** | `api.py`, `obs.py`, `cost.py`, `main.py` | `pytest tests/test_api.py tests/test_cost.py` passes. `POST /ask` without the tenant header returns 400. `cost_usd` is a string and equals the Decimal arithmetic. | FastAPI dependencies, structured logging, Decimal rounding, per-stage timers | 5 h |
| P7 Evaluation **(extra: nDCG, 20-question fixture)** | `evaluation/metrics.py`, `evaluation/runner.py`, `tests/fixtures/eval_questions.json` | `pytest tests/test_metrics_and_eval.py` passes, including the tiny known case (nDCG@3 = 0.91972). Live Recall@3 is measured and written in the docs (live, later). | Recall@k, MRR, nDCG, oracle and empty baselines, offline vs live evals | 4 h |
| P8 Ship and retro **(extra: deploy, timeout and retry, cache)** | Dockerfile and deploy files under `code/deploy/` if hosting is wanted; per-tenant keyword cache; provider timeout and retry; live E2E run; ADR review | Live run: Recall@3 at least 0.85, p95 under 3 s, cost under US$0.01 per query, all measured and logged. Retro lists what broke and what changed. | Latency budgets, retries with timeouts, cache invalidation, measurement and retro | 8 h |

## Notes

- The learner runs every command. The code was written without running it.
- Live rows (P3 pgvector check, P7 Recall@3, P8 E2E) need PostgreSQL with pgvector and real model settings in `code/.env`.
- If a phase fails its test, fix the code, then rerun only that phase's tests before moving on.
