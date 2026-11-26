# p21 AI tutor with agentic RAG (code)

An AI tutor that answers from markdown lessons, cites the file and section it used, searches again at most once when the first results are weak, and says "I do not know" when the lessons do not answer. Notes and chat threads are private to each user.

**Status:** written, not run. Design and phase plan: `../docs/DESIGN.md` and `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

| Path | What it holds |
|---|---|
| `app/core/llminfo.py` | `get_llm()` (Claude Haiku on Azure AI Foundry) and `get_embeddings()` (Azure OpenAI). Raise `ValueError` when config is missing. |
| `app/core/config.py` | `load_settings()` from env: `DATABASE_URL`, `TUTOR_CORPUS_DIR`, `TUTOR_EMBED_DIM`, `TUTOR_LLM_TIMEOUT_S` |
| `app/ingest/chunk.py` | Heading-aware markdown chunks with word overlap (pure Python) |
| `app/ingest/ingest.py` | Chunk, embed and store a folder of lessons or one user's note |
| `app/retrieval/` | `text.py` (tokens, coverage), `store.py` (store protocol and in-memory store), `hybrid.py` (keyword plus vector, RRF), `pg_store.py` (pgvector) |
| `app/graph/` | `state.py`, `nodes.py` (route, search, grade, rewrite, refuse), `answer.py` (answer, cite_check), `tutor.py` (graph assembly, thread scoping) |
| `app/stream.py` | SSE turn streaming: `step`, `answer`, `error` events; one lock per thread |
| `app/api.py` | FastAPI: `/tutor/chat` (SSE), `/tutor/notes`, `/tutor/threads/{id}`, `/health`. `X-User-Id` header required. |
| `tests/test_acceptance.py` | The six acceptance tests, on the real graph with a scripted chat model |
| `tests/helpers.py` | Scripted chat model, graph builder, note helper |
| `tests/fixtures/corpus/` | Six FICTIONAL lesson files, each labelled as fictional |
| `tests/fixtures/eval_questions.json` | 15 FICTIONAL gold questions: question, expected file, expected section |
| `tests/test_eval_fixture.py` | Checks that each gold pair is a real section of the corpus |

## Offline tests (no network, no `.env` needed)

Needs Python 3.11 or newer (`asyncio.timeout` in `app/stream.py`).

```bash
cd code
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

What is covered: the six acceptance tests, and the eval fixture check (every gold question points at a real corpus section). Unit tests for the chunker, RRF, owner filter, config and API are planned in `docs/PHASES.md` and are not written yet.

## Live run (after Azure and PostgreSQL are set up)

```bash
cp .env.example .env          # fill in the values; never commit .env
# PostgreSQL 18 with pgvector on port 5433, database "tutor"
uvicorn app.api:app --reload --port 8001
curl -N -H "X-User-Id: user-a" -H "Content-Type: application/json" \
     -d '{"message": "What is the batch size?"}' http://localhost:8001/tutor/chat
```

Startup ingests the corpus folder into `tutor_chunks`. A missing variable stops the process with a message that names it.

## Verify on first install

Nothing has been run. These import paths and parameter names were checked from memory when the code was written. Check them on the first `pytest` run:

- `langgraph.checkpoint.base`, `langgraph.checkpoint.memory` (`MemorySaver`) and `langgraph.graph` (`StateGraph`, `START`, `END`) import from the installed `langgraph`.
- `langchain_core.embeddings.DeterministicFakeEmbedding` and `langchain_core.language_models.fake_chat_models.FakeListChatModel` import.
- `langchain_anthropic.ChatAnthropic` accepts `api_key=` and `base_url=`, and `langchain_openai.AzureOpenAIEmbeddings` accepts `dimensions=`. Only the live run (`app/core/llminfo.py` via `app/api.py`) uses them.

## Known gaps (stated, not hidden)

- **Threads are in memory** (`MemorySaver`, one process). Restart loses chat history, and two worker processes or replicas do not share threads. Postgres checkpointer is a phase 9 item (DESIGN section 12, item 1).
- **No token streaming.** The SSE stream sends `step` events and one `answer` event.
- **`X-User-Id` is trusted.** Anyone who sets it can act as that user. Use only on a private network or behind the site's login.
- **Ingest runs on every start** and re-embeds the corpus. Fine for six files, not for thousands.
- **Grading is by keyword coverage**, so a paraphrase with no shared words goes "weak" (ADR-003).
- **Re-uploading a note keeps its old chunks** (DESIGN section 12, item 10).
- **The timeout does not stop a running provider call**, because the LLM calls block (DESIGN section 12, item 11).
- **Eval set is 15 gold questions only.** The 5 unanswerable questions are still to write (DESIGN section 12, item 8).

## Review pass (26 Nov 2026)

Static read only. Nothing was run.

- Added `tests/fixtures/eval_questions.json` (15 fictional gold questions) and `tests/test_eval_fixture.py` (each gold pair must be a corpus section).
- `docs/PHASES.md`: four phase-end interview questions at the end. Phase 8 says the 5 unanswerable questions are still to write.
- Threads in memory: stated as a limit in `docs/DESIGN.md` sections 2, 7 and 9, in this README, and as a comment in `app/graph/tutor.py`.
- `docs/DESIGN.md`: `GET /tutor/notes` returns `{"notes": [...]}`; `regen_count` runs 0 to 2 (note added under section 6); `chunk_id` includes the owner prefix; edge routers are in `nodes.py` and `answer.py`; section 10 says what is written; "(target)" removed from the 50 KB note limit, which the API enforces.
- `docs/adr/ADR-002`: graph wiring is `build_tutor_graph(deps)`. `docs/adr/ADR-001`: thread store is in memory in v1.
- README: Python 3.11 requirement, first-install checks, layout rows, known gaps.

**Open issues** (DESIGN.md section 12, items 8 to 11):
- Five unanswerable questions not written (phase 8).
- Planned unit tests not written: chunker, RRF and owner filter, config, API.
- Re-upload keeps old chunks.
- The timeout does not stop the blocking LLM call.
- AGENTS.md asks for four interview questions per phase. Only the project set of four is written, as the known-issues list asked.
