# p21 AI tutor with agentic RAG: system design

Status: design and code written on 26 Nov 2026. **Nothing has been run.** Every check here is either offline pytest (fake LLM, fake embeddings, no network) or a live eval the learner runs after Azure is set up.

Course stack replaced: ChromaDB → PostgreSQL with pgvector (ADR-001); OpenAI models → Azure AI Foundry through LangChain classes (ADR-002). Rule-based grade and citation check (ADR-003).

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
8. **Five unanswerable questions are not written.** Section 2 and PHASES phase 8 call for 5 unanswerable questions to test the refusal target. Only the 15 gold questions exist (`tests/fixtures/eval_questions.json`). Reason: the review brief asked for the 15. Add the 5 in phase 8.
9. **Planned unit tests are not written.** The chunker, RRF and owner-filter, config and API tests named in sections 9 and 10 and in PHASES phases 1 to 6 do not exist yet. Reason: the build covered the six acceptance tests. Write the owner-filter test first, since it guards the isolation rule.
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
