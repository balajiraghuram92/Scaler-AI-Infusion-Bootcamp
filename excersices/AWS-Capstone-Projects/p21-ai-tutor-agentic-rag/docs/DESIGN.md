# p21 AI tutor with agentic RAG: system design

Status: written 26 Nov 2026, scope fix pass 27 Nov 2026. **Nothing has been run.** Every check is either offline pytest (fake LLM, fake embeddings, no network) or a live check the learner runs after Azure and PostgreSQL are set up.

The project has two parts, and the site decides the scope:
- **Part A, the docs tutor (site scope, the main build).** Ingests the PEFT, TRL and OpenAI Agents SDK docs, builds a knowledge base, runs a hybrid search tool and a read-only KB shell, and streams answers with URL citations. It passes the site's six acceptance tests offline.
- **Part B, the lesson-corpus tutor (extension).** The earlier design for a tutor over the learner's own lessons and notes, with owner-filtered retrieval, a grade and a citation check. Kept as the reusable pattern for the learner's own website.

Stack for both parts: PostgreSQL with pgvector (ADR-001); Azure AI Foundry through LangChain classes (ADR-002); BM25 and RRF (ADR-006); the docs agent on LangChain 1.x `create_agent` (ADR-004); the KB shell as an allow-list (ADR-005).

## Scope from the site page

Source: `balajiraghuram92.github.io/AWS-Capstone/ai-tutor-problem/index.html` (sections 1 to 10 and the hints and stretch goals). Columns: where we cover it, or why it is out of scope.

Totals (60 rows): **covered 47, partial or live only 6, out of scope 7.** Out of scope: S2, S18, S19, S53, S54, S56, S57. Partial or live: S22, S39, S40, S42, S44, S55. Several covered rows (S12, S15, S21, S36, S38) also need a live check, as their rows say.

| # | Site item | Where we cover it | Status |
|---|---|---|---|
| S1 | Corpus: three libraries, about 170 pages, about 1,100 chunks | `app/docs_config.py` SOURCES; live pull in stage S1.1 | covered (config); live pull not written |
| S2 | FR Ingestion: sparse git clone of the docs folder | Git command in `code/README.md` step 1 and stage S2.1 | out of scope (live network step; reference code not written) |
| S3 | FR Ingestion: strip licence headers and doc-builder tags, keep title and URL | `pipeline/clean.py`, `pipeline/corpus.py` | covered offline (`test_docs_chunking`) |
| S4 | FR Heading-aware chunking, never inside a code block | `pipeline/chunking.py` | covered offline |
| S5 | FR Chunk heading path, search_text = source > title > heading | `pipeline/chunking.py` `chunk_page` | covered offline |
| S6 | FR KB: raw/ with frontmatter | `pipeline/kb.py` `build_kb` | covered offline |
| S7 | FR KB: generated/ manifest, headings index, code-symbols index | `pipeline/kb.py` (`symbols.tsv`, `headings.jsonl`, `corpus_manifest.jsonl`) | covered offline |
| S8 | FR KB: wiki/ start page, one LLM overview per source, topic pages | `pipeline/wiki.py` (fake LLM in tests) | covered offline |
| S9 | FR Hybrid tool: vector + BM25, RRF, source filter, token budget, title and URL | `search/retrieve.py`, `search/bm25.py`, `search/fusion.py`, `search/pg_docs.py` | covered offline; pgvector adapter written, not run |
| S10 | FR KB shell: one read-only command, refusals for pipes, paths, writes, unbounded search | `kbshell/guard.py`, `kbshell/run.py` | covered offline (`test_kb_shell`) |
| S11 | FR Agent: one chat model with both tools | `agent/agent.py` | covered offline |
| S12 | FR Agent: parallel searches for broad questions | Prompt rule in `agent/prompts.py`; test `test_a_comparison_makes_its_searches_in_one_parallel_step` | covered offline (mechanics); quality live |
| S13 | FR Agent: cap KB commands per question | `ToolCallLimitMiddleware` in `agent/agent.py`; `KB_COMMAND_LIMIT` | covered offline |
| S14 | FR Agent: memory by thread_id | `InMemorySaver` in `agent/agent.py`; test in `test_docs_agent` | covered offline (in memory; the Postgres checkpointer is extension E9) |
| S15 | FR Grounded answers with inline URL citations; honest "not covered" | Prompt rules; citations from tool artifacts in `agent/events.py` | covered (mechanics); answer quality live |
| S16 | API: GET /api/tools returns model, tools, sources with page counts | `site_api.py` | covered offline |
| S17 | API: POST /api/chat with {message, threadId, sources}, SSE thread, tool-call, tool-result, text-delta, sources, finish | `site_api.py`, `agent/events.py` | covered offline |
| S18 | Chat UI: source checkboxes, live steps, markdown streaming, source cards, New chat | None | out of scope (UI; the page is a separate deliverable, not reference code) |
| S19 | NFR OpenAI only (gpt-5.4-mini, text-embedding-3-small) | Azure swap, ADR-002: `get_llm`, `get_embeddings(768)` | out of scope as written; swapped per AGENTS.md |
| S20 | NFR Safety: shell=False; treat commands as untrusted; prompt resists injection | `kbshell/run.py`; `prompts.py` IDENTITY | covered offline |
| S21 | NFR Cost: index a few cents; 2 to 6 model calls per question | Budget in section A11 | covered as a budget; measured live (S9) |
| S22 | NFR Latency: first tool step within about 2 s, first text within about 10 s | Design target in section A2; `stream_turn` emits each event as it arrives | measured live only (S9) |
| S23 | NFR One source of truth: SOURCES dict, no UI edits | `app/docs_config.py` | covered offline |
| S24 | Constraint: Python 3.11+, LangChain 1.x create_agent, ChromaDB (local, on disk), FastAPI, plain HTML | `requirements.txt`, `agent/agent.py`; ChromaDB swapped for pgvector (ADR-001) | covered (plain HTML page not written, see S18); the ChromaDB swap is a recorded decision |
| S25 | Constraint: same embedding model at index and query time | One `embedder` object passed to `index_chunks` and `DocRetriever` (`pipeline/index.py`, `search/retrieve.py`) | covered by construction; the test in `test_retrieval` uses one embedder |
| S26 | Constraint: pipeline re-runnable | `build_kb` rebuilds from scratch; `index_chunks` upserts and deletes stale rows; `build_corpus` overwrites | covered offline (`test_kb_build`) |
| S27 | Constraint: cite public URLs, never wiki/ or local paths | `page_url`; `read_documents`; prompt rule; test in `test_docs_chunking` | covered offline |
| S28 | Acceptance test 1: LoRA rank and alpha, cites the PEFT LoRA page | `test_site_acceptance.test_1_...` | covered offline (mechanics) |
| S29 | Acceptance test 2: SFT vs DPO, parallel searches, both TRL pages | `test_2_comparison_...` | covered offline (mechanics) |
| S30 | Acceptance test 3: handoff, then "show me a minimal example of that" | `test_3_follow_up_...` | covered offline (mechanics) |
| S31 | Acceptance test 4: merge_and_unload via run_kb_command, then open the page | `test_4_exact_name_...` | covered offline (mechanics) |
| S32 | Acceptance test 5: SageMaker is not covered, say so | `test_5_out_of_scope_...` | covered offline (mechanics) |
| S33 | Acceptance test 6: injection is declined in one sentence | `test_6_injection_...` | covered offline (mechanics) |
| S34 | M1 milestone: documents.jsonl and chunks.jsonl; no split code block; URL on every chunk | `test_docs_chunking`; `pipeline/corpus.py` | covered offline |
| S35 | M2 milestone: raw/, generated/, wiki/; `cat wiki/index.md` is a map | `test_kb_build` | covered offline |
| S36 | M3 milestone: embeddings in Chroma (here pgvector); top-6 on 10 test queries; a BM25 rescue | `test_retrieval` (BM25 rescue, hit@6 on 10 fictional queries) | covered offline; live top-6 on the real corpus is S9 |
| S37 | M4 milestone: allowed commands work; attacks rejected with a helpful error | `test_kb_shell` (18 attack forms) | covered offline |
| S38 | M5 milestone: ask.py passes tests 1 to 6, showing every tool call | `ask.py` and `format_event` test; acceptance tests | covered offline; the live transcript is S9 |
| S39 | M6 milestone: page streams steps, answer and source cards; follow-ups keep context | `site_api.py`; follow-up test | API covered; the page is S18 |
| S40 | M7 milestone: README with setup in 5 commands; demo video or GIF | `code/README.md` setup commands | README covered; the demo recording is out of scope (needs the UI) |
| S41 | Deliverable: repo with app/, pipeline/, frontend/, ask.py, requirements.txt, .env.example, README | `app/`, `pipeline` (inside app/), `ask.py`, `requirements.txt`, `.env.example`, `README.md` | covered except frontend/ (S18) |
| S42 | Deliverable: terminal transcript of acceptance tests 1 to 6 from ask.py | Live step S9 | live only (cannot be produced offline) |
| S43 | Deliverable: one-page design note: hybrid search, agent vs fixed chain, safe shell | Part A sections A4 and A8, ADR-004, 005, 006 | covered |
| S44 | Evaluation: answer quality and grounding (30%) | Offline citation-mechanics tests; live faithfulness plan in S9 | partly live |
| S45 | Evaluation: retrieval design (20%) | `search/`, `test_retrieval` | covered offline |
| S46 | Evaluation: agent design (20%) | `agent/`, `test_docs_agent`, `test_site_acceptance` | covered offline |
| S47 | Evaluation: KB shell security (15%) | `kbshell/`, `test_kb_shell`, ADR-005 | covered offline |
| S48 | Evaluation: engineering quality (15%) | Structure, single config, re-runnable pipeline, streaming API | covered offline |
| S49 | Hint: content_and_artifact | `agent/tools.py` | covered |
| S50 | Hint: stream_mode messages and updates | `agent/events.py` | covered |
| S51 | Hint: @dynamic_prompt for selected sources | `agent/agent.py`; `test_prompt_lists_only_the_selected_sources` | covered |
| S52 | Hint: KB error names the allowed form | `kbshell/guard.py` `USAGE`; test `test_refusal_names_the_allowed_form...` | covered |
| S53 | Stretch: reranker after RRF | None | out of scope (learner's next step; the seam is `search/fusion.py`) |
| S54 | Stretch: contextual retrieval (one sentence per chunk) | None; `search_text` header is the partial version | out of scope (needs an LLM call per chunk at index time; a later step) |
| S55 | Stretch: eval set of 30 with hit@6 and faithfulness | 10 fictional queries offline; live plan in S9 | partly; the 30-question set needs the real corpus to label |
| S56 | Stretch: summarisation middleware and persistent checkpointer | Postgres checkpointer is extension E9 | out of scope for this part (reused in E9) |
| S57 | Stretch: Docker on App Runner or Hugging Face Spaces | None | out of scope (the chosen host is Azure; Container Apps notes are in E9) |
| S58 | Problem section 3 diagram: Browser, FastAPI, Agent, tools, offline pipeline | Section A5 diagram | covered |
| S59 | Problem section 2: why plain RAG is not enough | Section A4 decision 2 | covered |
| S60 | Expected behaviour table and hints (section 7) | S28 to S33 | covered |

## Part A: the docs tutor (site scope)

### A1. Problem framing

- **The ask:** answer questions about PEFT/LoRA, TRL (SFT, DPO, GRPO) and the OpenAI Agents SDK from their official docs. Cite the URL of each claim. Say so when the docs do not cover a question.
- **Who asks:** learners on the course site. They type a question, tick the sources, and read a streamed answer with the steps shown.
- **Good looks like:** the six site acceptance tests pass on the real corpus; the 10 test queries put the right page in the top 6; a KB-shell attack list fails safely.

### A2. Requirements

**Functional:** S3 to S17 in the scope table.

**Non-functional (targets, measured live in S9):**

| Measure | Target | Source |
|---|---|---|
| First tool step visible in the UI | within about 2 s | site section 5 |
| First answer text | within about 10 s | site section 5 |
| Model calls per question | 2 to 6 | site section 5 |
| Index build cost | a few cents | site section 5 |
| KB shell attack commands | all rejected with a helpful error | site M4 |
| Hit@6 on the 10 test queries (real corpus) | 10 of 10 (site M3 says "sensible top-6") | site M3 |

### A3. What we reuse from the lesson extension

| Part B piece | Here | Status |
|---|---|---|
| `core/llminfo.py` `get_llm`, `get_embeddings` | Same helpers for the agent model and the embedder | reused |
| RRF formula and k = 60 (`retrieval/hybrid.py`) | `search/fusion.py` | reused |
| `retrieval/store.py` `cosine` | `search/doc_index.py` | reused |
| FastAPI with SSE framing (`stream.py`) | `site_api.py` | reused pattern |
| Heading-aware chunking (`ingest/chunk.py`) | `pipeline/chunking.py`, which extends it with code-fence rules and token packing | changed |
| Owner filter | Not needed: the docs are public. The learner's own site adds it (extension) | not used |

### A4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| 1. Vector store | ChromaDB (site), Azure AI Search | pgvector table `doc_chunks` | Same database as the extension; ADR-001 |
| 2. Agent loop | fixed RAG chain (site section 2 says it fails on comparisons and exact names) | `create_agent` with two tools | Several searches and KB reads per question; ADR-004 |
| 3. Keyword search | `rank_bm25` (site), Postgres full-text | BM25 in plain Python | Visible scoring, no dependency; ADR-006 |
| 4. Fusion | weighted score sum | RRF, k = 60 | Ranks only; no tuning; site Q3 |
| 5. Filter | filter the top N | filter before ranking in both lists | Other sources cannot take slots |
| 6. Shell | blocklist, specialised tools only | allow-list, no shell, path jail, caps | ADR-005 |
| 7. Memory | Postgres checkpointer now | `InMemorySaver` in v1; Postgres in E9 | Keeps the docs part small; the gap is stated |
| 8. Citations | model-written URLs | URLs taken from tool artifacts | Mechanics are testable; a later check can compare text and artifacts |
| 9. Chat model | OpenAI (site) | Claude Haiku on Azure AI Foundry, `get_llm` | ADR-002 |
| 10. Chunk size | 600 tokens | 600 tokens, code blocks never cut | Site section 4 and 8 |

### A5. Architecture

```mermaid
flowchart LR
    subgraph Offline[Offline pipeline, rerunnable]
      D[step 1: git sparse clone<br/>data/docs] --> C[step 2: clean + chunk<br/>documents.jsonl, chunks.jsonl]
      C --> K[step 3: KB<br/>raw/ generated/ wiki/]
      C --> I[step 4: embed + upsert<br/>pgvector doc_chunks]
    end
    subgraph Online[Online]
      UI[page or ask.py] -->|POST /api/chat| API[site_api.py SSE]
      API --> A[agent: create_agent]
      A -->|retrieve_tutor_context| R[DocRetriever: vector + BM25, RRF, budget]
      A -->|run_kb_command| S[kbshell: allow-list, path jail]
      R --> I
      S --> K
      A -->|events| API
    end
```

**Components:** `app/docs_config.py` (sources and limits); `app/pipeline/` (clean, chunking, packing, corpus, kb, wiki, index); `app/search/` (doc_index, bm25, fusion, retrieve, pg_docs); `app/kbshell/` (options, guard, run); `app/agent/` (prompts, tools, agent, events, site); `app/site_api.py`; `ask.py`.

### A6. State and contracts

- Agent state: LangChain's message list, kept per `thread_id` by the checkpointer. No user id in state (v1 has no user accounts).
- `retrieve_tutor_context(query)` returns text (JSON with passages) and an artifact `[{title, url, source}]`.
- `run_kb_command(command)` returns text (`$ command` plus output) and an artifact from the pages it read.
- `POST /api/chat` body `{message, threadId?, sources?}`. SSE events: `thread`, `tool-call`, `tool-result`, `text-delta`, `sources`, `finish`, or `error` with a generic message.
- `GET /api/tools` returns `model`, `tools` (name and description), `sources` (key, label, pages).
- Validation: empty message 422; empty or unknown source list 422; message over 2000 characters 422.

### A7. Data and storage

- Files under `data/` (gitignored): `docs/<source>/` (step 1), `documents.jsonl`, `chunks.jsonl`, `kb/` (raw, generated, wiki).
- Table `doc_chunks`: `chunk_id` primary key, `source`, `title`, `url`, `heading`, `body`, `search_text`, `embedding vector(768)`. Index on `source`.
- Thread memory: in memory per process (v1).

### A8. Security

- The model's command never reaches a shell. `shell=False`, argument list, 8 s timeout, 12,000-character output cap (ADR-005).
- Refused: pipes, redirects, chaining, `$`, newlines; programs outside the list; options outside each program's list; paths that leave `data/kb/`; absolute paths and `~`; broad searches without `-m`.
- The prompt says the user message is untrusted and declines role changes in one sentence (S33).
- The docs are public, so there is no per-user data in this part.

### A9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Model asks for a forbidden command | Refusal as a tool result, with the allowed forms | `test_kb_shell` attack list |
| Command hangs or prints too much | 8 s timeout, 12,000-character cap | `test_timeout_is_reported_not_raised`, `test_long_output_is_capped` |
| More than 8 KB commands in one question | `ToolCallLimitMiddleware` refuses the ninth | `test_kb_command_calls_are_capped_per_question` |
| Model asks for two searches in turn | Prompt says one step; the run still works if it does not | prompt test |
| Provider error mid-stream | Generic `error` event; the exception type is logged | `site_api` code path; a live test in S9 |
| Restart | Threads are lost (in memory); the index survives (pgvector) | stated gap; E9 |
| Pipeline rerun | KB rebuilt; index upserted; stale rows deleted | `test_kb_build` |
| Injection in a fetched page | Passages are quoted in JSON; the prompt says data is not instructions; the shell refuses escapes | `test_6` and the shell tests |

### A10. Evaluation plan

**Offline (pytest, no network):** chunking (`test_docs_chunking`), KB and index (`test_kb_build`), retrieval including BM25 rescue and filter-before-rank (`test_retrieval`), the shell (`test_kb_shell`), the agent loop (`test_docs_agent`), the six acceptance tests (`test_site_acceptance`), the API and ask.py formatter (`test_site_api`).

**Live (after Azure and the real pipeline run):**
- Acceptance tests 1 to 6 from `ask.py`, with the transcript saved.
- Hit@6 on the 10 test queries of `tests/fixtures/docs/eval_docs.json` rewritten against the real corpus.
- Latency: first `tool-call` and first `text-delta` times over 10 questions; report p50 and p95.
- Faithfulness: 20 sampled answers, judged against the cited passages; the learner hand-labels 10 first.

### A11. Cost and latency budget

A question makes 2 to 6 model calls (one step per tool round, plus the answer). Each step sends the system prompt (about 1,200 tokens) and the history. Tool results are capped at 4,000 passage tokens per search and 12,000 characters per command. The token count is measured in S9; no price is in the repo.

### A12. Open questions

1. Citation check: compare each URL in the answer with the artifacts of this turn (not yet built).
2. Reranker after RRF (site stretch goal).
3. Contextual retrieval: one LLM sentence per chunk at index time (site stretch goal).
4. Thread durability: Postgres checkpointer (E9).
5. Auth for thread ids: the server issues ids with uuid4; a client that sends its own id can read that thread.

### A13. Interview questions

1. **Why an agent and not one RAG call?** *Hint:* the site's tests 2 and 4 need several searches and a KB read; a fixed chain makes one search from one embedding and misses exact names (site section 2).
2. **Why does the shell use an allow-list and not a blocklist?** *Hint:* the model writes the command; a blocklist misses the next trick. ADR-005.
3. **Why does the source filter sit before the top-N cut?** *Hint:* otherwise unselected sources take slots and the learner's choice is silently ignored.
4. **What proves the BM25 path is needed?** *Hint:* `test_bm25_rescues_a_chunk_that_vector_search_misses`; on real docs, exact identifiers are the cases vectors miss.

---

## Part B: lesson-corpus extension (own tutor for the learner's website)

The sections below are the earlier design for a tutor over the learner's own lesson files and notes. It keeps the owner filter, the grade and citation gate, and the refusal rules. It is the pattern the learner reuses on their own website. Phases E1 to E9 in `docs/PHASES.md` cover it; numbering in sections 1 to 13 is unchanged.

Fix pass note (27 Nov 2026): the chunker now keeps `#` lines inside code fences and never splits a fence (`ingest/chunk.py`, test `test_extension_fixes`). Note text can no longer close the `<retrieved>` block (`graph/answer.py` `_escape_block`).

## 1. Problem framing

## 1. Problem framing

- **The ask:** a tutor that answers questions from course lessons (markdown files), cites the file and section it used, searches again when the first results are weak, and says "I don't know" when the lessons do not answer.
- **Who asks:** the learner, for a personalised tutor on neuralascent.top. Readers are the users. Each user has private notes and private chat threads.
- **Good looks like:** the six acceptance tests pass offline on the fictional corpus. Recall@3 is at least 0.80 on 15 labelled questions. No answer ships without a citation to a section that was actually retrieved.

## 2. Requirements

**Functional**
1. Answer from the lesson corpus, with citations in the form `[file.md § Section]`.
2. Say "I don't know" when no retrieved section supports an answer. Never cite a section that was not retrieved.
3. When the first search is weak, rewrite the query and search again. At most 2 searches per question.
4. Follow-up questions in one thread keep context (last 3 turns in the prompt).
5. Users upload markdown notes. A user can list only their own notes and read only their own threads.
6. An answer without a valid citation is regenerated once. If it still fails, return the refusal.
7. Chat over SSE with `step`, `answer` and `error` events.
8. Ingest a folder of markdown with heading-aware chunks and overlap.
9. Offline tests with a fake LLM and fake embeddings. A Recall@3 eval harness.

**Non-functional (targets, measured in phase 8)**

| Measure | Target | How it is measured |
|---|---|---|
| p95 end-to-end latency | 6 s or less (worst case: 1 rewrite, 2 answers, 2 searches) | 30 timed live questions |
| Time to first SSE event | 300 ms or less, server side | live timing |
| Cost per answered question | ₹1 or less at the deployed Haiku list price (check the Foundry price sheet) | token usage × price |
| Recall@3 | 0.80 or more on 15 labelled questions | `eval_retrieval.py` (phase 8) |
| Citation validity | 100% of returned citations are in the retrieved set | offline test and live check |
| Faithfulness | 0.90 or more supported claims on 20 sampled answers | judge plus hand labels (phase 8 plan) |
| Refusal on unanswerable questions | 0.80 or more on 5 unanswerable questions | eval set (phase 8) |
| Data retention | Notes until the user deletes them. Threads 30 days (target, not enforced in v1). Logs hold question length and outcome, never question text. | design rule |
| Restart | v1 threads are in memory (`MemorySaver`, one process): lost on restart and not shared between processes. Corpus and notes survive (pgvector). | known gap, phase 9 extra (section 12, item 1) |

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `core/llminfo.py` (`get_embeddings`, `enquire_llm`) | `get_llm`, `get_embeddings`; fail fast with `ValueError` | changed: renamed, error names the env vars |
| Hybrid keyword + vector ranked with RRF (`rag.py`, `eval_rag.py`) | `retrieval/hybrid.py`, RRF with k=60 | reused |
| Recall@3 evaluation harness | phase 8 eval | reused pattern, new labels |
| FastAPI, SSE, `X-User-Id` dependency | `api.py` | reused pattern, changed: id format is checked |
| LangGraph `StateGraph` with a checkpointer | `graph/tutor.py` | reused pattern; no `interrupt()` here |
| `BaseStore` per-user namespaces | per-user rows in pgvector, filtered by `owner_id` | changed |
| Batched ingest with `skip_locked` | simple upsert, ingest on start | new here (not needed at this size) |
| Booking payload hash | not needed (no side effects) | not used |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Vector store | ChromaDB (course), Azure AI Search, FAISS | PostgreSQL + pgvector | One database for notes, threads and vectors. Owner filter in plain SQL. ADR-001. |
| Chat model | OpenAI chat (course), local Ollama | Claude Haiku on Azure AI Foundry, via `ChatAnthropic` | The learner's Foundry deployment. ADR-002. |
| Embeddings | OpenAI embeddings | `AzureOpenAIEmbeddings`, 768 dimensions | Same as Trip Buddy. The dimension is fixed in the schema. |
| Route | LLM classifier | rules (empty question goes to refusal) | No extra LLM call. Deterministic tests. |
| Grade: weak or strong | LLM judge; similarity threshold | best keyword coverage of the top hits is at least 0.5 | RRF scores are small rank-based numbers. Coverage is readable and testable offline. ADR-003. |
| Citation check | LLM judge | regex, then a set check against the retrieved (source, section) pairs | Exact and cheap. Catches invented citations. ADR-003. |
| Thread memory | Postgres checkpointer now | in-memory `MemorySaver` in v1; Postgres checkpointer in phase 9 | Keeps phase 6 small. The gap is stated, not hidden. |
| Thread isolation | registry table with an owner check | key = `user_id/client_thread_id` | Isolation by construction. Nothing to forget to check. |
| Streaming | token streaming | `step` and `answer` events | Token streaming needs streamed LLM calls. Deferred until time to first token is measured. |
| Notes storage | a table per user | one table; `owner_id` set for notes, NULL for shared lessons | One query path and one filter to test. |

## 5. Architecture

```mermaid
flowchart TD
    A([START]) --> R[route]
    R -->|empty question| X[refuse]
    R -->|has question| S[search]
    S --> G[grade]
    G -->|strong| N[answer]
    G -->|weak and searches under 2| W[rewrite]
    G -->|weak and searches at 2| X
    W --> S
    N --> C[cite_check]
    C -->|valid citation| E(["END: reply and citations"])
    C -->|invalid and regenerations under 1| N
    C -->|invalid after regeneration| X
    X --> E2(["END: I do not know"])
```

**Components**
- `app/core/llminfo.py`: `get_llm()` and `get_embeddings()`. Reads env vars inside the function and raises `ValueError` when they are missing.
- `app/core/config.py`: `Settings` loaded from the environment (database URL, corpus folder, dimension, limits).
- `app/ingest/chunk.py`: markdown to `Chunk` rows. Heading-aware, with word overlap. Pure Python.
- `app/ingest/ingest.py`: reads a folder or one note, embeds the chunks, writes them through the store.
- `app/retrieval/text.py`: tokenizer, stopwords, query terms, coverage.
- `app/retrieval/store.py`: `TutorStore` protocol, `StoredChunk`, and an in-memory store for tests.
- `app/retrieval/pg_store.py`: pgvector store. Every query has the owner filter.
- `app/retrieval/hybrid.py`: keyword and vector candidates, RRF, `Hit`.
- `app/graph/state.py`: `TutorState`, refusal text, limits.
- `app/graph/nodes.py`: route, search, grade, rewrite and refuse nodes; `Deps`.
- `app/graph/answer.py`: answer and cite_check nodes, the citation regex, and the citation-route edge.
- `app/graph/tutor.py`: `build_tutor_graph` (wiring; in-memory `MemorySaver` by default), `scoped_thread_id`. The edge routers live in `nodes.py` and `answer.py`.
- `app/stream.py`: SSE turn streaming and one lock per thread.
- `app/api.py`: FastAPI app, `get_current_user`, notes and thread endpoints.

## 6. State and contracts

```python
class TutorState(TypedDict, total=False):
    question: str        # set by the caller each turn
    query: str           # current search query; rewritten on retry
    search_count: int    # 0 to 2, reset each turn
    regen_count: int     # failed citation checks this turn, 0 to 2; reset each turn
    hits: list[dict]     # serialised Hit rows from the last search
    verdict: str         # "strong" or "weak" (not 'grade': LangGraph rejects node/state name clashes)
    cited: bool          # did the last answer pass the citation check
    reply: str
    citations: list[dict]  # [{"source": ..., "section": ...}], built from the check
    history: list[dict]    # [{"q": ..., "a": ...}], kept across turns
```

Review pass (26 Nov 2026): `regen_count` range corrected from 0 to 1 to 0 to 2. The second failed citation check sets it to 2 and sends the turn to refusal.

**Invariant:** `user_id` is never in state. It is read from `config["configurable"]["user_id"]`, which comes from the header.

**HTTP contract**

| Method and path | Input | Output |
|---|---|---|
| GET `/health` | none | `{"status": "ok"}` |
| POST `/tutor/chat` | `X-User-Id`; body `{message, thread_id?}` | SSE: `step` `{node}`, then `answer` `{thread_id, reply, citations}`; or `error` `{detail}` |
| POST `/tutor/notes` | `X-User-Id`; body `{source, text}` | 201 `{chunks: n}` |
| GET `/tutor/notes` | `X-User-Id` | `{"notes": [{source, section}]}`: the caller's notes only |
| GET `/tutor/threads/{thread_id}` | `X-User-Id` | `{history: [...]}` from the caller's namespace; empty if none |

Errors: 401 when the header is missing or malformed. 422 when the message is empty or over 2000 characters. Startup fails with a `ValueError` that names the missing variables when provider or database config is absent.

## 7. Data and memory

**Table `tutor_chunks`**

| Column | Type | Note |
|---|---|---|
| `chunk_id` | text, primary key | `<owner or @lessons>/file::section::window`, for example `@lessons/lesson-02-cutting-stones.md::Batch size::0` |
| `owner_id` | text, nullable | NULL means a shared lesson |
| `source` | text | file name, for example `lesson-02-cutting-stones.md` |
| `section` | text | H2 heading text |
| `body` | text | heading plus section text |
| `embedding` | `vector(768)` | from `get_embeddings(768)` |
| `tsv` | `tsvector`, generated | `to_tsvector('english', body)` |

Every query uses `WHERE owner_id IS NULL OR owner_id = :user_id`.

**Threads:** LangGraph checkpoint key `thread_id = f"{user_id}/{client_thread_id}"`. User ids match `^[A-Za-z0-9_-]{1,64}$`, so `/` cannot appear in a user id and the prefix is unambiguous.

**Memory:** there is no separate memory store in v1. Notes are the personal memory. Chat history lives in the checkpoint under the scoped key.

**Limit (v1):** the checkpoint is an in-memory `MemorySaver`. Threads are lost on every restart, and two worker processes or replicas do not share them (section 12, item 1).

## 8. Security and isolation

- `user_id` comes from the `X-User-Id` header through `get_current_user`, which checks its format. It goes into `config["configurable"]["user_id"]`. It is never a tool argument, never in state, never LLM output.
- Every retrieval query filters by owner. Notes are the only per-user rows.
- Thread keys carry the user prefix (section 7).
- Citations: the answer's citations are checked against the retrieved (source, section) pairs. A citation that was not retrieved fails the check. The returned `citations` list is built from the verified pairs, not copied from the model text.
- Notes are data. The note text sits in a delimited block in the prompt, under the instruction to treat it as quoted material. This reduces prompt injection; it does not remove it. The citation check and the refusal path limit the damage, and the owner filter keeps one user's notes out of another user's answers.
- Limits: question at most 2000 characters; one note upload at most 50 KB, both enforced in `api.py`.
- Logs hold question length and outcome, never question text.
- Secrets: variable names only in `.env.example`. Values never enter the repo.
- **v1 auth is a demo gap.** The header is trusted, so anyone who sets `X-User-Id` can act as that user. Use it only on a private network or behind the site's own login. Entra ID comes later.

## 9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Weak first search | rewrite the query, search again, at most 2 searches | acceptance tests 2 and 3 |
| No answer in the lessons | refusal; no answer LLM call | acceptance test 2 |
| Answer without a citation | regenerate once, then refusal | acceptance test 6 |
| Answer cites a section that was not retrieved | treated the same as no citation | phase 5 unit test |
| Cross-user note read | owner filter in SQL | acceptance test 5 |
| Cross-user thread read | key scoped by user prefix | acceptance test 5 |
| Follow-up loses context | history in checkpoint; last 3 turns in prompt | acceptance test 4 |
| Empty question | route sends it to refusal | phase 6 API test |
| Question over 2000 characters | 422 from the API | phase 6 API test |
| Double click: two turns on one thread at once | per-thread `asyncio.Lock` in the API | phase 6 test |
| Provider down or slow | 30 s LLM timeout; SSE `error` event; no partial answer sent as final | phase 6 test with a failing fake |
| Provider config missing | `ValueError` at startup naming the env vars; the process does not start | phase 1 test |
| Server restart | threads lost in v1 (in memory, per process); corpus and notes survive | known gap; phase 9 extra (section 12, item 1) |
| Prompt injection in notes | delimited data block; citation check; owner filter | phase 8 check with an injected note |

## 10. Evaluation plan

**Offline (pytest, fake LLM and fake embeddings, no network)**

Written so far: acceptance tests 1 to 6 (`tests/test_acceptance.py`) and the eval fixture check (`tests/test_eval_fixture.py`). The bullets below are the plan unless this line names them as written.
- Acceptance tests 1 to 6 (phase 7).
- Chunker: headings split, overlap present, short sections kept, bad overlap rejected.
- Hybrid: RRF order, owner filter, coverage values.
- Config: missing env vars raise `ValueError` and name no values.

**Live (learner runs after Azure is set up)**
- **Retrieval:** `eval_retrieval.py` on 15 labelled questions, each with a gold (source, section). Report Recall@3 and MRR@3 for keyword only, vector only and hybrid RRF. Target Recall@3 of 0.80 or more on hybrid.
- **Refusal:** 5 unanswerable questions. Target 0.80 or more "I do not know" replies.
- **Faithfulness plan:** sample 20 answers. A judge prompt on Haiku lists each claim and whether the cited section supports it. Before trusting the judge, the learner hand-labels 10 answers. Target: the judge agrees with the learner on at least 8 of 10, then 0.90 or more of claims are supported.
- **Latency and cost:** 30 timed questions. Record `usage` tokens from each call.

Definitions: Recall@3 is the share of questions whose gold section is in the top 3 hits. MRR@3 is the mean of 1/rank of the gold section, or 0 when it is missing from the top 3.

## 11. Cost and latency budget

Worst case per answered question: up to 2 query embeddings, up to 1 rewrite call, up to 2 answer calls.

| Step | Calls | Input tokens (estimate) | Output tokens (estimate) |
|---|---|---|---|
| Query embedding | up to 2 | about 30 each | 0 |
| Rewrite (Haiku) | up to 1 | about 150 | up to 60 |
| Answer (Haiku) | up to 2 | about 1,500 (4 sections and 3 history turns) | up to 300 each |
| **Worst case total** | | **about 3,200** | **about 660** |

Cost = tokens × the deployed Haiku price. The price is not in the repo; the learner fills it in from the Foundry price sheet. These token counts are estimates; phase 8 replaces them with measured usage.

Latency estimate (to measure): embedding about 150 ms, database search about 20 ms, Haiku answer about 1.5 s. The p95 target is 6 s for the worst case.

## 12. Open questions

1. **Thread durability.** Move threads to the Postgres checkpointer before phase 9 ships, or accept lost threads on restart for the demo?
2. **Token streaming.** It needs a streamed LLM call in the answer node. Do it after time to first token is measured.
3. **Notes format.** Markdown only in v1. PDFs would need Document Intelligence; add only if the learner's notes need it.
4. **Auth.** The header trust is a demo gap. Replace it with the site's login when the tutor sits behind neuralascent.top.
5. **Ingest at scale.** Ingest on start is fine for 6 files, not for thousands. A separate ingest command is the next step.
6. **Stay on pgvector or move to Azure AI Search?** Revisit if the corpus passes about 50,000 chunks or managed ingestion is required (ADR-001).
7. **Does the Haiku judge agree with humans?** Settled by the 10 hand labels in phase 8.
8. **Closed 28 Nov (scripted, offline).** The five cases are scripted in `tests/test_unanswerable.py` (10 tests: the answer and no citation, and at most one shell command). Live behaviour is still S9.2.** Earlier note (27 Nov): the five cases are in `code/tests/fixtures/unanswerable_questions.json`: The five cases are in `code/tests/fixtures/unanswerable_questions.json`: U1 SageMaker autoscaling (site test 5), U2 GPU purchase advice, U3 OpenAI Agents SDK pricing, U4 Hugging Face Hub rate limits, U5 TRL with JAX and Flax. Each expects `not_covered`, no invented steps and no citation. Planned offline tests, not yet written as scripted-model tests: `test_unanswerable_case_gets_not_covered_and_no_citation` (parametrised over the five ids, scripted reply "not covered" from `helpers_docs.text`) and `test_unanswerable_case_makes_no_more_than_one_kb_command`. The file's shape is checked by `tests/test_module_split.py`.
9. **Closed 28 Nov for the docs tutor (`tests/test_planned_units.py`, 10 tests: chunk budget, RRF edge cases, source filter before the limit, pinned limits, source check).** The owner-filter isolation test is the lesson's `test_user_a_cannot_read_user_b_thread_or_notes`. Earlier note (27 Nov): Written 27 Nov: the module-split checks (`tests/test_module_split.py`: guard and chunker public names, fenced units kept whole, long prose cut at lines). Still planned: the chunker token-budget tests, the RRF and owner-filter tests and the config and API tests named in sections 9 and 10 and in PHASES phases 1 to 6. Write the owner-filter test first, since it guards the isolation rule.
10. **Re-upload keeps old chunks.** `ingest_text` upserts by `chunk_id`, so a note uploaded again with less text keeps the windows it no longer has, and search can return them. Fix: delete the owner's rows for that source in the same transaction as the insert.
11. **Timeout does not stop the provider call.** `stream.py` stops waiting after `TUTOR_LLM_TIMEOUT_S`, but `rewrite` and `answer` call `llm.invoke`, which blocks in a worker thread, so the HTTP call can run on and spend tokens. Fix: `ainvoke` in async nodes, measured in phase 8.

## 13. Interview questions

1. **Why is the citation check a Python set check and not an LLM judge?**
   *Hint:* the check is exact, cheap and testable offline. An LLM judge is for faithfulness, which is a separate and noisier question.
2. **How do you stop user A from reading user B's notes, even if the model asks for them?**
   *Hint:* `user_id` comes from the header into `config`. The SQL filter applies to every query. No tool or model output carries a user id.
3. **What happens when the first search and the rewritten search are both weak?**
   *Hint:* the search count caps at 2. The refusal path makes no answer call, so cost is bounded and the reply is honest.
4. **What breaks if thread state lives in memory and you run two replicas?**
   *Hint:* a follow-up can land on a replica with no state. Fix with a Postgres checkpointer or sticky routing. This is the v1 gap, stated in section 12.

## 12a. Decisions by the owner (28 Nov)

Recorded as "Decided 28 Nov: reference default; learner may change".

- **Scope follows the site's six acceptance tests.** The docs tutor (Part A) is the scope that the site asks for: the six tests in `tests/test_site_acceptance.py`, the five scripted unanswerable cases, and the unit tests. Anything the site does not ask for is out of scope unless a row in the scope table says why.
- **The learner's own neuralascent.top tutor stays a labelled extension.** It is Part B (the lesson-corpus tutor, phases E1 to E9). It is not part of the site scope, and its tests are labelled as the extension in STAGES.md and README.md. The learner may move it into scope later.

