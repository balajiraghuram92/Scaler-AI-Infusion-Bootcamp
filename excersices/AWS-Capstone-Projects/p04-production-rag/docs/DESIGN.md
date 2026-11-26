# Production RAG: Pinecrest Outfitters Q&A (fictional store)

Status: written 26 Nov 2026. The code is written but **not run**. Targets below are design targets until the live tests in PHASES.md are done.

## 1. Problem framing

A fictional online store, Pinecrest Outfitters, wants a Q&A assistant for its policy and product pages (returns, shipping, sizing, care, warranty, loyalty, store hours, community FAQ). Customers ask in plain language and need a short answer with links to the source page. The product owner asks for three things: the answer must be grounded in the store's own documents, it must be safe against instructions hidden in those documents, and it must be measurable (quality, cost, latency) before it is trusted.

A good result: a correct answer in one or two sentences, each claim cited to a page, a refusal with no citation when the pages do not answer, and a per-query log that shows where time and money went.

## 2. Requirements

**Functional**

- F1. Ingest Markdown and HTML pages per tenant. PDF through an optional adapter. Images and scanned pages through an OCR interface.
- F2. Split pages by heading into chunks with overlap. Chunk ids are deterministic.
- F3. Hybrid retrieval: vector search and BM25 keyword search, fused with Reciprocal Rank Fusion (RRF).
- F4. Rerank the fused candidates with an LLM reranker. The default implementation uses `get_llm`.
- F5. Answer with inline citations (`[S1]`). Drop markers that name no source. Refuse when no valid citation exists.
- F6. Treat retrieved text as untrusted data. Strip lines that give instructions, and log each one.
- F7. Filter every store query by tenant. Tenant comes from the `X-Tenant-Id` header only.
- F8. `POST /ask` returns JSON with the answer, citations, stage timings, token counts and cost.
- F9. Offline evaluation: Recall@k, MRR and nDCG@k on a 20-question fictional fixture.

**Non-functional (targets; each is measured in a later phase)**

- NF1. Latency: p95 of `/ask` under 3.0 s, with the LLM calls included. Per-stage timings are logged.
- NF2. Cost: at most US$0.01 per query on the example price in section 11. Cost uses Decimal, rounded to 6 places.
- NF3. Quality: Recall@3 at least 0.85 on the 20-question set. Every answer is either cited or refused. A citation is checked for existence, not for faithfulness, which is measured live (section 10). *Review pass, 26 Nov: wording only; the target is unchanged.*
- NF4. Security: no query can read another tenant's chunks. Injection lines never reach a model prompt.
- NF5. Data retention: logs hold the question length, not the question text. The only page text in logs is an instruction-like line that was stripped, kept for audit. Chunk text is stored only in the vector database, and no secret is logged. *Review pass, 26 Nov: the stripped-line logging was already in the code; this line now says so.*
- NF6. Test: the offline suite runs with no network and no database. Live tests are listed separately.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| `core/llminfo.py` fail-fast factories with `ValueError` | **changed** | Provider switch by `LLM_PROVIDER` / `EMBED_PROVIDER`. Provider packages are imported only inside each branch. |
| `bots/trip_buddy/rag.py` pgvector table and cosine search | **changed** | Generic `rag_chunks` table with `tenant_id` on every query. |
| `rag.py` RRF with `RRF_K = 60` | **changed** | Pure function `rrf_fuse`, with duplicates counted once and deterministic ties. |
| `rag.py` Postgres `tsvector` keyword search | **replaced** | BM25 in pure Python (`retrieval/bm25.py`), so the keyword side runs without Postgres and is easy to test. |
| `eval_rag.py` Recall@3 and MRR@3 | **changed** | Adds nDCG@k and a runner over a fixture file. Runs offline with an oracle and an in-memory store. |
| `graph.py` `async` nodes with `asyncio.to_thread` | **not reused** | This pipeline is linear, so a plain service class is enough. See the decision table. |
| Batched `ingest_pending_tips` with `skip_locked` | **new here** | The indexer is a plain function. Locking is a later phase (PHASES P8). |
| Approval payload hash, `hmac.compare_digest` | **not used** | No side-effecting action in this project. |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Vector store | Azure AI Search; Chroma; FAISS | PostgreSQL with pgvector | One database, same as Trip Buddy. Tenant filter is plain SQL. ADR-001. |
| Keyword search | Postgres `tsvector`; Azure AI Search; BM25 library | BM25 in Python, over the tenant's chunks | Works offline in tests and shows the maths. Rebuilt per request, which is fine at this size. |
| Fusion | Weighted score sum; learned fusion | RRF, k = 60 | No score normalisation, and it is one line of maths to test. |
| Reranker | Cross-encoder model; LLM JSON order | LLM returns JSON labels; falls back to RRF order on bad output | No extra model to host. Bad output degrades instead of failing. ADR-002. |
| Tenant | Path parameter; JWT claim; header | `X-Tenant-Id` header, validated by regex, required on every store call | Auth is out of scope for v1. Store methods have no default for `tenant_id`. ADR-003. |
| Citations | Structured tool output; inline markers | Inline `[S#]` markers, checked against the source list | Simple, and easy to check in code. Unknown markers are removed. |
| Injection defence | Classifier model; strip and label | Regex strip of instruction-like lines, plus untrusted tags in the prompt | Cheap and deterministic. A classifier can be added later as a second layer. ADR-003. |
| Chunking | Fixed token windows; sentence splitter | Heading-aware sections, then character windows broken on spaces, with overlap | Keeps a policy heading with its text. No tokenizer dependency. |
| OCR | Silent empty text; a bundled engine | Interface with a default that raises `OcrNotConfiguredError` | No silent data loss. Azure Document Intelligence is the later option (AZURE_REPLACEMENTS.md). |
| Token counts | Provider usage only | Provider `usage_metadata` when present, else a labelled word-count estimate | Tests can run with fakes. The output says `token_source`. |
| Eval scope | Full RAG judge in CI | Retrieval metrics offline; answer faithfulness live | Retrieval metrics are deterministic. Faithfulness needs a model and a human rubric. |

## 5. Architecture

```mermaid
flowchart LR
  subgraph Ingest
    F[Pages: md, html, pdf, image] --> L[loader]
    L --> S1[sanitize lines]
    S1 --> C[heading chunker]
    C --> E1[embed]
    E1 --> DB[(rag_chunks in pgvector)]
  end
  subgraph Ask
    REQ[POST /ask + X-Tenant-Id] --> SVC[RagService]
    SVC --> EQ[embed question]
    EQ --> VS[vector search, tenant filter]
    SVC --> BM[BM25 over tenant chunks]
    VS --> RRF[RRF fuse]
    BM --> RRF
    RRF --> S2[sanitize lines]
    S2 --> RR[LLM reranker]
    RR --> GEN[answer LLM, untrusted sources]
    GEN --> CIT[citation check]
    CIT --> REQ
  end
  DB -.-> VS
  DB -.-> BM
```

Components (one responsibility each, all under `code/app/`):

- `ingest/`: `loader.py` (suffix dispatch), `html_markdown.py`, `pdf_adapter.py`, `ocr.py`, `chunking.py`, `indexer.py`.
- `security/injection.py`: instruction-line detection and stripping.
- `retrieval/`: `store.py` (interface), `memory_store.py`, `pgvector_store.py`, `bm25.py`, `rrf.py`, `hybrid.py`, `reranker.py`.
- `answer/`: `prompt.py`, `citations.py`, `service.py` (the orchestrator).
- `evaluation/`: `metrics.py`, `runner.py`.
- Shared: `schemas.py`, `config.py`, `cost.py`, `obs.py`, `tenant.py`, `core/llminfo.py`.
- Edges: `api.py` (FastAPI routes) and `main.py` (composition root, the only place that reads real environment settings).

## 6. State and contracts

Pydantic v2 models in `app/schemas.py`:

- `SourceDoc(tenant_id, doc_id, title, url, markdown)`
- `Chunk(chunk_id, tenant_id, doc_id, title, url, heading_path, ordinal, text)`
- `Hit(chunk, score)`
- `Citation(source_label, chunk_id, doc_id, title, url)`
- `AskRequest(question 3-500 chars, top_k 1-5)`
- `AnswerResult(answer, grounded, citations, candidates, injection_lines_stripped, reranker_fallback, tokens_in, tokens_out, token_source, cost_usd, stage_ms)`

Example response (fictional values):

```json
{
  "answer": "Items can be returned within 30 days of delivery [S1].",
  "grounded": true,
  "citations": [{"source_label": "S1", "chunk_id": "3f9a...", "doc_id": "returns-policy",
                 "title": "Returns policy (fictional)", "url": "https://pinecrest.example/help/returns-policy"}],
  "candidates": 10, "injection_lines_stripped": 0, "reranker_fallback": false,
  "tokens_in": 1480, "tokens_out": 42, "token_source": "provider",
  "cost_usd": "0.005070", "stage_ms": {"embed_query": 120.4, "rerank": 690.2, "generate": 910.7}
}
```

Log event `ask_completed` (JSON, one line): tenant id, question length, grounded, counts, token source, cost, stage timings. The question text is not logged.

## 7. Data and memory

| Data | Where | Read by |
|---|---|---|
| Chunks and vectors | `rag_chunks` table (pgvector), primary key (`tenant_id`, `chunk_id`) | `list_chunks(tenant)`, `vector_search(tenant, vector, k)` |
| Keyword index | Built in memory from `list_chunks(tenant)` for each request | `Bm25Index(...).search` |
| Source pages | `code/tests/fixtures/pinecrest/` for tests; a real corpus is loaded from a folder | `load_document` |
| Eval questions | `code/tests/fixtures/eval_questions.json` (20 rows) | `load_cases` |

- The tenant filter sits in the store. Every method takes `tenant_id` with no default, and `check_tenant_id` runs before any query.
- `chunk_id` hashes the tenant, so the same page in two tenants gets two chunk ids. The primary key is (`tenant_id`, `chunk_id`), so a write can never replace another tenant's row, even when a chunk id repeats. *Review pass, 26 Nov: the key was `chunk_id` alone before; it now matches the in-memory store.*
- There is no per-user memory in v1. Conversation memory is out of scope.
- The keyword index is not cached, so it always matches the stored chunks. Caching per tenant and version is an extra phase (PHASES P8).

## 8. Security and isolation

- **Tenant:** taken only from the `X-Tenant-Id` header, validated by regex. The LLM never chooses a tenant, and the request body has no tenant field.
- **Injection:** retrieved text is cleaned twice. Ingest removes instruction-like lines from pages. Answer time removes them again from candidates, before the reranker. Each removal is logged. The page title is cleaned the same way at ingest, because it is also written into the prompt. Sources are wrapped as `untrusted="true"` and the rules say to ignore instructions inside them.
- **Forged tags:** a line containing `<source` or `</source` is stripped, so a page cannot close our wrapper.
- **Citations:** the model can only cite labels we gave it. Unknown labels are removed.
- **OCR and PDF:** they fail closed. A scanned page raises instead of being indexed as empty text.
- **Secrets:** only variable names live in `.env.example`. `load_dotenv` runs in `main.py` only. No value is printed.
- **Refusal:** no valid citation means the answer is replaced with the refusal sentence.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Reranker returns bad JSON or no valid label (unknown labels are dropped) | Keep RRF order, set `reranker_fallback=true`, log `reranker_fallback` | `test_reranker.py::test_bad_output_falls_back_to_rrf_order_and_logs` |
| Nothing retrieved (empty tenant or no match) | Refuse with no LLM call, `token_source=none` | `test_tenant_isolation.py::test_empty_tenant_refuses_without_calling_any_model` |
| Model cites a label that does not exist | Remove the marker. If no valid marker is left, refuse | `test_citations.py::test_answer_citing_only_unknown_labels_is_refused` |
| Cross-tenant read | Store signature requires tenant, and every query filters on it | `test_tenant_isolation.py` (signatures, primary key, cross-tenant reads) |
| Injection in a page or title | Strip at ingest and at answer time, log each line | `test_injection.py` (ingest, answer, forged title) |
| Scanned file with no OCR configured | Raise `OcrNotConfiguredError`, for images and PDF pages | `test_ocr.py::test_loading_an_image_without_ocr_fails`; `test_ocr.py::test_pdf_page_without_text_and_without_ocr_raises` |
| Empty text after parse or OCR | Raise `ValueError`, never index an empty document | `test_ocr.py::test_empty_ocr_output_is_never_indexed` |

*Review pass, 26 Nov: the test counts in the cross-tenant and injection rows were wrong (4 and 3). They now name the cases instead of counting.*
| Vector size differs from the table | Store refuses the write | **Untested.** Code path exists in `pgvector_store.py` and `memory_store.py`. |
| Provider down or slow | Exception propagates, request fails with 500. No retry or timeout yet | **Untested.** Phase P8 adds timeout and retry. |
| Token usage missing from provider | Estimate by word count, labelled `token_source=estimate` | `test_cost.py::test_invoke_with_usage_estimates_when_the_model_reports_none` |
| Money drift (floats) | Decimal arithmetic, rounded half-up to 6 places | `test_cost.py::test_cost_is_an_exact_decimal` |
| Double click or retry on `/ask` | Read-only, no writes, so repeats are safe | **Untested** (by design: no side effects) |
| Restart | Chunks are durable in pgvector. The keyword index is rebuilt per request | **Untested live.** |

## 10. Evaluation plan

**Offline (pytest, runs now):**

- Chunking: deterministic ids, heading paths, overlap continuity.
- BM25: the right page ranks first for 8 fixed queries.
- RRF: exact arithmetic, ordering, duplicate handling.
- Metrics: a tiny known case (`recall@1 = 0.5`, `MRR = 1.0`, `nDCG@3 = 0.91972`) and the runner's oracle and empty-retriever cases.
- Isolation, injection, OCR, citations, reranker fallback, cost and API shape.

**Live (later, needs pgvector and a real model):**

- Recall@1, Recall@3, MRR and nDCG@3 on the 20 questions, for keyword only, vector only and hybrid. Target: Recall@3 of at least 0.85 for hybrid.
- Faithfulness: review 20 answers by hand. Each claim must be supported by the cited source. Target: no unsupported claim.
- Refusal: add 5 out-of-scope questions. Target: all 5 refused.
- Latency and cost per query over 50 runs: p50, p95, tokens and ₹ or $ per query.

## 11. Cost and latency budget

Calls per `/ask` with `top_k = 3` and 10 candidates:

| Call | Input tokens (estimate) | Output tokens (estimate) |
|---|---|---|
| Embed question | about 30 | none |
| LLM rerank (10 candidates, 400 chars each, rules) | about 1,500 | about 60 |
| LLM answer (3 sources, 600 chars each, rules) | about 800 | about 120 |

Example price for the arithmetic only: US$3 per million input tokens and US$15 per million output tokens. Check the current price list before using it.

- Cost per query: (2,300 × 3 + 180 × 15) / 1,000,000 = US$0.0096, under the US$0.01 target. The embedding call is small and not counted.
- Latency budget (targets): embed 150 ms, vector and BM25 under 50 ms, rerank 800 ms, answer 1,200 ms, overhead 100 ms. The sum is about 2.3 s, under the 3.0 s p95 target. These are estimates until measured.
- The reranker is the largest cost lever. Reducing candidates from 10 to 6 cuts its input by about 40%.

## 12. Open questions

1. Do we add Azure AI Search when the corpus grows past a few thousand pages, or keep pgvector?
2. Should the keyword index be cached per tenant? When does rebuild time become a problem?
3. Is an LLM reranker good enough, or do we need a cross-encoder once we measure quality?
4. Which OCR service should be used for scanned pages: Azure Document Intelligence, or another?
5. How is tenant identity set in production? Header only, or Entra ID with a tenant claim?
6. Should refusals be measured as a quality metric, and what is the right threshold?
7. The injection phrase list has false positives: "you are now ..." strips a valid policy line such as "you are now eligible". Tune it on real pages before launch. (Found in review, 26 Nov; not changed.)
8. The injection filter works line by line, so a `<` at the end of one line and `source>` at the start of the next is not caught. A classifier layer is the answer (ADR-003). (Found in review; not changed.)
9. The TEMPLATE lists `enquire_llm` in `core/llminfo.py`. This project has none. `cost.invoke_with_usage` is the single call site, so it was left out on purpose. (Found in review; not changed.)
10. The PDF path is tested only with a fake pypdf reader. `page.images` and real scanned PDFs are untested. (Found in review; not changed.)
11. The pgvector SQL (upsert, search) is untested. Only the method signatures and the primary key are checked offline. (Found in review; not changed.)

## 13. Four senior interview questions

1. **Why does `tenant_id` have no default in the store methods, and what does that protect against?**
   Hint: a forgotten filter is a silent cross-tenant leak. A required argument turns it into a type or call error that tests catch.
2. **Your reranker returns invalid JSON in 2% of calls. What does the user see, and how do you know it is 2%?**
   Hint: fallback to RRF order, `reranker_fallback` in the response, a log event, and a dashboard counter on that field.
3. **Why use RRF rather than adding BM25 and cosine scores?**
   Hint: BM25 and cosine are on different scales. RRF uses only ranks, so it needs no normalisation and is robust to score drift.
4. **How would you prove the citations are faithful, not just present?**
   Hint: present is a string check, and it is what the offline tests check. Faithful needs a judge or a human rubric over the cited text, measured on a labelled set, run live.
