# p21 AI tutor with agentic RAG (code)

Two parts in one package. **Status: offline suite run 28 Nov: 109 passed.** Nothing live has run. Design: `../docs/DESIGN.md`. Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/`.

- **Docs tutor (site scope, the main build).** Answers questions about PEFT/LoRA, TRL and the OpenAI Agents SDK from their docs. Uses a pipeline that builds a knowledge base, a hybrid search tool (vector plus BM25, RRF, source filter, token budget), a read-only KB shell, and a streamed API with URL citations. Modules: `app/docs_config.py`, `app/pipeline/`, `app/search/`, `app/kbshell/`, `app/agent/`, `app/site_api.py`, `ask.py`.
- **Lesson-corpus tutor (extension).** Answers from the learner's own lesson files and private notes, with a grade and a citation check. Modules: `app/core/`, `app/ingest/`, `app/retrieval/`, `app/graph/`, `app/stream.py`, `app/api.py` (the `/tutor/*` routes). Reuse it for your own website.

Both use Azure AI Foundry (Claude Haiku for chat, Azure OpenAI for embeddings) through LangChain classes, and PostgreSQL with pgvector.

## Layout

| Path | What it holds |
|---|---|
| `app/docs_config.py` | SOURCES (three docs sources), paths, chunk size, retrieval and shell limits. The only place a source is listed. |
| `app/pipeline/clean.py` | Cleaning (licence comments, doc tags, noise lines outside fences), page title, public URL |
| `app/pipeline/chunking.py` | Heading-aware chunks; code blocks never cut; `search_text` header |
| `app/pipeline/packing.py` | Units (code fences, prose paragraphs), line-cut of big prose, token packing |
| `app/pipeline/corpus.py` | Step 2: documents.jsonl and chunks.jsonl (rerunnable) |
| `app/pipeline/kb.py` | Step 3: `raw/` (frontmatter), `generated/` (manifest, headings, symbols) |
| `app/pipeline/wiki.py` | Step 3: `wiki/` index, one LLM overview per source, topic pages |
| `app/pipeline/index.py` | Step 4: embed `search_text` in batches, upsert, delete stale rows |
| `app/search/doc_index.py` | `IndexRow`, the `DocIndex` protocol, `MemoryDocIndex` (tests) |
| `app/search/pg_docs.py` | `PgDocIndex`, the pgvector table `doc_chunks` (written, not run) |
| `app/search/bm25.py` | BM25 keyword scores, source filter before ranking |
| `app/search/fusion.py` | RRF (k = 60) and the token budget |
| `app/search/retrieve.py` | `DocRetriever.search(query, sources)` |
| `app/kbshell/options.py` | `GuardError`, usage text, option parsing, path jail (ADR-005) |
| `app/kbshell/guard.py` | Allow-list, per-program handlers, `-m` and `-maxdepth` rules, `validate` (ADR-005) |
| `app/kbshell/run.py` | `execute_command`: `shell=False`, 8 s timeout, 12,000-character cap |
| `app/agent/prompts.py` | System prompt: six sections, sources listed per turn |
| `app/agent/tools.py` | `retrieve_tutor_context` and `run_kb_command` (`content_and_artifact`) |
| `app/agent/agent.py` | `create_agent` with `dynamic_prompt` and `ToolCallLimitMiddleware` (ADR-004) |
| `app/agent/events.py` | `stream_turn`: tool-call, tool-result, text-delta, sources, finish |
| `app/agent/site.py` | `build_site_state` (injected parts) and `load_site_from_env` (fails fast) |
| `app/site_api.py` | `GET /api/tools`, `POST /api/chat` (SSE). Included by `app/api.py`. |
| `ask.py` | Terminal client: prints every step, the answer and the sources |
| `app/core/llminfo.py` | `get_llm(max_tokens)` and `get_embeddings(dimensions)`; fail fast |
| `app/ingest/chunk.py` | Lesson extension: heading-aware chunks with word overlap; fence-safe (fixed 27 Nov) |
| `app/graph/answer.py` | Lesson extension: answer and citation check; `<retrieved>` escaping (fixed 27 Nov) |
| `tests/fixtures/docs/` | FICTIONAL docs pages for the docs tutor, plus `eval_docs.json` (10 queries) |
| `tests/fixtures/corpus/` | FICTIONAL lesson files for the extension |

## Offline tests (no network, no `.env`)

Needs Python 3.11 or newer.

```bash
cd code
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Five commands to a green run. Offline tests use a scripted chat model (`tests/helpers_docs.py`) and deterministic fake embeddings. Two tests in `test_kb_shell.py` run `grep`, `cat`, `sed` and `wc`; none needs `rg`.

Test files by phase: `test_docs_chunking` (S2), `test_kb_build` (S3, S4 index), `test_retrieval` (S4), `test_kb_shell` (S5), `test_docs_agent` (S6), `test_site_acceptance` (S7, the six site tests), `test_site_api` (S7), `test_extension_fixes`, `test_acceptance` and `test_eval_fixture` (extension).

## Live run (after the pipeline is run and Azure is set up)

```bash
cp .env.example .env            # fill in the values; never commit .env
# Pipeline (network and Azure needed). Run from code/.
#   1. git sparse checkout of each source's docs folder into data/docs/<source>/ (stage S8.1)
python -c "from app.pipeline.corpus import build_corpus; print(build_corpus())"
python -c "from app.pipeline.kb import build_kb; from app.pipeline.corpus import read_documents; print(build_kb(read_documents()))"
python -c "from app.pipeline.corpus import read_documents; from app.pipeline.kb import build_kb; from app.pipeline.wiki import write_wiki; from app.core.llminfo import get_llm; d=read_documents(); build_kb(d); write_wiki(d, get_llm())"
python -c "from app.pipeline.corpus import chunk_documents, read_documents; from app.pipeline.index import index_chunks; from app.core.llminfo import get_embeddings; from app.search.pg_docs import PgDocIndex; from sqlalchemy import create_engine; import os; i=PgDocIndex(create_engine(os.environ['DATABASE_URL']), 768); i.ensure_schema(); print(index_chunks(chunk_documents(read_documents()), get_embeddings(768), i))"
# Ask from the terminal (prints every step)
python ask.py "How do I choose the LoRA rank and alpha in PEFT?" --sources peft
# Web API
uvicorn app.api:app --reload --port 8001
curl -N -H "Content-Type: application/json" -d '{"message": "What is a handoff?", "sources": ["openai_agents"]}' http://localhost:8001/api/chat
```

The pipeline commands above are shown inline for the learner. Stage S8.2 turns them into a short script the learner writes. The `DATABASE_URL` used here must point at PostgreSQL 18 with pgvector.

The lesson extension's live steps (its own `/tutor/*` routes) are in the extension section of `../docs/STAGES.md`.

## Verify on first install

Nothing has been run. These names were written from memory or from the site's code. Check each one on the first `pytest` run or the first live run:

1. `langchain.agents.create_agent`, `langchain.agents.middleware` (`ModelRequest`, `ToolCallLimitMiddleware` with `tool_name=` and `run_limit=`, `dynamic_prompt`), `langchain.tools` (`ToolRuntime`, `tool`). Check the installed version's names and the `request.runtime.context` attribute.
2. `tests/helpers_docs.py`: a `GenericFakeChatModel` subclass that overrides `_generate`, `_stream` and `bind_tools`. Check that `create_agent` accepts it, and that `AIMessageChunk(tool_calls=...)` gives the agent a tool call in the `updates` stream. If the tool calls are lost, the scripted tests fail with "no tool-call events".
3. `ToolRuntime[TutorContext]` injection inside a closure in `app/agent/tools.py`.
4. `ToolCallLimitMiddleware`: the ninth `run_kb_command` gets an error result that mentions a limit (`test_kb_command_calls_are_capped_per_question` looks for the word "limit").
5. `langchain_core` fake and message imports: `GenericFakeChatModel`, `DeterministicFakeEmbedding`, `ChatGenerationChunk`, `AIMessageChunk`.
6. `app/search/pg_docs.py`: `= ANY(:sources)` with a Python list through psycopg; `CAST(:vec AS vector)`; the `vector` extension is installed.
7. `rg` is installed if the `rg` forms are used at run time (`brew install ripgrep` or `apt install ripgrep`). Without it, the runner returns the "not installed" message.
8. `pathlib.Path.is_relative_to` (Python 3.9+) and `asyncio.timeout` in the lesson `stream.py` (3.11+).

## Fix pass (27 Nov 2026)

- Scope: added the scope table (60 rows) to `docs/DESIGN.md`; made the docs tutor the main build (Part A); kept the lesson tutor as Part B.
- Added `app/docs_config.py` (one source list and limits, with site values).
- Added `app/pipeline/` (clean, chunking, corpus, kb, wiki, index).
- Added `app/search/` (doc_index, bm25, fusion, retrieve, pg_docs).
- Added `app/kbshell/` (guard with the allow-list and path jail, run with `shell=False`).
- Added `app/agent/` (prompts, tools, agent with `create_agent`, events, site wiring).
- Added `app/site_api.py` (`/api/tools`, `/api/chat` SSE with 422 checks) and included it in `app/api.py`; the lifespan sets `app.state.site`.
- Added `ask.py` (terminal client; `format_event` is tested).
- Fixed the audit bug: `app/ingest/chunk.py` now keeps `#` lines inside code fences and never splits a fence (test: `test_extension_fixes.py`).
- Fixed the audit bug: `app/graph/answer.py` `_escape_block` stops note text from closing `<retrieved>` (test: `test_extension_fixes.py`).
- Import order: `tests/helpers.py` imports app modules inside its functions, so a phase test collects without later phases.
- Added the six site acceptance tests (`tests/test_site_acceptance.py`), with their mechanics checked offline.
- Added ADR-004 (create_agent), ADR-005 (KB shell allow-list), ADR-006 (BM25 and RRF); extended ADR-001 and ADR-002 for the site swaps.
- Added `langchain>=1.0` to `requirements.txt`.
- Rewrote `docs/PHASES.md` (S1 to S9, E1 to E9) and `docs/STAGES.md` (site stages with 13 blocks; extension phase-end blocks wrapped).
- Not written, by rule: the git download step, the chat page (`frontend/`), the live evaluation, and the demo recording. Each has a stage and a design row.

## Known gaps (stated, not hidden)

- **Docs tutor threads** are in memory (`InMemorySaver`). A restart loses history. Postgres checkpointer: extension phase E9.
- **No citation check on the docs tutor.** Citations come from tool artifacts; the wording of an answer is not compared with them. Open item A12.1 in DESIGN.
- **Thread ids are not owned.** The server issues ids with uuid4; a client that sends its own id can read that thread.
- **Token streaming** is per model turn, not per token, in the offline fake; the live model streams tokens.
- **Module size.** Closed 27 Nov (see below): `guard.py` and `chunking.py` are split.
- **Extension (lesson tutor):** the planned unit tests for the chunker, RRF, config and API are still not written (DESIGN Part B, section 12 item 9). Re-upload keeps old chunks (section 12 item 10). The timeout does not stop a running provider call (section 12 item 11). Five unanswerable questions not written (section 12 item 8).
- **Latency and cost** are not measured. Stage S9 measures them.
- **BM25 on the real corpus** is in memory; about 1,100 chunks is fine, more needs a search service (ADR-006).

## Open items for the lead

- Stage S8 (live pipeline) and S9 (live gate) need the learner's Azure and PostgreSQL. Nothing live has run.
- `data/` is generated output. Closed 27 Nov: `code/.gitignore` ignores `data/`, `chroma/`, `.env` (the `.env.example` stays), `.venv/` and caches.

## Closed in the 27 Nov open-items pass

- Module size: `app/kbshell/guard.py` split into `options.py` (66 lines: error, usage, option parsing, path jail) and `guard.py` (137 lines: handlers and `validate`). `guard.py` re-exports `GuardError` and `validate`, so `run.py` and the tests import as before.
- Module size: `app/pipeline/chunking.py` split into `packing.py` (77 lines: units, big-prose cut, packing) and `chunking.py` (96 lines). `count_tokens` is re-exported from `chunking.py` for `app/search/retrieve.py`.
- `code/.gitignore` added (`data/`, `chroma/`, `.env` with `.env.example` kept, `.venv/`, caches).
- Five unanswerable questions written as data: `tests/fixtures/unanswerable_questions.json` (U1 to U5). Their scripted tests are planned, not written (DESIGN section 12, item 8).
- Regression test for the split: `tests/test_module_split.py` (public names still resolve; fenced units stay whole; a long prose unit is cut at lines). It fails before the split because the new modules do not exist.
- STAGES re-checked for the files that changed: S2.2 (chunking and packing pointers, review checklist, recall points) and S5.1 (options and guard pointers, real test file name). Other stage pointers were not re-checked line by line.
- Audit bugs for the lesson chunker and the `<retrieved>` escape were already fixed in an earlier pass with tests in `tests/test_extension_fixes.py`. Re-read in this pass; no change.

## Still open after the 27 Nov pass

- Not run: everything (no pytest, no live pipeline, no Azure).
- The scripted tests for the five unanswerable cases and the chunker token-budget tests are planned, not written.
- Stage pointers in the other stages are unchecked line by line.
- Scope table in `docs/DESIGN.md` was not extended in this pass.


Test run 27 Nov: 89 passed. Fixed: numpy missing from the venv (now in requirements.txt, caused 24 NameError failures); kbshell/options.py now accepts bundled short flags like grep -rn; pipeline/clean.py strips [[autodoc]] lines that have trailing text.

## Closed in the 28 Nov build pass

Run offline: `pytest -q` from `code/` gives 109 passed (89 before, plus 20 new). Live steps are still not run.

- Five unanswerable questions (DESIGN section 12, item 8): `tests/test_unanswerable.py`, 10 tests. Each case from `tests/fixtures/unanswerable_questions.json` gets a scripted refusal: the answer says the docs do not cover it, has no link and no numbered steps; a second test allows at most one `run_kb_command`. Scripted, so it checks wiring, not model quality (S9.2).
- Planned unit tests (DESIGN section 12, item 9): `tests/test_planned_units.py`, 10 tests. Chunk token budget, RRF edge cases, the source filter before the limit (`MemoryDocIndex.dense`), the pinned retrieval and shell limits, and the source-list rule in `app/site_api.py`. The owner-filter test is the lesson's `test_user_a_cannot_read_user_b_thread_or_notes`.
- Decisions recorded in DESIGN section 12a (28 Nov, reference default, learner may change): scope follows the site's six acceptance tests; the neuralascent.top tutor stays a labelled extension (Part B).
- STAGES re-checked: 63 pointers in the site stages and 8 in the extension stages were checked for bounds and for the named symbol. No pointer was wrong; the flags were descriptive words in parentheses. New stages S7.3 and S7.4 cite the new tests with real line numbers.

Verify on first install (from `code/`):
1. `pytest tests/test_unanswerable.py tests/test_planned_units.py` (expect 20 passed, offline).
2. `pytest` for the full run (expect 109 passed).

Remaining open items: DESIGN section 12, items 1 to 7, 10 and 11 (thread durability, token streaming, notes format, auth, ingest at scale, pgvector versus Azure AI Search, judge agreement, re-upload keeps old chunks, timeout does not stop a provider call). Latency and cost are measured only in S9. Faithfulness of citations on the five unanswerable cases is a live check.

