# Production RAG: Pinecrest Outfitters Q&A (fictional store)

Status: written 26 Nov 2026. Fix pass 27 Nov 2026 added the scope table, the extra build items and the ADRs 004 to 007. The code is written but **not run**. Targets below are design targets until the live tests in PHASES.md are done.

## Scope from the site page

Source: `AWS-Capstone/production-rag/index.html` (Project 4, modules 00 to 14, labs, simulations and the capstone exercises). Covered = built in code, with a test. Added = design and phase row, reference code partly or not written (see the Stage column in PHASES.md). Out = not built, with the reason.

Counts (79 rows; rows 61 to 77 were added after the 27 Nov open-items pass, rows 78 and 79 in the second audit on 27 Nov): **built in code, including partial: 38**; **mixed (code for part, design for the rest): 5** (rows 18, 22, 32, 42, 43); **design and phase only: 30**; **out of scope: 6** (rows 54, 55, 60, 76, 77, 78). Row 77 is a learner decision: AGENTS.md says the learner writes the labs.

Rows added on 27 Nov from a second read of the site page: 61 to 75 were missing from the first table. Rows 76 and 77 are the reading module and the lab scripts.

| # | Site deliverable (module) | Where we cover it | Status |
|---|---|---|---|
| 1 | Upload API: type and size checks, SHA-256 de-dup, 202 Accepted (M4) | `ingest/upload.py`, `ingest/intake.py`, `api_documents.py` (P6) | covered |
| 2 | Object storage keeps originals (M3, M4) | `ingest/blobs.py` local folder; Azure Blob in ADR-005 (P6) | covered (local) |
| 3 | Queue with priorities: interactive and bulk (M4) | `ingest/queue.py` (P6) | covered (in-process) |
| 4 | Statuses uploaded, queued, processing, indexed, failed (M4) | `ingest/jobs.py` (P6) | covered |
| 5 | Retries with back-off 10, 30, 60 s; dead-letter (M4) | `ingest/worker.py`, `ingest/jobs.py` (P6) | covered |
| 6 | Idempotency: deterministic chunk ids, replace in one transaction (M4) | `ingest/chunking.py`, `replace_document` in both stores (P1, P3) | covered |
| 7 | Duplicate upload returns the existing document (M4, exercise 1) | `intake.submit` returns `duplicate: true` (P6) | covered |
| 8 | Delete a document and its chunks (M13, exercise 5) | `DELETE /documents/{id}` (P6). Cached answers built from it are dropped by the index version (row 73, closed 27 Nov) | covered |
| 9 | Heading and table extraction; font-size headings (M5) | Markdown and HTML headings in `html_markdown.py` (P1). Font-size headings and PDF tables are not built | design only (not built in the reference) for the rest |
| 10 | Page routing: text, scanned, mixed; OCR only where needed (M5) | `ingest/page_route.py` (P1). `pdf_adapter.py` still uses its own empty-text test | covered (routing function) |
| 11 | VLM escalation when OCR output is poor (M5) | `needs_vlm` in `page_route.py` (P1). The VLM call is not built | covered (decision only) |
| 12 | Text cleaning: NFKC, footers, hyphen breaks, one rupee form (M5) | `ingest/cleaning.py` (P1), wired into the indexer | covered |
| 13 | Repeated header and footer removal (M5) | `strip_repeated_lines` (P1). Not yet wired into the PDF adapter | covered (function) |
| 14 | CSV row written as "column: value" (M5) | `csv_row_to_text` (P1) | covered |
| 15 | Heading-aware chunking, overlap, metadata (M6) | `ingest/chunking.py` (P1), with access and status copied to chunks | covered |
| 16 | Six or seven chunking strategies and the chunking lab (M6, lab 03) | Heading and window strategies built. Semantic, LLM-based, parent-child and late chunking are design only (P9) | design only (not built in the reference) for the rest |
| 17 | Contextual retrieval: one situating sentence per chunk (M6, M12) | Heading path is the free version (P1). LLM version is P9 | design only (not built in the reference) for the rest |
| 18 | Embedding model choice, metadata, MRL and quantisation (M7, lab 04) | `embedding_model` stored per vector (P3). Model choice and quantisation are design and lab rows (P9) | covered (storage), added (choice) |
| 19 | HNSW, IVF and PQ index choice; ef_search (M8, lab 05) | pgvector HNSW defaults in DESIGN section 4 (P3). The FAISS lab is not built | design only (not built in the reference) |
| 20 | Hybrid search: vector plus BM25, fused with RRF k = 60 (M8, lab 06) | `retrieval/rrf.py`, `bm25.py`, `hybrid.py` (P2, P3) | covered |
| 21 | Metadata filters: status, version, access (M8, M11) | `retrieval/acl.py` (P3) | covered |
| 22 | Post-filter trap and iterative scans (M8) | Filters run before scoring in the in-memory store. The pgvector iterative-scan setting is live (P3, open item 11) | covered (in memory), added (live) |
| 23 | Self-query, multi-query, HyDE, routing (M8, lab 07) | Design rows only (P9) | design only (not built in the reference) |
| 24 | Conversation rewriting for follow-up questions (M8) | Not built, single-turn API (P9) | design only (not built in the reference) |
| 25 | LLM reranker with safe fallback (M8, lab 08) | `retrieval/reranker.py` (P4) | covered |
| 26 | Cross-encoder reranker (M8) | Design row only, needs a model (P9) | design only (not built in the reference) |
| 27 | Context budget, lost-in-the-middle ordering, refusal threshold (M9) | Citation check and refusal sentence (P4). Token budget and edge ordering are design rows (P9) | covered (partial) |
| 28 | Grounding rules and exact refusal sentence (M9) | `answer/prompt.py`, `answer/citations.py` (P4) | covered |
| 29 | Structured JSON answer with self-check (M9) | Plain text answer with citations. JSON mode is design only (P9) | design only (not built in the reference) for the rest |
| 30 | Golden set of 33 questions with unanswerable share of 20% or more (M10) | `tests/fixtures/eval_questions.json`, 33 rows, 7 unanswerable (P7, ADR-007) | covered |
| 31 | Retrieval metrics: hit, recall, precision, MRR, nDCG, context precision (M10) | `evaluation/metrics.py` (P7) | covered |
| 32 | Answer metrics: correctness, faithfulness, relevancy, refusal accuracy (M10) | `refusal_accuracy` (P7). Faithfulness and the LLM judge need a live model (P7, live) | covered (refusal), added (judge) |
| 33 | Regression gate and CI for every change (M10) | `evaluation/migration.py` decides cutover (P7). The CI workflow is not written | design only (not built in the reference) for the rest |
| 34 | Online signals and slices by question type (M10) | `question_type` in each case, slices in the runner (P7). Online feedback is not built | covered (slices) |
| 35 | Access control in retrieval with groups from the verified caller (M11) | `access.py`, `retrieval/acl.py`, `X-Groups` (P3, P5, P6). Header stands in for auth (ADR-003) | covered |
| 36 | PII redaction at ingest with checksums: Aadhaar, PAN, card, mobile, email (M11) | `security/pii.py`, `security/checksums.py` (P1) | covered |
| 37 | Injection: detect, strip, label untrusted, log (M11) | `security/injection.py` (P1, P5). Chunk quarantine (row 70) closes the wrapped attack (27 Nov) | covered |
| 38 | Tracing: trace id and per-stage spans (M12) | `trace_id` and `stage_ms` in every answer and log (P4, P6) | covered (JSON logs) |
| 39 | Semantic cache at 0.92, scoped by groups and index version (M12) | `answer/cache.py` (P8), called by `RagService.ask` since 27 Nov. Grounded answers only | covered |
| 40 | Prompt caching, embedding cache, batch APIs (M12) | Design rows only (P8) | design only (not built in the reference) |
| 41 | Cost per query in Decimal; cost levers (M12) | `cost.py` (P0), `cost_usd` in answers (P6) | covered |
| 42 | Latency budget by stage and streaming (M12) | `StageTimer` per stage (P0). Streaming is not built | covered (timers), added (streaming) |
| 43 | Blue/green embedding migration with shadow evaluation (M12, reembed) | `evaluation/migration.py` cutover gate (P7). The backfill and column swap are live work (P10) | covered (gate), added (swap) |
| 44 | Freshness: new, changed and deleted documents; index versions (M12) | Replace on re-ingest (P1, P3), delete (P6). Index versioning is `index_version` (P8) | covered |
| 45 | Failure handling table: fallbacks, failover, escalation (M12) | Failure table in DESIGN section 9. Provider failover and keyword-only fallback are design rows (P8, P9) | covered (partial) |
| 46 | Agentic RAG with a step cap of 4 (M12, M14) | Design row (P9). Reference code not written | design only (not built in the reference) |
| 47 | Text-to-SQL over a read-only view (M12) | Design row (P9). Reference code not written | design only (not built in the reference) |
| 48 | Tools for personal data through the caller's own token, such as an orders API (M12, M14) | Design row (P9). Needs a live API | design only (not built in the reference) |
| 49 | Multimodal RAG: captions or multimodal embeddings (M12, M14) | Design row (P9). Needs a VLM | design only (not built in the reference) |
| 50 | GraphRAG (M12) | Design row (P9), listed as not worth it at this size | design only (not built in the reference) |
| 51 | Production checklist (M13) | Written in the code README as the first-install list | covered (partial) |
| 52 | Docker Compose with Postgres, Redis and API (M13, option A) | Not written. It needs live infrastructure | design only (not built in the reference) |
| 53 | CLI scripts: `ingest_samples.py`, `ask.py` (M13) | The API and `python -m app.main ingest` cover them. The scripts are not written | design only (not built in the reference) |
| 54 | Web UI and interactive docs pages (M13, M4 simulation) | Out of scope: UI work. FastAPI's `/docs` page is the UI we use | out of scope |
| 55 | Interactive simulations on the site (M02 to M12) | Out of scope: UI work | out of scope |
| 56 | Hindi and Indian-language retrieval and OCR (M14, M5) | Design row (P9). The golden set has no Hindi question yet | design only (not built in the reference) |
| 57 | Redis and RQ queue (M4, M13) | Swapped for the in-process queue, ADR-005 | covered (swapped) |
| 58 | S3 or MinIO object storage (M3) | Swapped for the local folder, ADR-005 | covered (swapped) |
| 59 | Tesseract, Textract and VLM OCR providers (M5) | Interface only. Azure Document Intelligence is the target, ADR-006 | design only (not built in the reference) for the rest |
| 60 | Paid hosted services: Langfuse, LangSmith, Cohere Rerank, Voyage, Textract (M10, M12) | Out of scope: paid services we cannot fake offline. Their open-source equivalents are the observability row (P8) | out of scope |
| 61 | Web pages as sources: fetch, strip menus and footers, keep the URL and fetch date, re-crawl by hash (M4) | `doc_url` builds the URL from the document id (P6, 27 Nov). Fetching needs the network and the re-crawl schedule is not built | design only (not built in the reference) for the rest |
| 62 | Hard line breaks merged, tables to Markdown, nav and footer removed from HTML (M5) | Hyphen joins, footers and rupee form are built (P1). `html_markdown.py` drops only script, style and head. The other three are not built | design only (not built in the reference) for the rest |
| 63 | Tables kept whole with their header, one row chunk per CSV row, one-sentence table summary (M6) | CSV rows with column names built (row 14). Table chunks and the summary chunk are not built | design only (not built in the reference) for the rest |
| 64 | Chunk metadata: access, status, version, trust level, language, embedding model (M6) | `access`, `status`, `embedding_model` and `quarantined` are built (P1, P3). Trust level and language are not | covered (partial) |
| 65 | Cosine, dot product and L2 give one ranking on unit vectors; query and passage prefixes (M7, lab 04) | Not built. `core/llminfo.py` has no prefix handling, and no lab compares the three metrics | design only (not built in the reference) |
| 66 | Near-duplicate chunk removal, token budget, relevance threshold before the LLM (M8, M9) | Not built. Refusal runs only after the LLM sees the context (row 27) | design only (not built in the reference) |
| 67 | Output guardrails: banned promises, unknown URLs, personal data in answers (M9) | The citation check is built (row 28). Output filters are not | design only (not built in the reference) for the rest |
| 68 | Conflicting versions: prefer the active and newest source, and say an older version existed (M9) | Archived versions are hidden by default (row 21). The conflict note is not built | covered (partial) |
| 69 | Sync permissions from the source system: Drive sharing, SharePoint groups, Confluence spaces (M11) | Not built. Groups come from the `X-Groups` header through a gateway (ADR-003) | design only (not built in the reference) |
| 70 | Quarantine chunks that hold an instruction-like line, and hide them in retrieval (M11, layer 1) | `security/quarantine.py`, the `quarantined` flag in `retrievable()`, the pgvector column and `test_quarantine.py` (27 Nov). The wrapped attack is hidden | covered |
| 71 | Denial of wallet: per-user rate limit, input length cap, output token cap (M11) | Input is capped at 500 characters (`AskRequest`). No rate limit and no output cap | covered (partial) |
| 72 | Data poisoning and embedding inversion: alerts on edits to trusted pages, protected vector store (M11) | Design only (section 8). No alert is built | design only (not built in the reference) |
| 73 | Cached answers dropped on delete or edit, for erasure requests (M11, M12) | `RagService` checks the cache under the index version. Delete and edit change the version, so old answers are unreachable (27 Nov, `tests/test_answer_cache.py`) | covered |
| 74 | Alerts and dashboards: p95 per stage, refusal rate, queue depth, index size against document count (M12) | Per-stage timers and JSON logs are built (rows 38, 42). Dashboards and alerts are not | design only (not built in the reference) for the rest |
| 75 | Model routing: a cheap model for easy questions, a strong one only when needed (M12) | Not built. One answer model is configured (`get_llm`) | design only (not built in the reference) |
| 76 | Modules 1 and 3: RAG against fine-tuning and tools, and the component diagram (M1, M3) | Reading and diagrams. The architecture is in section 5 of this file | out of scope (reading module, no code) |
| 77 | Course lab scripts, `labs/lab00` to `lab13` (M2 to M12) | Out of scope: the learner writes the code (AGENTS.md). The same steps are in `app/` and `tests/` | out of scope (learner decision) |
| 78 | Nimbu Mart knowledge base: 14 documents and a 33-question golden set, the course's running example (M0, M13) | Replaced by the Pinecrest fixture: 8 files in `tests/fixtures/pinecrest/` and our own 33 questions (ADR-007). The Nimbu Mart files are not in this repo | out of scope (learner decision, ADR-007) |
| 79 | India's DPDP Act duties: purpose limitation, consent records, deletion on request, breach notice (M11) | Deletion is built (rows 8 and 73). Consent records, purpose limits and breach notice are design only. The site says the main duties apply from May 2027 | design only (not built in the reference) for the rest |

Learner decision, recorded: Azure instead of AWS and LangChain for LLM calls (AGENTS.md). The three swaps are ADR-005 (queue, blobs) and ADR-006 (OCR). The fixture corpus is ADR-007.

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
- F9. Offline evaluation: Recall@k, MRR, nDCG@k and context precision on a 33-question fictional fixture, 7 of them unanswerable.
- F10. Access groups on every document and chunk. A caller sees only chunks whose groups overlap its own, and only active versions unless it asks for archived ones. Enforced in the store, before scoring.
- F11. Ingest through a job: upload returns 202 with the job id. Statuses uploaded, queued, processing, indexed, failed. Retries with back-off 10, 30 and 60 s, then failed after four attempts. Re-upload of the same bytes is a duplicate.
- F12. Redact personal data (mobile, email, PAN, Aadhaar, card number) before chunking. Cards and Aadhaar numbers need a valid check digit.
- F13. Delete a document: its chunks go, its job goes. Re-ingest of a changed document replaces every chunk of it.

**Non-functional (targets; each is measured in a later phase)**

- NF1. Latency: p95 of `/ask` under 3.0 s, with the LLM calls included. Per-stage timings are logged.
- NF2. Cost: at most US$0.01 per query on the example price in section 11. Cost uses Decimal, rounded to 6 places.
- NF3. Quality: Recall@3 at least 0.85 on the 26 answerable questions of the 33-question set (section 10). Every answer is either cited or refused. A citation is checked for existence, not for faithfulness, which is measured live (section 10). *Review pass, 26 Nov: wording only; the target is unchanged.*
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
| Access groups | Per-user filter in the prompt; ACL in the store | `X-Groups` header for the caller, `access` list on each document, required `groups` on every store read | Enforced before scoring, so hidden chunks never reach BM25, the reranker or the prompt. ADR-003. |
| Job queue | Redis + RQ; Azure Service Bus | In-process `JobQueue` with two priorities and a fake-clock test | One process only; swap later. ADR-005. |
| Originals | S3 or MinIO; Azure Blob | Local folder, `LocalBlobStore` | Keeps originals for re-processing. ADR-005. |
| Keyword search | Postgres `ts_rank_cd` | BM25 in Python (see the row above) | ADR-004. |
| OCR | Textract; Tesseract | Interface and fail-fast default; Azure Document Intelligence as target | ADR-006. |
| Personal data | Presidio NER for everything | Regex with check digits (Luhn, Verhoeff) for numbers. A light name rule (honorific or label, 28 Nov). NER for full names later | Few false positives on order numbers. Names without a label or honorific are open (section 12, item 18). |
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
| Chunks and vectors | `rag_chunks` table (pgvector), primary key (`tenant_id`, `chunk_id`); columns `access`, `status`, `embedding_model`, `quarantined` (27 Nov) | `list_chunks(tenant, groups)`, `vector_search(tenant, vector, k, groups, embedding_model)`, `replace_document`, `delete_document` |
| Keyword index | Built in memory from `list_chunks(tenant, groups)` for each request; quarantined chunks are not in it | `Bm25Index(...).search` |
| Source pages | `code/tests/fixtures/pinecrest/` for tests; a real corpus is loaded from a folder | `load_document` |
| Eval questions | `code/tests/fixtures/eval_questions.json` (33 rows: 26 answerable, 7 unanswerable) | `load_cases` |
| Jobs and originals | `PgJobStore` (table `ingest_jobs`, 28 Nov; the in-memory `JobStore` is the test fake) and `LocalBlobStore` folder | `DocumentIntake`, `IngestWorker`, `requeue_unfinished` |
| Semantic cache | `SemanticCache[AnswerResult]` keyed by tenant, groups and `index_version`. `index_version` is `include_archived` plus a hash of the chunk ids the caller can see (27 Nov) | `answer/cache.py`, `RagService.ask`, `answer/result.py` |

- The `quarantined` column is added to an existing table by `create_schema` (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`). The pgvector SQL for it is not run yet (open item 11).

- The tenant filter sits in the store. Every method takes `tenant_id` with no default, and `check_tenant_id` runs before any query.
- `chunk_id` hashes the tenant, so the same page in two tenants gets two chunk ids. The primary key is (`tenant_id`, `chunk_id`), so a write can never replace another tenant's row, even when a chunk id repeats. *Review pass, 26 Nov: the key was `chunk_id` alone before; it now matches the in-memory store.*
- There is no per-user memory in v1. Conversation memory is out of scope.
- The keyword index is not cached, so it always matches the stored chunks. Caching per tenant and version is an extra phase (PHASES P8).

## 8. Security and isolation

- **Tenant:** taken only from the `X-Tenant-Id` header, validated by regex. The LLM never chooses a tenant, and the request body has no tenant field.
- **Injection:** retrieved text is cleaned three times. Ingest removes instruction-like lines from pages. A chunk that held one is quarantined (27 Nov): it is stored with `quarantined = true`, and `retrievable()` never returns it, to any caller. Answer time removes instruction-like lines again from candidates, before the reranker. Each removal is logged, and each quarantine is logged as `chunk_quarantined`. Quarantine hides the whole chunk, so a legitimate line beside an attack is hidden too (open item 19). The page title is cleaned the same way at ingest, because it is also written into the prompt. Sources are wrapped as `untrusted="true"` and the rules say to ignore instructions inside them.
- **Forged tags:** a line containing `<source` or `</source` is stripped, so a page cannot close our wrapper.
- **Citations:** the model can only cite labels we gave it. Unknown labels are removed.
- **OCR and PDF:** they fail closed. A scanned page raises instead of being indexed as empty text.
- **Secrets:** only variable names live in `.env.example`. `load_dotenv` runs in `main.py` only. No value is printed.
- **Refusal:** no valid citation means the answer is replaced with the refusal sentence.
- **Access groups:** `X-Groups` is parsed by `access.py`; `public` is always added for the caller and never implicit for a document. Store reads require `groups` with no default. A public caller cannot list or rank an HR chunk (`tests/test_acl.py`, `tests/test_documents_api.py`).
- **Uploads:** allow-list by suffix, 20 MB limit, magic-byte check for PDF and images, UTF-8 check for text, executables refused (`ingest/upload.py`).
- **Personal data:** redacted before chunking. A number is redacted only if its check digit is valid. Logs hold labels and counts, never values (`security/pii.py`).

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

| Vector size differs from the table | Store refuses the write | **Untested.** Code path exists in `pgvector_store.py` and `memory_store.py`. |
| Provider down or slow | Exception propagates, request fails with 500. No retry or timeout yet | **Untested.** Phase P8 adds timeout and retry. |
| Token usage missing from provider | Estimate by word count, labelled `token_source=estimate` | `test_cost.py::test_invoke_with_usage_estimates_when_the_model_reports_none` |
| Money drift (floats) | Decimal arithmetic, rounded half-up to 6 places | `test_cost.py::test_cost_is_an_exact_decimal` |
| Double click or retry on `/ask` | Read-only, no writes, so repeats are safe | **Untested** (by design: no side effects) |
| Restart | Chunks are durable in pgvector. The keyword index is rebuilt per request. Job rows are durable (`ingest_jobs`, 28 Nov). The in-memory queue is rebuilt at start-up from queued and processing rows (`requeue_unfinished`). The `processing` row of a crashed attempt is retried with its attempt count kept | Offline: `tests/test_job_store.py::test_restart_requeues_unfinished_jobs_and_indexes_them` (SQLite stands in). **Untested live:** the SQL file on PostgreSQL. |
| Ingest failure (OCR timeout, bad file) | Retry at 10, 30 and 60 s, then `failed` with the error | `test_worker.py::test_failures_back_off_then_dead_letter_after_four_attempts` |
| Corrupt or empty file (`PermanentIngestError`) | Default: retried like any failure (site exercise 4). With `fail_fast_permanent=True`: `failed` at once, no retry. The switch is off until the learner decides (open item 17) | `test_worker.py::test_a_corrupt_file_is_retried_by_default_like_the_site`, `test_a_corrupt_file_is_dead_lettered_at_once_when_fail_fast_is_on`, `test_ocr.py::test_a_corrupt_pdf_is_a_permanent_error` |
| Chunk with an instruction-like line (wrapped attack) | Quarantined at ingest and hidden from every retrieval path | `test_quarantine.py`, `test_injection.py::test_wrapped_attack_is_quarantined_and_never_retrieved` |
| Two uploads with one file name | Each document gets its own URL from its id | `test_worker.py::test_two_uploads_with_one_file_name_get_their_own_urls` |
| Repeated numbered lines ("Rule 1" to "Rule 4") | Kept: only page counters are compared as one shape | `test_cleaning.py::test_numbered_lines_that_differ_only_in_a_digit_are_kept` |
| Repeat question | Served from the semantic cache, no LLM call, cost 0 | `test_answer_cache.py::test_a_repeated_question_is_served_from_the_cache_without_an_llm_call` |
| Document deleted or edited after an answer was cached | The index version changes, so the old answer is unreachable | `test_answer_cache.py::test_deleting_the_cited_document_drops_its_cached_answer` |
| Re-upload of the same bytes | Returns the existing job, `duplicate: true`, HTTP 200 | `test_documents_api.py::test_the_same_file_again_returns_200_as_a_duplicate` |
| Re-ingest of a changed document | Replaces every chunk of that document in one call; no stale rows | `test_ingest.py::test_reingest_replaces_stale_chunks` |
| Caller without the group | Chunk not listed, not ranked, and not cited | `test_acl.py`, `test_documents_api.py::test_the_question_respects_the_callers_groups` |
| Wrapped injection across lines | The first line is stripped and the chunk is quarantined, so the payload lines are hidden too (closed 27 Nov, open item 12) | `test_injection.py::test_wrapped_attack_is_quarantined_and_never_retrieved` (was an xfail) |

*Review pass, 26 Nov: the test counts in the cross-tenant and injection rows were wrong (4 and 3). They now name the cases instead of counting.*

## 10. Evaluation plan

**Offline (pytest, runs now):**

- Chunking: deterministic ids, heading paths, overlap continuity.
- BM25: the right page ranks first for 8 fixed queries.
- RRF: exact arithmetic, ordering, duplicate handling.
- Metrics: a tiny known case (`recall@1 = 0.5`, `MRR = 1.0`, `nDCG@3 = 0.91972`) and the runner's oracle and empty-retriever cases.
- Isolation, injection, OCR, citations, reranker fallback, cost and API shape.

**Live (later, needs pgvector and a real model):**

- Recall@1, Recall@3, MRR, nDCG@3 and context precision on the 26 answerable questions, for keyword only, vector only and hybrid. Target: Recall@3 of at least 0.85 for hybrid.
- Refusal accuracy on the 7 unanswerable questions (`refusal_accuracy`). Target: at least 6 of 7 refused.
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
11. The pgvector SQL (replace, delete, search with the access overlap) is untested. Only the method signatures and the primary key are checked offline. (Found in review; not changed.)
12. **Closed 27 Nov.** Chunk quarantine is built: `security/quarantine.py`, the `quarantined` flag, and `retrievable()`. The wrapped attack in `tests/fixtures/attacks/` is hidden, and its xfail is now a passing test.
13. **Closed 27 Nov.** `RagService.ask` checks the semantic cache under `index_version`, so deleting or editing a document drops the answers built from it (`tests/test_answer_cache.py`). Only grounded answers are cached. A live check of the 0.92 threshold for false hits is open (item 21).
14. **Closed 28 Nov, live check open.** Job rows are in a durable table: `migrations/001_ingest_jobs.sql` and `app/ingest/pg_jobs.py` (`PgJobStore`), behind the `JobRepository` interface in `app/ingest/jobs.py`. The in-memory `JobStore` stays as the test fake. A restart requeues queued and processing rows (`requeue_unfinished`). The queue itself stays in process (ADR-005). **Untested live:** the SQL file on PostgreSQL. `tests/test_job_store.py` runs the same contract on both stores, with SQLite standing in.
15. **Closed 27 Nov.** The document URL is built from the document id (`doc_url`, used by the worker), so two uploads with one file name get two URLs (`tests/test_worker.py`).
16. **Closed 27 Nov.** Repeated-line removal blanks only page counters, so "Rule 1" to "Rule 4" are kept (`tests/test_cleaning.py`). The check on a real PDF is still live (item 10).
17. **Decided 28 Nov: reference default; learner may change.** Corrupt or empty files are retried like any failure, so the default stays off (`fail_fast_permanent=False`). Site exercise 4 expects four attempts for a broken PDF. A `PermanentIngestError` dead-letters at once only when the learner turns the flag on (`app/ingest/worker.py`).
18. **Partly closed 28 Nov.** The golden set is 33 questions (26 answerable, 7 unanswerable), the site's count, and it is ours (ADR-007). Names: a light rule redacts a capitalised name after an honorific (Mr, Dr, Shri) or a label (Name:, Customer:, Contact:) (`app/security/pii.py`, `tests/test_pii.py`). **Still open:** a full name with no label or honorific, and addresses. An NER tool (Presidio) needs a choice and a test on real text.
19. **Decided 28 Nov: reference default; learner may change.** Quarantine hides the whole chunk. In `community-faq.md` the attack line shares a chunk with the legitimate "Repairs" line, so the repairs answer is hidden too. Golden q17 ("Do you offer repairs for zips and buckles?", expects `community-faq`) may miss. Accepted as built. The offline test checks bounds only, so the live recall shows this miss. Splitting each chunk by paragraph before quarantine is the alternative, left to the learner.
20. **Decided 28 Nov: reference default; learner may change.** The answer cache stores only grounded answers, and its scope is the visible chunk set (`index_version`). Refusals are not cached, as built. The learner may decide to cache refusals too, since a refusal is cheap to repeat.
21. **New, live.** Measure false cache hits on 50 real question pairs at 0.92 ("cancel my order" against "cancel my membership"). Open until it has a number.

## 13. Four senior interview questions

1. **Why does `tenant_id` have no default in the store methods, and what does that protect against?**
   Hint: a forgotten filter is a silent cross-tenant leak. A required argument turns it into a type or call error that tests catch.
2. **Your reranker returns invalid JSON in 2% of calls. What does the user see, and how do you know it is 2%?**
   Hint: fallback to RRF order, `reranker_fallback` in the response, a log event, and a dashboard counter on that field.
3. **Why use RRF rather than adding BM25 and cosine scores?**
   Hint: BM25 and cosine are on different scales. RRF uses only ranks, so it needs no normalisation and is robust to score drift.
4. **How would you prove the citations are faithful, not just present?**
   Hint: present is a string check, and it is what the offline tests check. Faithful needs a judge or a human rubric over the cited text, measured on a labelled set, run live.
