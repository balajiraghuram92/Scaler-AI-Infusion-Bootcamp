# p05 agentic RAG: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p05-agentic-rag/`. Reference: `excersices/AWS-Capstone-Projects/p05-agentic-rag/code/`.
In this file, "Files" paths are relative to the learner folder. "Reference" paths are relative to the reference `code/` folder, with line ranges read from the real files.
Status: phases 1 to 7 have reference code (never run). Phases 8 and 9 have no code yet, so their Reference lines say "none" and the learner builds from the spec.

## Module warm-up (once, before Phase 1)

1. Why does `LLM_PROVIDER` have no default, and why does `get_llm` raise instead of picking whichever key is set?
2. Why does `parse_grade` fail closed to `no`, but `parse_route` defaults to `pdf`?
3. Why is the citation check a plain Python function before the LLM graders, rather than an LLM judge?
4. Why are rounds counted at `generate`, and not at `web_search`?

<details><summary>Answer key (tutor only)</summary>

1. A quiet default could send handbook questions to the wrong model. Config must be explicit, so a wrong model fails at startup, not silently in an answer.
2. An unreadable grader must never let a passage or claim through (fail closed). An unreadable router sends the question to the handbook, the default source, which is safe because the grader still checks each passage.
3. It is free, deterministic, and can prove an id exists. An LLM judge costs a call and cannot check ids. The LLM grader still runs after it for paraphrase.
4. Rounds bound model drafting cost and latency. A web search costs no model call, and the widen step is limited to once by `web_used`, so the cap counts only drafts.

</details>

---

## Phase 1: Scaffold and model helpers

Delivers the package, `Settings`, and the provider switch. Done when: `pytest` collects with no import errors; `get_llm()` raises `ValueError` for an unset or unknown provider and for missing variables (the error names the variables, never their values); with `LLM_PROVIDER=ollama`, `get_llm()` returns a `ChatOllama`.

### Stage 1.1: Settings and project scaffold

1. **Goal:** the `app/` package imports, `Settings.from_env()` returns defaults, and bad limits raise `ValueError`.
2. **Files the learner creates or edits:** `app/__init__.py`, `app/core/__init__.py`, `app/core/config.py`, `pytest.ini`, `tests/__init__.py`, `tests/fixtures/ardenvale_handbook.md` (copy the fixture; it is data, not the solution).
3. **Reference:** `code/app/core/config.py:10-12` (`_int_env`), `:15-17` (`_float_env`), `:20-34` (`Settings` and `__post_init__`), `:36-43` (`from_env`); `code/pytest.ini:1-3`; `code/tests/fixtures/ardenvale_handbook.md:1-31`; package docstrings `code/app/__init__.py:1`, `code/app/core/__init__.py:1`.
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `__post_init__`, `@classmethod`, `os.getenv`, `str.strip`, `int()` and `float()`, pytest `pythonpath`.
5. **Concept questions before coding:**
   - Why make `Settings` frozen?
   - What does an empty `AGENT_TOP_K=` do if you call `int("")` directly?
   - When does `__post_init__` run, and why check limits there and not in `from_env`?

<details><summary>Answer key (tutor only)</summary>

- A frozen settings object cannot change during a run, so every node sees the same limits.
- `int("")` raises `ValueError`. `_int_env` treats an empty string as "unset" and uses the default.
- `__post_init__` runs on every construction, including direct `Settings(max_rounds=9)` in tests, so the rule holds for every caller.

</details>

6. **Pseudocode:**
   1. Create the empty package `__init__.py` files with one docstring line each.
   2. Write two helpers, one for int and one for float, that read an env var, strip it, return the default when empty, and convert otherwise.
   3. Write a frozen dataclass with five fields (`max_rounds`, `top_k`, `min_relevant`, `min_coverage`, `web_max_results`) and defaults 3, 3, 1, 0.6, 3.
   4. In `__post_init__`, reject `max_rounds` outside 1 to 5, any count below 1, and `min_coverage` outside (0, 1]. Each message names the env variable.
   5. Write `from_env` as a classmethod that reads four env values and passes them to the constructor.
   6. Write `pytest.ini` with `pythonpath = .` and `testpaths = tests`.
   7. Copy the fixture handbook into `tests/fixtures/`.

7. **Learner writes:**
   - `app/__init__.py` and `app/core/__init__.py`, each with a one-line docstring.
   - `app/core/config.py`: `_int_env`, `_float_env`, the `Settings` dataclass, `__post_init__`, `from_env`.
   - `pytest.ini`.
   - `tests/__init__.py` and the fixture copy.

8. **Review checklist (tutor):**
   - `_int_env` and `_float_env` return the default for an empty or missing variable, and never call `int("")`.
   - `Settings` is `frozen=True`.
   - The `max_rounds` check accepts 1 and 5, and rejects 0 and 6.
   - Every `ValueError` message names an env variable and prints no value.
   - `from_env` passes `AGENT_MAX_ROUNDS`, `AGENT_TOP_K`, `AGENT_MIN_COVERAGE` and `WEB_MAX_RESULTS`.
   - `pytest.ini` sets `pythonpath = .`, so `from app...` works from the learner folder.

9. **Common mistakes:**
   - Calling `int(os.getenv(...))`. Spot it: `None` or `""` crashes at import. Fix: the `_int_env` helper.
   - An off-by-one range, such as `1 <= max_rounds < 5`. Spot it: `max_rounds=5` raises. The spec says 1 to 5 inclusive.
   - `min_coverage` parsed with `int`. Spot it: `0.6` crashes. Use `float`.

10. **Verify:** from the learner folder, run `pytest --collect-only -q`. Pass: no import errors. Exit code 5 ("no tests collected") is expected at this stage. Then run `python -c "from app.core.config import Settings; print(Settings.from_env())"` and check the printed defaults are 3, 3, 0.6, 3.

11. **Known reference issues:** none for this stage. Note for the tutor: `min_relevant` is not read from the environment (`code/app/core/config.py:24`, not in `from_env` at `:36-43`). This is intentional as far as the code shows, but it is not documented.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Why is an empty env var a different case from an unset one, and which helper handles both? Points: both mean "use the default"; `_int_env` checks the stripped value before calling `int`.
2. Where would you add a sixth limit, and what must it check? Points: a field with a default, a range check in `__post_init__`, a read in `from_env`.
3. Why does `Settings(max_rounds=0)` fail even when a test constructs it directly? Points: `__post_init__` runs on every construction, so the rule holds for env and code callers alike.

</details>

12. **Done when:** `pytest --collect-only -q` shows no import errors, and `Settings.from_env()` prints the expected defaults.

### Stage 1.2: Model helpers

1. **Goal:** `get_llm`, its two provider branches, `enquire_llm` and `get_embeddings` exist, and `tests/test_llminfo.py` passes offline.
2. **Files the learner creates or edits:** `app/core/llminfo.py`, `tests/test_llminfo.py`.
3. **Reference:** `code/app/core/llminfo.py:1-6` (docstring), `:8-13` (imports), `:15-17` (constants), `:20-21` (`_env`), `:24-31` (`get_llm`), `:34-45` (`_ollama_llm`), `:48-64` (`_azure_llm`), `:67-70` (`enquire_llm`), `:73-92` (`get_embeddings`). Tests: `code/tests/test_llminfo.py:9-24` (env names and autouse cleanup), `:27-36`, `:39-55`, `:58-75`, `:78-82`.
4. **Concepts to look up:** `ChatOllama`, `ChatAnthropic`, `AzureOpenAIEmbeddings`, `str.removesuffix`, `str.rstrip`, `pytest.raises(match=...)`, `monkeypatch.setenv` and `monkeypatch.delenv`.
5. **Concept questions before coding:**
   - Why read env inside each function, not at import time?
   - Why does the error message name variables but never values?
   - Why can a test build a `ChatOllama` without a running Ollama server?

<details><summary>Answer key (tutor only)</summary>

- Import-time reads freeze the config before a test can set it, so tests and reloads see stale values.
- Names help the learner fix `.env`. Values are secrets, and an error message ends up in logs.
- Constructing a LangChain chat model makes no network call. The call happens on `invoke`.

</details>

6. **Pseudocode:**
   1. In `get_llm(max_tokens)`, read `LLM_PROVIDER`, lower-case it, and dispatch to a helper for `ollama` or `azure`. Raise `ValueError` for anything else. Never return a canned reply.
   2. In `_ollama_llm`, read `OLLAMA_BASE_URL` and `OLLAMA_MODEL`. If either is empty, raise a `ValueError` that names both. Return `ChatOllama` with `num_predict=max_tokens`, `temperature=0`, and a client timeout.
   3. In `_azure_llm`, read the endpoint, model name and key. Strip the trailing `/` and remove `/v1/messages` from the endpoint. If any value is missing, raise a `ValueError` naming all three. Return `ChatAnthropic` with `timeout`.
   4. `enquire_llm` builds `get_llm`, calls `invoke` with the prompt, and returns the stripped text.
   5. `get_embeddings(dim)`: check `dim > 0` first, then read the endpoint, deployment and key, then return `AzureOpenAIEmbeddings`.
   6. In the tests, use a fixture that deletes every config name before each test.

7. **Learner writes:**
   - `app/core/llminfo.py`: `_env`, `get_llm`, `_ollama_llm`, `_azure_llm`, `enquire_llm`, `get_embeddings`.
   - `tests/test_llminfo.py`: the autouse cleanup fixture and the seven tests (provider required, unknown provider, Ollama missing vars, Ollama builds, Azure needs key, Azure builds, embeddings config and dimension).

8. **Review checklist (tutor):**
   - `get_llm` has no fallback branch. An unknown provider raises.
   - Each helper checks all its required variables before it constructs a model.
   - The endpoint is stripped in this order: whitespace, `rstrip("/")`, then `removesuffix("/v1/messages")`.
   - `temperature=0` and `max_tokens` are passed through.
   - `enquire_llm` does not catch exceptions.
   - `get_embeddings` checks `dim` before it reads any config.

9. **Common mistakes:**
   - Reading `os.environ` at module import. Spot it: a test that sets `LLM_PROVIDER` after import still fails. Fix: read inside the function.
   - Returning a placeholder string when config is missing. Spot it: `test_provider_must_be_chosen_explicitly` passes with no exception. Fix: raise.
   - Keeping `/v1/messages` in the Anthropic base URL. Spot it: calls go to a doubled path. Fix: `removesuffix`.

10. **Verify:** `pytest tests/test_llminfo.py -q`. Expect 7 passed. The reference was never run, so a failure here is a finding, not a learner error.

11. **Known reference issues:**
    - From `code/README.md` "Verify on first install": `ChatOllama(client_kwargs=...)` (`code/app/core/llminfo.py:44`) and `ChatAnthropic(base_url=..., timeout=...)` (`:57-63`) are written from memory. If the installed package rejects one, the constructor fails in `test_llminfo.py`. Check the installed version's signature, then update ADR-002.
    - `get_llm` default `max_tokens=400` (`code/app/core/llminfo.py:24`) is a risk in Phase 6. See Stage 6.2.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What happens for `LLM_PROVIDER=OLLAMA` (upper case)? Points: `.lower()` at `:26` makes it work.
2. Why must `get_embeddings(dim=0)` raise "positive" even when no config is set? Points: the dim check at `:75` runs first.
3. Why is `enquire_llm` allowed to raise? Points: a smoke check should fail loudly, and the graph nodes use the model they are given.

</details>

12. **Done when:** `pytest tests/test_llminfo.py -q` passes all seven tests, and the learner can say why `get_llm` has no fallback.

### Phase 1 end

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the collect check and the Settings print), *Read statically* (llminfo branches), and *Untested* (live Ollama and Azure calls; `get_embeddings` against Azure).
- **Four senior interview questions** (hint in each dropdown):
  1. How do you make a provider switch safe in production? <details><summary>Hint</summary>explicit config, fail at startup, one dispatch point, no default.</details>
  2. Why fail fast at startup instead of at the first user request? <details><summary>Hint</summary>a wrong model or missing key shows up in the first deploy check, not in a live answer.</details>
  3. How would you add a third provider without touching callers? <details><summary>Hint</summary>one new helper and one branch in `get_llm`; the nodes take a model object.</details>
  4. What may an error message say about config, and what must it not say? <details><summary>Hint</summary>names of variables, never values or key prefixes.</details>

---

## Phase 2: Handbook ingest and in-memory store

Delivers the reader interface, the chunker, the `Passage` type, the store interface and the term-coverage ranking. Done when: the fixture gives 3 pages and 11 passages with ids `p1-c1` to `p3-c4`; the overtime question ranks `p2-c1` first; the refund question ranks `p2-c2` first; the chess question returns nothing; a blank page raises "no text found"; an unknown file type raises.

### Stage 2.1: Readers, chunker and Passage

1. **Goal:** a markdown fixture turns into 11 passages with page-based ids, and an unknown file type is rejected.
2. **Files the learner creates or edits:** `app/ingest/__init__.py`, `app/ingest/readers.py`, `app/ingest/chunker.py`, `app/ingest/ingest.py`, `app/retrieval/__init__.py`, `app/retrieval/store.py` (`Passage` and `ChunkStore` only).
3. **Reference:** `code/app/ingest/readers.py:11` (`PAGE_HEADING`), `:14-16` (`PageReader`), `:19-25` (`MarkdownPageReader`), `:28-35` (`PypdfPageReader`), `:38-44` (`reader_for`). `code/app/ingest/chunker.py:10` (paragraph regex), `:13-22` (`chunk_pages`). `code/app/ingest/ingest.py:10-14` (`ingest_document`). `code/app/retrieval/store.py:9-13` (`Passage`), `:16-21` (`ChunkStore`). Tests: `code/tests/test_ingest.py:19-26` (ids), `:29-31` (count), `:56-61`, `:64-69`, `:72-74`.
4. **Concepts to look up:** `typing.Protocol`, `re.compile` with `re.MULTILINE`, `re.split`, `Path.read_text(encoding=...)`, `Path.suffix.lower()`, `pydantic.BaseModel`, `int | None`, `enumerate(..., start=1)`.
5. **Concept questions before coding:**
   - Why does the reader sit behind a `Protocol` instead of being a function?
   - Why does `split` on the page heading give `parts[0]` as a title, not a page?
   - Why is an id like `p2-c1` better for citations than `1`, `2`, `3`?

<details><summary>Answer key (tutor only)</summary>

- A PDF reader and a markdown reader can share one method. The rest of the code never knows which one ran.
- With `re.split` and a capturing-free pattern, the text before the first `## Page` heading lands at index 0. The code drops it.
- A citation id should show where the text came from. `p2-c1` gives page and paragraph, so a reader can check the claim.

</details>

6. **Pseudocode:**
   1. Define `Passage` with `passage_id`, `source`, `text`, and `page` (optional, `None` for web results).
   2. Define `ChunkStore` as a `Protocol` with `add` and `search`. Add docstrings only.
   3. Define `PageReader` as a `Protocol` with `read_pages(path) -> list[str]`.
   4. `MarkdownPageReader.read_pages`: read the file, split on the page heading, strip each part after index 0. If the list is empty, raise a `ValueError` naming the file.
   5. `PypdfPageReader.read_pages`: import `pypdf` inside the method, wrap `ImportError` with an install hint, return one stripped string per page.
   6. `reader_for(path)`: check the suffix, return the matching reader, otherwise raise `ValueError` listing the two supported types.
   7. `chunk_pages(pages, source)`: for each page number (from 1), split on blank lines, collapse whitespace in each paragraph, drop empties, and make a `Passage` with id `p{page}-c{n}`.
   8. `ingest_document(path, reader, store)`: chunk, raise `ValueError` if no passages, return `store.add(passages)`.

7. **Learner writes:**
   - `app/retrieval/store.py`: `Passage`, `ChunkStore`.
   - `app/ingest/readers.py`: `PageReader`, `MarkdownPageReader`, `PypdfPageReader`, `reader_for`.
   - `app/ingest/chunker.py`: `chunk_pages`.
   - `app/ingest/ingest.py`: `ingest_document`.
   - The three `__init__.py` docstrings.

8. **Review checklist (tutor):**
   - `MarkdownPageReader` drops `parts[0]`, and page numbers match the `## Page N` headings in the fixture.
   - `chunk_pages` uses `start=1` for both the page and the paragraph counter.
   - Ids follow `p{page}-c{n}` exactly, with no zero padding.
   - Paragraphs are joined with single spaces (`" ".join(part.split())`), so newlines inside a paragraph do not split it.
   - `ingest_document` raises before calling `store.add` when there are no passages.
   - `reader_for` lower-cases the suffix.

9. **Common mistakes:**
   - Ids starting at `p0` or `c0`. Spot it: the id test at `test_ingest.py:19-26` fails on the first item.
   - Splitting on single newlines. Spot it: the count is far above 11. Fix: split on a blank line.
   - Importing `pypdf` at module top. Spot it: offline tests need `pypdf` installed. Fix: import inside the method.

10. **Verify:** `pytest tests/test_ingest.py -q -k "fixture_has or ingest_reports or markdown_without or blank_pages or unknown_document"`. Expect 5 passed. The ranking tests belong to Stage 2.2.

11. **Known reference issues:**
    - Code README "Known gaps": PDFs with single line breaks become one large passage per page, which dilutes coverage. The PDF path is untested (`code/README.md` "Not tested"). Scanned PDFs raise "no text found".
    - `code/app/ingest/chunker.py:16` joins a paragraph's words with one space, so a paragraph that is one long block stays one passage. This is a design limit, not a bug.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What id does the fourth paragraph of page 3 get? Points: `p3-c4`.
2. Why is a web passage given `page=None`? Points: no page exists; the type must allow `None`.
3. What does `reader_for(Path("x.PDF"))` return? Points: `PypdfPageReader`, because the suffix is lower-cased first.

</details>

12. **Done when:** the four `test_ingest.py` tests in the verify command pass, and the learner can list the 11 ids in order without looking.

### Stage 2.2: Term coverage and the in-memory store

1. **Goal:** `content_terms` and `coverage` rank passages deterministically, and the overtime, refund and chess questions return the expected result.
2. **Files the learner creates or edits:** `app/core/text.py`, `app/retrieval/memory_store.py`, `tests/test_text.py`.
3. **Reference:** `code/app/core/text.py:8-18` (imports, `STOPWORDS`, `_WORD`, `MIN_STEM`), `:21-28` (`_stem`), `:31-33` (`content_terms`), `:36-40` (`coverage`). `code/app/retrieval/memory_store.py:9-15` (class and `add`), `:17-27` (`search`). Tests: `code/tests/test_text.py:10-17`, `:20-26`, `:29-34`, `:37-39`, `:42-43`; `code/tests/test_ingest.py:34-53`.
4. **Concepts to look up:** `frozenset`, `re.findall`, `set` comprehension, `set.intersection` (`&`), `sorted` with a tuple key, `list` slicing `[:k]`.
5. **Concept questions before coding:**
   - Why is the store deterministic, and why does that matter for tests?
   - What does the tie-break `index` in the sort key do?
   - Why must the query and the passage go through the same `content_terms`?

<details><summary>Answer key (tutor only)</summary>

- The same input gives the same score, so an exact ranking test can run offline.
- Equal scores keep insertion order. Without it, two runs can rank differently.
- If only one side is stemmed, "refunded" and "refund" never match.

</details>

6. **Pseudocode:**
   1. Define `STOPWORDS` as a frozen set of common words.
   2. `_stem(word)`: if the word ends in `s`, not `ss`, and keeps at least `MIN_STEM` letters, drop the `s`. Then for `ing` and then `ed`, if the word ends in it and keeps `MIN_STEM` letters, return the stem.
   3. `content_terms(text)`: lower-case, find `[a-z0-9]+`, drop stop words, stem each, return a set.
   4. `coverage(terms, text)`: return 0.0 for no terms; otherwise the share of `terms` that is in `content_terms(text)`.
   5. `MemoryChunkStore.search(query, k)`: raise `ValueError` if `k < 1`. Score each passage with coverage. Keep only scores above 0. Sort by (negative score, insertion index). Return the first `k`.

7. **Learner writes:**
   - `app/core/text.py`: `STOPWORDS`, `_stem`, `content_terms`, `coverage`.
   - `app/retrieval/memory_store.py`: `MemoryChunkStore` with `add` and `search`.
   - `tests/test_text.py`: the six tests (refunded, refund window coverage, store with refunded, plural and verb forms, short words, stop words).

8. **Review checklist (tutor):**
   - `_stem` does not strip `s` from `ss` endings ("class").
   - `MIN_STEM` is checked before every strip, so "bus", "need" and "thing" stay whole.
   - `search` filters out zero scores, so a no-overlap query returns `[]`.
   - The sort key is `(-score, index)`, so the best score comes first and ties keep insertion order.
   - `add` returns the count added.

9. **Common mistakes:**
   - Stripping `s` from "class" or "bus". Spot it: `test_short_words_and_ss_endings_stay_whole` fails. Fix: the `ss` check and `MIN_STEM`.
   - Returning zero-score passages. Spot it: the chess question returns passages instead of `[]`. Fix: the `score > 0` filter.
   - Sorting by score without a tie-break. Spot it: the order flips between runs when scores tie.

10. **Verify:** `pytest tests/test_text.py tests/test_ingest.py -q`. Expect the ranking tests to pass: overtime gives `p2-c1` first, refund gives `p2-c2` first, chess gives `[]`.

11. **Known reference issues:**
    - Word forms are a suffix stripper, not a stemmer. Irregular forms and synonyms miss: "charged" vs "charge", "cancel" vs "cancellation" (`code/app/core/text.py:3-5`, `code/README.md` "Known gaps").
    - Not in the reference README, found by reading `_stem` (`code/app/core/text.py:23-24`): a plural "es" is only half stripped. "passes" becomes "passe" and "pass" stays "pass", so the two never match. "addresses" becomes "addresse". Untested. The tutor should have the learner write one failing test for "passes" vs "pass", then decide whether to add an "es" rule or accept the miss and record it in the eval.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Why does "need" stay "need"? Points: it ends in `ed`, but the stem would be 2 letters, below `MIN_STEM` 3.
2. What does `coverage` return for a query with only stop words? Points: `0.0`, because there are no terms.
3. Why does `search` take `k` and not return every match? Points: the grader cost is per passage, and the top k limits it (`top_k`).

</details>

12. **Done when:** `pytest tests/test_text.py tests/test_ingest.py -q` passes, and the learner has written a test for "passes" vs "pass" and knows the result.

### Phase 2 end

- **Evidence Ledger prompt:** *Ran & Passed* (ingest and text tests), *Read statically* (store and readers), *Untested* (PDF path, which needs a real PDF).
- **Four senior interview questions:**
  1. Why is term coverage a reasonable first retriever, and what does it miss? <details><summary>Hint</summary>exact terms and deterministic ranking; no synonyms, no paraphrase.</details>
  2. What happens if `ingest_document` runs twice at startup? <details><summary>Hint</summary>`add` extends the list, so the store holds duplicates. Ask how the learner would make ingest idempotent.</details>
  3. What should a PDF reader do with a scanned page? <details><summary>Hint</summary>return empty text, then fail loudly, and never invent text. Ask about OCR cost and when it is worth it.</details>
  4. Where does a user-scoped document filter go in this store? <details><summary>Hint</summary>first filter in `search`, from the authenticated `user_id`, never from the model.</details>

---

## Phase 3: Graders as JSON, parsed into Pydantic

Delivers the schemas, the fail-closed parsers, `ask()`, the shared state and deps, and the document grader node. Done when: the grader keeps the relevant passage and drops the other two; unreadable grader output counts as `no`; `<think>` blocks and code fences are removed before parsing.

### Stage 3.1: Schemas and parsing

1. **Goal:** every model output has one parser. `parse_model` returns a validated object or raises `ValueError`, and each caller chooses its own default.
2. **Files the learner creates or edits:** `app/graph/__init__.py`, `app/graph/schemas.py`, `app/graph/parsing.py`, `tests/test_parsing.py`.
3. **Reference:** `code/app/graph/schemas.py:8-10` (`RouteDecision`), `:13-15` (`YesNoGrade`), `:18-20` (`Claim`), `:23-24` (`DraftAnswer`). `code/app/graph/parsing.py:15-16` (regexes), `:19-31` (`parse_model`), `:34-39` (`parse_route`), `:42-47` (`parse_grade`). Tests: `code/tests/test_parsing.py:9-12`, `:15-18`, `:21-23`, `:26-28`, `:31-32`, `:35-36`.
4. **Concepts to look up:** `typing.Literal`, `typing.TypeVar(bound=BaseModel)`, `pydantic.Field(min_length, max_length, default_factory)`, `BaseModel.model_validate_json`, `pydantic.ValidationError`, `re.DOTALL`, `str.find` and `str.rfind`.
5. **Concept questions before coding:**
   - Why does `parse_model` take the outer `{...}` instead of parsing the whole text?
   - Why does `parse_model` raise `ValueError`, not return `None`?
   - Why is `parse_route` and `parse_grade` a separate function from `parse_model`?

<details><summary>Answer key (tutor only)</summary>

- Models add prose around JSON. Taking the outer braces ignores that prose.
- A `None` is easy to forget to check. A raised `ValueError` forces each caller to decide what a failure means.
- Each caller has a different safe default: route to `pdf`, grade to `no`, draft to `None`.

</details>

6. **Pseudocode:**
   1. In `schemas.py`, define `RouteDecision` (route is one of three literals), `YesNoGrade` (verdict is `yes` or `no`), `Claim` (text 1 to 400 characters, a list of cites), and `DraftAnswer` (a list of claims).
   2. In `parsing.py`, define two regexes: a think block (with `DOTALL`), and a code fence that captures its contents.
   3. `parse_model(raw, model)`: remove think blocks, strip. If a fence matches, use its contents. Find the first `{` and last `}`. If either is missing, raise `ValueError`. Validate the slice with `model_validate_json`. Turn `ValidationError` into `ValueError`.
   4. `parse_route(raw)`: try `parse_model` with `RouteDecision`. On `ValueError`, return a `pdf` decision with a reason.
   5. `parse_grade(raw)`: same, but the fallback is `no`.

7. **Learner writes:**
   - `app/graph/schemas.py`: the four models.
   - `app/graph/parsing.py`: `parse_model`, `parse_route`, `parse_grade`.
   - `tests/test_parsing.py`: the six tests.

8. **Review checklist (tutor):**
   - The `Claim.text` limits are 1 and 400 (`code/app/graph/schemas.py:19`).
   - `parse_model` strips think blocks before it looks for fences.
   - The `ValueError` messages name the model class and never echo the raw text.
   - `parse_route` and `parse_grade` each catch `ValueError` only, not every exception.
   - `parse_grade` returns `YesNoGrade(verdict="no", ...)` on failure.
   - No model call is in this file.

9. **Common mistakes:**
   - Using `re.compile` without `DOTALL` for the think block. Spot it: a multi-line thought survives. Fix: the flag.
   - Using `text.find("{")` and `text.find("}")` without `rfind`. Spot it: nested JSON cuts short. Fix: `rfind`.
   - Making `parse_grade` default to `yes`. Spot it: `test_unreadable_grade_fails_closed_to_no` fails. Fix: default to `no`.

10. **Verify:** `pytest tests/test_parsing.py -q`. Expect 6 passed.

11. **Known reference issues:**
    - `Claim.text` has `max_length=400` (`code/app/graph/schemas.py:19`). One long claim makes the whole draft fail validation. `generate` then sets `draft = None`, so the citation check says "draft could not be read". The message is misleading, and no test covers it. Phase 8 should count these.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What does `parse_model` return for `'{"verdict": "maybe"}'`? Points: `ValueError`, with "does not match YesNoGrade".
2. Why strip think blocks before the fence search? Points: a fence inside a think block would be read as the answer.
3. What is the fallback for unreadable router output, and why? Points: `pdf`, because the handbook is the default source and the grader still checks each passage.

</details>

12. **Done when:** `pytest tests/test_parsing.py -q` passes, and the learner can say what each caller does on failure.

### Stage 3.2: State, deps, prompts and the document grader

1. **Goal:** the graph state, the injected dependencies, the prompt helper and the document grader node exist. `grade_documents` keeps only the `yes` passages.
2. **Files the learner creates or edits:** `app/graph/state.py` (`AgentState` and `initial_state` only; `REFUSAL_TEXT` comes in Stage 7.2), `app/graph/deps.py`, `app/graph/prompts.py` (role constants, `UNTRUSTED`, `DOC_GRADER_RULES`, `ask`, `doc_payload`), `app/graph/nodes_route.py` (`grade_documents`), `tests/test_graders.py`.
3. **Reference:** `code/app/graph/state.py:12-27` (`AgentState`), `:30-43` (`initial_state`). `code/app/graph/deps.py:12-17` (`Deps`). `code/app/graph/prompts.py:13-18` (role constants), `:20` (`UNTRUSTED`), `:28-31` (`DOC_GRADER_RULES`), `:52-58` (`ask`), `:61-62` (`doc_payload`). `code/app/graph/nodes_route.py:3-17` (imports), `:35-41` (`grade_documents`). Tests: `code/tests/test_graders.py:12-15`, `:18-19`, `:22-31`, `:34-48`.
4. **Concepts to look up:** `typing.TypedDict(total=False)`, `Annotated[list[str], operator.add]`, `@dataclass(frozen=True)`, `langchain_core.messages.SystemMessage` and `HumanMessage`, `langchain_core.language_models.BaseChatModel`, `llm.invoke(...).content`, `langchain_core.language_models.fake_chat_models.FakeListChatModel`.
5. **Concept questions before coding:**
   - Why is the role in a `[role=...]` tag at the top of the system prompt, and who reads it?
   - Why does `grade_documents` call the model once per passage, not once for all three?
   - Why does `Deps` hold the model and the store, and not the nodes?

<details><summary>Answer key (tutor only)</summary>

- The tests read the tag to script replies per role (`code/tests/helpers.py:36-47`). The same tag is in production, so the tests run the real prompt path.
- One verdict per passage means a bad passage cannot drag the good ones out, and each verdict has its own reason.
- Passing dependencies in lets a test substitute a scripted model and an in-memory store with no code change.

</details>

6. **Pseudocode:**
   1. `AgentState` as a `TypedDict(total=False)`: the question, route, query, passages, evidence, web flag, rounds, feedback, draft, problems, the two grader flags, reply, citations, and a trace that appends with `operator.add`.
   2. `initial_state(question)`: return the starting dict with empty lists, zero rounds, `False` flags, and `query` set to the question.
   3. `Deps` as a frozen dataclass with `llm`, `store`, `web`, `settings`.
   4. In `prompts.py`, define the six role strings, the `UNTRUSTED` sentence, and `DOC_GRADER_RULES`.
   5. `ask(llm, role, instructions, payload)`: build a system message starting `[role=<role>]`, a human message with the payload, call `llm.invoke`, return the content as text.
   6. `doc_payload(question, passage)`: one block with the question and the passage id and text.
   7. `grade_documents(state, deps)`: for each passage in `state["passages"]`, call `ask` with the doc-grader role, parse with `parse_grade`, keep the passage if the verdict is `yes`. Return `evidence` and the trace.

7. **Learner writes:**
   - `app/graph/state.py`: `AgentState`, `initial_state`.
   - `app/graph/deps.py`: `Deps`.
   - `app/graph/prompts.py`: the role constants (all six, now), `UNTRUSTED`, `DOC_GRADER_RULES`, `ask`, `doc_payload`.
   - `app/graph/nodes_route.py`: the imports and `grade_documents`.
   - `tests/test_graders.py`: the two tests (keeps the relevant one, fails closed for four reply shapes).

8. **Review checklist (tutor):**
   - `grade_documents` appends a passage only when the verdict is `yes`, and only for passages it was given.
   - `ask` puts the role tag as the first line of the system message.
   - `AgentState` has `trace` as `Annotated[list[str], operator.add]`, so each node's trace is appended.
   - `Deps` is `frozen=True`.
   - The node returns only the keys it changes (`evidence`, `trace`).
   - `ask` returns text and never parses it.

9. **Common mistakes:**
   - Forgetting the `[role=...]` tag. Spot it: `RoleScriptedChatModel` raises "unknown" in tests. Fix: the first line of the system prompt.
   - Overwriting `trace` instead of returning a one-item list. Spot it: `trace` in the routing test has only the last node. Fix: return `["grade_documents"]` and let the reducer append.
   - Parsing inside `ask`. Spot it: each caller has to re-handle failures. Fix: keep `ask` text-only.

10. **Verify:** `pytest tests/test_graders.py -q`. Expect 5 passed (one for the kept-or-dropped case, four parametrized fail-closed cases).

11. **Known reference issues:** none for this stage. Note: `ROLE_*` constants for later phases (generator, grounding, answer grader, direct) are defined here (`code/app/graph/prompts.py:13-18`), so the learner's later stages use them without edits.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What happens to a passage whose grader reply is `"maybe"`? Points: `parse_grade` returns `no`, so the passage is dropped.
2. Why is `initial_state` a function and not a module-level dict? Points: a fresh dict per question, so state from one question never leaks into the next.
3. Which key does `grade_documents` write, and who reads it next? Points: `evidence`, read by `after_grading` and `generate`.

</details>

12. **Done when:** `pytest tests/test_graders.py -q` passes, and the learner can explain why the tag is in the system message.

### Phase 3 end

- **Evidence Ledger prompt:** *Ran & Passed* (parsing and graders), *Read statically* (prompts and state), *Untested* (live Ollama JSON replies, which may wrap JSON in prose or thinking).
- **Four senior interview questions:**
  1. Why JSON text instead of `with_structured_output` or tool calling? <details><summary>Hint</summary>scripted replies work offline with `FakeListChatModel`, one path for Ollama and Azure, and a clear failure. The cost is a parser you own.</details>
  2. Fail closed or fail open for a grader: what does each cost you? <details><summary>Hint</summary>fail closed drops a good passage (recall loss). Fail open lets an unchecked claim through (faithfulness loss). Ask which one the eval should watch.</details>
  3. How do you test a grader without a model? <details><summary>Hint</summary>scripted per-role replies, plus unreadable-output cases that must fail closed.</details>
  4. What breaks if a reasoning model puts its JSON inside a think block? <details><summary>Hint</summary>the think block is stripped before parsing; an unclosed block is not stripped and the parse fails closed.</details>

---

## Phase 4: Router and direct path

Delivers the router node, the direct-answer node, and the first graph edges. Done when: the direct route gives exactly `route_question` then `direct_answer`; unreadable router output routes to `pdf`; an empty or 501-character question raises before any model call.

### Stage 4.1: Router and direct-answer nodes

1. **Goal:** `route_question` sets a route from the model's JSON, and `direct_answer` answers greetings with no retrieval and no citations.
2. **Files the learner creates or edits:** `app/graph/prompts.py` (`ROUTER_RULES`, `DIRECT_RULES`), `app/graph/nodes_route.py` (`route_question`, `direct_answer`).
3. **Reference:** `code/app/graph/prompts.py:21-27` (`ROUTER_RULES`), `:46-49` (`DIRECT_RULES`). `code/app/graph/nodes_route.py:20-22` (`route_question`), `:25-27` (`direct_answer`).
4. **Concepts to look up:** `Literal` routes, `dict` lookup for a mapping, `str.strip`.
5. **Concept questions before coding:**
   - Why does the model choose among three fixed routes, and not a free-text tool name?
   - What does the direct route give up, and why does it have no citations?
   - Why is the default for an unreadable router `pdf`, not `direct`?

<details><summary>Answer key (tutor only)</summary>

- A fixed set can be checked in code. A free-text route can be anything, and the graph cannot handle it.
- A general-knowledge answer has no source to check, so it skips the grader and citation checks. That is why the direct route is narrow (greetings and questions about the assistant).
- `direct` gives an unchecked answer. `pdf` is checked by the grader. A safe default checks more, not less.

</details>

6. **Pseudocode:**
   1. Write `ROUTER_RULES` as a short instruction: three options with one-line meanings, and the exact JSON shape to return.
   2. Write `DIRECT_RULES`: reply briefly, do not invent handbook facts, and if asked about the handbook, say what the assistant answers.
   3. `route_question(state, deps)`: call `ask` with the router role and the question. Call `parse_route` on the reply. Return the route and `trace: ["route_question"]`.
   4. `direct_answer(state, deps)`: call `ask` with the direct role. Strip the reply. Return `reply`, `citations: []`, and the trace.

7. **Learner writes:**
   - `ROUTER_RULES` and `DIRECT_RULES` in `prompts.py`.
   - `route_question` and `direct_answer` in `nodes_route.py`.

8. **Review checklist (tutor):**
   - `route_question` uses `parse_route`, not `parse_model`, so an unreadable reply routes to `pdf`.
   - The router prompt lists exactly `pdf`, `web` and `direct`.
   - `direct_answer` returns `citations: []`, not a missing key.
   - Both nodes return a one-item trace list.
   - Neither node touches the store or the web.

9. **Common mistakes:**
   - Letting the router return "handbook" instead of `pdf`. Spot it: `RouteDecision` validation fails, and the default kicks in silently. Fix: the exact literal in the prompt.
   - Forgetting `citations: []` on the direct path. Spot it: `result.citations` is missing and the direct-route test fails.

10. **Verify:** no test runs until Stage 4.2 builds the graph. Check by hand: call `route_question` with a scripted model that returns `"not sure"` and confirm the returned route is `pdf`.

11. **Known reference issues:** none.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Which function turns the router reply into a route, and what does it default to? Points: `parse_route`, `pdf`.
2. Why does the direct answer have no `trace` for retrieval? Points: the node never calls retrieval.
3. What is the one thing the router prompt must not allow? Points: a route outside the three values, since the graph only maps those three.

</details>

12. **Done when:** the learner can show the hand check result, and both nodes return the trace names the reference uses (`route_question`, `direct_answer`).

### Stage 4.2: The graph start, the runner and the direct route

1. **Goal:** a graph with `route_question`, `direct_answer` and the route edge compiles. `answer_question` rejects bad questions before the graph runs.
2. **Files the learner creates or edits:** `app/graph/build.py` (the start of the graph, with the three nodes that exist so far), `app/graph/runner.py`, `tests/test_routing.py` (the direct and validation tests).
3. **Reference:** `code/app/graph/build.py:25-26` (`after_route`), `:29-33` (signature and settings), `:56-58` (two node registrations), `:69-75` (START, route edge, direct to END). The full file is 111 lines; the learner adds the rest in Phases 2 to 7. `code/app/graph/runner.py:8` (`MAX_QUESTION_CHARS`), `:11-16` (`AnswerResult`), `:19-31` (`answer_question`), `:20-24` (validation), `:25` (invoke). Tests: `code/tests/test_routing.py:77-89` (direct), `:92-105` (unreadable router), `:151-164` (validation).
4. **Concepts to look up:** `langgraph.graph.StateGraph`, `START`, `END`, `add_node`, `add_edge`, `add_conditional_edges`, `langgraph.graph.state.CompiledStateGraph` (verify the import path on first install), `pydantic.BaseModel`.
5. **Concept questions before coding:**
   - What does a conditional edge return, and where does it get its target names?
   - Why must `answer_question` validate before `graph.invoke`?
   - Why does `AnswerResult` use `.get(...)` with defaults for route and trace?

<details><summary>Answer key (tutor only)</summary>

- The function returns a key, and a mapping from that key to a node name decides the next node. A missing key is a runtime error, so every return value must be in the mapping.
- Validation first means an empty or long question costs no model call (`test_empty_question_is_rejected_before_any_model_call`).
- A route is missing on the validation path. Defaults keep the result type stable.

</details>

6. **Pseudocode:**
   1. In `build.py`, write `after_route(state)` that maps the route value to the node name through a dict.
   2. In `build_agent_graph(deps)`, create a `StateGraph(AgentState)`. Add a node for each function with a `lambda s: fn(s, deps)`.
   3. Add an edge from `START` to `route_question`. Add a conditional edge from `route_question` using `after_route`, mapping each name to itself. Add an edge from `direct_answer` to `END`. Compile and return.
   4. In `runner.py`, define `MAX_QUESTION_CHARS`, `AnswerResult`, and `answer_question(graph, question)`: strip the question, raise `ValueError` if empty or too long, call `graph.invoke(initial_state(text))`, and build the result with `.get` defaults.

7. **Learner writes:**
   - `app/graph/build.py`: `after_route`, `build_agent_graph` with the three nodes and the route edges.
   - `app/graph/runner.py`: `MAX_QUESTION_CHARS`, `AnswerResult`, `answer_question`.
   - `tests/test_routing.py`: the three tests named above, plus the imports and helpers they use.

8. **Review checklist (tutor):**
   - Every value returned by `after_route` is a key in the mapping.
   - `answer_question` raises before `graph.invoke`.
   - `MAX_QUESTION_CHARS` is 500, and the check is `>` (so 500 is allowed and 501 is not).
   - `AnswerResult` fields are `reply`, `route`, `rounds`, `citations`, `trace`.
   - The graph uses `AgentState` from `state.py`.
   - No node name in `build.py` differs from its `add_node` name.

9. **Common mistakes:**
   - A node name typo in the mapping (`"direct"` vs `"direct_answer"`). Spot it: LangGraph raises at compile or run. Fix: use the registered name.
   - Checking length after `invoke`. Spot it: the model is called for a 501-character question. Fix: check first.
   - Forgetting `.strip()` before the empty check. Spot it: `"   "` passes. Fix: strip, then check.

10. **Verify:** `pytest tests/test_routing.py -q -k "direct_route or empty_question or over_long"`. Expect 3 passed. The `unreadable_router` test also runs the whole handbook path (grader, generator, graders), so it waits until Stage 7.3. Say so when it is skipped.

11. **Known reference issues:**
    - `from langgraph.graph.state import CompiledStateGraph` (`code/app/graph/build.py:4`, `runner.py:3`) is written from memory. Check the import on first install (`code/README.md` "Verify on first install"; open-items table in `excersices/AWS-Capstone-Projects/README.md`, row P5).
    - `code/tests/test_routing.py:92-105` needs the full handbook path. Only the router and direct tests run at this stage.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What happens if `after_route` returns a value that is not in the mapping? Points: an error at run time; every value must be a registered node.
2. Why is `MAX_QUESTION_CHARS` a module constant and not an env var? Points: it is a fixed product limit, not a deployment setting.
3. What does the direct route's trace prove in a test? Points: retrieval, grading and web were never called.

</details>

12. **Done when:** the three named tests pass, the `unreadable_router` test is recorded as waiting for Stage 7.3, and the direct route trace is exactly `route_question` then `direct_answer`.

### Phase 4 end

- **Evidence Ledger prompt:** *Ran & Passed* (validation and direct tests), *Read statically* (router rules and edges), *Untested* (live router output from a real model).
- **Four senior interview questions:**
  1. Routing is a classification. What does a wrong route cost? <details><summary>Hint</summary>a handbook question sent to the web costs a search and may be answered from the internet; a web question sent to the handbook gets a refusal. Ask which is worse for a staff member.</details>
  2. Why default an unreadable router to `pdf`? <details><summary>Hint</summary>the default source is checked by the grader, so a wrong default is safe. Ask what `direct` would risk.</details>
  3. Who decides the route: the model or the code? <details><summary>Hint</summary>the model proposes one of three; the code maps it to a node. The model never calls a tool.</details>
  4. How would you measure route accuracy? <details><summary>Hint</summary>10 labelled questions, route per question, compare to the label (Phase 8).</details>

---

## Phase 5: Web fallback behind a tool interface

Delivers the `WebSearch` interface, the Tavily adapter, the `web_search` node, the `retrieve` node, and the fallback edges. Done when: web fallback runs when the handbook has no match and when every graded passage is rejected; a failed web search counts as no results; Tavily is not called in tests.

### Stage 5.1: Web search interface and Tavily adapter

1. **Goal:** `WebSearch` and `WebSearchError` exist, and `TavilyWebSearch` turns both Tavily reply shapes into `WebResult` objects, with a stub tool in tests.
2. **Files the learner creates or edits:** `app/tools/__init__.py`, `app/tools/web_search.py`, `app/tools/tavily_search.py`, `tests/test_tavily_parse.py`.
3. **Reference:** `code/app/tools/web_search.py:11-12` (`WebSearchError`), `:15-18` (`WebResult`), `:21-23` (`WebSearch`). `code/app/tools/tavily_search.py:13-26` (`parse_tavily_rows`), `:29-36` (`_build_tavily_tool`), `:39-48` (`TavilyWebSearch`). Tests: `code/tests/test_tavily_parse.py:11-26` (rows and expected), `:29-41` (stub tool), `:44-48`, `:51-54`, `:57-60`, `:63-65`, `:68-70`, `:73-77`, `:80-84`.
4. **Concepts to look up:** `typing.Protocol`, `typing.Any`, `isinstance`, `dict.get`, lazy `import` inside a function, `raise ... from exc`, `pydantic.BaseModel`.
5. **Concept questions before coding:**
   - Why does the adapter catch every exception from the vendor SDK?
   - Why import `langchain_tavily` inside `_build_tavily_tool`?
   - Why does the stub tool take `tool` as an argument instead of patching the import?

<details><summary>Answer key (tutor only)</summary>

- A vendor SDK can raise several error types. The graph needs one answer: "no results". `WebSearchError` is that single type.
- Offline tests run without the package or the key, so the import waits until the adapter is built for real.
- Dependency injection through an argument is simpler and does not need `monkeypatch` on imports.

</details>

6. **Pseudocode:**
   1. In `web_search.py`, define `WebSearchError(Exception)`, `WebResult` (title, url, content), and the `WebSearch` protocol with `search(query) -> list[WebResult]`.
   2. `parse_tavily_rows(raw)`: if `raw` is a dict, take its `results` key (default empty). If the result is not a list, raise `WebSearchError("unexpected web search result shape")`. For each row that is a dict with a non-empty `url`, make a `WebResult`.
   3. `_build_tavily_tool(max_results)`: if `TAVILY_API_KEY` is empty, raise `ValueError` naming it. Import `TavilySearch` inside a try, wrap `ImportError` with an install hint. Return `TavilySearch(max_results=...)`.
   4. `TavilyWebSearch.__init__(max_results, tool=None)`: use the injected tool, or build one.
   5. `TavilyWebSearch.search(query)`: call `self._tool.invoke({"query": query})` in a try. On any exception, raise `WebSearchError`. Return `parse_tavily_rows(raw)`.

7. **Learner writes:**
   - `app/tools/web_search.py`: the exception, the model, the protocol.
   - `app/tools/tavily_search.py`: `parse_tavily_rows`, `_build_tavily_tool`, `TavilyWebSearch`.
   - `tests/test_tavily_parse.py`: the seven tests and the stub class.

8. **Review checklist (tutor):**
   - `parse_tavily_rows` skips rows with no `url`, and skips non-dict rows.
   - A dict with no `results` gives `[]`, and a string gives `WebSearchError`.
   - `search` wraps only the `invoke` call in the try, so a parse error is not hidden.
   - `TAVILY_API_KEY` is checked before the import.
   - The `ImportError` is re-raised with `from exc`.
   - No test needs the key or the package.

9. **Common mistakes:**
   - Parsing only the list shape. Spot it: `test_dict_with_a_results_key_is_parsed_the_same_way` fails. Fix: handle the dict.
   - Wrapping the parse in the same try as `invoke`. Spot it: a bad reply shape is reported as "call failed". Fix: keep the parse outside.
   - Importing `langchain_tavily` at module top. Spot it: offline tests fail on a machine without the package. Fix: import inside the builder.

10. **Verify:** `pytest tests/test_tavily_parse.py -q`. Expect 7 passed.

11. **Known reference issues:**
    - Tavily reply shape: the code accepts a list and a dict with `results`. Confirm which one `langchain-tavily` returns on the first live search (`code/README.md` "Verify on first install").
    - `from langchain_tavily import TavilySearch` and `invoke({"query": ...})` (`code/app/tools/tavily_search.py:33`, `:45`) are from memory. Open-items table, row P5.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Why does a row with an empty `url` disappear without an error? Points: `parse_tavily_rows` filters it out, because a result without a link cannot be cited.
2. What does `TavilyWebSearch()` do without a key, and when? Points: `ValueError` at construction, before any search.
3. Why is a failed call and a "no results" the same to the graph? Points: the graph refuses honestly in both cases and never invents an answer.

</details>

12. **Done when:** `pytest tests/test_tavily_parse.py -q` passes all seven tests.

### Stage 5.2: The retrieve node, the web_search node and the fallback edges

1. **Goal:** the handbook path retrieves and grades, then falls back to the web when nothing is graded relevant. The web path skips the store. A failed web search refuses.
2. **Files the learner creates or edits:** `app/graph/nodes_route.py` (`retrieve`, `web_search`), `app/graph/build.py` (`after_grading`, `after_web`, and the edges for these nodes), `tests/test_routing.py` (web route and fallback tests), `tests/test_loop.py` (the no-evidence test).
3. **Reference:** `code/app/graph/nodes_route.py:30-32` (`retrieve`), `:44-57` (`web_search`). `code/app/graph/build.py:32-37` (`after_grading`, `after_web`), `:76-82` (retrieve to grade, and the two conditional edges). Tests: `code/tests/test_routing.py:39-56` (handbook trace, needs Phase 6 and 7 nodes; read it now), `:59-74`, `:108-132`, `:135-148`. `code/tests/test_loop.py:74-86`. Helpers: `code/tests/helpers.py:50-67` (`StubWebSearch`, `canned_web`).
4. **Concepts to look up:** `add_conditional_edges` with a mapping, `state.get(key, default)`, `Passage(page=None)`, pytest `parametrize`, `StubWebSearch.queries` as a record of calls.
5. **Concept questions before coding:**
   - Why does a web result get `page=None` and an id `w1`, `w2`?
   - Why does `after_web` send an empty evidence list to `refuse`, not to `generate`?
   - Why does the web route skip `grade_documents` entirely?

<details><summary>Answer key (tutor only)</summary>

- No page exists for a web result. The `w` prefix separates it from handbook ids in citations and the citation check.
- Generating with no evidence invites an invented answer. The refusal is the honest result.
- Web results come from a search, not the handbook, so there is no handbook passage to grade.

</details>

6. **Pseudocode:**
   1. `retrieve(state, deps)`: call `deps.store.search(state["query"], k=settings.top_k)`. Return `passages` and the trace.
   2. `web_search(state, deps)`: call `deps.web.search(query)` and keep the first `web_max_results`. On `WebSearchError`, use an empty list. Build a `Passage` per result with id `w{n}` (starting at 1), `source=url`, text from content or title, and `page=None`. Return the appended evidence, `web_used: True`, and the trace.
   3. `after_grading(state)`: return `generate` when there are at least `min_relevant` evidence items, otherwise `web_search`.
   4. `after_web(state)`: return `generate` when evidence is non-empty, otherwise `refuse`.
   5. In `build.py`, add the nodes `retrieve` and `grade_documents` (already defined) and `web_search`. Add the edge from `retrieve` to `grade_documents`, the conditional edge from `grade_documents`, and the conditional edge from `web_search`. Map `refuse` to a placeholder for now only if `refuse` is not yet written, and say so.

7. **Learner writes:**
   - `retrieve` and `web_search` in `nodes_route.py`.
   - `after_grading` and `after_web` in `build.py`, and the edges they use.
   - The web-route and fallback tests in `test_routing.py`, and the no-evidence test in `test_loop.py`.

8. **Review checklist (tutor):**
   - `web_search` catches `WebSearchError` only, and sets `web_used` to `True` even on failure.
   - Web ids start at `w1` and count up with `enumerate(start=1)`.
   - `web_search` returns the appended list, not a replacement of graded evidence.
   - `after_web` checks `evidence`, which includes any graded handbook passages.
   - The fallback edge from `grade_documents` goes to `web_search`, not to `refuse`.
   - The web route in `after_route` goes straight to `web_search`.

9. **Common mistakes:**
   - Replacing evidence instead of appending. Spot it: a handbook passage disappears after a widen. Fix: `[*state.get("evidence", []), *web_passages]`.
   - Letting a failed search raise out of the node. Spot it: `fail=True` in `test_no_evidence_anywhere_refuses_without_generating` crashes the run. Fix: catch `WebSearchError`.
   - Starting web ids at `w0`. Spot it: the web route test expects `w1`.

10. **Verify:** no reference test can pass at this stage, because the web route and the fallback tests reach `generate`, the graders and `finalize`. Check by hand: stub the web search to fail, and confirm the trace is `route_question`, `web_search`, `refuse` after Stage 7.2 is in place. Run `pytest tests/test_routing.py tests/test_loop.py -q -k "web or no_evidence"` after Stage 7.2.

11. **Known reference issues:**
    - `code/tests/test_loop.py:74-86` expects the trace `route_question, retrieve, grade_documents, web_search, refuse`. `refuse` lands in Stage 7.2. Until then, expect a missing-node error for that test.
    - Word-form misses change which passages grade as relevant. Keep this in mind when a fallback fires unexpectedly (`code/README.md` "Known gaps").

<details><summary>Recall questions (answer before reading the points)</summary>

1. Why does the web route set `web_used`, and what reads it later? Points: `retry_or_refuse` reads it to limit the widen to once.
2. What happens when the handbook has one relevant passage and `min_relevant` is 1? Points: `after_grading` sends it to `generate`, with no web search.
3. Why does a failed search and an empty search give the same trace? Points: the graph cannot tell them apart by design; both lead to `refuse` on the web route.

</details>

12. **Done when:** the learner can state both fallback traces from memory, and the web route, both fallback tests and the no-evidence test pass after Stage 7.2.

### Phase 5 end

- **Evidence Ledger prompt:** *Ran & Passed* (Tavily parse tests, web fallback), *Read statically* (Tavily adapter, live shape), *Untested* (live Tavily call, real reply shape).
- **Four senior interview questions:**
  1. Why treat a failed web search as "no results"? <details><summary>Hint</summary>the graph refuses honestly. A raised error would crash the run or tempt a guess.</details>
  2. Why does the model never call the web tool? <details><summary>Hint</summary>the route is code. The model proposes a route; only the graph calls the tool, so a page or prompt cannot start a search.</details>
  3. How do you validate a third-party reply shape? <details><summary>Hint</summary>parse both shapes, raise on anything else, and check the live reply once on first install.</details>
  4. What is the residual prompt-injection risk from web text? <details><summary>Hint</summary>a page can mislead a claim inside its own text. The grounding grader and the eval are the mitigation (`docs/DESIGN.md` section 8).</details>

---

## Phase 6: Drafting with citations and the citation check

Delivers the deterministic citation check and the `generate` and `verify_citations` nodes. Done when: a supported claim has no problems; a claim about helmets cited to `p2-c1` is flagged as unsupported; a cite to `p9-c9` is flagged as unknown; a claim with no cite is flagged; unreadable and empty drafts are flagged.

### Stage 6.1: The deterministic citation check

1. **Goal:** `find_citation_problems` returns a list of problems for a draft, with no model call.
2. **Files the learner creates or edits:** `app/graph/citations.py`, `tests/test_citations.py`.
3. **Reference:** `code/app/graph/citations.py:9-13` (imports), `:16-38` (`find_citation_problems`). Tests: `code/tests/test_citations.py:7` (`MIN_COVERAGE`), `:10-11` (`_evidence`), `:14-17`, `:20-29`, `:32-37`, `:40-43`, `:46-49`. Helpers: `code/tests/helpers.py:31` (`CLAIM_OVERTIME`).
4. **Concepts to look up:** `collections.abc.Sequence`, `dict` comprehension, `str.join`, `coverage` and `content_terms` (from Phase 2), `enumerate(..., start=1)`.
5. **Concept questions before coding:**
   - What is the order of the four checks, and why does order matter?
   - Why is the cited text joined across all cited passages, not checked one by one?
   - Why is a term-overlap check a first gate, and not the final word on support?

<details><summary>Answer key (tutor only)</summary>

- No draft, then no claims, then a missing cite, then an unknown id, then overlap. Each later check assumes the earlier ones passed.
- A claim can cite two passages. Support can come from both together, so the overlap uses their joined text.
- Overlap misses paraphrase and synonyms. It is a cheap gate that catches the obvious failures, and the LLM grounding grader handles the rest.

</details>

6. **Pseudocode:**
   1. If the draft is `None`, return `["draft could not be read"]`.
   2. If the draft has no claims, return `["no claims: the passages were not used"]`.
   3. Build a dict from passage id to passage for the evidence.
   4. For each claim, numbered from 1: if it has no cites, record "has no citation" and move on. If any cite is not in the dict, record the unknown ids and move on.
   5. Join the text of all cited passages. If `coverage(content_terms(claim.text), cited_text)` is below `min_coverage`, record "is not supported by" with the ids.
   6. Return the list of problems.

7. **Learner writes:**
   - `app/graph/citations.py`: `find_citation_problems`.
   - `tests/test_citations.py`: the five tests and the `_evidence` helper.

8. **Review checklist (tutor):**
   - The `None` and empty-claims checks come first and return early.
   - Unknown ids are reported once per claim, with all unknown ids in one message.
   - Claim numbering starts at 1.
   - The overlap uses `content_terms` on the claim and the joined cited text.
   - The threshold is the `min_coverage` argument, not a hard-coded number.
   - The function makes no model call and reads no env var.

9. **Common mistakes:**
   - Checking overlap on the claim text against each passage separately. Spot it: a claim supported by two passages is flagged. Fix: join the cited text.
   - Continuing after "no citation" and then reporting an unknown id for the same claim. Spot it: two messages for one claim. Fix: `continue`.
   - Hard-coding `0.6`. Spot it: the setting in `Settings` is ignored.

10. **Verify:** `pytest tests/test_citations.py -q`. Expect 5 passed.

11. **Known reference issues:**
    - ADR-003 records that suffix stripping is in place, but a claim using "charged" for a passage that says "charge" is still flagged. Count these in the Phase 8 eval (`docs/adr/ADR-003-json-graders-and-citation-check.md`).

<details><summary>Recall questions (answer before reading the points)</summary>

1. What does `find_citation_problems(None, ...)` return? Points: `["draft could not be read"]`.
2. Why is a missing citation checked before an unknown id? Points: an empty cite list has no ids to check, so the first check catches it.
3. Why does a claim fail when the overlap is 0.5 and the threshold is 0.6? Points: 0.5 is below 0.6, so the claim is flagged.

</details>

12. **Done when:** `pytest tests/test_citations.py -q` passes all five tests.

### Stage 6.2: The generate and verify_citations nodes

1. **Goal:** `generate` asks for a draft from the evidence and parses it, or sets `draft` to `None`. `verify_citations` runs the check and records the problems as feedback.
2. **Files the learner creates or edits:** `app/graph/prompts.py` (`GENERATOR_RULES`, `generator_payload`), `app/graph/nodes_answer.py` (`cited_ids`, `generate`, `verify_citations`), `app/graph/build.py` (the edge from `generate` to `verify_citations`).
3. **Reference:** `code/app/graph/prompts.py:32-37` (`GENERATOR_RULES`), `:65-70` (`generator_payload`). `code/app/graph/nodes_answer.py:22-29` (`cited_ids`), `:36-52` (`generate`), `:55-59` (`verify_citations`). `code/app/graph/build.py:83` (generate to verify).
4. **Concepts to look up:** `DraftAnswer | None`, `parse_model` (from Phase 3), `state.get(key, default)`, a list with a membership check, `"; ".join(...)`.
5. **Concept questions before coding:**
   - Why does `generate` set `draft = None` instead of raising on unreadable output?
   - Why does `generate` clear `feedback` at its start?
   - Why is `rounds` incremented in `generate`, not in `verify_citations`?

<details><summary>Answer key (tutor only)</summary>

- The citation check then reports the unreadable draft, so the loop retries. A raised error would crash the run with no answer.
- `verify_citations` sets new feedback after the check. Clearing it in `generate` means feedback from the last failure is shown once to the next draft.
- Each attempt at a draft is one round, whether or not it passes. The round cap counts attempts.

</details>

6. **Pseudocode:**
   1. `GENERATOR_RULES`: answer only from the passages, one short factual sentence per claim, cite the passage ids copied exactly, and return `{"claims": []}` if the passages do not answer.
   2. `generator_payload(question, passages, feedback)`: the question, one line per passage with its id, and the feedback (or "not applicable").
   3. `cited_ids(draft)`: every cited id, once each, in first-cited order.
   4. `generate(state, deps)`: call `ask` with the generator role. Try `parse_model` with `DraftAnswer`. On `ValueError`, set `draft = None`. Return `draft`, `rounds + 1`, `feedback: ""`, and the trace.
   5. `verify_citations(state, deps)`: call `find_citation_problems` with the draft, evidence and `min_coverage`. Return `problems`, `feedback` as the problems joined with "; ", and the trace.
   6. In `build.py`, add the edge from `generate` to `verify_citations`.

7. **Learner writes:**
   - `GENERATOR_RULES` and `generator_payload` in `prompts.py`.
   - `cited_ids`, `generate`, `verify_citations` in `nodes_answer.py`.
   - The edge in `build.py`.

8. **Review checklist (tutor):**
   - `generate` catches `ValueError` only, and sets `draft = None` on failure.
   - `rounds` is `state.get("rounds", 0) + 1`.
   - `verify_citations` passes `deps.settings.min_coverage`, not a constant.
   - `cited_ids` keeps first-cited order and removes duplicates.
   - The generator prompt says to copy the passage id exactly.
   - No LLM call happens in `verify_citations`.

9. **Common mistakes:**
   - Incrementing `rounds` in `verify_citations`. Spot it: the cap test counts one extra round. Fix: move it to `generate`.
   - Not catching the parse error. Spot it: an unreadable draft crashes the run. Fix: `try` around `parse_model`.
   - Feedback not cleared. Spot it: the next draft is told about a failure that was already fixed.
   - Note from the reference: `max_tokens=400` (`code/app/core/llminfo.py:24` default, `code/app/cli.py:48`). A draft with several claims can be cut off mid-JSON, so `generate` gets an unreadable draft and the run refuses. This is untested. Ask the learner to raise `max_tokens` for the generator and record the value in an ADR.

10. **Verify:** `pytest tests/test_citations.py -q` still passes. The `generate` and `verify_citations` nodes are first exercised by `tests/test_loop.py::test_unreadable_draft_is_retried_not_crashed_on` in Stage 7.3. No reference test calls `generate` alone.

11. **Known reference issues:** `max_tokens=400` default (see the common mistakes). `code/app/cli.py:48` passes `max_tokens=400` for the whole graph, which every role shares.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What does `cited_ids` return for citations `p2-c1, p2-c1, p2-c2`? Points: `["p2-c1", "p2-c2"]`, deduplicated, first-cited order.
2. What is `feedback` used for after `verify_citations`? Points: the next `generate` call reads it through `generator_payload`.
3. Which node changes `rounds`, and what does the loop use it for? Points: `generate`; the loop compares it to `max_rounds`.

</details>

12. **Done when:** the learner can explain the two behaviours (unreadable draft, feedback) and has the edge in `build.py`.

### Phase 6 end

- **Evidence Ledger prompt:** *Ran & Passed* (citation tests), *Read statically* (generate and verify wiring), *Untested* (live drafts, since the reference never ran a real generator).
- **Four senior interview questions:**
  1. Why a deterministic check before the LLM grader? <details><summary>Hint</summary>cheap, exact on ids, no model call; the LLM handles paraphrase.</details>
  2. What does term overlap miss, and how often? <details><summary>Hint</summary>synonyms and word forms like "charged" vs "charge". Measure the false-flag rate in Phase 8.</details>
  3. How would you cite at sentence level instead of claim level? <details><summary>Hint</summary>split the draft into sentences, one cite list each; the check and the prompt both change.</details>
  4. What fails if the generator invents an id? <details><summary>Hint</summary>`unknown id` flags it, the loop retries, and the id never reaches the reply because `finalize` only uses evidence ids.</details>

---

## Phase 7: The loop with a round cap and honest refusal

Delivers the two LLM graders, the exits (`finalize`, `refuse`), `REFUSAL_TEXT`, and the loop control with its round cap. Done when: with caps of 1, 2 and 3 the generator runs exactly that many times and the reply is `REFUSAL_TEXT`; an unreadable draft is retried; an answer-grader rejection loops back; no evidence refuses without generating; the full `pytest` run passes.

### Stage 7.1: The grounding and answer graders

1. **Goal:** `grade_grounding` and `grade_answer` each return a `yes` or `no` verdict with feedback, and each is parsed fail-closed.
2. **Files the learner creates or edits:** `app/graph/prompts.py` (`GROUNDING_RULES`, `ANSWER_RULES`, `grounding_payload`, `answer_payload`), `app/graph/nodes_answer.py` (`answer_text`, `grade_grounding`, `grade_answer`).
3. **Reference:** `code/app/graph/prompts.py:38-45` (`GROUNDING_RULES`, `ANSWER_RULES`), `:73-76` (`grounding_payload`), `:79-80` (`answer_payload`). `code/app/graph/nodes_answer.py:32-33` (`answer_text`), `:62-72` (`grade_grounding`), `:75-87` (`grade_answer`).
4. **Concepts to look up:** `parse_grade` (Phase 3), a set of ids for membership, a list comprehension with a filter, `" ".join` over claim text.
5. **Concept questions before coding:**
   - Why does `grade_grounding` send only the cited passages, not all the evidence?
   - Why is the grounding grader a different question from the answer grader?
   - What does `grade_answer` see, and what does it not see?

<details><summary>Answer key (tutor only)</summary>

- Only the cited passages can support a claim. Sending more gives the grader room to excuse a claim with a passage it was not cited for.
- Grounding asks "is each claim supported?" Answer asks "does this address the question?" A reply can be supported and still off topic.
- The answer grader sees the question and the joined claim text. It does not see the passages, so it judges relevance, not support.

</details>

6. **Pseudocode:**
   1. `GROUNDING_RULES`: is every claim fully supported by the cited passages, with a claim that goes beyond them as `no`, and the JSON verdict shape.
   2. `ANSWER_RULES`: does the answer address the question, with an answer about something else as `no`, and the JSON verdict shape.
   3. `grounding_payload(draft, cited)`: the claims with their cites, then the cited passages.
   4. `answer_payload(question, answer)`: the question and the answer text.
   5. `answer_text(draft)`: the claim texts joined with a space.
   6. `grade_grounding(state, deps)`: collect the ids cited by the draft, filter the evidence to those, call `ask` with the grounding role, parse with `parse_grade`. Return `grounded`, feedback (empty when grounded), and the trace.
   7. `grade_answer(state, deps)`: call `ask` with the answer-grader role and `answer_payload`. Parse with `parse_grade`. Return `answers_question`, feedback, and the trace.

7. **Learner writes:**
   - `GROUNDING_RULES`, `ANSWER_RULES`, `grounding_payload`, `answer_payload` in `prompts.py`.
   - `answer_text`, `grade_grounding`, `grade_answer` in `nodes_answer.py`.

8. **Review checklist (tutor):**
   - Both graders use `parse_grade`, so unreadable output is `no`.
   - `grade_grounding` filters evidence to the cited ids before the call.
   - Feedback is empty on a pass and a short reason on a fail.
   - The grounding and answer roles are different strings.
   - `grade_answer` uses `answer_text(state["draft"])`, not the raw JSON.
   - Each node returns a one-item trace.

9. **Common mistakes:**
   - Sending all evidence to the grounding grader. Spot it: a claim passes with a wrong cite. Fix: filter to cited ids.
   - Using `parse_model` instead of `parse_grade`. Spot it: an unreadable grader reply raises and crashes. Fix: `parse_grade`.
   - Reusing the grounding role for the answer grader. Spot it: the scripted queues in `test_loop.py` run out. Fix: the role string in the prompt tag.

10. **Verify:** no reference test calls a grader alone. Check by hand with a scripted model that returns `"maybe"`, and confirm `grounded` is `False`. The full check comes in Stage 7.3.

11. **Known reference issues:** the grader prompts are untested against a real model. ADR-003 notes that a grounding grader can disagree with the citation check; the Phase 8 agreement check measures it.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Which evidence does `grade_grounding` send? Points: only passages whose id is cited in the draft.
2. What does `grade_answer` do with an answer that is true but about another topic? Points: verdict `no`, feedback "does not address the question".
3. What does an unreadable grounding reply cause? Points: `no`, so the loop retries.

</details>

12. **Done when:** the learner can show each grader returns `no` for an unreadable reply.

### Stage 7.2: The exits: finalize, refuse, and REFUSAL_TEXT

1. **Goal:** a passing draft becomes a reply with a sources footer, and a failed run becomes the fixed refusal. Both are terminal nodes wired to `END`.
2. **Files the learner creates or edits:** `app/graph/state.py` (`REFUSAL_TEXT`), `app/graph/nodes_answer.py` (`finalize`, `refuse`), `app/graph/build.py` (the `finalize` and `refuse` nodes and their edges to `END`, plus the grader edges from Stage 7.1).
3. **Reference:** `code/app/graph/state.py:9` (`REFUSAL_TEXT`). `code/app/graph/nodes_answer.py:90-97` (`finalize`), `:100-101` (`refuse`). `code/app/graph/build.py:56-67` (all node registrations), `:94-110` (grounding, answer, `finalize` and `refuse` edges).
4. **Concepts to look up:** `dict` comprehension to map ids to sources, `"\n".join`, a fixed string constant, `add_edge` to `END`.
5. **Concept questions before coding:**
   - Why is the refusal text a constant and not generated by the model?
   - Why does `finalize` take its sources from the evidence, not from the draft?
   - Why does `refuse` return `citations: []`?

<details><summary>Answer key (tutor only)</summary>

- A generated refusal could be a fluent guess. A constant is honest, testable, and identical every time.
- The draft's cite ids are checked against evidence, so the evidence map is the only trusted source for a URL or file name.
- A refusal has no evidence, so no citation can be honest. An empty list says so.

</details>

6. **Pseudocode:**
   1. In `state.py`, add `REFUSAL_TEXT` as a single sentence saying the answer could not be found in the handbook or on the web, and that the assistant will not guess.
   2. `finalize(state, deps)`: build a map from passage id to source from the evidence. Take the cited ids in order. Make one line per claim with its cites. Make one footer line per cited id with its source. Join the claim lines, a blank line, a "Sources:" heading, and the footer. Return `reply`, `citations`, and the trace.
   3. `refuse(state, deps)`: return `reply = REFUSAL_TEXT`, `citations: []`, and the trace.
   4. In `build.py`, add the `finalize` and `refuse` nodes. Add the edges from `grade_grounding` and `grade_answer` as the conditional mappings already show, then an edge from `finalize` to `END` and from `refuse` to `END`.

7. **Learner writes:**
   - `REFUSAL_TEXT` in `state.py`.
   - `finalize` and `refuse` in `nodes_answer.py`.
   - The two node registrations and the two `END` edges in `build.py`.

8. **Review checklist (tutor):**
   - `REFUSAL_TEXT` matches the test constant (`code/tests/test_loop.py:6`), imported from `state.py`.
   - `finalize` reads sources from `evidence`, not from the draft.
   - Each cited id appears once in the footer, in first-cited order.
   - `refuse` never calls a model.
   - Both nodes end at `END`.
   - The reply for `finalize` contains the cite brackets, for example `[p2-c1]`.

9. **Common mistakes:**
   - Using `draft` claims as the source map. Spot it: a fake id gets a source. Fix: evidence only.
   - Returning `citations` from the draft without de-duplicating. Spot it: `result.citations` repeats an id. Fix: reuse `cited_ids`.
   - Writing `REFUSAL_TEXT` with the wrong wording, so the test's string check fails. Fix: copy the constant exactly.

10. **Verify:** `pytest tests/test_routing.py -q -k "handbook or web_route"`. Expect the handbook trace (ending `finalize`) and the web route trace to pass. Then `pytest tests/test_loop.py -q -k no_evidence` once Stage 7.3 is done.

11. **Known reference issues:** none for these nodes. `code/tests/test_routing.py:39-56` expects the handbook reply to contain `[p2-c1]`, which depends on the footer format above.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Why does `finalize` map ids to sources from `evidence`? Points: the evidence is the only set the citation check approved.
2. What is in `result.citations` after a refusal, and why? Points: an empty list, because nothing was grounded.
3. What two edges end the graph? Points: `finalize` to `END` and `refuse` to `END`.

</details>

12. **Done when:** the handbook and web route traces pass, and the learner can show the reply format on one example.

### Stage 7.3: The loop control, the round cap and the full run

1. **Goal:** every failed check goes through one function, `retry_or_refuse`. It refuses at the cap, widens once on the handbook route, or regenerates. The full `pytest` run passes.
2. **Files the learner creates or edits:** `app/graph/build.py` (`retry_or_refuse`, `after_citations`, `after_grounding`, `after_answer`, and the conditional edges from `verify_citations`, `grade_grounding`, `grade_answer`).
3. **Reference:** `code/app/graph/build.py:39-45` (`retry_or_refuse`), `:47-54` (`after_citations`, `after_grounding`, `after_answer`), `:84-108` (the conditional edges). Tests: `code/tests/test_loop.py:16-19` (queues), `:22-39` (round cap), `:42-56` (unreadable draft), `:59-71` (answer rejection), `:74-86` (no evidence). Limits: `code/app/core/config.py:22` (`max_rounds`).
4. **Concepts to look up:** nested functions that close over `settings`, `state.get(key, default)`, `add_conditional_edges` with a mapping that lists every target, pytest `parametrize`, `llm.roles_seen` to count calls.
5. **Concept questions before coding:**
   - Why does every failed check call the same `retry_or_refuse`?
   - Why does the widen run only on the handbook route and only once?
   - Why does the cap test expect the widen only when `max_rounds > 1`?

<details><summary>Answer key (tutor only)</summary>

- One decision point means one place to change the policy and one place the cap is enforced.
- A web route has already searched. A second search adds nothing new. The handbook route benefits from one web widen (`web_used` guards it).
- With one round there is no round left to use a widen, so the widen is skipped.

</details>

6. **Pseudocode:**
   1. `retry_or_refuse(state)`: if `rounds` is at or above `max_rounds`, return `refuse`. If the route is `pdf` and web has not been used, return `web_search`. Otherwise return `generate`.
   2. `after_citations(state)`: if there are problems, return `retry_or_refuse(state)`; otherwise return `grade_grounding`.
   3. `after_grounding(state)`: if grounded, return `grade_answer`; otherwise return `retry_or_refuse(state)`.
   4. `after_answer(state)`: if the answer addresses the question, return `finalize`; otherwise return `retry_or_refuse(state)`.
   5. Add the conditional edges from `verify_citations`, `grade_grounding` and `grade_answer`, mapping every possible return value. The mapping must list `web_search`, `generate`, `refuse`, and the next step.
   6. Run the full suite from the learner folder.

7. **Learner writes:**
   - The four routing functions and `retry_or_refuse` in `build.py`.
   - The three conditional-edge registrations with complete mappings.

8. **Review checklist (tutor):**
   - `retry_or_refuse` checks the cap first.
   - The web widen checks both the `pdf` route and `web_used`.
   - Each conditional mapping lists every return value of its function (a missing one fails at run time).
   - `after_grounding` and `after_answer` call `retry_or_refuse` on failure, not `refuse` directly.
   - The round check uses `>=`, so `max_rounds=1` refuses after one draft.
   - No node writes to a store or calls a tool in this stage.

9. **Common mistakes:**
   - Using `>` instead of `>=`. Spot it: `max_rounds=1` makes two drafts. Fix: `>=`.
   - A mapping that omits `refuse` or `web_search`. Spot it: a run errors when a check fails on the last round. Fix: list every value.
   - Widening on the web route. Spot it: the web route calls `web_search` twice. Fix: only the `pdf` check.

10. **Verify:** `pytest -q` from the learner folder. Expect the full suite to pass. Quote the count. If a test fails, check the trace it prints before changing the code. Expected: the cap tests (1, 2, 3), the unreadable draft test, the answer-grader test, and the no-evidence tests (with and without a failing web search).

11. **Known reference issues:**
    - The reference was never run. The whole `test_loop.py` depends on the scripted queues matching the number of calls exactly, so a change in call count fails the test on purpose.
    - No overall run deadline. A run can make up to 13 model calls at the default cap, each with a 30 s (Azure) or 120 s (Ollama) timeout (`code/README.md` "Known gaps"; Phase 9 adds a deadline).
    - `code/app/core/config.py:24` (`min_relevant`) is not read from the env. Fine for now, but say so in the retro.

<details><summary>Recall questions (answer before reading the points)</summary>

1. With `max_rounds=3`, how many generator calls happen when every check fails and the route is `pdf`? Points: 3 (the test `test_loop_stops_at_the_round_cap_then_refuses`); the widen is one extra web call, not a model call.
2. Why does the answer-grader test expect `rounds == 2`? Points: one failed answer, one widen, one regenerate that passes.
3. What happens to a web search that returns nothing during a widen? Points: `after_web` still goes to `generate` because evidence exists, so the round is spent on the same evidence. This is a known weakness.

</details>

12. **Done when:** `pytest -q` passes in the learner folder, and the learner can explain the cap test's expected numbers.

### Phase 7 end

- **Evidence Ledger prompt:** *Ran & Passed* (the full offline suite, with the count), *Read statically* (the graders and exits), *Untested* (live Ollama or Azure, and the round-cap behaviour against a real model).
- **Four senior interview questions:**
  1. Why cap the loop at 3, and what does the user see at the cap? <details><summary>Hint</summary>cost and latency are bounded (13 calls at the default); the user gets an honest refusal. Measure how often the cap is hit; a cap is also a quality decision.</details>
  2. Regenerate or widen: which failure does each fix? <details><summary>Hint</summary>regenerate fixes a bad draft on the same evidence; widen adds evidence when a fact is missing. Regenerating on missing evidence rarely helps.</details>
  3. How do you count cost in a loop? <details><summary>Hint</summary>count model calls per run from the trace, multiply by tokens per role; the cap sets the worst case.</details>
  4. Can the loop oscillate between two drafts? <details><summary>Hint</summary>yes, each round can flip between two failing drafts; the round cap ends it, and the feedback string is the only thing that changes.</details>

---

## Phase 8: Eval plan and live numbers

No code exists for this phase yet. The learner builds the eval set, harness and timing from the spec. Reference: none. The spec is `docs/DESIGN.md` section 2 (the targets table, lines 13-41), section 10 (the evaluation plan, lines 193-209), and `docs/PHASES.md` row 8. Trip Buddy's Recall@3 harness (`eval_rag.py` in the Lab project) is the reuse point; it was not read for this guide, so the tutor should have the learner read it first.

### Stage 8.1: The eval set and the offline harness

1. **Goal:** `tests/fixtures/eval_questions.json` holds the labelled sets, and a harness reports Recall@3 and MRR@3 for the keyword store with no network.
2. **Files the learner creates or edits:** `tests/fixtures/eval_questions.json`, `eval/harness.py` (the learner's choice of folder), `tests/test_eval_fixture.py`.
3. **Reference:** none (not built). Spec: `docs/DESIGN.md:193-209` (section 10), `docs/PHASES.md` row 8.
4. **Concepts to look up:** `json.load`, Recall@k and MRR (define them in your own words first), `sorted` with a key, `set` membership.
5. **Concept questions before coding:**
   - What does Recall@3 count, and what does MRR add?
   - Why must the eval set be separate from the questions used while building?
   - Why does an offline test check that every expected id exists in the fixture?

<details><summary>Answer key (tutor only)</summary>

- Recall@3 is the share of questions whose expected passage is in the top 3. MRR gives more credit for a higher rank.
- Tuning on the same questions inflates the number. A held-out set tells the truth.
- A label that points at a non-existent id scores zero forever. The offline check catches label typos before a live run.

</details>

6. **Pseudocode:**
   1. Write 10 routing labels, 12 passage labels (question to expected ids), 5 unanswerable questions, and the sample of 20 answers. Use the handbook fixture only.
   2. Load the JSON. For each passage label, run `store.search(question, k=3)` and check whether any expected id is in the result.
   3. Compute Recall@3 (share of labels with a hit) and MRR@3 (mean of 1/rank of the first hit, or 0).
   4. Test: every expected id in every label exists in the fixture passages.
   5. Test: the harness runs with no network and returns a number between 0 and 1.

7. **Learner writes:** the fixture JSON, the harness, and the two tests.

8. **Review checklist (tutor):**
   - The eval questions do not reuse the test questions in `test_ingest.py`.
   - Each expected id exists in the fixture.
   - Recall@3 and MRR@3 are computed over the same run.
   - The harness makes no network call.
   - The unanswerable questions have no expected passages.

9. **Common mistakes:**
   - Labels that point to ids from a different chunking. Spot it: the id test fails. Fix: regenerate the labels from the fixture.
   - MRR with rank starting at 0. Spot it: a first hit scores 0. Fix: rank starts at 1.
   - Counting a "hit" on any passage, not an expected one. Spot it: the number is inflated.

10. **Verify:** `pytest tests/test_eval_fixture.py -q`. Pass: the id check and the offline harness both run with no network.

11. **Known reference issues:** none. The keyword store has the misses listed in `code/README.md` "Known gaps"; Recall@3 will show them.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What does a Recall@3 of 0.80 mean for 12 labels? Points: at least 10 of 12 have an expected id in the top 3.
2. Why keep the 5 unanswerable questions separate? Points: they measure refusal, not retrieval.
3. Why is the offline check on ids run before the live check? Points: a bad label gives a meaningless live number.

</details>

12. **Done when:** both offline tests pass and the learner has a Recall@3 number from the keyword store.

### Stage 8.2: Live timing, token capture and the numbers

1. **Goal:** the live run records route accuracy, Recall@3, refusal, faithfulness sample, and p95 latency and cost on Azure, with the provider named on every number.
2. **Files the learner creates or edits:** a timing and token capture in the harness, and an ADR or retro entry with the numbers.
3. **Reference:** none (not built). Targets: `docs/DESIGN.md:13-41` (section 2 table) and `docs/DESIGN.md:193-209` (section 10).
4. **Concepts to look up:** `time.perf_counter`, percentile (p95), token usage fields returned by the provider client, the per-call timeout (30 s Azure, 120 s Ollama, from `code/app/core/llminfo.py:16-17`).
5. **Concept questions before coding:**
   - Why measure latency per question, not per call?
   - Why must the cost number name the provider and the price sheet date?
   - What does a p95 tell you that an average does not?

<details><summary>Answer key (tutor only)</summary>

- A question has several sequential calls. Users feel the total, so the per-question number is the one to report.
- Prices change. A number without a date and provider is not reproducible.
- The average hides the slow tail; p95 is the time that 95 percent of questions beat.

</details>

6. **Pseudocode:**
   1. Time each `answer_question` call with a monotonic clock. Record the route and rounds from `AnswerResult`.
   2. Capture token counts per call from the provider response, if the client returns them. If not, say so and estimate from text length, labelled as an estimate.
   3. Run the 30 timed questions on Azure. Compute p95 from the sorted times.
   4. Compute route accuracy, Recall@3 and refusal from the labels. Hand-label 20 sampled answers for faithfulness.
   5. Write one table with each number, its provider and the date.

7. **Learner writes:** the timing wrapper, the run script, and the results table in an ADR or the retro.

8. **Review checklist (tutor):**
   - Each number names its provider.
   - The p95 is computed from sorted times, not an average.
   - Cost uses the price sheet of the test day, with the date written down.
   - Faithfulness is hand-labelled, and the sample is 20 answers.
   - No number is quoted that was not measured in this run.

9. **Common mistakes:**
   - Quoting the keyword baseline as the Azure number. Spot it: the table has no provider column. Fix: a column.
   - Averaging latency. Spot it: the table has no p95. Fix: sort and index.
   - Quoting a price from memory. Spot it: no date. Fix: read the price sheet on the day.

10. **Verify:** the results table has every target from `docs/DESIGN.md` section 2, each with a measured value or "not measured", and a provider.

11. **Known reference issues:** the reference never ran, so there is no baseline number. The Phase 8 numbers are the first real data.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What is p95 and why do users feel it? Points: the time 95 percent of runs beat; the slow tail is what people notice.
2. Why is a faithfulness sample of 20 answers enough for a first check? Points: it is a first estimate with a stated sample size; it is not a claim of population accuracy.
3. What must every quoted number carry? Points: the provider, the model, and the date.

</details>

12. **Done when:** the results table exists, every number has a provider, and the learner has critiqued one number that missed its target.

### Phase 8 end

- **Evidence Ledger prompt:** *Ran & Passed* (offline harness), *Read statically* (the timing wrapper), *Untested* (every live number until it is measured).
- **Four senior interview questions:**
  1. How do you choose the eval set size, and avoid tuning to it? <details><summary>Hint</summary>small sets are noisy; keep a held-out set, and say the confidence honestly.</details>
  2. How well does the grounding grader agree with your hand labels? <details><summary>Hint</summary>target is at least 8 of 10 agree (DESIGN section 10). Ask what a disagreement teaches.</details>
  3. Why report per provider? <details><summary>Hint</summary>an 8B local model and Haiku differ on graders; one blended number hides the gap.</details>
  4. Which metric would you trust least, and why? <details><summary>Hint</summary>faithfulness on 20 hand labels, because the sample is small and the labels are subjective. Say what you would do to tighten it.</details>

---

## Phase 9: Ship and retro

No code exists for this phase yet. The learner builds the run deadline, the persistent store and the retro from the spec. Reference: none. The spec is `docs/PHASES.md` row 9, and `docs/DESIGN.md:170-192` (section 9, the run-deadline and store rows), `docs/DESIGN.md:151-161` (section 7, the pgvector table).

### Stage 9.1: Run deadline for the whole question

1. **Goal:** a question that runs past a deadline returns an error, never a partial answer.
2. **Files the learner creates or edits:** `app/core/config.py` (a `run_deadline_s` setting), `app/graph/runner.py` (the deadline check), `tests/test_deadline.py`.
3. **Reference:** none (not built). Known gap: `code/README.md` "Known gaps" (no run deadline), `docs/DESIGN.md` section 9 (failure table, "Run takes too long").
4. **Concepts to look up:** `time.monotonic`, `concurrent.futures` timeout or `asyncio.wait_for` (pick one and say why), a timeout error type of your own.
5. **Concept questions before coding:**
   - Why must a deadline return an error, not the partial reply?
   - Which clock do you use, and why not `time.time()`?
   - What happens to a model call still running when the deadline passes?

<details><summary>Answer key (tutor only)</summary>

- A partial answer is an unchecked answer. The checks run in order, so a partial draft has skipped checks.
- `time.monotonic` does not jump when the wall clock changes.
- The thread or task keeps running unless it is cancelled. The learner must say what happens to its result and cost.

</details>

6. **Pseudocode:**
   1. Add `run_deadline_s` to `Settings`, with a default and a range check in `__post_init__`.
   2. In `answer_question`, record a monotonic start. Run the graph with a timeout. On timeout, raise a `RunTimeoutError` (your own class).
   3. Test with a scripted model that sleeps past the deadline; assert the error and no `reply`.
   4. Decide and write down what happens to the background call (ignored, cancelled, or waited on).

7. **Learner writes:** the setting, the error class, the timeout wrapper, the test, and a short ADR on the choice.

8. **Review checklist (tutor):**
   - The timeout raises; it never returns a partial `AnswerResult`.
   - The deadline setting is validated in `__post_init__`.
   - The clock is monotonic.
   - The test uses a scripted slow model, not real time.
   - The ADR says what happens to the running call.

9. **Common mistakes:**
   - Returning the best draft at the deadline. Spot it: the reply has unchecked claims. Fix: raise.
   - Using `time.time()`. Spot it: a clock change breaks the timing. Fix: `time.monotonic`.
   - Forgetting the still-running call. Spot it: cost keeps going after the error. Fix: decide and record.

10. **Verify:** `pytest tests/test_deadline.py -q`. Pass: the slow test raises and returns no reply.

11. **Known reference issues:** none in code (not built). The known gap is open until this stage is done.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Why does a deadline error beat a partial reply? Points: the partial one skipped checks.
2. Which clock and why? Points: `time.monotonic`, because wall time can move.
3. What must the ADR say about the running call? Points: whether it is cancelled, ignored or waited on, and its cost.

</details>

12. **Done when:** the deadline test passes and the ADR is written.

### Stage 9.2: The pgvector store behind the same interface

1. **Goal:** a persistent store with the same `ChunkStore` interface passes the same contract tests as `MemoryChunkStore`.
2. **Files the learner creates or edits:** `app/retrieval/pgvector_store.py`, `tests/test_store_contract.py` (shared contract tests run against both stores), a fake connection for offline tests.
3. **Reference:** none (not built). Spec: `docs/DESIGN.md` section 7 (pgvector table), `docs/PHASES.md` row 9. The interface to copy: `code/app/retrieval/store.py:16-21`.
4. **Concepts to look up:** `ChunkStore` (Protocol), `pgvector` distance operators (confirm the name on the installed version), `psycopg` or a fake connection for tests, an embeddings call through `get_embeddings` (Phase 1).
5. **Concept questions before coding:**
   - What must a contract test check that works for both stores?
   - Why does `search` on pgvector still need a `user_id` filter if private documents come later?
   - Why use a fake connection for the offline test?

<details><summary>Answer key (tutor only)</summary>

- Same inputs give the same ids and ordering, `k` is respected, a no-match query returns nothing, and `add` returns the count.
- A filter added later, applied first, stops one user reading another's documents (`docs/DESIGN.md` section 7).
- A fake connection tests the SQL and the mapping without a database, which keeps the offline gate true.

</details>

6. **Pseudocode:**
   1. Write the contract tests once, parametrized over both store factories.
   2. Implement `add` (insert rows with id, source, page, text, embedding) and `search` (order by distance, limit `k`).
   3. Map rows back to `Passage` objects.
   4. Run the contract tests against the fake connection for the pgvector store, and against the memory store.

7. **Learner writes:** the store class, the contract test file, and the fake connection.

8. **Review checklist (tutor):**
   - The contract tests run unchanged against both stores.
   - `search` orders by distance and returns at most `k`.
   - `add` returns the number inserted.
   - No SQL string is built from user input (parameters only).
   - The store returns `Passage` objects, not rows.

9. **Common mistakes:**
   - Building SQL with f-strings from the question. Spot it: a quote in the question breaks the query. Fix: parameters.
   - Different ordering for ties in the two stores. Spot it: the contract test fails on one. Fix: a stable tie-break.
   - Testing only the pgvector store. Spot it: the memory store drifts. Fix: parametrize.

10. **Verify:** `pytest tests/test_store_contract.py -q`. Pass: the contract tests pass for both stores with the fake connection.

11. **Known reference issues:** none in code (not built). The live pgvector path is untested until a database is available.

<details><summary>Recall questions (answer before reading the points)</summary>

1. What makes a contract test useful for two stores? Points: the same assertions run on both.
2. Why parameters and not f-strings in SQL? Points: injection and quoting.
3. Why is the store interface unchanged? Points: the graph depends on the interface, so no node changes.

</details>

12. **Done when:** the contract tests pass for both stores offline.

### Stage 9.3: The retro and the interview critique

1. **Goal:** a written retro with the measured numbers, what broke, and what changes first. The four interview answers are critiqued.
2. **Files the learner creates or edits:** `docs/RETRO.md` (learner's own file), with a link from the eval results.
3. **Reference:** none (not built). Spec: `docs/PHASES.md` row 9 ("Retro: what the numbers showed, what broke, what to change first"), `docs/DESIGN.md` section 13 (the four project questions).
4. **Concepts to look up:** the evidence trail (numbers with provider and date), ADR format (`docs/adr/`), the "what I would change first" ordering.
5. **Concept questions before coding:**
   - Which number surprised you most, and what did it change?
   - What did the graders get wrong that the eval caught?
   - What is the first change you would make, and what number would prove it worked?

<details><summary>Answer key (tutor only)</summary>

- A good retro names one number and one decision. Vague "it went well" answers are not evidence.
- Graders that disagree with hand labels show up in the agreement check, so the answer should cite that check.
- A good first change has a target number and a way to measure it.

</details>

6. **Pseudocode:**
   1. List the measured numbers, each with its provider and date.
   2. List what broke, using the failure-mode table in `docs/DESIGN.md` section 9.
   3. Rank the next changes by impact on the worst number.
   4. Answer the four interview questions in your own words, then compare with `docs/DESIGN.md` section 13.
   5. Link the ADRs and the eval results.

7. **Learner writes:** `docs/RETRO.md` with the sections above.

8. **Review checklist (tutor):**
   - Every number has a provider and date, and matches the results table.
   - "What broke" names a real failure with a test or a measurement.
   - The first change has a target number.
   - The four answers are critiqued, not just restated.
   - No number appears that was not measured.

9. **Common mistakes:**
   - Restating the design as the retro. Spot it: no measured numbers. Fix: start from the table.
   - Ranking changes by how interesting they are. Spot it: the first change does not move the worst number. Fix: rank by impact.
   - Skipping the critique. Spot it: each answer is just the hint. Fix: ask what the answer misses.

10. **Verify:** the retro links to every ADR and the results table, and every number matches the table.

11. **Known reference issues:** the open items in `excersices/AWS-Capstone-Projects/README.md` for P5 (Tavily shapes and import paths) stay open until the first live run is recorded in the retro.

<details><summary>Recall questions (answer before reading the points)</summary>

1. Which number did the eval show as the weakest? Points: the learner names one with its target and actual value.
2. What breaks first at scale, and how would you know? Points: latency tail or the round cap; measured by p95 and cap-hit count.
3. What is still open? Points: the P5 import and shape checks, the live pgvector path, and the faithfulness sample size.

</details>

12. **Done when:** `docs/RETRO.md` is written with measured numbers, and the four answers are critiqued.

### Phase 9 end

- **Evidence Ledger prompt:** *Ran & Passed* (the deadline, contract and full offline tests), *Read statically* (the pgvector SQL), *Untested* (live Azure run, live pgvector, the CLI answer on one handbook and one web question).
- **Four senior interview questions:**
  1. Why a run deadline, and what happens to partial work? <details><summary>Hint</summary>partial work is unchecked, so the deadline returns an error; say what happens to the running call.</details>
  2. One interface, two stores: what proves they behave the same? <details><summary>Hint</summary>the shared contract tests, run against both.</details>
  3. Managed identity or an API key in the container? <details><summary>Hint</summary>managed identity removes a secret from the image; name the trade-off in setup effort and local testing.</details>
  4. What did the numbers show, and what changes first? <details><summary>Hint</summary>one measured number, one change, one target that proves it.</details>
