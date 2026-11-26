# p21 AI tutor with agentic RAG: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep every answer key hidden until the learner has answered. Re-read each reference line range before quoting it: the reference was never run and can be wrong (see "Known reference issues" in each stage).

Learner folder: `excersices/Capstone-Practice/p21-ai-tutor-agentic-rag/` (it does not exist yet; create it with `app/`, `tests/`, `pytest.ini` and `requirements.txt`). Reference: `excersices/AWS-Capstone-Projects/p21-ai-tutor-agentic-rag/code/`.

Rules for this project: all tests in stages 1 to 7 are offline (fake LLM, fake embeddings, no network, no `.env`). The corpus is FICTIONAL. Live Azure and PostgreSQL checks start in phase 8, after the offline gate passes. The reference has no tests for config, chunking, RRF, owner filter, API, eval harness or checkpointer; the learner writes those.

## Module warm-up (once, before Phase 1)

1. Why does `get_llm()` raise `ValueError` when config is missing, instead of returning a canned reply?
2. Where must `user_id` come from, and why must it never be an LLM-chosen argument or a state key?
3. Why fuse keyword and vector results by rank (RRF) and not by adding raw scores?
4. Why are the grade and the citation check plain Python and not an LLM judge?

<details><summary>Answer key (tutor only)</summary>

1. Fail fast: a canned reply hides a broken deployment (ADR-002, "Silent fallback"). The message names the env var names, never values.
2. From the `X-User-Id` header through `get_current_user`, into `config["configurable"]`. Never LLM output: isolation by construction (DESIGN section 8; `state.py` has no user key).
3. Keyword scores are counts and vector scores are cosines, so their scales differ. RRF uses only position: 1/(k+rank), k=60 (`hybrid.py:34-43`).
4. The check is exact, cheap and testable offline. A judge can agree with an invented citation; a set check cannot (ADR-003).

</details>

## Phase 1: Scaffold

Delivers: package layout, config and LLM/embedding helpers, pytest setup, six fictional lesson files. Done when: `pytest` collects with zero import failures, and `get_llm()` and `get_embeddings()` raise `ValueError` with no env vars set, naming the variables but no values.

### Stage 1.1: Settings and LLM/embedding helpers

1. **Goal:** `app/core/config.py` and `app/core/llminfo.py` exist, import with an empty environment, and fail fast.
2. **Files the learner creates or edits:** `app/core/config.py`, `app/core/llminfo.py`, `app/core/__init__.py`, `pytest.ini`, `requirements.txt`, `tests/test_config.py`.
3. **Reference:** `code/app/core/config.py:15-39` (Settings 15-20, load_settings 23-39); `code/app/core/llminfo.py:12-57` (`_env` 15-16, `get_llm` 19-35, `get_embeddings` 38-57); `code/pytest.ini:1-4`; `code/requirements.txt:1-12`.
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `collections.abc.Mapping`, `pathlib.Path`, `os.getenv`, `str.removesuffix`, `langchain_anthropic.ChatAnthropic`, `langchain_openai.AzureOpenAIEmbeddings`, `raise ValueError`, `from __future__ import annotations`.
5. **Concept questions before coding:**
   - Why read env vars inside the function and not at import time?
   - Why does `load_settings` take an optional `env` mapping?
   - Why `removesuffix("/v1/messages")` and not `rstrip("/v1/messages")`?

   <details><summary>Answer key (tutor only)</summary>
   Import must not need config, so tests and tools can import without it. The mapping makes the function a pure function of its input. `rstrip` removes any trailing characters from a set, not a suffix string.
   </details>

6. **Pseudocode:**
   1. In `config.py`, a frozen `Settings` dataclass with four fields.
   2. `load_settings(env=None)`: use `os.environ` when `env` is None.
   3. Strip `DATABASE_URL` and `TUTOR_CORPUS_DIR`; raise `ValueError` naming the missing variable.
   4. Read `TUTOR_EMBED_DIM` (default "768") with `int`, and `TUTOR_LLM_TIMEOUT_S` (default "30") with `float`.
   5. In `llminfo.py`, `_env(name)` returns the stripped `os.getenv` value or "".
   6. `get_llm(max_tokens=400)`: endpoint = strip, `rstrip("/")`, `removesuffix("/v1/messages")`; if endpoint, model or key is empty, raise `ValueError` naming the three variables; return `ChatAnthropic(model, api_key, base_url, max_tokens, temperature=0)`.
   7. `get_embeddings(dimensions=768)`: raise if dimensions <= 0; read endpoint, deployment, key and API version (default "2024-10-21"); raise naming the variables; return `AzureOpenAIEmbeddings(...)`.
   8. `tests/test_config.py`: `pytest.raises(ValueError, match="DATABASE_URL")`, and a happy-path `load_settings` call with a dict.
7. **Learner writes:**
   - [ ] `Settings` (fields `database_url`, `corpus_dir` as Path, `embed_dim`, `llm_timeout_s`) and `load_settings(env=None)`.
   - [ ] `_env`, `get_llm(max_tokens=400)`, `get_embeddings(dimensions=768)`.
   - [ ] `pytest.ini`: `[pytest]`, `pythonpath = .`, `testpaths = tests`.
   - [ ] `requirements.txt` with the same twelve packages as the reference.
   - [ ] `tests/test_config.py` with two tests.
8. **Review checklist (tutor):**
   1. Both helpers read env inside the function body, not at module top level.
   2. Every `ValueError` message names variable names only; no f-string includes a value.
   3. `get_llm` checks endpoint, model and key together (`llminfo.py:24`).
   4. `ChatAnthropic` has `temperature=0`.
   5. `get_embeddings` checks `dimensions <= 0` before reading env (`llminfo.py:40-41`).
   6. `Settings` is frozen and `corpus_dir` is a `Path`.
   7. `python -c "import app.core.llminfo"` works with an empty environment.
9. **Common mistakes:**
   - Module-level `ENDPOINT = os.getenv(...)`: import reads config. Spot: a name assigned from `os.getenv` outside a function.
   - No `.strip()`: a trailing space from `.env` breaks the URL. Spot: `os.getenv` used without strip.
   - Echoing a value in the error. Spot: `f"...{endpoint}"` inside a raise.
   - `int(os.getenv(...))` with no default: `TypeError` instead of a clear error. Spot: no `or "768"`.
10. **Verify:** from the learner folder, `env -i PATH="$PATH" python -c "from app.core.llminfo import get_llm; get_llm()"`. Pass: a `ValueError` naming `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME` and `AZURE_API_KEY`, with no values. Then `pytest tests/test_config.py -q`.
11. **Known reference issues:** no config or llminfo tests exist (DESIGN section 12, item 9). `int()` on a bad `TUTOR_EMBED_DIM` echoes the value in Python's own message; these are not secrets, so accept it and say so if asked. `get_llm` defaults to `max_tokens=400` (`llminfo.py:19`); DESIGN section 11 expects rewrites near 60 tokens (see Stage 4.2).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is `load_settings` a pure function of a mapping? Points: testable, no global mutation, no read at import.
    2. What does `removesuffix` do, and why is it safer than `rstrip`? Points: removes the exact suffix; `rstrip` removes any trailing characters from the set.
    3. What does `temperature=0` give you, and what does it not guarantee? Points: repeatable output, not identical text (ADR-002 consequences).
    </details>
13. **Done when:** both helpers raise `ValueError` with no env vars, the message names variables and no values, and `tests/test_config.py` passes.

### Stage 1.2: Package layout and fictional corpus

1. **Goal:** the package tree and six fictional lesson files exist; pytest collects with zero import errors.
2. **Files the learner creates or edits:** `app/__init__.py`, `app/ingest/__init__.py`, `app/retrieval/__init__.py`, `app/graph/__init__.py`, `tests/fixtures/corpus/lesson-01-quarry-overview.md`, `lesson-02-cutting-stones.md`, `lesson-03-keyword-and-vector-search.md`, `lesson-04-fusing-results.md`, `lesson-05-measuring-recall.md`, `lesson-06-citations-and-refusals.md`.
3. **Reference:** `code/app/__init__.py:1-2`; `code/app/graph/__init__.py:1`; corpus headings (checked by grep): lesson-01 H1 at line 1, H2 "What a quarry is" line 5, "Glossary" line 9; lesson-02 "Batch size" line 7, "Overlap" line 11; lesson-03 "Keyword lookup" line 5, "Vector lookup" line 9; lesson-04 "Reciprocal rank fusion" line 5; lesson-05 "Recall at three" line 5; lesson-06 "Citations" line 5, "When the lessons are silent" line 9.
4. **Concepts to look up:** package `__init__.py`, `pytest --collect-only`, `pythonpath` in `pytest.ini`, Markdown `#` vs `##`, blockquote `>`.
5. **Concept questions before coding:**
   - Why must each fixture be labelled fictional?
   - Why must H2 names match `eval_questions.json` exactly (Phase 8)?
   - What does `pythonpath = .` let tests import?

   <details><summary>Answer key (tutor only)</summary>
   Not real course material, and no real source is implied. Gold pairs are compared as strings, so a case or spacing difference breaks them. `pythonpath = .` lets tests import `app.*` and `tests.helpers`.
   </details>

6. **Pseudocode:**
   1. Create the package folders and one-line docstrings in each `__init__.py`.
   2. Each lesson: one H1 title, one blockquote line marking it FICTIONAL (the chunker drops it), then H2 sections with the exact names above, each with a few sentences.
   3. Keyword rules for Phase 7 (check by grep; write your own text): no file contains "code", "vault", "capital", "france", "big" or "group"; the "Batch size" section contains "batch size"; the "Overlap" section contains "overlap".
7. **Learner writes:**
   - [ ] Five `__init__.py` files (one docstring line each).
   - [ ] Six lesson files with the exact file names above.
   - [ ] Each lesson has exactly one `# ` line and the H2 names listed.
8. **Review checklist (tutor):**
   1. Each lesson has one `# ` H1 and the exact H2 names (case and spacing).
   2. Each lesson has a `>` FICTIONAL line.
   3. No real organisation names or course material.
   4. `grep -il "code\|vault\|capital\|france\|big\|group" tests/fixtures/corpus/*.md` prints nothing.
   5. `grep -c "^## " tests/fixtures/corpus/*.md` gives 2, 2, 2, 1, 1, 2 for lessons 01 to 06.
   6. No text sits above the first H2 except the H1 and the blockquote (it would land under "Introduction", `chunk.py:31`).
9. **Common mistakes:**
   - H3 (`###`) used for sections: the chunker splits only on `## ` (`chunk.py:34`), so sections merge. Spot: a `###` line in a lesson.
   - Trailing colon on a heading ("Batch size:"): the gold pair will not match. Spot: heading text in `grep "^## "`.
   - An `app/` folder without `__init__.py`: imports break. Spot: missing file in the tree.
10. **Verify:** from the learner folder, `pytest --collect-only -q` shows zero errors. Then the two greps in review items 4 and 5.
11. **Known reference issues:** none in the fixtures. `split_sections` also splits on a `## ` line inside a fenced code block (`chunk.py:34`); the fixtures have no code blocks.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does the chunker drop H1 and `>` lines (`chunk.py:38-39`)? Points: titles and labels are not content; keep them out of retrieval.
    2. What happens to text above the first `##`? Points: stored under the "Introduction" section (`chunk.py:31`).
    3. Why keep fixtures fictional and offline? Points: tests need no network or licence; expected answers stay fixed.
    </details>
13. **Done when:** `pytest --collect-only` runs with no import error, and the six files match the heading list.

**Phase 1 end.** Evidence Ledger prompt: ask for *Ran & Passed* (the `get_llm` error check, `test_config.py`, collect-only), *Read statically* (llminfo fail-fast paths), *Untested* (live Azure config; the import paths in `Verify on first install`, README lines 50-56).

Four senior interview questions:
1. Why does `get_embeddings` take `dimensions` and not read it from the table? Hint: the vector column size is fixed in the schema, so the embedder and the DB must agree (DESIGN section 4).
2. If Azure rotates a key, what changes in your code? Hint: nothing in code; the env value changes; the helper fails fast at startup, not per request.
3. Why not one helper that hides the provider completely? Hint: keep names provider-agnostic, but the classes stay LangChain's (ADR-002, "Alternatives").
4. What is the cost of failing at startup instead of at the first request? Hint: a deploy that never starts is visible at once; a silent fallback reply is not (ADR-002).

## Phase 2: Chunking and ingest

Delivers: heading-aware chunks with overlap, and an ingest that writes owner-prefixed chunk rows through a store protocol. Done when: each H2 is its own chunk; a section over 150 words gives windows sharing 25 words; a short section stays one chunk; `overlap >= max_words` raises `ValueError`; chunk ids are unique across the corpus.

### Stage 2.1: Heading-aware chunker (pure functions)

1. **Goal:** `chunk_markdown` turns one markdown file into `Chunk` rows with overlap, with no I/O.
2. **Files the learner creates or edits:** `app/ingest/chunk.py`, `tests/test_chunk.py`.
3. **Reference:** `code/app/ingest/chunk.py:7-8` (defaults 150 and 25), `11-20` (`Chunk`, `chunk_id`), `23-43` (`split_sections`), `46-72` (`chunk_markdown`: validation 53-56, step 58, seen counter 60 and 65-66, empty skip 63, windows 67-71).
4. **Concepts to look up:** `@dataclass(frozen=True)`, `str.splitlines`, `str.startswith(tuple)`, `str.split()`, `range(0, n, step)`, `enumerate`, `dict.get`.
5. **Concept questions before coding:**
   - Why keep the heading at the top of each section body?
   - Why overlap windows at all?
   - Why must the chunker have no I/O?

   <details><summary>Answer key (tutor only)</summary>
   The heading words must be searchable, so the query "batch size" can match "Batch size". Overlap keeps a fact that crosses a window edge whole in at least one window (recall insurance). Pure functions give the same chunks for the same text, and tests need no files.
   </details>

6. **Pseudocode:**
   1. `Chunk`: fields `source`, `section`, `window`, `text`; property `chunk_id` = `source::section::window`.
   2. `split_sections`: walk lines; a line starting `## ` flushes the previous (heading, body) and starts a new section whose body begins with the heading text; skip lines starting `# ` or `>`; keep other lines; flush at the end.
   3. `chunk_markdown`: raise `ValueError` if max_words <= 0, overlap < 0, or overlap >= max_words; `step = max_words - overlap`.
   4. For each (heading, body): `words = body.split()`; skip if empty; bump `seen[heading]`; label is the heading, or "heading (n)" when n > 1.
   5. For each `start` in `range(0, len(words), step)`: piece = `words[start:start+max_words]`; append `Chunk` with the window index; stop after the piece that reaches the end.
7. **Learner writes:**
   - [ ] `Chunk` dataclass (four fields) with the `chunk_id` property.
   - [ ] `split_sections(markdown)` returning a list of (heading, body) pairs.
   - [ ] `chunk_markdown(source, markdown, max_words=150, overlap_words=25)`.
   - [ ] `tests/test_chunk.py` with five tests: H2 split; a body over 150 words gives windows where window 1 starts with the last 25 words of window 0; a short section is one chunk; bad overlap raises; chunk ids unique over the fixture corpus.
8. **Review checklist (tutor):**
   1. `step` is `max_words - overlap_words` (`chunk.py:58`), not `max_words`.
   2. The loop stops after the window that reaches the end (`chunk.py:70-71`); no duplicate tail.
   3. Empty sections are skipped before `seen` increments (`chunk.py:63-65`), so "(2)" labels stay correct.
   4. H1 and blockquote lines are dropped (`chunk.py:38-39`).
   5. Validation runs before any work (`chunk.py:53-56`) and raises `ValueError`.
   6. The "(2)" label goes into `section`, so the second section has a different `chunk_id`.
9. **Common mistakes:**
   - `step = max_words` (no overlap): the shared-25-words test fails. Spot: window 1 starts exactly where window 0 ends.
   - Splitting on `#` instead of `##`: the H1 becomes a section. Spot: "Quarry overview" as a section name.
   - Counting `seen` before the empty check: a second same-named section becomes "(3)". Spot: a label jump in the test.
   - Heading left out of the body: a keyword query on the heading misses. Spot: the body lacks the heading words.
10. **Verify:** from the learner folder, `pytest tests/test_chunk.py -q`. Pass: five tests green. Then `python -c` on a 300-word body (no heading) and check the windows: three windows, the last one short.
11. **Known reference issues:** `split_sections` splits on a `## ` line inside a fenced code block (`chunk.py:34`) and drops any `>` line, including `>` inside code (`chunk.py:38`). The fixtures avoid both. A real heading equal to "X (2)" could collide with a generated label; unlikely, not handled.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does the second "Overlap" section become "Overlap (2)", and what does a citation to it look like? Points: `seen` counter (`chunk.py:60-66`); the citation copies the label text.
    2. What breaks if `overlap_words >= max_words`? Points: `step` is zero or negative; `range` raises or yields no windows; the check (`chunk.py:55-56`) stops it early.
    3. Why is `chunk_id` built from source, section and window? Points: unique per window; citations name the section, not the window.
    </details>
13. **Done when:** the five chunker tests pass, and the learner can say which line makes the overlap.

### Stage 2.2: Ingest through a store protocol

1. **Goal:** `ingest_text` and `ingest_dir` write `StoredChunk` rows through a `TutorStore` protocol, with owner-prefixed ids. A list-backed fake store is enough until Phase 3.
2. **Files the learner creates or edits:** `app/retrieval/store.py` (only `StoredChunk` and the `TutorStore` protocol with `add` for now), `app/ingest/ingest.py`, `tests/test_ingest.py`.
3. **Reference:** `code/app/ingest/ingest.py:1-6` (docstring: owner prefix), `13-14` (imports), `16` (`SHARED_PREFIX`), `19-20` (`DocEmbedder`), `23-50` (`ingest_text`; empty check 32-33, embed 35, prefix 36, zip strict 47), `53-59` (`ingest_dir`, sorted glob 56); `code/app/retrieval/store.py:16-23` (`StoredChunk`), `26-33` (`TutorStore` protocol).
4. **Concepts to look up:** `typing.Protocol`, `zip(..., strict=True)`, `Path.glob`, `Path.read_text(encoding=...)`, `sorted`, `owner_id or "@lessons"`.
5. **Concept questions before coding:**
   - Why does the chunk id get an owner prefix?
   - Why is the embedder a Protocol and not a concrete class?
   - What does `zip(..., strict=True)` protect?

   <details><summary>Answer key (tutor only)</summary>
   Two users' notes with the same file and section must not overwrite each other (`ingest.py:3-5`). Ingest only calls `embed_documents`, so tests pass a fake. `strict=True` raises when chunks and vectors differ in length, instead of silently dropping rows.
   </details>

6. **Pseudocode:**
   1. `StoredChunk`: frozen dataclass; `chunk_id`, `source`, `section`, `text`, `owner_id`, `embedding` (default empty list).
   2. `TutorStore`: a Protocol with `add(rows)` only.
   3. `ingest_text(source, text, *, store, embedder, owner_id)`: chunk with `chunk_markdown`; return 0 if none; vectors = `embedder.embed_documents(texts)` in one call; prefix = `owner_id or "@lessons"`; `store.add` with ids `f"{prefix}/{chunk.chunk_id}"` and `owner_id` set; return the count.
   4. `ingest_dir(root, *, store, embedder)`: sorted `*.md` files, read as utf-8, `ingest_text` with `owner_id=None`; return the total.
7. **Learner writes:**
   - [ ] `StoredChunk` and the `TutorStore` protocol (only `add`).
   - [ ] `SHARED_PREFIX = "@lessons"`, `ingest_text`, `ingest_dir`.
   - [ ] `tests/test_ingest.py`: a list-backed fake store and a fake embedder returning fixed 4-number vectors; checks that lesson ids start with `@lessons/`, note ids start with the owner id, and `ingest_dir` on the fixture corpus returns the sum of `chunk_markdown` counts.
8. **Review checklist (tutor):**
   1. Empty chunk list returns 0 before the embedder is called (`ingest.py:32-33`).
   2. `chunk_id` prefix is `owner_id or SHARED_PREFIX` (`ingest.py:36`).
   3. `owner_id` on each `StoredChunk` is the owner, None for lessons (`ingest.py:44`).
   4. `zip(..., strict=True)` is present (`ingest.py:47`).
   5. `ingest_dir` uses a sorted glob and utf-8 reads (`ingest.py:56-57`).
   6. `ingest.py` imports no database driver; it stays store-agnostic.
9. **Common mistakes:**
   - `chunk.chunk_id` without the prefix: two users' notes collide. Spot: ids without `@lessons/` or the owner id.
   - Embedding `chunk.section` instead of `chunk.text`. Spot: the embed call's argument.
   - Forgetting `owner_id` on the row: a note looks shared. Spot: `owner_id=None` for a note.
   - One embedding call per chunk inside a loop. Spot: `embed_documents` called with one string.
10. **Verify:** `pytest tests/test_ingest.py -q`. Pass: all green. Expect lesson ids to start with `@lessons/` and note ids with the user id.
11. **Known reference issues:** re-uploading a note keeps its old chunks (DESIGN section 12, item 10): `ingest_text` only upserts, so windows that no longer exist stay searchable. The fix needs a delete by owner and source inside the same transaction; it is planned in Stage 6.2 and needs the store. `ingest_dir` re-embeds the corpus on every API start (`api.py:55`; known gap).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why embed one list rather than each chunk? Points: one batched call, fewer round trips, lower latency and cost.
    2. What does the `@lessons` prefix protect? Points: user ids cannot contain `@` (`code/app/graph/tutor.py:17`, `USER_ID_RE`), so shared ids never match a user's prefix.
    3. Why does `ingest_text` return a count? Points: the API returns `{"chunks": n}` (`api.py:105`); tests check counts.
    </details>
13. **Done when:** the three ingest tests pass with a fake store, and `ingest_dir` total equals the sum of chunk counts over the six fixtures.

**Phase 2 end.** Evidence Ledger prompt: *Ran & Passed* (chunker and ingest tests), *Read statically* (store protocol, zip strict), *Untested* (the re-upload case, a real embedder, the live store).

Four senior interview questions:
1. Two `##` sections in one file have the same heading. What does the chunker store for each, and what does a citation look like after that? What happens to stored answers when someone reorders those sections? Hint: the second label gets " (2)" from the `seen` counter; a citation copies the label text, so an old answer can point at a different section (PHASES, phase 2).
2. Why is overlap a recall fix and not a precision fix? Hint: overlap duplicates text, so more windows match one query; the cost is more rows and more embedding calls.
3. The chunker splits on `##` only. What does a document with `###` headings do to retrieval? Hint: the `###` text merges into the parent section, so one chunk holds several topics and coverage is diluted.
4. Why does the owner prefix live in the id and not only in `owner_id`? Hint: the primary key must be unique per owner; two users' rows with the same section would otherwise collide on insert.

## Phase 3: Retrieval: RRF and owner filter

Delivers: text helpers, the in-memory store used by tests, hybrid keyword and vector search fused with RRF, and the pgvector store with the owner filter in SQL. Done when: one keyword match ranks first under RRF; user B's note never appears in user A's results on either path; coverage is 1.0 for a chunk holding every query term. Live check (later): `EXPLAIN` shows the owner filter.

### Stage 3.1: Text helpers and the in-memory store

1. **Goal:** `text.py` (tokens, stopwords, coverage) and `store.py` (owner rule, cosine, `MemoryStore`) work offline.
2. **Files the learner creates or edits:** `app/retrieval/text.py`, `app/retrieval/store.py` (complete the file from Stage 2.2), `tests/test_text.py`, `tests/test_store.py`.
3. **Reference:** `code/app/retrieval/text.py:7` (`_WORD`), `9-17` (STOPWORDS), `20-22` (`tokenize`), `25-27` (`query_terms`), `30-34` (`coverage`, zero check 32-33); `code/app/retrieval/store.py:36-37` (`visible`), `40-45` (`cosine`, zero norm 43-44), `48-80` (`MemoryStore`: add 54-56, keyword 61-68, vector 70-76, owned_sections 78-80).
4. **Concepts to look up:** `re.compile`, `re.findall`, `frozenset`, set intersection `&`, `math.sqrt`, `zip(strict=True)`, `sorted(key=..., reverse=True)`.
5. **Concept questions before coding:**
   - Why no stemming in `tokenize`?
   - Why is coverage divided by the number of query terms and not by the number of words in the text?
   - Why is `visible` the same rule in `MemoryStore` and in SQL?

   <details><summary>Answer key (tutor only)</summary>
   The grade must be easy to explain, and PostgreSQL's stemming differs (ADR-001 consequences; ADR-003). Coverage asks "what share of the question is here", so a long text does not win by length. One rule, tested twice: a shared lesson has `owner_id` NULL and a note has the owner id (`pg_store.py:13`).
   </details>

6. **Pseudocode:**
   1. `_WORD`: lowercase `[a-z0-9]+`; `STOPWORDS`: a frozenset of the common words in the reference list.
   2. `tokenize(text)`: lowercase, find words, return a set.
   3. `query_terms(query)`: words of the query that are not stopwords, as a frozenset.
   4. `coverage(terms, text)`: 0.0 if no terms; else `len(terms & tokenize(text)) / len(terms)`.
   5. `visible(row, user_id)`: true when `owner_id is None` or equals `user_id`.
   6. `cosine(a, b)`: 0.0 when either norm is zero; else dot / (norm_a * norm_b).
   7. `MemoryStore`: a dict keyed by `chunk_id`. `add` overwrites by id. `keyword_candidates`: filter visible rows first, score by count of query terms in row tokens, drop zeros, sort, take `limit`. `vector_candidates`: filter visible first, sort by cosine, take `limit`. `owned_sections`: sorted distinct (source, section) for rows whose owner is this user.
8. **Learner writes:**
   - [ ] `text.py`: `STOPWORDS`, `tokenize`, `query_terms`, `coverage`.
   - [ ] `store.py`: `visible`, `cosine`, `MemoryStore` with four methods; the protocol gains the three query methods and `owned_sections`.
   - [ ] `tests/test_text.py`: stopwords removed; "What is the batch size?" gives {batch, size}; coverage 1.0 for a text with every term.
   - [ ] `tests/test_store.py`: user B's row is absent from user A's keyword results, vector results and `owned_sections(user-a)`; user A's shared lesson is present for both users.
9. **Review checklist (tutor):**
   1. `tokenize` lowercases before matching (`text.py:20-22`).
   2. `query_terms` removes stopwords (`text.py:25-27`).
   3. `coverage` returns 0.0 for empty terms (`text.py:32-33`).
   4. `visible` uses `is None or ==` (`store.py:37`).
   5. `keyword_candidates` drops zero scores (`store.py:66`).
   6. `vector_candidates` filters visibility before ranking (`store.py:71-75`): filter then rank.
   7. `cosine` returns 0.0 for a zero norm (`store.py:43-44`).
10. **Common mistakes:**
   - Ranking, then filtering the top N: another user's rows take slots, and a test can pass by accident. Spot: the visibility filter after `sorted(...)[:limit]`.
   - No `.lower()` before the stopword check: "What" stays a term. Spot: `query_terms("What")` returns "what".
   - Coverage divided by text length. Spot: `len(text.split())` in the denominator.
   - Forgetting `user_id` in `owned_sections`. Spot: the method returns other users' sections.
11. **Verify:** `pytest tests/test_text.py tests/test_store.py -q`. Pass: all green, including the owner test. Hand check: `python -c "from app.retrieval.text import query_terms; print(sorted(query_terms('What is the batch size?')))"` prints `['batch', 'size']`.
12. **Known reference issues:** none in this stage. `MemoryStore` is for tests only (its docstring says so).
13. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does `visible` match the SQL `WHERE` in `pg_store.py:13`? Points: one rule, enforced in both stores, and tested in the memory store.
    2. Filter-then-rank versus rank-then-filter: which is `store.py:71-75`, and why does it matter? Points: filter first; otherwise other users' rows can fill the top N.
    3. Why is cosine computed by hand here but by pgvector in production? Points: offline tests need no database; the ranking intent is the same.
    </details>
14. **Done when:** the text and store tests pass, and the learner can explain why the owner test would fail if the filter ran after ranking.

### Stage 3.2: Hybrid search with RRF

1. **Goal:** `hybrid_search` fuses keyword and vector candidates with RRF (k=60), returns `Hit` rows with coverage, for one user.
2. **Files the learner creates or edits:** `app/retrieval/hybrid.py`, `tests/test_hybrid.py`.
3. **Reference:** `code/app/retrieval/hybrid.py:1-5` (docstring), `15-17` (RRF_K 60, POOL 8, TOP_K 4), `20-21` (`QueryEmbedder`), `24-32` (`Hit`), `34-43` (`rrf_fuse`; enumerate 39, score 40, sort 42), `46-70` (`hybrid_search`; calls 57-58, slice 59, coverage 67).
4. **Concepts to look up:** reciprocal rank fusion `1/(k + rank)`, `enumerate(..., start=1)`, `dataclass(frozen=True)`, `Protocol`, stable `sorted` for ties.
5. **Concept questions before coding:**
   - Why fuse by rank and not by raw score?
   - Why k=60?
   - A chunk is rank 1 in keyword and absent from vector. Another is rank 2 in both. Which wins under RRF?

   <details><summary>Answer key (tutor only)</summary>
   Scores live on different scales; rank does not. k=60 is the usual constant; it stops rank 1 from dominating. The first chunk scores 1/61 ≈ 0.0164; the second scores 2/62 ≈ 0.0323, so the second wins. This is the point of fusion: agreement across lists beats one strong list.
   </details>

6. **Pseudocode:**
   1. Constants `RRF_K`, `POOL`, `TOP_K`.
   2. `Hit`: frozen dataclass with `chunk_id`, `source`, `section`, `text`, `score`, `coverage`.
   3. `rrf_fuse(lists, k)`: two dicts (scores, rows); for each list and each `rank` from 1, add `1/(k+rank)` to the row's score and keep the row; sort by score descending; return (row, score) pairs.
   4. `hybrid_search(query, *, user_id, store, embedder, top_k, pool)`: `terms = query_terms(query)`; keyword list from `store.keyword_candidates(query, user_id, pool)`; vector list from `store.vector_candidates(embedder.embed_query(query), user_id, pool)`; fuse; cut to `top_k`; build `Hit` with `coverage(terms, row.text)`.
7. **Learner writes:**
   - [ ] Constants, `QueryEmbedder` protocol, `Hit`, `rrf_fuse`, `hybrid_search`.
   - [ ] `tests/test_hybrid.py`: a fixed keyword match ranks first; the owner test passes `user_id` through both paths (user B's note absent from user A's hits); coverage 1.0 when the chunk holds every query term.
8. **Review checklist (tutor):**
   1. `enumerate(candidates, start=1)` (`hybrid.py:39`): rank 1 is the top.
   2. Each list adds `1.0 / (k + rank)` (`hybrid.py:40`).
   3. Ties keep first-seen order (stable sort; `hybrid.py:42`).
   4. `user_id` goes to both store calls (`hybrid.py:57-58`).
   5. `coverage` uses terms from the original query (`hybrid.py:56`, `67`).
   6. `top_k` slicing happens after fusion (`hybrid.py:59`).
9. **Common mistakes:**
   - Starting rank at 0: the top hit gets 1/60, and the RRF numbers stop matching the eval. Spot: `start=0`.
   - Adding raw keyword counts to cosine scores. Spot: `score +=` with a count.
   - `user_id` missing from the vector call. Spot: the call signature at `hybrid.py:58`.
   - Rows dict filled only from the keyword list: a vector-only chunk is lost. Spot: the `rows[...] =` line position.
10. **Verify:** `pytest tests/test_hybrid.py -q`. Pass: all green. Hand check the 1/61 vs 2/62 example in Python.
11. **Known reference issues:** none in the offline code. The Python RRF is not yet compared with the SQL path in `pg_store.py`; that comparison belongs to the Phase 8 live gate.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Compute the RRF score for a chunk at rank 1 in keyword and rank 3 in vector. Points: 1/61 + 1/63 ≈ 0.0323.
    2. Why pass `user_id` into both candidate calls? Points: filter before rank; other users' rows must not use slots.
    3. What does coverage tell the grade node that RRF does not? Points: whether the query words appear; RRF knows only positions.
    </details>
13. **Done when:** the three hybrid tests pass, and the learner can explain the 1/61 vs 2/62 example.

### Stage 3.3: pgvector store with the owner filter in SQL

1. **Goal:** `PgVectorStore` creates the table and serves keyword and vector candidates with the owner filter in every query.
2. **Files the learner creates or edits:** `app/retrieval/pg_store.py`, `tests/test_pg_store.py` (offline checks only).
3. **Reference:** `code/app/retrieval/pg_store.py:1-5` (docstring), `12-13` (`_SELECT`, `_VISIBLE`), `16-17` (`_vector_literal`), `20-28` (`_row`), `31-36` (`__init__`, dim check 33-34), `38-55` (`ensure_schema`, statements 39-52), `57-84` (`add`, upsert 60-71), `86-99` (`keyword_candidates`; terms 87, tsquery 90, WHERE 93, params 98), `101-111` (`vector_candidates`; ORDER BY 105), `113-119` (`owned_sections`, WHERE 116).
4. **Concepts to look up:** SQLAlchemy 2.0 `text()`, `engine.begin()` vs `engine.connect()`, `:name` bind parameters, `CAST(:x AS vector)`, `vector(768)`, `GENERATED ALWAYS AS ... STORED`, `to_tsvector`, `to_tsquery`, `ts_rank`, `@@`, `<=>`, `ON CONFLICT ... DO UPDATE`, `EXCLUDED`.
5. **Concept questions before coding:**
   - Why is the owner filter in `WHERE` and not applied in Python after the query?
   - Why does `to_tsquery` join terms with `|`?
   - Why does `ensure_schema` create the extension first?

   <details><summary>Answer key (tutor only)</summary>
   `WHERE` runs before `ORDER BY` and `LIMIT`; filtering in Python would load other users' rows first. `|` means any term may match, and `ts_rank` orders them. The extension defines the `vector` type that the table needs.
   </details>

6. **Pseudocode:**
   1. Constants `_SELECT` and `_VISIBLE` (the `_VISIBLE` text is `owner_id IS NULL OR owner_id = :user_id`).
   2. `_vector_literal(vector)`: "[" + comma-joined floats + "]".
   3. `_row(mapping)`: map `body` to `text`, `embedding` to an empty list.
   4. `__init__(engine, dim)`: reject dim <= 0; store engine and dim.
   5. `ensure_schema()`: in one `engine.begin()`, run the extension, the `CREATE TABLE` with `vector({dim})` and the generated `tsv` column, the owner index and the GIN index on `tsv`.
   6. `add(rows)`: return if empty; one `INSERT ... ON CONFLICT (chunk_id) DO UPDATE SET ...` with an executemany list.
   7. `keyword_candidates(query, user_id, limit)`: sorted terms; if none, return []; `tsquery` = terms joined by " | "; `SELECT ... WHERE {_VISIBLE} AND tsv @@ to_tsquery(...) ORDER BY ts_rank(...) DESC LIMIT`.
   8. `vector_candidates(vector, user_id, limit)`: `WHERE {_VISIBLE} ORDER BY embedding <=> CAST(:vec AS vector) LIMIT :limit`.
   9. `owned_sections(user_id)`: `SELECT DISTINCT source, section ... WHERE owner_id = :user_id ORDER BY source, section`.
7. **Learner writes:**
   - [ ] `pg_store.py`: the constants, the two helpers, and `PgVectorStore` with `ensure_schema`, `add`, `keyword_candidates`, `vector_candidates`, `owned_sections`.
   - [ ] `tests/test_pg_store.py`: `PgVectorStore(None, 0)` raises `ValueError`; `_vector_literal([1.0, 2.5])` gives "[1.0,2.5]"; the `_VISIBLE` string appears in the module text the keyword and vector queries use.
8. **Review checklist (tutor):**
   1. Every per-user SELECT puts `{_VISIBLE}` in `WHERE` before `ORDER BY` (`pg_store.py:93`, `104`).
   2. `owned_sections` filters on `owner_id = :user_id` only (`pg_store.py:116`); notes only, by design.
   3. `add` upserts and never deletes the old windows of a note (`pg_store.py:64-70`); known issue.
   4. The vector column size is `self._dim` and nothing checks the embedding length in `add`; a mismatch fails in the database.
   5. Terms reach `to_tsquery` only after `query_terms` (`pg_store.py:87`, `90`), so they are `[a-z0-9]+` only.
   6. `_row` maps `body` to `text` (`pg_store.py:25`).
9. **Common mistakes:**
   - Owner filter in the caller only: a vector query without `_VISIBLE` returns other users' rows. Spot: a SELECT with no `_VISIBLE`.
   - `user_id` missing from the params dict: SQLAlchemy raises at run time. Spot: `keyword_candidates` params at `pg_store.py:98`.
   - Passing a Python list as the vector without `CAST(... AS vector)`. Spot: no CAST in the SQL.
   - `engine.begin()` for reads: works, but read with `connect()`. Spot: the read methods.
10. **Verify:** offline: `pytest tests/test_pg_store.py -q`. Live (Phase 8 gate, needs PostgreSQL 18 with pgvector on port 5433): `EXPLAIN` of the vector query with a user filter shows the `owner_id` condition. Do not run live yet.
11. **Known reference issues:** nothing has been run against PostgreSQL. The `add` upsert keeps stale windows of a re-uploaded note (`pg_store.py:64-70`; DESIGN section 12, item 10; fixed in Stage 6.2). `to_tsquery` uses PostgreSQL's English stopword list, which can differ from `text.py`'s `STOPWORDS` (ADR-001 consequences); measure it in Phase 8.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is the owner filter in `WHERE` and not in `ORDER BY`? Points: `WHERE` removes rows before sorting and `LIMIT`; `ORDER BY` only sorts.
    2. What does `ON CONFLICT (chunk_id) DO UPDATE` do and what does it not do? Points: upsert by id; it does not delete other windows of the same note.
    3. What does `ts_rank` compute, and why is `tsv` a generated column? Points: relevance for full-text match; generated keeps `tsv` in step with `body`.
    </details>
13. **Done when:** the offline pg tests pass, and the learner can point to the owner filter in each SELECT. The live `EXPLAIN` waits for the Phase 8 gate.

**Phase 3 end.** Evidence Ledger prompt: *Ran & Passed* (text, store, hybrid, pg offline tests), *Read statically* (SQL text, `EXPLAIN` not run), *Untested* (live pgvector DDL, the SQL keyword path against the Python RRF, the re-upload case).

Four senior interview questions:
1. Why does RRF rank a chunk that appears in both lists above one that is rank 1 in only one list? Hint: 2/62 beats 1/61 (PHASES, phase 3).
2. The grade ignores the RRF score and uses keyword coverage of the top hits. Name one question it gets wrong, and say which number from the eval would show it. Hint: a paraphrase with no shared words scores 0 and goes weak; ADR-003 names Recall@3 (PHASES, phase 3).
3. Where exactly does user A's note get excluded in the SQL path, and what would a missing clause leak? Hint: `_VISIBLE` in every SELECT; a missing clause returns other users' rows on keyword and vector paths.
4. Why does the generated `tsv` column matter for keeping search correct after an upsert? Hint: it recomputes from `body` on every write, so keyword search cannot drift from the stored text.

## Phase 4: Agent loop with search-again

Delivers: state, route, search, grade, one rewrite, refuse, and the graph wiring with stub answer nodes. Done when: a weak first search leads to exactly one rewrite and a second search; two weak searches stop with no third search; an empty question routes to refusal; the rewrite call count is at most 1.

### Stage 4.1: State, route, search and grade

1. **Goal:** the typed state and the deterministic nodes route, search and grade work, with the limits from `state.py`.
2. **Files the learner creates or edits:** `app/graph/state.py`, `app/graph/nodes.py` (route, search and grade parts), `tests/test_nodes.py`.
3. **Reference:** `code/app/graph/state.py:9-13` (limits and refusal text), `16-26` (`TutorState`); `code/app/graph/nodes.py:1-7` (docstring: no `from __future__`), `21-25` (`Deps`), `28-32` (`user_id_of`), `35-40` (`text_of`), `43-49` (`with_turn`), `52-64` (`route`), `67-68` (`route_after_route`), `71-84` (`make_search`; asdict 80), `87-89` (`grade`), `92-97` (`route_after_grade`).
4. **Concepts to look up:** `TypedDict(total=False)`, `dataclass(frozen=True)`, `dataclasses.asdict`, `RunnableConfig`, `config.get("configurable")`, closures, LangGraph's rule that a node name cannot equal a state key, `max(..., default=0.0)`.
5. **Concept questions before coding:**
   - Why is `user_id` read from config and not from state?
   - Why is the grade result named `verdict`?
   - Why does `make_search` return a closure?

   <details><summary>Answer key (tutor only)</summary>
   The invariant: `user_id` is never in state or model output (DESIGN section 8). LangGraph rejects a node whose name equals a state key (`state.py:3-4`). The closure receives `deps` (llm, embedder, store) without globals, so tests pass fakes.
   </details>

6. **Pseudocode:**
   1. `state.py`: constants `MAX_SEARCHES = 2`, `MIN_COVERAGE = 0.5`, `MAX_REGENERATIONS = 1`, `HISTORY_TURNS = 3`, `REFUSAL_REPLY`; `TutorState` with the keys in DESIGN section 6.
   2. `Deps`: frozen dataclass with `llm`, `embedder`, `store`.
   3. `user_id_of(config)`: read `configurable.user_id`; raise `RuntimeError` if missing.
   4. `route(state)`: strip the question; reset per-turn keys (query, search_count 0, regen_count 0, hits, verdict, cited, citations, reply).
   5. `route_after_route(state)`: "search" when a question exists, else "refuse".
   6. `make_search(deps)` returns `search(state, config)`: `hybrid_search(state["query"], user_id=user_id_of(config), ...)`; return hits as dicts and `search_count + 1`.
   7. `grade(state)`: best coverage over hits (default 0.0); "strong" if best >= MIN_COVERAGE, else "weak".
   8. `route_after_grade(state)`: strong gives "answer"; `search_count < MAX_SEARCHES` gives "rewrite"; else "refuse".
7. **Learner writes:**
   - [ ] `state.py`: constants and `TutorState`.
   - [ ] `nodes.py`: `Deps`, `user_id_of`, `text_of`, `with_turn`, `route`, `route_after_route`, `make_search`, `grade`, `route_after_grade`. No `from __future__` import.
   - [ ] `tests/test_nodes.py`: `route` strips and resets; `grade` is strong at exactly 0.5 and weak at 0.49; `route_after_grade` gives refuse when weak and search_count is 2; `user_id_of` raises `RuntimeError` with no user id.
8. **Review checklist (tutor):**
   1. `route` resets every per-turn key (`nodes.py:52-64`), so hits do not leak across turns.
   2. `user_id_of` reads only `configurable` (`nodes.py:28-32`); no state key holds a user id.
   3. `grade` uses `>=` (`nodes.py:89`), matching ADR-003.
   4. `route_after_grade` compares `< MAX_SEARCHES` (`nodes.py:95`).
   5. `make_search` converts hits with `asdict` (`nodes.py:80`) so the checkpoint stores plain dicts.
   6. No `from __future__` in `nodes.py` (`nodes.py:6`).
9. **Common mistakes:**
   - A node named `grade` alongside a state key `grade`: LangGraph fails at compile. Spot: the name in `add_node` and in `TutorState`.
   - `state.get("user_id")` in a node: breaks the invariant. Spot: any read of user id from state.
   - `<=` in the search cap: a third search happens. Spot: `route_after_grade`.
   - Storing `Hit` objects: the checkpoint cannot serialise them. Spot: no `asdict`.
10. **Verify:** `pytest tests/test_nodes.py -q`. Pass: the boundary tests are green.
11. **Known reference issues:** none in these nodes. Each search embeds the query again, so a rewrite costs one more embedding call and one more database query (DESIGN section 11).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does a rewrite cost in calls, and which ones? Points: one LLM call for the rewrite, plus a query embedding and a database search for the second search.
    2. What stops the loop after two weak searches? Points: `route_after_grade` with search_count 2 gives refuse; `MAX_SEARCHES`.
    3. Why is coverage a float from 0 to 1? Points: normalised by query term count, so queries of different lengths compare.
    </details>
13. **Done when:** the node tests pass and the learner can state where the user id enters the graph.

### Stage 4.2: Rewrite, refuse and graph wiring

1. **Goal:** the full loop runs on the real graph, with `answer` and `cite_check` as stubs (Phase 5 replaces them).
2. **Files the learner creates or edits:** `app/graph/nodes.py` (add `make_rewrite`, `refuse`), `app/graph/answer.py` (stubs only), `app/graph/tutor.py` (`build_tutor_graph`), `tests/test_graph_loop.py`.
3. **Reference:** `code/app/graph/nodes.py:100-111` (`make_rewrite`; invoke 108, `[:12]` slice, fallback `or state["query"]`), `114-119` (`refuse`); `code/app/graph/tutor.py:1-5` (docstring), `7-15` (imports), `29-62` (`build_tutor_graph`; wiring 31-57, edge rewrite to search 50, conditional cite_check 52-56, MemorySaver 59-61). Do not copy `scoped_thread_id` yet (Stage 6.1).
4. **Concepts to look up:** `StateGraph(TutorState)`, `add_node`, `add_edge`, `add_conditional_edges(source, router, mapping)`, `START`, `END`, `graph.invoke`, `langgraph.checkpoint.memory.MemorySaver`, `str.split()[:12]`.
5. **Concept questions before coding:**
   - Why does the rewrite cap output at 12 words in code, when the prompt asks for 2 to 8?
   - What does `add_conditional_edges` need?
   - Why does `refuse` make no LLM call?

   <details><summary>Answer key (tutor only)</summary>
   The prompt asks for a short query; the code bounds the damage if the model rambles, so a long reply cannot bloat the search. A router function returns a key, and the mapping turns the key into a node name. The refusal path costs nothing and cannot be talked into a citation (ADR-003).
   </details>

6. **Pseudocode:**
   1. `make_rewrite(deps)` returns `rewrite(state)`: build a prompt with the question and the previous query; `deps.llm.invoke(prompt)`; words = `text_of(reply).split()[:12]`; return `{"query": " ".join(words) or state["query"]}`.
   2. `refuse(state)`: return `reply` = REFUSAL_REPLY, `citations` = [], `history` = `with_turn(state, REFUSAL_REPLY)`.
   3. `answer.py` stubs: `make_answer(deps)` returns a node that sets `reply` to a placeholder; `cite_check(state)` sets `cited` True, `citations` [] and appends history.
   4. `build_tutor_graph(deps, checkpointer=None)`: add the seven nodes; START to route; route to search or refuse; search to grade; grade to answer, rewrite or refuse; rewrite to search; answer to cite_check; cite_check to END; refuse to END. Default checkpointer `MemorySaver()`. Compile.
7. **Learner writes:**
   - [ ] `make_rewrite` and `refuse` in `nodes.py`.
   - [ ] `answer.py` with the two stubs.
   - [ ] `tutor.py` with `build_tutor_graph`.
   - [ ] `tests/test_graph_loop.py` with a scripted `FakeListChatModel`, `MemoryStore` and a fake embedder: (a) weak then strong: one rewrite, search_count 2; (b) two weak: search_count 2, one LLM call, refusal; (c) empty question: refusal, no search.
8. **Review checklist (tutor):**
   1. `make_rewrite` calls `invoke` once (`nodes.py:108`).
   2. `route_after_grade` sends to rewrite only below the cap (`nodes.py:95`).
   3. `refuse` appends history only for a non-empty question (`with_turn`, `nodes.py:44-48`).
   4. The graph has `rewrite` to `search` (`tutor.py:50`) and no direct search to answer edge.
   5. The default checkpointer is `MemorySaver` with the v1 comment (`tutor.py:59-61`).
   6. The empty question is routed by `route_after_route` (`nodes.py:67-68`), not by an LLM.
9. **Common mistakes:**
   - A plain `add_edge("grade", ...)` instead of a conditional edge: the loop never ends and LangGraph raises a recursion error. Spot: `grade` with one outgoing edge.
   - The user id put into the rewrite prompt. Spot: `user_id` in the prompt text.
   - Empty LLM reply replacing the query with "" (the search then finds nothing). Spot: missing `or state["query"]`.
   - Forgetting the stub's `history`: later tests read history and fail. Spot: `history` missing in the stub return.
10. **Verify:** `pytest tests/test_graph_loop.py -q`. Pass: three tests green. In case (a), the scripted LLM is called once for the rewrite.
11. **Known reference issues:**
    - Timeout does not stop a running call: `make_rewrite` uses blocking `invoke` (`nodes.py:108`), and the same holds in `answer.py:57`. DESIGN section 12, item 11. The fix is `ainvoke` in async nodes, measured in Phase 8. Do not change it in Phase 4.
    - Cost mismatch: DESIGN section 11 expects rewrite output up to 60 tokens, but `get_llm` defaults to `max_tokens=400` (`llminfo.py:19`). Decide in Phase 8 whether the rewrite needs its own cap.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Walk a question with two weak searches. Which nodes run, in order, and how many LLM calls? Points: route, search, grade, rewrite, search, grade, refuse, END; one LLM call.
    2. Why keep the previous query when the rewrite returns nothing? Points: an empty query finds nothing; the cap still bounds the loop.
    3. What does a conditional edge need that a plain edge does not? Points: a router function and a mapping from its return values to nodes.
    </details>
13. **Done when:** the three loop tests pass, and the learner can name the number of searches and rewrite calls for each case.

**Phase 4 end.** Evidence Ledger prompt: *Ran & Passed* (node and loop tests), *Read statically* (stub answer path), *Untested* (the real answer node, the threshold 0.5 on real questions, blocking calls under timeout).

Four senior interview questions:
1. A weak first search is followed by a rewrite that returns the same words. What does the user pay for, and what stops a third search? Hint: one LLM call, an extra embedding and database search; `search_count` caps at 2; no test covers an identical rewrite (PHASES, phase 4).
2. Why is the grade a coverage threshold and not an LLM judge? Name the test that would show the cost. Hint: ADR-003; an extra call per search; a scripted judge tests the script, not the behaviour.
3. What is the grade threshold 0.5 based on, and what would change it? Hint: a guess until Phase 8 measures it on 15 questions; change it with the numbers (ADR-003).
4. The rewrite is an LLM call inside a graph node. What does `graph.invoke` do while that call runs? Hint: it waits; the blocking call stays in its thread even if the caller times out (DESIGN section 12, item 11).

## Phase 5: Citations and refusal

Delivers: the answer node, a citation check that compares citations with retrieved (source, section) pairs, one regeneration, refusal as a designed outcome. Done when: a citation to a section not retrieved fails; one regeneration, then refusal; a valid citation builds `citations` from the check; each returned citation matches a retrieved pair.

### Stage 5.1: Answer node and prompt

1. **Goal:** `make_answer` builds a grounded prompt from retrieved hits and recent history, and makes the regeneration prompt stricter.
2. **Files the learner creates or edits:** `app/graph/answer.py` (replace the stub: `CITATION_RE`, `_unique`, `_answer_prompt`, `make_answer`), `tests/test_answer_prompt.py`.
3. **Reference:** `code/app/graph/answer.py:1-7` (docstring: no `from __future__`), `9-14` (imports), `16` (`CITATION_RE`), `19-27` (`_unique`), `30-51` (`_answer_prompt`; strict rule 36-40, history 41, retrieved block 43-45, question 50), `54-59` (`make_answer`; strict 56, invoke 57).
4. **Concepts to look up:** `re.compile`, `re.finditer`, `Match.group`, `set` for de-duplication, `str.join`, `dict.get`.
5. **Concept questions before coding:**
   - Why must the regex require `.md` and the `§` sign?
   - Why wrap retrieved text in `<retrieved>` tags and call it quoted material?
   - What changes in the prompt on a regeneration?

   <details><summary>Answer key (tutor only)</summary>
   The format is fixed by the prompt, so a bare "[1]" is not a citation. The tags and the instruction reduce prompt injection from notes; they do not remove it (DESIGN section 8). The strict rule line is added only when `regen_count > 0` (`answer.py:36-40`).
   </details>

6. **Pseudocode:**
   1. `CITATION_RE`: matches `[name.md § section]` and captures the source and the section.
   2. `_unique(items)`: keep the first occurrence of each (source, section), in order.
   3. `_answer_prompt(state, strict)`: a rules list; when strict, add the "must include one citation" rule; history = last `HISTORY_TURNS` turns as Student and Tutor lines, or "none"; retrieved block = each hit as `[source § section]` plus text, separated by blank lines, inside `<retrieved>`; end with the student question.
   4. `make_answer(deps)`: strict = `regen_count > 0`; return `{"reply": text_of(deps.llm.invoke(prompt))}`.
7. **Learner writes:**
   - [ ] `CITATION_RE`, `_unique`, `_answer_prompt`, `make_answer` in `answer.py`, replacing the stub.
   - [ ] `tests/test_answer_prompt.py`: the strict line appears only when strict; a fourth history turn is excluded; retrieved text sits between `<retrieved>` and `</retrieved>`.
8. **Review checklist (tutor):**
   1. The regex needs `.md` and `§` (`answer.py:16`).
   2. `_answer_prompt` keeps only the last `HISTORY_TURNS` turns (`answer.py:41`).
   3. The strict line is added only when strict (`answer.py:36-40`).
   4. `make_answer` reads `regen_count` (`answer.py:56`).
   5. Hits come from `state["hits"]`, never from the model (`answer.py:44`).
   6. No `from __future__` in `answer.py` (`answer.py:6`).
9. **Common mistakes:**
   - `group(0)` used as the section: the brackets stay in it. Spot: a citation with `[` in its section.
   - All history sent, not the last three. Spot: a slice missing in `_answer_prompt`.
   - Retrieved text outside the tags. Spot: `<retrieved>` placement.
   - Switching to `ainvoke` here: the sync `graph.invoke` tests break. Async belongs to Phase 6.
10. **Verify:** `pytest tests/test_answer_prompt.py -q`. Hand check: `python -c` on "[lesson-02-cutting-stones.md § Batch size]" with `CITATION_RE` returns the two groups.
11. **Known reference issues:** `make_answer` uses blocking `invoke` (`answer.py:57`), the same issue as the rewrite (DESIGN section 12, item 11); handled in Stage 6.1.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does the answer node not return citations? Points: citations are built in `cite_check` from the check, not copied from text (ADR-003).
    2. What does `_unique` protect against? Points: duplicate citation entries for the same section.
    3. Could the prompt stop an invented citation on its own? Points: no; the prompt only shows retrieved sections; the code check is the guard.
    </details>
13. **Done when:** the prompt tests pass and the learner can show the strict and normal prompts side by side.

### Stage 5.2: Citation check, regeneration and refusal wiring

1. **Goal:** `cite_check` accepts an answer only when every citation is a retrieved pair; one regeneration; then refusal.
2. **Files the learner creates or edits:** `app/graph/answer.py` (`cite_check`, `route_after_cite_check`), `app/graph/tutor.py` (the conditional edge after cite_check), `tests/test_citations.py`.
3. **Reference:** `code/app/graph/answer.py:62-69` (`cite_check`; found 65, all-check 66, citations 67, failure return 69), `72-77` (`route_after_cite_check`; `<=` at 75); `code/app/graph/tutor.py:52-57` (conditional mapping `finish`, `answer`, `refuse`); `code/app/graph/nodes.py:114-119` (`refuse`).
4. **Concepts to look up:** `re.finditer`, `Match.group(1)`, `all()`, tuple membership in a set, `add_conditional_edges`, counters in state.
5. **Concept questions before coding:**
   - Why does one bad citation fail the whole answer?
   - How many regenerations happen at most, and how is that counted?
   - Why compare (source, section) pairs and not file names alone?

   <details><summary>Answer key (tutor only)</summary>
   Partial trust is not trust: `all(...)` rejects an answer with one invented citation (DESIGN section 8). `regen_count` counts failed checks; the first failure sends the turn back once (count 1), the second sets 2 and refuses (`answer.py:75`). A real file with an invented section is still invented.
   </details>

6. **Pseudocode:**
   1. `allowed` = set of (source, section) from `state["hits"]`.
   2. `found` = list of (source, section stripped) from each regex match in `reply`.
   3. If `found` is non-empty and every pair is in `allowed`: build `citations` with `_unique`; return cited True, citations, history with the turn appended.
   4. Otherwise: return cited False, citations [], `regen_count + 1`. Do not append history.
   5. `route_after_cite_check`: cited gives "finish"; `regen_count <= MAX_REGENERATIONS` gives "answer"; else "refuse".
   6. `tutor.py`: replace the cite_check to END edge with the conditional edge: finish to END, answer to answer, refuse to refuse.
7. **Learner writes:**
   - [ ] `cite_check` and `route_after_cite_check` in `answer.py`.
   - [ ] The conditional edge in `tutor.py`.
   - [ ] `tests/test_citations.py`: (a) a citation to a section not retrieved gives cited False and regen_count 1; (b) two uncited or invented answers give refusal, reply equal to the constant, citations []; (c) a valid citation gives `citations` from the check and history grows by one.
8. **Review checklist (tutor):**
   1. `found and all(...)` (`answer.py:66`): an empty list fails.
   2. Citations come from the regex matches, not free text (`answer.py:67`).
   3. History is not appended on a failed check (`answer.py:69`).
   4. `route_after_cite_check` uses `<=` (`answer.py:75`), so the second failure goes to refuse.
   5. The mapping has three keys that match the router's return strings (`tutor.py:55`).
   6. The refuse path from cite_check appends history (`nodes.py:118`).
9. **Common mistakes:**
   - `any(...)` instead of `all(...)`: one valid citation saves an answer with invented ones. Spot: line 66.
   - `<` instead of `<=`: refusal after the first failure, no regeneration. Spot: line 75; test (b) shows only one answer call.
   - History appended on a failed check: the next turn sees an answer the user never saw. Spot: the failure return.
   - Mapping keys that do not match the router strings: a KeyError at run time. Spot: `tutor.py:55`.
10. **Verify:** `pytest tests/test_citations.py -q`. Pass: three tests green. In (b), the answer call count is exactly 2.
11. **Known reference issues:** none in `cite_check`. Faithfulness is not checked: a valid citation can still support the wrong claim (ADR-003 note; Phase 8).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Walk a regeneration: what is regen_count after one and two failed checks, and which node runs next? Points: 1 gives answer; 2 gives refuse.
    2. Why is the citation check deterministic and not a judge? Points: exact, cheap, offline-testable; judges are for faithfulness (ADR-003).
    3. Why does the refusal path make no LLM call? Points: cost is bounded and a refusal cannot be talked into a citation.
    </details>
13. **Done when:** the three citation tests pass, and the learner can list the allowed (source, section) pairs for a question and say why.

**Phase 5 end.** Evidence Ledger prompt: *Ran & Passed* (prompt and citation tests), *Read statically* (regex, edge mapping), *Untested* (the real model following the citation rule; faithfulness; regex on non-English section names).

Four senior interview questions:
1. Why must a citation be checked against the retrieved set and not only by the regex? Hint: an invented section in the right format passes the regex; the set check catches it (ADR-003).
2. The prompt tells the model to cite, and the code still rejects an answer. What does that say about where trust sits? Hint: in code, not the prompt (DESIGN section 8).
3. What does a refusal cost, and why is that a design feature? Hint: no LLM call and a fixed string; DESIGN section 9 failure table.
4. A note tells the model to cite a section that was never retrieved. What stops it, and what does not? Hint: tags reduce it; the citation check and the owner filter limit the damage; the injection is not removed (DESIGN section 8).

## Phase 6: API, SSE and per-user threads

Delivers: the turn stream with a per-thread lock and a timeout, the FastAPI routes, and the `X-User-Id` dependency. Done when: API tests pass offline: missing header gives 401; malformed id gives 401; a 2001-character message gives 422; SSE emits `step` then `answer`; a provider exception emits `error` and no `answer`; two concurrent posts on one thread both return with no crash.

### Stage 6.1: SSE turn streaming, thread keys and the lock

1. **Goal:** `sse_event`, `lock_for` and `turn_events` stream one turn; `scoped_thread_id` builds the per-user key.
2. **Files the learner creates or edits:** `app/stream.py`, `app/graph/tutor.py` (add `USER_ID_RE` and `scoped_thread_id`), `tests/test_stream.py`.
3. **Reference:** `code/app/stream.py:1-7` (docstring: no `from __future__`), `9-15` (imports, logger), `18-19` (`sse_event`), `22-26` (`lock_for`), `29-60` (`turn_events`; lock 36, timeout 38, astream 39-43, aget_state 44, answer event 46-53, TimeoutError 54-56, Exception 57-60); `code/app/graph/tutor.py:17` (`USER_ID_RE`), `20-26` (`scoped_thread_id`).
4. **Concepts to look up:** async generators with `yield`, `asyncio.Lock` and `async with`, `asyncio.timeout` (Python 3.11+), `graph.astream(stream_mode="updates")`, `graph.aget_state`, `json.dumps(ensure_ascii=False)`, SSE framing, `logging`.
5. **Concept questions before coding:**
   - Why does an SSE frame end with a blank line?
   - Why does the lock cover the whole turn, including the state read?
   - Why does the error event hide the exception message?

   <details><summary>Answer key (tutor only)</summary>
   A blank line is the SSE event delimiter (`stream.py:19`). A second turn must not start, or read state, halfway through the first one. The message can echo the prompt, and the prompt holds the question, so only the exception type is logged (`stream.py:58-59`).
   </details>

6. **Pseudocode:**
   1. `sse_event(event, payload)`: "event: NAME", "data: JSON", blank line.
   2. `lock_for(state, key)`: create an `asyncio.Lock` in `state.locks` on first use; return it.
   3. `turn_events(state, message, config, client_thread, lock)`: `async with lock`; inside try, `async with asyncio.timeout(state.settings.llm_timeout_s)`: loop over `graph.astream({"question": message}, config, stream_mode="updates")`, yielding a `step` event for each node name; after the loop read `graph.aget_state(config)`; yield `answer` with `thread_id` (the client id), `reply` and `citations`.
   4. `except TimeoutError`: log a warning; yield `error` with a generic detail. `except Exception`: log the type name only; yield a generic `error`.
   5. `scoped_thread_id(user_id, client_thread_id)`: reject a user id that fails `USER_ID_RE` and an empty thread id; return `user_id/client_thread_id`.
7. **Learner writes:**
   - [ ] `sse_event`, `lock_for`, `turn_events` in `stream.py`.
   - [ ] `USER_ID_RE` and `scoped_thread_id` in `tutor.py`.
   - [ ] `tests/test_stream.py`: exact SSE framing string; `scoped_thread_id("user-a", "t1") == "user-a/t1"`; a user id with "/" raises `ValueError`; a fake graph with `astream` and `aget_state` gives step then answer; a fake graph that raises gives error and no answer.
8. **Review checklist (tutor):**
   1. Frame format is `event: ...`, `data: ...`, blank line (`stream.py:19`).
   2. `lock_for` creates locks lazily per key (`stream.py:24-25`).
   3. The timeout wraps the stream loop and the state read (`stream.py:38-44`).
   4. The `TimeoutError` branch comes before the generic one (`stream.py:54-57`).
   5. The error path logs `type(exc).__name__` only (`stream.py:59`).
   6. `scoped_thread_id` checks the user id before joining (`tutor.py:22-23`).
9. **Common mistakes:**
   - The answer yielded inside the `async for`, before the graph ends. Spot: the answer event within the loop.
   - One module-level `asyncio.Lock()` for all threads: every turn queues behind every other. Spot: a lock created outside `lock_for`.
   - `log.error("%s", exc)`: may write the question into logs. Spot: `str(exc)` in the log call.
   - Missing `json.dumps`: the client gets a Python repr. Spot: the data string.
10. **Verify:** `pytest tests/test_stream.py -q`. Pass: all green.
11. **Known reference issues:**
    - Timeout does not stop the provider call: `nodes.py:108` and `answer.py:57` block inside a worker thread; the user gets `error` while tokens are still spent (DESIGN section 12, item 11). The fix is `ainvoke` in async nodes, measured in Phase 8. The learner decides here whether to start that change.
    - Not in the reference README: `asyncio.timeout` also counts the time the generator is paused at a `yield` (`stream.py:38-53`), so a slow client uses up the 30 s budget.
    - Not in the reference README: `state.locks` gains one entry per thread key and never shrinks (`stream.py:24-25`). Acceptable for v1; write it down.
    - No token streaming yet: DESIGN section 4 defers it until time to first token is measured. Do not add it in this stage.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why read the final reply from `aget_state` and not from the last streamed update? Points: the checkpoint holds the final reply and citations after cite_check; updates carry node deltas.
    2. Why does a double click not run two turns at once? Points: the per-thread lock queues the second turn; both get a response.
    3. Why is the scoped thread id built from the user id? Points: isolation by construction; the same client thread id gives two checkpoints for two users (`tutor.py:3-5`).
    </details>
13. **Done when:** the stream tests pass, and the learner can point to the line that stops a provider exception from reaching the client.

### Stage 6.2: FastAPI routes, notes and thread endpoints

1. **Goal:** the API serves `/health`, `/tutor/chat` (SSE), notes and threads, with the header dependency and the limits from DESIGN section 6.
2. **Files the learner creates or edits:** `app/api.py`, `tests/test_api.py`.
3. **Reference:** `code/app/api.py:1-5` (docstring: no `from __future__`), `7-25` (imports), `27-29` (`MAX_MESSAGE_CHARS`, `MAX_NOTE_BYTES`, `NOTE_NAME_RE`), `32-39` (`ChatIn`, `NoteIn`), `42-46` (`get_current_user`; 401 at 45), `49-61` (`lifespan`; locks 60), `64` (`app`), `67-69` (`/health`), `72-83` (`/tutor/chat`), `86-105` (`POST /tutor/notes`; size check 94; to_thread 97-104; status 201 at 86), `108-114` (`GET /tutor/notes`), `117-126` (`GET /tutor/threads/{thread_id}`).
4. **Concepts to look up:** `Annotated[..., Depends()]`, `Header()` (maps `x_user_id` to `X-User-Id`), pydantic `Field(min_length, max_length)`, `StreamingResponse(media_type="text/event-stream")`, `FastAPI(lifespan=...)`, `app.state`, `asyncio.to_thread`, `TestClient` (without `with` the lifespan does not run), `app.dependency_overrides`.
5. **Concept questions before coding:**
   - Why is `user_id` a dependency and not a body field?
   - Why does `lifespan` read env vars and not module import do it?
   - Why `asyncio.to_thread` for notes?

   <details><summary>Answer key (tutor only)</summary>
   The user id must come only from the header (`api.py:42-46`); a body field could be forged, and LLM output must never supply it. Import must need no config, so tests can import `app`. Embedding and database calls block; `to_thread` keeps the event loop free.
   </details>

6. **Pseudocode:**
   1. Constants: 2000 characters, 50,000 bytes, note name pattern.
   2. `ChatIn`: `message` 1 to 2000 characters; `thread_id` optional, max 64. `NoteIn`: `source` 4 to 104 characters; `text` at least 1.
   3. `get_current_user(x_user_id)`: missing or not matching `USER_ID_RE`: raise 401; else return the id.
   4. `lifespan(app)`: `load_settings()`; `get_embeddings`; `PgVectorStore` on `create_engine`; `ensure_schema()`; `ingest_dir`; set `app.state` settings, embedder, store, graph (`build_tutor_graph(Deps(llm=get_llm(), ...))`) and `locks = {}`; yield.
   5. `/health`: `{"status": "ok"}`.
   6. `/tutor/chat`: thread = body id or a uuid hex; key = `scoped_thread_id`; config with thread and user ids; return `StreamingResponse(turn_events(...))`.
   7. `POST /tutor/notes`: source must match the name pattern, else 422; `len(text.encode("utf-8")) > 50,000` gives 422; `asyncio.to_thread(ingest_text, ..., owner_id=user)`; return `{"chunks": n}`.
   8. `GET /tutor/notes`: `to_thread(store.owned_sections, user)`; return `{"notes": [...]}`.
   9. `GET /tutor/threads/{thread_id}`: scoped key; `aget_state`; return `{"history": ...}` or [].
   10. Tests: `TestClient(app)` without `with`; set `app.state.graph`, `app.state.locks`, `app.state.settings` by hand using the helpers' graph and fake LLM.
7. **Learner writes:**
   - [ ] `app/api.py`: models, `get_current_user`, `lifespan`, the five routes.
   - [ ] `tests/test_api.py` with the six named checks from PHASES phase 6, using the helpers and `TestClient` without `with`.
8. **Review checklist (tutor):**
   1. `get_current_user` is the only way the user id enters (`api.py:42-46`); no body field carries it.
   2. `ChatIn.message` max length is 2000 (`api.py:33`).
   3. The note size check uses bytes (`api.py:94`), not characters.
   4. `ingest_text` runs through `to_thread` (`api.py:97-104`).
   5. The thread endpoint returns [] when there is no history (`api.py:126`).
   6. `app.state.locks = {}` is set in lifespan (`api.py:60`).
   7. The note route returns 201 (`api.py:86`).
9. **Common mistakes:**
   - `with TestClient(app)` in tests: the lifespan runs and needs a real database and env, so tests fail at startup. Spot: the `with` keyword.
   - Reading the header in each route instead of the dependency. Spot: a route with no `Depends`.
   - Measuring the note size in characters: multi-byte text passes the limit. Spot: `len(body.text)`.
   - Forgetting `status_code=201`. Spot: the decorator.
10. **Verify:** `pytest tests/test_api.py -q`. Pass: the six named checks green. Live check (Phase 8 gate, after Azure and PostgreSQL): `uvicorn app.api:app --reload --port 8001`, then the curl in the reference README (`code/README.md:43-45`).
11. **Known reference issues:**
    - Re-upload keeps old chunks: `POST /tutor/notes` calls `ingest_text` (`api.py:97-104`), which only upserts (`ingest.py:37-49`, `pg_store.py:64-70`). Fix: delete the owner's rows for that source in the same transaction before the insert (DESIGN section 12, item 10). Add a store method, call it in the route, and write a test where the second upload is shorter.
    - Startup ingests and re-embeds the corpus on every start (`api.py:55`); the reference notes this as a known gap (DESIGN section 12, item 5).
    - The header is trusted (DESIGN section 8): say so in the retro.
    - Threads are in memory (`tutor.py:59-61`); see Phase 9.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does FastAPI do when `X-User-Id` is missing, and which status do the tests expect? Points: the dependency raises `HTTPException` 401 (`api.py:44-45`).
    2. What does the note route return, and with which status? Points: `{"chunks": n}` with 201.
    3. Why is `X-User-Id` a demo gap? Points: anyone can set it; it is trusted; Entra ID comes later (DESIGN section 8).
    </details>
13. **Done when:** the six API checks pass offline, and the learner can state where the user id enters the system.

**Phase 6 end.** Evidence Ledger prompt: *Ran & Passed* (stream and API offline tests), *Read statically* (lifespan wiring, notes path), *Untested* (a real server, real SSE over the network, the re-upload fix if not yet done, concurrent real provider calls).

Four senior interview questions:
1. The 30 s timeout wraps the whole graph run, and `rewrite` and `answer` call blocking `invoke`. What happens to the provider call when the timeout fires, and what does the user see? Hint: asyncio cancels the wait, not the blocking call in its thread; the user gets `error` while tokens are still spent; the fix is `ainvoke`, and Phase 8 measures the cost (PHASES, phase 6).
2. Why does a note upload with the same source name need a delete before the insert? Hint: upsert keeps old windows (DESIGN section 12, item 10); search returns text the user removed.
3. What does trusting `X-User-Id` cost you in a demo, and what changes in production? Hint: anyone can act as any user; token validation or the site's login replaces the header (DESIGN section 8).
4. Two replicas each hold their own `MemorySaver`. What breaks for a follow-up question? Hint: the follow-up can land on a replica with no state; use a Postgres checkpointer or sticky routing (DESIGN section 13, item 4).

## Phase 7: Six acceptance tests

Delivers: the test helpers and the six named acceptance tests on the real graph. Done when: all six pass offline: 1 cited answer; 2 refusal with no invented citation and two searches; 3 weak then strong with one rewrite; 4 follow-up sees the earlier turn, a second thread does not; 5 user B's note and thread are invisible to user A, and B sees its own note; 6 no citation twice gives refusal.

### Stage 7.1: Helpers and acceptance tests 1 to 3

1. **Goal:** the helpers build the real graph over the fictional corpus with a scripted LLM, and tests 1 to 3 pass.
2. **Files the learner creates or edits:** `tests/helpers.py`, `tests/test_acceptance.py` (tests 1 to 3).
3. **Reference:** `code/tests/helpers.py:1-5` (docstring), `7-17` (imports), `19` (`CORPUS_DIR`), `20` (`EMBEDDER`), `23-30` (`RecordingFakeLLM`), `33-39` (`build_world`), `42-49` (`config_for`), `52-53` (`add_note`); `code/tests/test_acceptance.py:1-6` (docstring: keyword uniqueness), `8-9` (imports), `12-22` (test 1), `25-35` (test 2), `38-49` (test 3).
4. **Concepts to look up:** `FakeListChatModel(responses=[...])` (cycles when exhausted), subclassing a pydantic model, `Field(default_factory=list)`, `DeterministicFakeEmbedding(size=16)`, `Path(__file__).parent`, `graph.invoke(state, config)`.
5. **Concept questions before coding:**
   - Why does each acceptance query match exactly one lesson section by keyword?
   - Why does `RecordingFakeLLM` keep every prompt?
   - In test 3, why does the rewrite reply come first in the scripted list?

   <details><summary>Answer key (tutor only)</summary>
   One keyword-matching section means RRF order does not depend on the noisy fake vectors (`test_acceptance.py:3-6`). Tests assert what the model was shown (citation text, rules, call counts). The graph calls the LLM in order: rewrite first, answer second; the list is consumed in that order.
   </details>

6. **Pseudocode:**
   1. `RecordingFakeLLM`: subclass `FakeListChatModel`; `_call` appends the joined message contents to `prompts`, then calls super.
   2. `build_world(replies)`: LLM with the replies, `MemoryStore`, `ingest_dir(CORPUS_DIR)`, graph from `build_tutor_graph(Deps(...))`; return graph, LLM and store.
   3. `config_for(user, thread)`: `{"configurable": {"thread_id": scoped_thread_id(...), "user_id": user}}`.
   4. `add_note(store, user, source, text)`: `ingest_text` with an owner.
   5. Test 1: "What is the batch size?" with one scripted answer; one search; citation to lesson-02 "Batch size".
   6. Test 2: "What is the capital of France?" with one scripted reply; refusal; two searches; one LLM call.
   7. Test 3: "How big is each group?" with the rewrite reply "batch size" then the answer; two searches; the rewritten query is the one that found the lesson.
8. **Learner writes:**
   - [ ] `tests/helpers.py`: `RecordingFakeLLM`, `build_world`, `config_for`, `add_note`.
   - [ ] `tests/test_acceptance.py`: tests 1, 2 and 3, with the criterion number in each docstring.
9. **Review checklist (tutor):**
   1. Test 1 asserts `search_count == 1` (strong, no rewrite).
   2. Test 2 asserts `len(llm.prompts) == 1`: rewrite only, no answer call.
   3. Test 3 asserts `query == "batch size"`: the rewrite found the lesson.
   4. `config_for` uses `scoped_thread_id` (`helpers.py:46`), so tests use the production key format.
   5. `build_world` uses `MemoryStore` and the same `Deps` as production (`helpers.py:36-38`).
   6. The tests run the real graph, not a copy of its logic.
10. **Common mistakes:**
   - Scripted replies in the wrong order: the rewrite consumes the answer reply and the citation assertion fails for the wrong reason. Spot: `llm.prompts[0]` lacks "Rewrite the student's question".
   - An answer reply added to test 2: the test still passes the refusal check but the one-call assertion fails. Spot: the reply list length.
   - `CORPUS_DIR` built from the working directory: `FileNotFoundError` or zero hits. Spot: a path not based on `__file__`.
11. **Verify:** from the learner folder, `pytest tests/test_acceptance.py -q -k "answer_comes or no_answer or weak_results"`. Pass: three green. Note: if the `DeterministicFakeEmbedding` import fails, check the import path first (reference `code/README.md:55`, "Verify on first install").
12. **Known reference issues:** none in these three tests. The `langchain_core` fake import paths are unverified (`code/README.md:50-56`).
13. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does test 2 assert one LLM call? Points: no answer call on refusal (ADR-003).
    2. What does the keyword-uniqueness note in `test_acceptance.py` protect? Points: RRF order is decided by keywords, not by fake vectors.
    3. Why build `config_for` with `scoped_thread_id`? Points: a key-format bug shows up in tests.
    </details>
14. **Done when:** tests 1 to 3 pass with the learner's helpers and corpus.

### Stage 7.2: Acceptance tests 4 to 6 and the full offline run

1. **Goal:** all six acceptance tests pass, and the full offline suite runs with no network.
2. **Files the learner creates or edits:** `tests/test_acceptance.py` (tests 4 to 6).
3. **Reference:** `code/tests/test_acceptance.py:52-72` (test 4), `75-96` (test 5), `99-110` (test 6).
4. **Concepts to look up:** `graph.get_state(config).values`, comparing lists of dicts, per-thread checkpoints, `REFUSAL_REPLY` import from `app.graph.state`.
5. **Concept questions before coding:**
   - Why does test 4 use a second thread and not a second user?
   - In test 5, why does user A run before user B?
   - Why does test 6 use exactly two scripted replies?

   <details><summary>Answer key (tutor only)</summary>
   Test 4 proves thread memory inside one user; test 5 proves the user prefix. A's rewrite must consume the first scripted reply, so A runs first (`test_acceptance.py:82`). Two replies are the first answer and one regeneration; a third would never be reached.
   </details>

6. **Pseudocode:**
   1. Test 4: one world with two replies; invoke twice on the same config; assert the history questions in order; assert the second prompt contains "Student: <first question>"; assert a second thread's history is empty.
   2. Test 5: replies "vault code" then the answer with citation to `my-notes.md`; add user B's note; run A (expect refusal and no "zephyr" in A's hits); run B (expect a citation); assert each user's history under the shared client thread id has one turn.
   3. Test 6: two uncited answers; expect refusal, search_count 1, two LLM calls, and "You must include" only in the second prompt.
7. **Learner writes:**
   - [ ] Tests 4, 5 and 6 in `tests/test_acceptance.py`.
   - [ ] Run `pytest -q` from the learner folder and record the count.
8. **Review checklist (tutor):**
   1. Test 4 keeps the same config (same thread id) for both turns.
   2. Test 5 asserts "zephyr" is absent from A's hits (`test_acceptance.py:86`).
   3. Test 5 checks both histories under the same client thread id (`test_acceptance.py:93-96`).
   4. Test 6 asserts `search_count == 1` (no rewrite on a strong first search).
   5. The file has exactly six tests.
   6. The learner reports the full `pytest -q` count and any skips.
9. **Common mistakes:**
   - A different thread id for the second turn of test 4: the history is empty and the test fails. Spot: two different `config_for` thread arguments.
   - Test 5 with B first: A's rewrite consumes B's answer reply and the test fails for an unrelated reason. Spot: the order of invokes.
   - A hard-coded refusal string instead of the import. Spot: the literal text in the assertion.
10. **Verify:** `pytest -q` from the learner folder. Pass: the six acceptance tests and the learner's own tests green, no network, no `.env`.
11. **Known reference issues:** the keyword uniqueness that tests 3 and 5 rely on holds for the reference corpus only; if the learner edits lessons, rerun the Stage 1.2 grep. No other issues.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What proves user B's note is invisible to user A? Points: test 5 asserts no "zephyr" in A's hits and a refusal; B's positive control shows the filter is not blocking everything.
    2. Why exactly two scripted replies in test 6? Points: the first answer and one regeneration.
    3. Which key carries follow-up memory, and where is it stored? Points: `history` in the checkpoint, scoped by thread (`state.py:26`).
    </details>
13. **Done when:** all six acceptance tests pass offline, and the learner can say what each one proves (PHASES phase 7).

**Phase 7 end.** Evidence Ledger prompt: *Ran & Passed* (the six acceptance tests and the full offline suite, with the count), *Read statically* (the graph's wiring against DESIGN section 5), *Untested* (live model behaviour, faithfulness, unanswerable questions, the Phase 6 API checks if they were not run live).

Four senior interview questions:
1. Which acceptance test would catch a filter applied after ranking? Hint: test 5 may pass with a short candidate list; the crowding case needs a Phase 3 test with more rows than `POOL` (PHASES phase 3).
2. What does a fake LLM test prove, and what does it not prove? Hint: the code path and the rules; not model behaviour; that needs the live eval (DESIGN section 10).
3. Six tests pass. What have you not proven? Hint: no unit tests for chunker, RRF, config or API (DESIGN section 12, item 9); no live database; no faithfulness; no unanswerable set.
4. What does `RecordingFakeLLM` check that a plain fake cannot? Hint: prompt content and call count; it shows the rules are in the prompt, not that the model obeys them.

## Phase 8: Eval: Recall@3 and faithfulness plan

Delivers: the gold set and its check, an offline Recall@3 and MRR@3 harness, and a live measurement with a judge. Done when: offline, the harness runs on the fixture with fake embeddings and no network; live (learner): hybrid Recall@3 at or above 0.80; refusal at or above 0.80 on 5 unanswerable questions; judge agrees with the learner on at least 8 of 10 hand labels; faithfulness at or above 0.90 on 20 answers. Numbers go into the ADR log.

Reference gap: the reference has `eval_questions.json` (15 gold) and `test_eval_fixture.py` only. The harness, the judge prompt, the calibration sheet and the 5 unanswerable questions are NOT in the reference. The tutor must not quote code for them; use DESIGN section 10 and section 11 instead.

### Stage 8.1: Gold questions and the fixture check

1. **Goal:** the 15 gold questions stay valid, and 5 unanswerable questions are added without breaking the 15-question check.
2. **Files the learner creates or edits:** `tests/fixtures/eval_questions.json` (add a new key), `tests/test_eval_fixture.py`.
3. **Reference:** `code/tests/fixtures/eval_questions.json:1-20` (note line 2; questions lines 3-19; pairs use `expected_source` and `expected_section`); `code/tests/test_eval_fixture.py:15-21` (`_corpus_sections`, built with `chunk_markdown`), `24-33` (the test; length check at 27).
4. **Concepts to look up:** `json.loads`, `Path.read_text(encoding=...)`, sets of tuples, `pytest` assertion messages.
5. **Concept questions before coding:**
   - Why must each gold pair be a real corpus section?
   - Why keep the 5 unanswerable questions outside the 15?
   - Why is this test offline?

   <details><summary>Answer key (tutor only)</summary>
   A wrong gold label looks like a retrieval miss, so Recall@3 blames the wrong part. Recall@3 measures gold sections; an unanswerable question has none, and the test asserts 15 questions. The test checks labels against the chunker, not the retriever: no DB, no LLM.
   </details>

6. **Pseudocode:**
   1. Load the JSON; keep the 15 questions under `questions`.
   2. Build the corpus section set with `chunk_markdown` over every corpus file.
   3. For each gold item: question text non-empty; (expected_source, expected_section) in the set.
   4. Add a sibling key `unanswerable` with 5 items: `id`, `question`, and no expected fields.
   5. New test: exactly 5 unanswerable items; unique ids; none has `expected_source`.
7. **Learner writes:**
   - [ ] Five unanswerable questions in the learner's own words, clearly outside the corpus.
   - [ ] `tests/test_eval_fixture.py` with the existing check and the new unanswerable test.
8. **Review checklist (tutor):**
   1. The `questions` list still has 15 items (`test_eval_fixture.py:27`).
   2. Each `expected_section` matches a heading exactly (case and spacing).
   3. Unanswerable items have no `expected_source`.
   4. Section labels come from `chunk_markdown`, so a "(2)" label counts (`test_eval_fixture.py:19-20`).
   5. No gold pair points to a section that only exists in the learner's notes.
9. **Common mistakes:**
   - Appending the five to `questions`: the length assertion fails. Spot: the list length at line 27.
   - A typo in a section name: the assertion message shows the missing pair; read it.
   - Unanswerable questions that the corpus does answer: the refusal target becomes meaningless. Spot: an unanswerable question that matches a heading.
10. **Verify:** `pytest tests/test_eval_fixture.py -q`. Pass: both tests green.
11. **Known reference issues:** the five unanswerable questions are not written (DESIGN section 12, item 8; open item in `excersices/AWS-Capstone-Projects/README.md`). The fixture check does not test retrieval.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does a wrong gold label look like a retrieval failure? Points: Recall@3 counts misses; a wrong label is a miss the retriever cannot fix.
    2. Which question ids in the reference share the "Vector lookup" gold section? Points: q08 and q15 (`eval_questions.json` lines 11 and 18).
    3. Why need separate unanswerable questions for the refusal target? Points: refusal rate can only be measured on questions with no answer in the corpus.
    </details>
13. **Done when:** the fixture tests pass with 15 gold and 5 unanswerable items.

### Stage 8.2: Offline Recall@3 and MRR@3 harness

1. **Goal:** a harness that computes Recall@3 and MRR@3 for keyword, vector and hybrid modes on the fixture, with fake embeddings, offline.
2. **Files the learner creates or edits:** `eval_retrieval.py` (learner folder root), `tests/test_eval_retrieval.py`.
3. **Reference:** none for this file. Use DESIGN section 10 (definitions: Recall@3 and MRR@3) and section 3 (the Trip Buddy harness pattern; the learner's Lab project has it, read it yourself, the reference has no lines to quote).
4. **Concepts to look up:** Recall@K, MRR@K, `enumerate(start=1)`, de-duplicating ranked sections, `store.keyword_candidates`, `store.vector_candidates`, `hybrid_search`, `embed_query`.
5. **Concept questions before coding:**
   - What does Recall@3 count, and what does MRR@3 add?
   - Why report keyword, vector and hybrid separately?
   - What can fake embeddings measure offline, and what can they not?

   <details><summary>Answer key (tutor only)</summary>
   Recall@3 is yes or no: is the gold section in the top 3. MRR@3 is 1/rank, or 0 when absent, so rank 1 and rank 3 differ. Separate modes show which side earns the score (DESIGN section 10). Fake vectors are noise (`tests/helpers.py:3-4`), so offline numbers test the harness logic and the keyword side only.
   </details>

6. **Pseudocode:**
   1. Load the 15 gold questions from the JSON.
   2. For each mode (keyword, vector, hybrid): for each question get ranked hits for a fixed eval user id (lessons are visible to any user).
   3. Turn hits into (source, section) pairs in rank order; de-duplicate, keeping the first occurrence; keep the top 3.
   4. Recall@3 = questions whose gold pair is in the top 3, divided by 15.
   5. MRR@3 = mean over questions of 1/rank (rank 1-based) if the gold is in the top 3, else 0.
   6. Print one line per mode.
7. **Learner writes:**
   - [ ] `eval_retrieval.py` with `evaluate(...)` returning recall and MRR for a mode, and a `main()` that prints three rows.
   - [ ] `tests/test_eval_retrieval.py`: values lie in [0, 1]; a two-question toy set gives recall 0.5 when one gold is missing.
8. **Review checklist (tutor):**
   1. MRR uses 1-based rank.
   2. Only the top 3 pairs count; a gold at rank 4 gives MRR 0.
   3. Recall's denominator is the number of questions (15).
   4. Vector mode uses `embed_query`, not `embed_documents`.
   5. Gold pairs come from the JSON, not hard-coded.
   6. Offline output is labelled as harness-only, with fake embeddings.
9. **Common mistakes:**
   - Counting two windows of the same section as two hits: Recall and MRR shift. Spot: no de-duplication before the top 3.
   - Passing `user_id=None` to the store: the type is a string; use the eval id.
   - Ranking by score when the list order is the rank: the score and order can differ after fusion. Spot: sorting the hits again.
10. **Verify:** `pytest tests/test_eval_retrieval.py -q`, then `python eval_retrieval.py`. Pass: three rows print with no network. Label the numbers as harness output, not quality.
11. **Known reference issues:** `eval_retrieval.py` and its tests are not in the reference (open item in the batch README).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What is the difference between a chunk hit and a section hit for Recall@3? Points: gold is a (source, section) pair; windows of one section can repeat.
    2. Why is MRR more sensitive than Recall? Points: a rank change from 1 to 3 changes MRR but not Recall.
    3. Why use an eval user id and not a real user's id? Points: keeps real users' notes out of the metric; lessons are visible to any id.
    </details>
13. **Done when:** the offline harness prints three modes with no network, and the learner can explain both metrics.

### Stage 8.3: Live measurement, the judge and the ADR

1. **Goal:** measured live numbers for Recall@3, refusal, faithfulness (judge calibrated on 10 hand labels), latency p95 and tokens per answer, written into the ADR log.
2. **Files the learner creates or edits:** `eval_live.py` and `eval_faithfulness.py` (learner folder root), `eval/hand_labels.json` (learner-written), a new ADR in `docs/adr/`.
3. **Reference:** none. The judge prompt, calibration sheet and live harness are not in the reference. Use DESIGN section 10 (targets, method) and section 11 (token budget).
4. **Concepts to look up:** LLM-as-judge calibration and agreement rate, `time.perf_counter`, p95 by sorted index, `get_llm(max_tokens=...)`, `AIMessage.usage_metadata` (verify the attribute name on the installed version), `graph.astream` for time to first `step`.
5. **Concept questions before coding:**
   - Why hand-label 10 answers before trusting the judge?
   - Why report p95 and not the mean?
   - Where do token counts come from?

   <details><summary>Answer key (tutor only)</summary>
   Agreement tests the judge against a human; without it the judge is unmeasured. p95 is the tail users feel; DESIGN section 2 sets a 6 s target. Token counts come from the model response metadata; check the field on the installed `langchain-anthropic`.
   </details>

6. **Pseudocode:**
   1. Run 30 timed questions through the live graph; record total seconds from request to last event, time to the first `step` event, and tokens per call.
   2. Compute p95 = sorted latencies at index `ceil(0.95 * n) - 1`; report n, mean and p95.
   3. Cost per answer = measured tokens times the price from the Foundry price sheet (the learner fills in; not in the repo).
   4. Sample 20 answers. Hand-label 10 first, saving them to `eval/hand_labels.json` before running the judge.
   5. Judge prompt on `get_llm`: list each claim in the answer and say supported or not, given the cited section text. Parse the verdicts.
   6. Agreement = judge verdicts matching the hand labels, out of 10. Faithfulness = supported claims over all claims in the 20 samples.
   7. Write the numbers, the date and the exact command into the ADR.
7. **Learner writes:**
   - [ ] `eval_live.py`: timing and token capture for 30 questions.
   - [ ] `eval_faithfulness.py`: judge prompt, parse, agreement count, faithfulness rate.
   - [ ] `eval/hand_labels.json`: the learner's own 10 labels.
   - [ ] One ADR in `docs/adr/` with the measured numbers.
8. **Review checklist (tutor):**
   1. Latency runs from request start to the last event, not from the first LLM call.
   2. The judge uses `get_llm` (LangChain), not `httpx` (AGENTS.md rule).
   3. Hand labels are saved before the judge runs.
   4. Cost uses measured tokens and a price the learner supplies; no price in the repo.
   5. Every number in the ADR matches printed output, with the command beside it.
   6. Agreement is reported as X of 10, not a bare percentage.
9. **Common mistakes:**
   - Silently excluding the warm-up call. Spot: the first timing dropped without a note.
   - The judge sees only the reply, not the cited section. Spot: the judge prompt lacks the section text.
   - Faithfulness from 3 samples. Spot: the sample count printed.
   - Excluding timed-out calls from cost, though they still spent tokens (DESIGN section 12, item 11). Spot: the cost sum skips the timeout cases.
10. **Verify:** `python eval_live.py` and `python eval_faithfulness.py` with the learner's `.env` present (learner runs; values are never printed or pasted). Pass: n=30 latency p95, tokens, agreement X of 10, faithfulness over 20 answers. If `get_llm` raises `ValueError`, that is the fail-fast path working, not a bug.
11. **Known reference issues:** none to inherit; nothing live has run. DESIGN section 12, item 11 means a cost figure can include calls that ran after a timeout. The `usage_metadata` attribute name is from memory; verify it.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is agreement 8 of 10 not the same as 80% faithful? Points: agreement measures the judge; faithfulness is a separate rate on 20 answers.
    2. Why measure time to first event separately from p95? Points: the user waits for the first event; DESIGN section 2 targets 300 ms server side for it.
    3. Which target would a 45-second answer in the sample break, and what does it point at? Points: p95 at or below 6 s; a timeout case; the blocking `invoke` (DESIGN section 12, item 11).
    </details>
13. **Done when:** the four live numbers are in the ADR with the date and the commands. Agreement reaches 8 of 10, or the learner writes down why not (DESIGN section 13, question 7).

**Phase 8 end.** Evidence Ledger prompt: *Ran & Passed* (offline gold check, harness output), *Read statically* (judge prompt, metric code), *Untested* (any live number not yet measured; quote none that were not run).

Four senior interview questions:
1. Hybrid Recall@3 is 0.73. Which stage do you change first, and why? Hint: check the gold labels (Stage 8.1), then query terms and coverage (Phase 3); do not move the threshold by feel (ADR-003).
2. Refusal on the 5 unanswerable questions is 0.60. What does that say about the grade? Hint: weak grades trigger rewrites; check whether common words push an unanswerable question over the 0.5 coverage bar.
3. The grade threshold is 0.5. What would change it, and with which numbers? Hint: ADR-003 says change it in Phase 8 with the Recall@3 and refusal results, not by feel.
4. Why is quoting p50 from 30 questions not enough? Hint: tail latency decides the 6 s target; 30 samples give p95 only roughly; warm-up and blocking calls distort the tail.

## Phase 9: Ship and retro

Delivers: durable threads (Postgres checkpointer), the live API check, and the retro. Done when: the offline suite passes; live, the API serves `/health` and one SSE answer from Azure; a restart test shows a thread surviving a restart; the retro is written with the four interview answers critiqued.

Reference gap: no checkpointer code, no Dockerfile, no retro exists in the reference. `tutor.py:59-61` still uses `MemorySaver`.

### Stage 9.1: Durable threads and the restart test

1. **Goal:** the thread history survives a restart, with the same keys and the same offline tests.
2. **Files the learner creates or edits:** `app/api.py` (lifespan creates the checkpointer), `requirements.txt` (the checkpointer package), `app/graph/tutor.py` (only if the checkpointer type needs an import change). Tests stay offline with `MemorySaver`.
3. **Reference:** none. Use `code/app/graph/tutor.py:29-62` (`build_tutor_graph(deps, checkpointer)`; default `MemorySaver` at 59-61) and DESIGN section 12, item 1.
4. **Concepts to look up:** LangGraph Postgres checkpointer (`langgraph-checkpoint-postgres`, class and `setup()`; verify the import path on the installed version), `psycopg` connection, shutdown in lifespan.
5. **Concept questions before coding:**
   - Why does a thread survive a restart only with a durable checkpointer?
   - Why must every replica share the checkpointer?
   - What must run once before the first write?

   <details><summary>Answer key (tutor only)</summary>
   Thread state lives in the checkpointer, keyed by `thread_id`, not in the process. A follow-up can land on any replica (DESIGN section 13, item 4). `setup()` creates the checkpoint tables and must run once at startup, not per request.
   </details>

6. **Pseudocode:**
   1. Add the checkpointer package to `requirements.txt` (the learner picks the version and checks the import path).
   2. In lifespan, create the Postgres checkpointer from `DATABASE_URL`; call `setup()` once; pass it to `build_tutor_graph(deps, checkpointer=...)`; close it on shutdown.
   3. Leave the default `MemorySaver` in place so offline tests still run.
   4. Restart test (live, manual): post a question on thread T; stop uvicorn; start it again; post a follow-up on T; `GET /tutor/threads/T` shows both turns.
7. **Learner writes:**
   - [ ] The lifespan change and the requirement line.
   - [ ] A short manual restart procedure with the expected output, in the learner's README.
8. **Review checklist (tutor):**
   1. The offline default still uses `MemorySaver` (`tutor.py:59-61`).
   2. The checkpointer is created once, in lifespan, not per request.
   3. `setup()` is called before the first request.
   4. The thread key is still `user/thread` (`tutor.py:20-26`).
   5. No user id is written into state.
   6. The restart test is written as a manual step with expected output, not as a fake unit test.
9. **Common mistakes:**
   - A new checkpointer per request: history disappears between turns. Spot: a constructor call inside the chat route.
   - No `setup()`: the first write fails with a missing table. Spot: no setup call in lifespan.
   - An async saver with the sync graph, or the reverse. Spot: `aget_state` against a sync saver.
10. **Verify:** offline: `pytest -q` still passes. Live: the restart steps above; `GET /tutor/threads/T` shows both turns after the restart.
11. **Known reference issues:** threads are in memory today (`tutor.py:59-61`; DESIGN section 12, item 1). The reference README calls this a known gap (`code/README.md:60`).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does the thread key contain the user id? Points: isolation by construction; the same client thread id gives two checkpoints (`tutor.py:3-5`).
    2. What breaks with two replicas and `MemorySaver`? Points: a follow-up lands on a replica without the state.
    3. What does the restart test prove that the unit tests cannot? Points: real storage across process restart; the offline tests run in one process.
    </details>
13. **Done when:** the offline suite passes, the restart test passes live, and the learner writes the change into the ADR log (ADR-001 consequences).

### Stage 9.2: Live API check, optional container notes and the retro

1. **Goal:** `/health` and one live SSE answer work from the learner's environment, and the retro is written from measured numbers.
2. **Files the learner creates or edits:** the learner's `README.md` (live-run steps in the learner's own words), `docs/retro.md`, optionally a `Dockerfile` (not in the reference).
3. **Reference:** `code/README.md:38-48` (live run), `50-56` (verify on first install), `58-68` (known gaps), `69-85` (review pass); DESIGN section 2 (targets), section 12 (open questions).
4. **Concepts to look up:** `uvicorn`, `curl -N` (no buffering), SSE on the wire (`event:` and `data:` lines), container basics and managed identity (concepts only, optional).
5. **Concept questions before coding:**
   - What does `/health` prove, and what does it not prove?
   - What does `curl -N` show that a normal curl hides?
   - What belongs in a retro?

   <details><summary>Answer key (tutor only)</summary>
   `/health` shows the process is up; it does not call the database or Azure (`api.py:67-69`). `-N` turns off buffering so events show as they arrive. A retro lists measured numbers against targets, what broke, and the one change to make first (PHASES phase 9).
   </details>

6. **Pseudocode:**
   1. Start uvicorn; `GET /health` expects `{"status": "ok"}`.
   2. POST one question with `X-User-Id`; expect `step` events and one `answer` event on the wire.
   3. Retro table: each DESIGN section 2 target, the measured number, the command that produced it, met or missed.
   4. Retro lists what broke and the known gaps, with status.
   5. Critique the four phase-9 interview answers in the retro, citing code lines.
7. **Learner writes:**
   - [ ] A live-run section in the learner's README.
   - [ ] `docs/retro.md` with the target table, the broke list, the first change, and the critiques.
8. **Review checklist (tutor):**
   1. Each retro number has a command beside it.
   2. The known gaps are listed with status: header trust, ingest on start, re-upload, timeout, in-memory threads.
   3. Missed targets are written as missed.
   4. `/health` is not presented as proof that Azure config is right.
   5. No `.env` value appears in any markdown file.
   6. The interview critique is blunt and cites lines.
9. **Common mistakes:**
   - Retro numbers copied from DESIGN targets, not measured. Spot: a number with no command beside it.
   - Claiming the restart test passed without restarting. Spot: no before and after output.
   - Printing `.env` values while debugging. Spot: any value in a markdown file or a pasted log.
10. **Verify:** `uvicorn app.api:app --port 8001`, then `curl http://localhost:8001/health`, then `curl -N -H "X-User-Id: user-a" -H "Content-Type: application/json" -d '{"message": "What is the batch size?"}' http://localhost:8001/tutor/chat`. Pass: `{"status":"ok"}`, then `event: step` lines and one `event: answer` line with JSON data.
11. **Known reference issues:** the reference was never run. Its live steps need PostgreSQL 18 with pgvector on port 5433 and a database named "tutor" (`code/README.md:42`). Startup ingests the corpus (`api.py:55`). No Dockerfile exists in the reference.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does an SSE answer look like on the wire? Points: `event: step` lines, then `event: answer` with JSON data; a blank line ends each event (`stream.py:19`).
    2. Why is a "took too long" error not a crash? Points: `TimeoutError` is caught and sent as an `error` event (`stream.py:54-56`).
    3. Name the one change you would make first. Points: it cites a measured number from Phase 8 and a known gap with an owner.
    </details>
13. **Done when:** `/health` and one live SSE answer work, the retro is written, and the four interview answers are critiqued.

**Phase 9 end.** Evidence Ledger prompt: *Ran & Passed* (offline suite; `/health`; the live SSE answer if run), *Read statically* (checkpointer wiring), *Untested* (the restart test if not run, the Dockerfile if written, Azure identity, any target not measured).

Four senior interview questions:
1. What does "the thread survives a restart" prove that the unit tests cannot? Hint: real storage across processes; `MemorySaver` tests run in one process and always pass.
2. A user can read another user's notes through the header trust. Walk through the fix. Hint: validated tokens or the site's login replace the header; DESIGN section 8 and section 12, item 4.
3. What is your measured p95, and what do you do if it misses 6 s? Hint: `ainvoke` in async nodes; a per-call timeout that cancels the provider call; the cost of calls that keep running (DESIGN section 12, item 11).
4. Which claim in your retro would a skeptical reviewer ask you to re-run first? Hint: the one with the fewest samples: faithfulness on 20 answers, agreement on 10 hand labels.
