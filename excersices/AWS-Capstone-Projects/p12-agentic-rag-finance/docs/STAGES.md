# P12 Agentic RAG for finance compliance: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Read a stage's "Known reference issues" before the learner starts it, because several reference traps are about import order, not logic.

Setup (once, before Stage 0.1): create `excersices/Capstone-Practice/p12-agentic-rag-finance/` (it does not exist yet). The learner runs `python -m venv .venv`, activates it, and runs `pip install -r requirements.txt` there. The tutor never reads `.env` or `.env.txt`. The learner keeps keys in `.env`, and the tutor never prints them.

Learner folder: `excersices/Capstone-Practice/p12-agentic-rag-finance/`. Reference: `excersices/AWS-Capstone-Projects/p12-agentic-rag-finance/code/`. Paths in "Files" are relative to the learner folder. Paths in "Reference" are relative to the project folder.

Offline tests need no keys and no network. Live runs belong to Phase 10 only. Run every verify command from the learner folder.

## Module warm-up (once, before Phase 1)

Ask these four questions first. Let the learner answer before you move on.

1. Every pattern returns the same `Result` type. What breaks in the CLI and the triad if one pattern returns a plain string?
2. Why does each loop use `for attempt in range(1, max_attempts + 1)` and not `while True`?
3. `ScriptedChatModel` raises on an unknown task instead of returning an empty reply. Why?
4. The citation gate checks that a cited id is in the retrieved context. What does it not prove?

<details><summary>Answer key (tutor only)</summary>

1. The CLI and the triad read `contexts`, `citations` and the call counters from one shape. A string loses the counts and the contexts, so the table and the judges cannot work.
2. A bounded loop makes the worst-case cost and latency known in advance. `while True` can run without end when the model keeps refusing (ADR-004).
3. A silent default hides a missing script or a broken prompt tag. The test fails at the cause (ADR-002).
4. Presence only. It does not show that the chunk supports the claim. The groundedness judge scores support (DESIGN section 8).

</details>

## Phase 0: Scaffold

Delivers: config, schemas, the policy loader, the scripted test model and the fixtures.
Done when (PHASES.md): `test_ingest.py::test_eight_policies_with_distinct_domains` and `test_missing_domain_fails_fast` pass. In practice `test_ingest.py` imports the chunker (Phase 1), so this phase is closed at the end of Stage 1.1.

### Stage 0.1: Config and contracts

**Goal:** `app/config.py` and `app/schemas.py` exist and import cleanly.

**Files the learner creates or edits:** `app/__init__.py` (one-line docstring), `app/config.py`, `app/schemas.py`.

**Reference:** `code/app/config.py:1-25` (constants; the Phase 0 names are on lines 5 to 18, and the later ones are described in the note under step 1), `code/app/schemas.py:6-10` (Document), `:13-18` (Chunk), `:21-23` (RetrievedChunk), `:26-42` (Result, with `citations_valid` at `:39-42`), `:45-50` (QuestionCase).

**Concepts to look up:** `pydantic.BaseModel`, `pydantic.Field`, `Field(default_factory=list)`, `@property`.

**Concept questions before coding:**
1. Why put `MAX_HOPS` in `config.py` and not inside the pattern?
2. Why `default_factory=list` and not `= []`?
3. Why is `citations_valid` a property and not a stored field?

<details><summary>Answer key (tutor only)</summary>

1. One tuning point. Tests import the same name (`test_patterns.py:5`), so a cap cannot drift silently.
2. A default list is shared by every instance. `default_factory` builds a new one per object.
3. A stored flag can drift from `unknown_citations`. A property always agrees with it.

</details>

**Pseudocode:**
1. In `config.py`, write one constant per cap and threshold: `ABSTAIN_TOKEN`, `CHUNK_MAX_CHARS`, `RETRIEVAL_K`, `CANDIDATE_POOL`, `RRF_K`, `MAX_QUERIES`, `MAX_HOPS`, `MAX_ATTEMPTS`, `MIN_RELEVANT`, `WEB_K`, `MAX_REVISIONS`. Note (fix pass): the shipped file also has `HOP_K`, `AGENT_MAX_STEPS`, `RERANK_POOL`, `RERANK_TOP_N`, `RERANK_BATCH`, `TOKEN_CHARS` and `COST_CAP_INR`. Stage 4.1 adds `HOP_K`, and Stages 8.2, 8.3 and 9.2 add the rest. Do not write them in Phase 0.
2. In `schemas.py`, define `Document`, `Chunk`, `RetrievedChunk`, `Result` and `QuestionCase` as `BaseModel` subclasses with the reference field names.
3. Give every list field `Field(default_factory=list)`, and every counter and flag a default.
4. Make `citations_valid` a `@property` that returns `not self.unknown_citations`.

**Learner writes:**
1. `app/__init__.py` with a one-line docstring.
2. `app/config.py` with the 11 constants above. Values come from DESIGN section 2 and ADR-004.
3. `app/schemas.py` with the five models.
4. Check: `python -c "from app.schemas import Result; print(Result(pattern='x', question='q', answer='a').citations_valid)"` prints `True`.

**Review checklist (tutor):**
- `config.py` has all 11 constants with the reference names. `test_patterns.py:5` and `test_self_reflective.py:5` import them.
- `ABSTAIN_TOKEN` is exactly `INSUFFICIENT_EVIDENCE`. `is_abstention` and the tests depend on the text.
- The `Chunk.chunk_id` comment names both shapes: `<doc_id>#<n>` and `web:<n>`. `Chunk.url` holds a web result's source URL; `doc_id` stays stem-style.
- Every list field uses `Field(default_factory=list)`.
- `abstained` defaults to `False`, and the counters default to `0`.
- `citations_valid` is a property that reads `unknown_citations`.

**Common mistakes:**
- `citations: list[str] = []`. Spot it with a search for `= []` in `schemas.py`.
- `citations_valid` written as a field. Spot it by a field line, not a `@property`.
- A renamed constant such as `MAX_ATTEMPT`. Tests fail at import, so the error is at collection time.

**Verify:** from the learner folder, `python -c "import app.config as c; print(c.MAX_ATTEMPTS, c.RRF_K)"` prints `3 60`. The `Result` one-liner above prints `True`.

**Known reference issues:** none in `code/README.md` for this stage.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Why does `Result` carry `contexts` as well as `citations`? Points: the judges score the contexts, and the gate checks citations against them.
2. What does `QuestionCase.expected_doc_ids` drive later? Points: Recall@k in Phase 10.
3. Why is a Pydantic model a better boundary than a dict? Points: validation at the edge, so a bad fixture or model reply fails at once.

</details>

**Done when:** both imports work and the `Result` one-liner prints `True`.

### Stage 0.2: Policy loader and fixtures

**Goal:** `load_policies` returns eight `Document`s, `load_question` returns a `QuestionCase`, and a policy with no `domain` fails and names its file.

**Files the learner creates or edits:** `app/ingest/__init__.py` (one-line docstring), `app/ingest/loader.py`, `tests/__init__.py` (empty), and the fixtures copied unchanged into `tests/fixtures/`: the eight `policies/*.md` files and `question.json`. Fixtures are data, not code, so copying them is fine.

**Reference:** `code/app/ingest/loader.py:9-22` (`_split_front_matter`), `:25-36` (`load_policies`), `:39-40` (`load_question`). Fixtures: `code/tests/fixtures/`. Acceptance tests: `code/tests/test_ingest.py:10-12` and `:46-49`.

**Concepts to look up:** `Path.glob`, `Path.read_text(encoding="utf-8")`, `str.partition`, `list.index(value, start)`, `next(generator, default)`, `json.loads`, `QuestionCase.model_validate`.

**Concept questions before coding:**
1. `"no colon here".partition(":")` does not raise. What does the loader then store?
2. Why `lines.index("---", 1)` and not `lines.index("---")`?
3. Why fail on a missing `domain` instead of defaulting to the file stem?

<details><summary>Answer key (tutor only)</summary>

1. It returns the whole line, `""` and `""`. The loader stores the line as a junk key, so malformed front matter must be caught by the other checks.
2. Starting at index 1 skips the opening `---`. Without it, the opening fence matches itself as the closing fence.
3. Routing depends on `domain`. A silent default would send a question to the wrong policy.

</details>

**Pseudocode:**
1. `_split_front_matter`: check the first line is `---`. Find the closing `---` with `index(..., 1)`. Parse each `key: value` line with `partition` into a dict. Return the dict and the body after the closing line.
2. `load_policies`: glob `*.md` in sorted order. Read each file as UTF-8. Split the front matter. If `domain` is empty, raise `ValueError` that names `path.name`. The title is the first `# ` line, else the file stem. Strip the body.
3. If no files match, raise `ValueError` that names the folder.
4. `load_question`: read the JSON and validate it into `QuestionCase`.

**Learner writes:**
1. `_split_front_matter(raw) -> tuple[dict[str, str], str]`.
2. `load_policies(folder: Path) -> list[Document]`.
3. `load_question(path: Path) -> QuestionCase`.
4. Copy the eight policy files and `question.json` unchanged into `tests/fixtures/`.

**Review checklist (tutor):**
- A missing opening `---` and an unclosed block both raise `ValueError` with a readable message.
- The domain error includes `path.name`, not the full path and not any value.
- The glob is sorted, so document order is stable across machines.
- The title falls back to the file stem.
- The file encoding is explicit (`encoding="utf-8"`), and there are no `print` calls.
- The fixture files are byte-for-byte copies of the reference.

**Common mistakes:**
- `lines.index("---")` without the start index. The opening fence matches itself. Spot it in the closing-fence check.
- Missing `.strip()` on values. A domain with a trailing space never matches a routed name.
- Unsorted `os.walk` or `glob`. Document order changes between machines.
- A domain error that does not name the file.

**Verify:** from the learner folder, `python -c "from pathlib import Path; from app.ingest.loader import load_policies, load_question; d=load_policies(Path('tests/fixtures/policies')); print(len(d), len({x.domain for x in d})); print(load_question(Path('tests/fixtures/question.json')).case_id)"` prints `8 8` and `fictional-surveillance-001`. Pytest for `test_ingest.py` runs at the end of Stage 1.1, see Known issues.

**Known reference issues:**
- `code/tests/test_ingest.py:5` imports `app.ingest.chunking`, so `test_ingest.py` cannot import until Stage 1.1 is done.
- The fixture domains (`surveillance`, `escalation`, `records`) are the names the scripted route reply uses (`code/tests/fakes.py:97`). Keep them exact.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What happens with `domain:` left empty? Points: `ValueError` naming the file; nothing is loaded.
2. Why keep `expected_doc_ids` in the question file? Points: it is the labelled truth for Recall@k in Phase 10.
3. Why strip the body before chunking? Points: blank edges would make an empty first chunk or a chunk with only a newline.

</details>

**Done when:** the manual check prints `8 8` and the case id.

### Stage 0.3: Scripted model, fakes and test harness

**Goal:** a `ScriptedChatModel` that answers by the `[[TASK: name]]` tag, a `conftest.py` with the first fixtures, and the pytest settings.

**Files the learner creates or edits:** `app/llm/__init__.py` (one-line docstring), `app/llm/prompts.py` (only `TASK_TAG`, `TASK_PATTERN` and `tagged` for now), `tests/fakes.py` (`ScriptedChatModel` and `DEFAULT_RESPONSES` now; `HashingEmbeddings` in Stage 1.3; `FakeWebSearch` in Stage 5.2), `tests/conftest.py` (fixtures `docs`, `case`, `model` now; `retriever` in Stage 1.3; `web` in Stage 5.2), `pytest.ini`, `requirements.txt`.

**Reference:** `code/app/llm/prompts.py:8-13` (tag, pattern and `tagged`). `code/tests/fakes.py:1-19` (imports and `UNSUPPORTED` at line 18), `:21-55` (`ScriptedChatModel`, whose callable branch comes in Stage 8.2), `:105-130` (`DEFAULT_RESPONSES`). `code/tests/conftest.py:1-51`. `code/pytest.ini:1-3`. `code/requirements.txt:1-7`.

**Concepts to look up:** `langchain_core.language_models.BaseChatModel` (subclass, `_llm_type`, `_generate`), `langchain_core.outputs.ChatResult`, `ChatGeneration`, `langchain_core.messages.AIMessage`, `pydantic.Field`, `re` search, `pytest.fixture`, the `pythonpath` option in `pytest.ini`.

**Concept questions before coding:**
1. Why raise on an unknown task instead of returning a default?
2. A list reply has two items and the model is called three times. Which replies come back?
3. Why declare `calls` with `Field(default_factory=list)`?

<details><summary>Answer key (tutor only)</summary>

1. A default hides a missing script. The test fails at the cause (ADR-002).
2. First, second, second. The last item repeats.
3. `ScriptedChatModel` is a Pydantic model. A plain class attribute list would be rejected or shared.

</details>

**Pseudocode:**
1. In `prompts.py`, define the tag template, `TASK_PATTERN` as a regex for `[[TASK: name]]`, and `tagged(name, body)`.
2. In `fakes.py`, define `ScriptedChatModel(BaseChatModel)` with a `responses` field and a `calls` list field.
3. Override `_llm_type` to return a fixed string.
4. In `_generate`, read the content of the last message. Search it with `TASK_PATTERN`. Raise `AssertionError` if there is no tag, or if the task has no scripted reply.
5. Append the task name to `calls`. If the scripted value is a string, use it. If it is a list, index by the call count minus one, clamped to the last item.
6. Return a `ChatResult` wrapping an `AIMessage`.
7. Write `DEFAULT_RESPONSES` with the keys in the reference. Keys must match the task names exactly.
8. In `conftest.py`, define fixtures `docs`, `case` and `model`.

**Learner writes:**
1. `app/llm/__init__.py` (docstring).
2. `app/llm/prompts.py` with `TASK_TAG`, `TASK_PATTERN` and `tagged`.
3. `tests/fakes.py` with `ScriptedChatModel` and `DEFAULT_RESPONSES`.
4. `tests/conftest.py` with `docs`, `case` and `model`.
5. `pytest.ini` (three lines) and `requirements.txt` (seven lines).

**Review checklist (tutor):**
- `_generate` reads `messages[-1]`, the last message.
- A missing tag raises `AssertionError`. An unknown task raises `AssertionError` that names the task.
- `calls.append` runs before the list index, so `count - 1` is right (`fakes.py:45-50`).
- `TASK_PATTERN` is `\[\[TASK: (\w+)\]\]` (`prompts.py:9`).
- `DEFAULT_RESPONSES` has keys route, rewrite, decompose, plan, hyde, answer, revise, grade_chunk, grade_evidence, retry_query, check and the three `judge_*` keys.
- `pytest.ini` has `pythonpath = .`, so `from tests.fakes import` works.
- The fake makes no network call and reads no key.

**Common mistakes:**
- Leaving `calls` as a plain class attribute. Pydantic rejects it or shares it between instances.
- Indexing a list reply with `count` instead of `count - 1`. The first reply is skipped.
- No `pythonpath = .` in `pytest.ini`. Then `tests.fakes` cannot be imported.
- Copying `conftest.py` unchanged. It imports modules that do not exist yet (see Known issues).

**Verify:** from the learner folder, `python -c "from tests.fakes import ScriptedChatModel, DEFAULT_RESPONSES; print(ScriptedChatModel(responses=DEFAULT_RESPONSES).invoke('[[TASK: route]] hi').content)"` prints the route JSON that starts with `{"domains": ["surveillance"`. Full `python -m pytest -q` is expected to fail at collection until Phase 1. That is not a bug in this stage.

**Known reference issues:**
- The shipped `code/tests/conftest.py` imports `build_retriever` inside the `retriever` fixture (`conftest.py:27`), so it loads in Phase 0. The `web` fixture uses `FakeWebSearch` from `fakes.py`, which is already in the file. Copying the file unchanged is safe from Phase 0 on. (The fix pass moved the import; earlier copies had it at the top, which broke collection.)
- `code/tests/fakes.py:14` imports `TASK_PATTERN` from `app.llm.prompts`, so `prompts.py` must exist first. That is why this stage writes the tag helpers.
- `langchain_core.language_models.BaseChatModel` is on the "Verify on first install" list in `code/README.md`. Check the import on the installed version.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Why does the fake key on a tag in the prompt and not on call order? Points: call counts change with retries and hops; a tag fails loudly on a missing script.
2. What does the fake share with the live path? Points: the prompt builders and `TASK_PATTERN`, so the fake sees the same prompts the live model sees (ADR-002).
3. What does the offline suite prove, and what does it not? Points: structure and control flow; not answer quality, because the model is scripted.

</details>

**Done when:** the `invoke` check prints the route JSON, and the learner can name the two Phase 1 imports that still block collection.

### Phase 0 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the manual checks in Stages 0.1 to 0.3), *Read statically* (the rest), and *Untested* (every pytest case, which waits for Phase 1).

<details><summary>Senior interview questions (answer hints)</summary>

1. Why use Pydantic at every module boundary? Hint: validation at the edge, so a bad model reply or fixture fails at once.
2. How do you keep a fake LLM honest? Hint: key it on a tag the live prompt also carries, and fail on unknown tasks (ADR-002).
3. What fails fast on a bad corpus, and why is that good in compliance? Hint: a missing domain names the file; a silent default could send answers to the wrong policy.
4. Why keep all caps in one config file? Hint: one tuning point, and the tests assert the same names (ADR-004).

</details>

## Phase 1: Chunks and retrieval (extra)

Delivers: a paragraph chunker with heading carry, BM25 in pure Python, a `ChunkStore` interface with an in-memory store, RRF, `HybridRetriever` and the domain filter.
Done when (PHASES.md): `test_retrieval.py` passes, including the BM25 top hit for "wash trade", the empty-filter error and the hybrid top hit.

### Stage 1.1: Paragraph chunker

**Goal:** `chunk_corpus` turns the eight policies into chunks with ids `<doc_id>#<n>` (n starts at 1), each at most 500 characters, with each heading kept with its paragraph.

**Files the learner creates or edits:** `app/ingest/chunking.py`.

**Reference:** `code/app/ingest/chunking.py:7-22` (`_paragraphs`), `:25-27` (`_hard_split`), `:30-59` (`chunk_document`), `:62-63` (`chunk_corpus`). Acceptance tests: `code/tests/test_ingest.py:20-24`, `:27-28`, `:31-36`, `:39-43`.

**Concepts to look up:** `str.split("\n\n")`, `str.startswith("#")`, `enumerate(start=1)`, `range(0, len(text), step)` with slicing, f-strings, `Document`, `Chunk`.

**Concept questions before coding:**
1. Why does a heading attach to the next paragraph instead of forming its own chunk?
2. Why flush the buffer before a hard split?
3. What does a hard split risk?

<details><summary>Answer key (tutor only)</summary>

1. A heading alone has no answer content. A citation to it would point at a title, not a claim.
2. It keeps document order and the size cap. Without the flush, buffered text and windows interleave out of order.
3. It can cut a sentence in half. DESIGN D3 names this as a known gap.

</details>

**Pseudocode:**
1. `_paragraphs`: split on blank lines and skip empties. A paragraph that starts with `#` goes into `carry`. The next paragraph gets `carry` in front of it. Flush any leftover `carry` at the end.
2. `_hard_split`: slice the text into windows of `max_chars`.
3. `chunk_document`: reject `max_chars < 50`. For each paragraph: if it is longer than the cap, flush the buffer, add the hard-split windows, and continue. Otherwise join it to the buffer with `"\n\n"` if the result fits, or flush the buffer and start a new one with this paragraph.
4. Flush the last buffer. Build `Chunk` objects with ids `doc_id#n`, using `enumerate(start=1)`, and strip the text.
5. `chunk_corpus`: flatten `chunk_document` over the documents.

**Learner writes:**
1. `_paragraphs(text) -> list[str]`.
2. `_hard_split(text, max_chars) -> list[str]`.
3. `chunk_document(doc, max_chars=CHUNK_MAX_CHARS) -> list[Chunk]`.
4. `chunk_corpus(docs, max_chars=CHUNK_MAX_CHARS) -> list[Chunk]`.

**Review checklist (tutor):**
- Ids start at 1 with `start=1`, and the format is `<doc_id>#<n>`.
- `max_chars < 50` raises `ValueError` (`chunking.py:31-32`).
- The buffer is flushed before a hard split (`:36-41`).
- The fit test uses `<=` (`:43`).
- `"\n\n"` joins only a non-empty buffer (`:42`).
- The output text is stripped (`:56`).
- A heading-only tail is kept by the final carry flush (`:20-21`).

**Common mistakes:**
- No buffer flush before a hard split. Spot it by chunks out of document order.
- `split("\n")` instead of `split("\n\n")`. Every line becomes a chunk, and there are many one-line chunks.
- Numbering from 0. Spot `doc#0` ids; the tests and the citation examples use `#1`.
- Dropping the final carry flush. A heading-only tail disappears.

**Verify:** from the learner folder, `python -m pytest tests/test_ingest.py -q` prints `7 passed`. This is the first point where the Phase 0 `test_ingest.py` tests can run, because `conftest.py` from Stage 0.3 imports only the loader and the fakes. Also, `python -c "from pathlib import Path; from app.ingest.loader import load_policies; from app.ingest.chunking import chunk_corpus; cs=chunk_corpus(load_policies(Path('tests/fixtures/policies'))); print(len(cs), max(len(c.text) for c in cs), any(c.chunk_id=='trade-surveillance-policy#1' for c in cs))"` prints a count, a maximum of 500 or less, and `True`.

**Known reference issues:** none in `code/README.md`. DESIGN D3 names the hard-split gap, which can cut a sentence. Keep it as a retro item.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Why does chunk numbering matter to the citation gate? Points: the ids are the only thing the gate compares against the cited ids.
2. How does the heading rule protect a citation? Points: the chunk carries the policy heading and the claim together, so the citation reads in context.
3. What would overlap change? Points: duplicate text in two chunks, more tokens per call, and two ids that cover one claim. DESIGN D3 chose no overlap.

</details>

**Done when:** `tests/test_ingest.py` shows `7 passed`.

### Stage 1.2: Keyword index and in-memory store

**Goal:** `InMemoryChunkStore` with duplicate and dimension checks, BM25 keyword search and cosine vector search. Domain filters apply before ranking.

**Files the learner creates or edits:** `app/retrieval/__init__.py` (docstring), `app/retrieval/base.py`, `app/retrieval/bm25.py`, `app/retrieval/store.py`.

**Reference:** `code/app/retrieval/base.py:9-20` (`ChunkStore`), `:23-28` (`Retriever`). `code/app/retrieval/bm25.py:7` (`_TOKEN`, which keeps decimals whole, as in "1.18"), `:10-11` (`tokenize`), `:14-29` (`BM25Index.__init__`), `:31-46` (`scores`). `code/app/retrieval/store.py:10-13` (`_cosine`), `:16-18` (`_top_k`), `:21-25` (init), `:27-39` (`add`), `:41-44` (`_allowed`), `:46-53` (`keyword_search`), `:55-59` (`vector_search`), `:61-62` (`domains`).

**Concepts to look up:** `typing.Protocol`, `re.compile`, `re.findall`, `math.log`, `math.sqrt`, `zip`, `sorted(key=lambda ...)`, `ValueError`.

**Concept questions before coding:**
1. Why a `Protocol` and not an abstract base class?
2. Why does `_top_k` sort by `chunk_id` as the second key?
3. Why `1 +` inside the BM25 idf logarithm?

<details><summary>Answer key (tutor only)</summary>

1. A Protocol is structural. A pgvector store later needs only the same methods, not inheritance.
2. Ties break the same way on every run, so the same question gives the same order (ADR-001).
3. It keeps the idf positive for a term that appears in most documents.

</details>

**Pseudocode:**
1. `tokenize`: lowercase the text, then find runs of `[a-z0-9]+`.
2. `BM25Index.__init__`: keep per-document term counts, document frequencies, document lengths and the average length.
3. `scores(query_tokens)`: for each document, and for each distinct query term it contains, add idf times the term-frequency saturation term, with length normalisation.
4. `InMemoryChunkStore.add`: reject a length mismatch between chunks and vectors. Reject duplicate ids within the batch or against the store. Reject mixed vector sizes. Extend the lists, then rebuild the BM25 index over `title + text`.
5. `_allowed(domains)`: reject an empty set. Return the indexes that pass the filter. `None` means all.
6. `keyword_search`: return `[]` before the first add. Score the allowed chunks, keep scores above zero, then take the top k.
7. `vector_search`: cosine scores for the allowed chunks, then the top k.
8. `domains()`: the sorted set of domain names.

**Learner writes:**
1. `tokenize(text) -> list[str]`.
2. `BM25Index(docs, k1=1.5, b=0.75)` with `scores(query_tokens) -> list[float]`.
3. `_cosine(a, b) -> float` (a zero norm returns `0.0`) and `_top_k(hits, k)`.
4. `InMemoryChunkStore` with `add`, `_allowed`, `keyword_search`, `vector_search` and `domains`.
5. `app/retrieval/base.py` with the `ChunkStore` and `Retriever` Protocols, using `...` bodies.

**Review checklist (tutor):**
- `add` rejects a duplicate id inside the batch and against the store (`store.py:32-33`).
- Mixed vector dimensions are rejected (`:34-36`).
- The BM25 text is `title + text` (`:39`).
- An empty domain set raises `empty domain filter` (`:43`). `None` means all domains.
- The filter runs before ranking (`_allowed` at `:44` feeds the ranking). It does not run after top-k.
- `keyword_search` returns `[]` before the first add (`:49-50`) and drops zero scores (`:52`).
- `scores` skips zero term frequencies (`bm25.py:39-40`).

**Common mistakes:**
- Filtering after top-k. A domain then returns fewer than k, or none, even when matching chunks exist.
- A KeyError on `self._df[term]` for a query term absent from the corpus. The `tf == 0` skip prevents it.
- No title in the BM25 text. The keyword side then misses title-only terms.
- Ties not broken by `chunk_id`. The order changes between runs.

**Verify:** `python -m pytest tests/test_ingest.py -q` still prints `7 passed`. Manual check, from the learner folder: `python -c "from pathlib import Path; from app.ingest.loader import load_policies; from app.ingest.chunking import chunk_corpus; from app.retrieval.store import InMemoryChunkStore; cs=chunk_corpus(load_policies(Path('tests/fixtures/policies'))); s=InMemoryChunkStore(); s.add(cs,[[1.0,0.0]]*len(cs)); print(s.keyword_search('wash trade',1)[0][0].doc_id)"` prints `trade-surveillance-policy`.

**Known reference issues:**
- `code/app/retrieval/store.py:39` indexes `title + text` for BM25, but `code/app/retrieval/build.py:18` embeds only `chunk.text`. The asymmetry is not in DESIGN. Ask the learner why it is there and whether to keep it.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Why raise on an empty domain set instead of returning nothing? Points: an empty set would silently search nothing; `None` is the explicit "all domains".
2. Which two BM25 parameters limit a repeated word, and how? Points: `k1` saturates term frequency; `b` normalises by document length.
3. Why check duplicate ids in the store and not in the caller? Points: the store is the one place every write passes through.

</details>

**Done when:** the manual check prints `trade-surveillance-policy`, and `test_ingest.py` still shows `7 passed`.

### Stage 1.3: RRF fusion, hybrid retriever, decimal tokens and the site corpus

**Goal:** `build_retriever` chunks, embeds and stores the corpus. `HybridRetriever.retrieve` fuses the BM25 and cosine ranks with RRF (rank starts at 0, so the first place adds 1/60) and returns `RetrievedChunk`s. BM25 keeps "1.18" as one token, and the site's Acme corpus loads with its three domains. `tests/test_retrieval.py` passes.

**Files the learner creates or edits:** `app/retrieval/hybrid.py` (`rrf_fuse` and `HybridRetriever`, including the `enumerate` call in `rrf_fuse`), `app/retrieval/build.py`, `app/retrieval/bm25.py` (the `_TOKEN` regex), `tests/fakes.py` (add `HashingEmbeddings`), `tests/conftest.py` (add the `retriever` fixture), `tests/test_retrieval.py` (copy the reference as the acceptance spec, or write equivalents first and compare; add the last two tests), `tests/fixtures/acme/` (the three Markdown files with their front matter, and `question.json`, copied from the reference), `tests/test_site_corpus.py` (the first three tests only; the routing test needs Phase 3).

**Reference:** `code/app/retrieval/hybrid.py:10-16` (`rrf_fuse`, with `enumerate(ranking)` at `:14`), `:19-26` (class init and `domains`), `:28-44` (`retrieve`). `code/app/retrieval/build.py:12-21` (`build_retriever`). `code/app/retrieval/bm25.py:7` (`_TOKEN`), `:10-11` (`tokenize`). `code/tests/fakes.py:54-70` (`HashingEmbeddings`). `code/tests/conftest.py:25-28` (`retriever` fixture). `code/tests/test_retrieval.py:1-75` (the two new tests are the last two; the others are at `:20-24`, `:27-30`, `:33-34`, `:37-41`, `:44-47`, `:50-55`, `:58-61`). `code/tests/test_site_corpus.py:1-46`. `code/tests/fixtures/acme/` (all four files).

**Concepts to look up:** `langchain_core.embeddings.Embeddings`, `embed_documents`, `embed_query`, `langchain_core.embeddings.DeterministicFakeEmbedding(size=...)`, the RRF term `1 / (k + rank)`, `dict.get`, `sorted` with a negated key, a regex with an optional decimal group `(?:\.[0-9]+)?`, `re.findall`, `enumerate` and its default start, `pytest.approx`, YAML-style front matter read by `_split_front_matter`.

**Concept questions before coding:**
1. Why does RRF use ranks, not scores?
2. With k = 60, how much does rank 1 beat rank 2 by?
3. Why take a pool of 10 candidates from each signal before fusing?
4. Why keep "1.18" whole for keyword search?
5. Why does RRF rank start at 0 here?
6. Why is the domain in each Acme file's front matter?

<details><summary>Answer key (tutor only)</summary>

1. BM25 and cosine are on different scales, and the BM25 scale changes with each query (ADR-001).
2. 1/61 minus 1/62, about 0.00026. The top rank is damped, so the gap is small.
3. A chunk ranked lower by one signal can still reach the top if the other signal ranks it high. The pool is `max(pool, k)`.
4. Split numbers match unrelated text, and a figure is one word to a reader.
5. The site uses 0 for the first rank, so the first place adds 1/60, as the page shows. The order of results is the same either way.
6. The loader requires a `domain` line and raises when it is missing. The domain names are used by routing and by the agent's search action.

</details>

**Pseudocode:**
1. `rrf_fuse`: for each ranking, enumerate from rank 0 (`enumerate(ranking)`, with no start value). Add `1 / (k + rank)` to each item's score.
2. `HybridRetriever.__init__`: keep the store, the embeddings and the pool size.
3. `retrieve`: reject `k < 1`. Set `pool = max(self._pool, k)`. Get keyword hits from the store. Embed the query once. Get vector hits from the store. Build a `by_id` map from both lists. Fuse the two id rankings. Sort by `(-score, chunk_id)`, cut to k, and wrap each as `RetrievedChunk`.
4. `build_retriever`: chunk the documents. Raise if there are no chunks. Embed all chunk texts in one call. Create a store, add the chunks and vectors, and return a `HybridRetriever`.
5. Change the token regex to letters or digits, followed by an optional group of a dot and digits.
6. In `rrf_fuse`, keep the `enumerate(ranking)` call with no start value, so the first item has rank 0.
7. Copy the three Acme files and `question.json`. Check that each Markdown file starts with a `---` block that has a `domain:` line.
8. Add the two retrieval tests: the rank-zero sum (1/60, and 1/61 + 1/62), and the decimal token.
9. Copy the first three tests from `test_site_corpus.py`. Leave out the routing test until Phase 3.

**Learner writes:**
1. `rrf_fuse(rankings: list[list[str]], k: int = RRF_K) -> dict[str, float]`, using `enumerate(ranking)` with no start value.
2. `class HybridRetriever` with `domains()` and `retrieve(query, k, domains)`.
3. `build_retriever(docs, embeddings, max_chars) -> HybridRetriever`.
4. `HashingEmbeddings` in `tests/fakes.py`, and the `retriever` fixture in `tests/conftest.py`.
5. The new `_TOKEN` pattern in `app/retrieval/bm25.py`.
6. The Acme fixture files with their front matter.
7. `test_rank_starts_at_zero_so_the_first_place_adds_one_over_k` and `test_decimal_numbers_stay_one_token`.
8. The site-corpus tests that need no routing.

**Review checklist (tutor):**
- Rank starts at 0 (`enumerate(ranking)`, `hybrid.py:14`). The top item adds `1/60`, as the site's numbers say. The `rrf_fuse` ordering tests still pass after the change. (An earlier draft started at 1; the fix pass changed it.)
- `pool = max(self._pool, k)` (`:33`).
- The query is embedded once (`:35`).
- The sort key is `(-score, chunk_id)` (`:43`).
- `build_retriever` raises `no chunks to index` (`build.py:16-17`), and embeddings get the chunk text, not the title (`build.py:18`).
- The regex keeps "2.1" and "1.18" whole, and still splits words and punctuation.
- Each Acme Markdown file has a `domain:` line, or `load_policies` raises. `expected_doc_ids` in `question.json` uses file stems, not domain names.
- The keyword test uses `keyword_search`, not the hybrid retriever, so its result does not depend on the fake embeddings.

**Common mistakes:**
- Starting the rank at 1 instead of 0. Spot it by `enumerate(ranking, start=1)`. The top item then adds 1/61, not the site's 1/60, and `test_rank_starts_at_zero_so_the_first_place_adds_one_over_k` fails.
- The domain filter passed to one signal only. Spot it by a vector search call with no `domains` argument.
- Returning plain `Chunk`s and dropping the scores.
- Embedding the query once per signal. That doubles the embedding calls.
- Dropping the optional decimal group, so "1.18" splits again. Spot it by the token test failing on `"1.18"`.
- Putting `start=1` back into `enumerate`. Spot it by the 1/61 value in the rank test.
- Putting `question.json` in a folder the loader reads as Markdown. The loader reads only `*.md`, so this is safe, but keep the question with the fixtures.

**Verify:** from the learner folder, `python -m pytest tests/test_ingest.py tests/test_retrieval.py tests/test_site_corpus.py -q -k "not routing"` prints `19 passed` (7 in `test_ingest.py`, 9 in `test_retrieval.py`, 3 in `test_site_corpus.py`). The manual BM25 check from Stage 1.2 still prints `trade-surveillance-policy`.

**Known reference issues:**
- `code/tests/test_retrieval.py:27-30`: the first assertion compares two items that tie by construction, so it does not show that agreement wins. The second assertion does the real check. The test name claims more than the test does.
- `code/tests/fakes.py:54-70` (`HashingEmbeddings`) is test plumbing. Its word-count vectors are why the hybrid top-hit test passes, and the live embedding model shares none of that.
- `DeterministicFakeEmbedding` in `langchain_core.embeddings` (`conftest.py:6`, `test_retrieval.py:4`) is on the "Verify on first install" list. Check it on the installed version.
- The keyword test assumes that clause 2.1 is in one chunk. Paragraphs are kept whole when they fit in 500 characters, so it is. If you change `CHUNK_MAX_CHARS`, rerun it.
- The routing test in `test_site_corpus.py` runs in Phase 3, when the routing pattern exists.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does RRF give up compared with a weighted sum? Points: score magnitude; the ADR-001 consequence.
2. Why does one query embedding per search matter? Points: one embedding call per search; latency is roughly 1.5 s per model call (DESIGN section 11).
3. Why must the domain filter reach both signals? Points: otherwise one signal brings out-of-scope chunks into the fusion.
4. What does the decimal group change in the token list for "Q3 quick ratio was 1.18"? Points: `1.18` is one token, and `Q3` is one token (letters and digits together).
5. What is the rank-zero score of the first place in one list? Points: 1/60, about 0.0167.
6. Which file does the loader read, and what must it contain? Points: only `*.md` files. Each must start with a `---` block with a `domain:` line, or `load_policies` raises.

</details>

**Done when:** `test_ingest.py`, `test_retrieval.py` and the three non-routing site-corpus tests pass (19 tests in all), and the learner can state why the rank starts at 0.

### Phase 1 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (16 tests in `test_ingest.py` and `test_retrieval.py`, plus the three Acme keyword and figure tests from Stage 1.3), *Read statically* (the RRF and hybrid code), and *Untested* (live embeddings, `DeterministicFakeEmbedding` on the installed version, and pgvector, which is out of scope).

<details><summary>Senior interview questions (answer hints)</summary>

1. Why RRF instead of a weighted sum? Hint: DESIGN section 13.1. Ranks only, so no per-corpus tuning; you give up score magnitude.
2. How would you swap the in-memory store for pgvector without touching the patterns? Hint: the `ChunkStore` Protocol keeps the same methods; the domain filter becomes a SQL `WHERE`.
3. Why does the domain filter run before ranking? Hint: a post-filter returns fewer than k and can drop the correct policy.
4. What would you measure to choose between BM25, vectors and hybrid? Hint: Recall@k per signal on a labelled set (Phase 10). Trip Buddy's `eval_rag.py` ran the same idea.

</details>

## Phase 2: Naive baseline (extra)

Delivers: pattern 1 and the `Run` bookkeeping, citations and abstention detection.
Done when (PHASES.md): `test_patterns.py::test_pattern_returns_a_result_on_the_fixture[1-naive]` passes, and `test_json_and_citations.py` passes.

### Stage 2.1: Prompts, JSON parsing and output schemas

**Goal:** prompts open with a tag and cite chunk ids. Model JSON parses into a Pydantic model, or returns `None` so the caller fails closed.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `format_context` and `answer_prompt` now; the other builders come in their phases), `app/llm/json_io.py`, `app/llm/outputs.py`.

**Reference:** `code/app/llm/prompts.py:16-23` (`format_context`), `:26-35` (`answer_prompt`). `code/app/llm/json_io.py:11` (`_FENCE`), `:14-15` (`call_text`), `:18-24` (`parse_json_output`). `code/app/llm/outputs.py:6-31` (six models). Acceptance tests: `code/tests/test_json_and_citations.py:8-15`.

**Concepts to look up:** `re.compile(..., re.MULTILINE)`, `re.sub`, `json.loads`, `json.JSONDecodeError`, `pydantic.ValidationError`, `TypeVar(bound=BaseModel)`, `Field(ge=..., le=...)`, `BaseChatModel.invoke`.

**Concept questions before coding:**
1. Why does `parse_json_output` return `None` instead of raising?
2. Why catch `ValidationError` as well as `JSONDecodeError`?
3. Why does the answer prompt carry the abstain token?

<details><summary>Answer key (tutor only)</summary>

1. The caller fails closed, and no pattern raises on bad JSON (ADR-002).
2. JSON can parse and still fail the schema. A score of 1.5 is valid JSON but not a valid `JudgeVerdict`.
3. It gives the model one exact way to refuse. The pattern detects it by prefix.

</details>

**Pseudocode:**
1. `format_context`: if there are no chunks, say so. For each chunk, label web chunks `EXTERNAL, UNVERIFIED WEB` and other chunks by title. One line each: `[chunk_id] (label) text`.
2. `answer_prompt`: write the instructions (cite in brackets, mark web claims, reply with the abstain token). Add the notes list or `(none)`, the question and the context. Wrap the body with `tagged("answer", ...)`.
3. `parse_json_output`: strip an optional fence, run `json.loads`, run `model_validate`, and return `None` on either error.
4. `call_text`: invoke the model and return the stripped text.
5. `outputs.py`: define the six models with the reference fields. `JudgeVerdict` bounds `score` between 0 and 1.

**Learner writes:**
1. `format_context(chunks) -> str` and `answer_prompt(question, chunks, notes=None) -> str`.
2. `call_text(model, prompt) -> str` and `parse_json_output(raw, schema) -> T | None`.
3. Six models: `RouteDecision`, `QueryList`, `ChunkGrade`, `EvidenceGrade`, `Check`, `JudgeVerdict`.

**Review checklist (tutor):**
- `parse_json_output` catches both errors (`json_io.py:22-23`).
- The fence regex strips both the opening and the closing fence (`json_io.py:11`).
- `answer_prompt` includes `ABSTAIN_TOKEN` (`prompts.py:31`).
- The web label applies only when `domain == "web"` (`prompts.py:21`).
- `JudgeVerdict` has `ge=0.0, le=1.0` (`outputs.py:30`).
- `call_text` strips the reply.

**Common mistakes:**
- Catching only `JSONDecodeError`. A score of 1.5 then crashes the caller.
- A regex without `re.MULTILINE`. A closing fence on its own line is missed.
- An answer prompt without the tag. The scripted model then raises. Spot it on the first line of the prompt.
- Annotating `T | None` but returning the raw dict.

**Verify:** `python -c "from app.llm.json_io import parse_json_output; from app.llm.outputs import ChunkGrade; print(parse_json_output('sure', ChunkGrade))"` prints `None`. `tests/test_json_and_citations.py` needs `app/patterns/common.py` (imported at line 5), so it runs in Stage 2.2.

**Known reference issues:** none in `code/README.md` for prompts and parsing. `code/tests/test_json_and_citations.py:4-5` imports `app.patterns.common`, so see the registry trap in Stage 2.2.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What happens when the grader returns prose? Points: the grade is `None`, the grade counts as insufficient, and the note says the output was not valid JSON.
2. Why does an out-of-range judge score fail? Points: `JudgeVerdict` bounds it; the parse returns `None`; the triad scores 0.0.
3. Why is the tag the first line of every prompt? Points: the scripted tests key on it, and the trace shows it.

</details>

**Done when:** the `sure` check prints `None`, and the learner names the field that drives each output model's decision.

### Stage 2.2: Run bookkeeping, citations and pattern 1

**Goal:** `Run` counts model and search calls and builds the `Result`. Citations are extracted and checked against the context. Pattern 1 returns a `Result`.

**Files the learner creates or edits:** `app/patterns/__init__.py` (one-line docstring for now, then a registry with only `1-naive`; see Known issues), `app/patterns/common.py`, `app/patterns/naive.py`.

**Reference:** `code/app/patterns/common.py:17` (`_CITATION`, with `calc:` added in Phase 7), `:20-21` (`is_abstention`), `:24-30` (`extract_citations`), `:32-35` (`find_unknown_citations`), `:38-45` (`dedupe`), `:48-50` (`usable_queries`), `:53-55` (`estimate_tokens`, Phase 9), `:58-116` (`Run`: `:59-69` init, `:71-72` note, `:74-79` ask, `:81-85` ask_json, `:87-94` search, `:96-116` finish). Line numbers are for the final file. `code/app/patterns/naive.py:13-17`.

**Concepts to look up:** `re.compile`, `re.findall`, `str.upper`, `str.startswith`, instance counters, `list(self.steps)` as a copy, the `Result(...)` constructor.

**Concept questions before coding:**
1. Why count calls inside `Run.ask` and not in each pattern?
2. Why compare `unknown_citations` against the chunks passed to `finish`?
3. Why does the citation regex accept any id shape?

<details><summary>Answer key (tutor only)</summary>

1. One place counts every call, and `ask_json` inherits the count through `ask`.
2. The answer was written only from those chunks. Anything else is not in its evidence (DESIGN section 8).
3. A misspelt id must reach the gate and fail it. If the regex ignored it, the gate would never see it (`test_citation_gate.py:55-58`).

</details>

**Pseudocode:**
1. `is_abstention`: strip, uppercase, check `startswith(ABSTAIN_TOKEN)`.
2. `extract_citations`: `findall` with `_CITATION`. Keep the first-seen order and drop duplicates.
3. `find_unknown_citations`: build the set of chunk ids in the context. Return the cited ids that are not in it.
4. `dedupe`: keep the first chunk for each `chunk_id`.
5. `usable_queries`: strip each item, drop blanks, cap at the limit.
6. `Run.__init__`: store the pattern, question, retriever and model. Zero the three counters. Start an empty `steps` list.
7. `ask`: add one to `llm_calls`, then return `call_text`.
8. `ask_json`: call `ask`. If the parse returns `None`, add a note `model output was not valid <Schema> JSON`.
9. `search`: add one to `retrieval_calls`. Call the retriever. Add a note with the scope and the chunk ids. Return the chunks.
10. `finish`: build the `Result` with citations, unknown citations, contexts, a copy of the steps, the counters and `abstained`.
11. `naive.answer`: create a `Run`, search the raw question, ask with the answer prompt, then finish.

**Learner writes:**
1. `is_abstention`, `extract_citations`, `find_unknown_citations`, `dedupe`, `usable_queries`.
2. `class Run` with `note`, `ask`, `ask_json`, `search` and `finish`.
3. `naive.answer(question, retriever, model) -> Result` with `PATTERN = "1-naive"`.
4. `app/patterns/__init__.py`: a registry `PATTERNS` holding only `"1-naive": "app.patterns.naive"` (a module path, loaded by `importlib` inside `run_pattern`), and a `run_pattern` that calls it. Each later phase adds one string. No import is needed.

**Review checklist (tutor):**
- `ask` increments `llm_calls` before the call (`common.py:75`).
- `search` adds the note `search[<scope>] <query> -> [ids]` in `Run.search`. The Phase 3 test looks for `search[all]`.
- `finish` checks unknown citations against the `chunks` it was given (`common.py:106`).
- `abstained` comes from `is_abstention` (`common.py:115`).
- `naive.py` has no loop.
- `_CITATION` matches `doc#n`, `web:\d+` and, from Phase 7, `calc:\d+` (`common.py:17`).

**Common mistakes:**
- Checking unknown citations against every retrieved chunk, not the context. Spot it by the list `finish` receives.
- `is_abstention` using `in` instead of `startswith`. An answer that merely mentions the token counts as an abstention.
- `extract_citations` keeping duplicates. The test expects first-seen order with no repeats.
- Counting search calls inside `ask`. Counts then mix model calls with retrieval calls.

**Verify:** `python -m pytest tests/test_json_and_citations.py "tests/test_patterns.py::test_pattern_returns_a_result_on_the_fixture[1-naive]" -q` prints `5 passed` (4 JSON and citation tests, plus the naive case).

**Known reference issues:**
- The fix pass made the registry lazy. `code/app/patterns/__init__.py:17` holds module paths, and `run_pattern` loads a module with `importlib` only when it is asked for. So `from app.patterns.common import ...` loads no other pattern, and a phase can run with only its own modules present. Add one string to `PATTERNS` per pattern as each phase lands. The shipped `test_patterns.py` lists all ten names, so before Stage 8.3 it fails on the two names not built yet. Until then, cut its list to the patterns built so far.
- Citations are presence-checked only (DESIGN section 8; `code/README.md` Open issues).

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does `Result.steps` give the analyst? Points: a readable trail of what ran, for review.
2. Why is abstention read from the answer text? Points: every pattern uses the same token; one rule covers all of them.
3. Why does `finish` copy `steps`? Points: later notes do not change a Result already returned.

</details>

**Done when:** the four JSON tests and the `[1-naive]` case pass.

### Phase 2 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the five tests named in Stage 2.2), *Read statically* (patterns 2 to 8), and *Untested* (a live naive answer).

<details><summary>Senior interview questions (answer hints)</summary>

1. Why keep a naive baseline? Hint: every other pattern must beat it on Recall, calls and latency (PHASES P10).
2. How does the code know a citation is real? Hint: it proves presence in the retrieved context only. Support is judged elsewhere (DESIGN section 8).
3. Where do you count cost, and why there? Hint: calls per `Run`, times the current price. Never hard-code prices (DESIGN section 11).
4. What happens when the model returns prose instead of JSON? Hint: `parse` returns `None`, and the caller fails closed.

</details>

## Phase 3: Routing and rewriting (extra)

Delivers: pattern 2 (domain routing with validated names) and pattern 3 (up to three rewritten queries, merged).
Done when (PHASES.md): `test_routing_searches_only_the_chosen_domains` and `test_bad_router_output_falls_back_to_every_domain` pass.

### Stage 3.1: Pattern 2, routing

**Goal:** the model proposes domains. Code keeps only names that exist in the corpus. Search runs inside that scope, or across all domains when the choice is empty.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `route_prompt`), `app/patterns/routing.py`, `app/patterns/__init__.py` (add `2-routing`, and its import).

**Reference:** `code/app/patterns/routing.py:14-26`. `code/app/llm/prompts.py:38-45` (`route_prompt`). `code/app/llm/outputs.py:6-8` (`RouteDecision`). Acceptance tests: `code/tests/test_patterns.py:38-46`.

**Concepts to look up:** set comprehension, set membership, `retriever.domains()`, `or None`, `Run.ask_json`.

**Concept questions before coding:**
1. Why intersect the model's domains with the corpus list?
2. Why pass `None` and not `set()` when no domain is valid?
3. Why does a bad route search everything instead of nothing?

<details><summary>Answer key (tutor only)</summary>

1. Nothing the model invents reaches the store filter (DESIGN D4).
2. `set()` raises `ValueError` (`store.py:43`). `None` means all domains.
3. Searching everything can only add candidates. An empty search returns no evidence, and the answer then abstains.

</details>

**Pseudocode:**
1. `known = retriever.domains()`.
2. `decision = run.ask_json(route_prompt(question, known), RouteDecision)`.
3. `chosen` is the set of names in `decision.domains` that are also in `known`. It is empty if the decision is `None`.
4. Add a note for the route, or a note that no valid domain was found.
5. `chunks = run.search(question, domains=chosen or None)`.
6. `text = run.ask(answer_prompt(...))`, then `run.finish`.

**Learner writes:**
1. `route_prompt(question, domains)`, tagged `route`, asking for JSON only.
2. `routing.answer(question, retriever, model) -> Result` with `PATTERN = "2-routing"`.
3. The registry entry `"2-routing": routing.answer` and its import.

**Review checklist (tutor):**
- `chosen` is filtered against `known` (`routing.py:19`).
- `domains=chosen or None` (`routing.py:24`).
- Both notes exist (`routing.py:21` and `:23`).
- `ask_json` is used, so bad JSON notes and falls back.
- The route prompt lists the allowed names (`prompts.py:40`).

**Common mistakes:**
- Passing an empty set or list as the domain filter. The store raises.
- Skipping the intersection. A made-up domain name then empties the scope silently.
- A note format that does not match the test. The test looks for `search[all]`, which `Run.search` produces (`common.py:80`).

**Verify:** `python -m pytest "tests/test_patterns.py::test_routing_searches_only_the_chosen_domains" "tests/test_patterns.py::test_bad_router_output_falls_back_to_every_domain" -q` prints `2 passed`.

**Known reference issues:** none specific. The scripted route reply names `surveillance`, `escalation` and `records`, and all three exist in the fixture front matter.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. How many model calls does routing make? Points: two (route and answer), DESIGN section 11.
2. What does the scope note show the analyst? Points: which domains were searched, in the trace.
3. Why is a validated list better than free-text domains? Points: schema plus intersection, so the model cannot widen the filter with an invented name.

</details>

**Done when:** both routing tests pass.

### Stage 3.2: Pattern 3, query rewriting

**Goal:** up to `MAX_QUERIES` rewritten queries. Each is searched once, the hits are merged, and the merged context is capped.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `rewrite_prompt`), `app/patterns/rewrite.py`, `app/patterns/__init__.py` (add `3-rewrite` and its import).

**Reference:** `code/app/patterns/rewrite.py:15-27`. `code/app/llm/prompts.py:48-55` (`rewrite_prompt`). `code/app/patterns/common.py:36-48` (`dedupe`, `usable_queries`). Acceptance test: `code/tests/test_patterns.py:56-61`.

**Concepts to look up:** list slicing `[:n]`, `dedupe`, `usable_queries`, `2 * RETRIEVAL_K`.

**Concept questions before coding:**
1. Why cap the queries before searching, not after?
2. Why does `dedupe` keep the first occurrence?
3. Why cap the merged context at `2 * RETRIEVAL_K`?

<details><summary>Answer key (tutor only)</summary>

1. The cap bounds the search count, which is the cost and the loop limit.
2. It keeps the order the searches returned the chunks in.
3. It bounds the prompt size. Eight chunks of at most 500 characters is the context budget.

</details>

**Pseudocode:**
1. `plan = run.ask_json(rewrite_prompt(question, MAX_QUERIES), QueryList)`.
2. `queries = usable_queries(plan.queries or [], MAX_QUERIES)`.
3. If the list is empty, add a note and use `[question]`.
4. For each query, `pooled.extend(run.search(query))`.
5. `chunks = dedupe(pooled)`, cut to `2 * RETRIEVAL_K`.
6. Answer and finish.

**Learner writes:**
1. `rewrite_prompt(question, max_queries)`, tagged `rewrite`.
2. `rewrite.answer(question, retriever, model) -> Result` with `PATTERN = "3-rewrite"`.
3. The registry entry `"3-rewrite": rewrite.answer` and its import.

**Review checklist (tutor):**
- `usable_queries` is called with `MAX_QUERIES` (`rewrite.py:18`).
- The fallback note and `[question]` are present (`:19-21`).
- One search per query (`:23-24`).
- Dedupe runs before the cap (`:25`).
- The task tag is `rewrite` (`prompts.py:55`).

**Common mistakes:**
- Looping over `plan.queries` without the cap. The six-query test then fails on `retrieval_calls`.
- Deduping by text instead of `chunk_id`.
- No fallback. An empty plan gives zero searches and an empty context.

**Verify:** `python -m pytest tests/test_patterns.py -q -k query_lists` shows the `3-rewrite` case passing. The `8-planner-checker` case fails with a `KeyError` until Phase 6. That is expected.

**Known reference issues:** `code/app/patterns/rewrite.py:25` uses a literal `2 * RETRIEVAL_K` cap that is not in `config.py`. It is acceptable, but it is not in the ADR-004 cap list. Ask the learner whether it belongs there.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. How many searches can this pattern run at most? Points: `MAX_QUERIES`, which is 3.
2. Why merge the hits and answer once? Points: one answer over the pooled context, so the gate sees every chunk the answer used.
3. What breaks without the cap? Points: more searches than the design allows, and the cap test fails.

</details>

**Done when:** the `query_lists` case for `3-rewrite` passes.

### Phase 3 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the routing tests and the `3-rewrite` cap case), *Read statically* (the rest of patterns 2 and 3), and *Untested* (live routing accuracy).

<details><summary>Senior interview questions (answer hints)</summary>

1. Where can a metadata filter go wrong? Hint: an invented name widens or empties the scope. Intersect with the corpus (DESIGN D4).
2. Why validate model output against a schema? Hint: fail closed, with a visible note in the trace.
3. What does rewriting cost in calls and searches? Hint: two calls, and up to three searches (DESIGN section 11).
4. Dedupe or RRF when merging several queries? Hint: dedupe is simple; RRF rewards chunks that several queries found. Try the second in a later pass and compare.

</details>

## Phase 4: Multi-hop and HyDE (extra)

Delivers: pattern 4 (decompose, one search per hop, synthesise, hop cap) and pattern 7 (a hypothetical passage as the query).
Done when (PHASES.md): `test_multihop_stops_at_the_hop_limit` passes, and both patterns pass the fixture test.

### Stage 4.1: Pattern 4, multi-hop decomposition

**Goal:** decompose into at most `MAX_HOPS` sub-questions. Search each with `HOP_K` chunks, answer each hop, then answer the whole question with the hop notes.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `decompose_prompt`), `app/patterns/multihop.py`, `app/patterns/__init__.py` (add `4-multihop` and its import).

**Reference:** `code/app/patterns/multihop.py:5` (`HOP_K` imported from `config.py`), `:12` (`PATTERN`), `:15-30` (`answer`). `code/app/llm/prompts.py:58-64` (`decompose_prompt`). Acceptance test: `code/tests/test_patterns.py:49-53`.

**Concepts to look up:** `answer_prompt(question, chunks, notes)`, `dedupe`, `usable_queries`, a bounded `for` loop.

**Concept questions before coding:**
1. Why enforce the hop count in code and not only in the prompt?
2. Why `HOP_K = 2` per hop?
3. Why does the final answer see both the hop notes and the chunks?

<details><summary>Answer key (tutor only)</summary>

1. Models ignore instructions. The slice is the guarantee, and the test sends five hops to check it.
2. Each hop stays small, and the union of the hops feeds the final answer.
3. The notes say what each sub-question found. The chunks are what the answer can cite.

</details>

**Pseudocode:**
1. `plan = ask_json(decompose_prompt(question, MAX_HOPS), QueryList)`.
2. `hops = usable_queries(plan.queries or [], MAX_HOPS)`. If empty, add a note and use `[question]`.
3. For each hop: `chunks = search(hop, k=HOP_K)`, `pooled.extend(chunks)`, and append `hop -> answer to the hop` to `notes`.
4. `chunks = dedupe(pooled)`.
5. `text = ask(answer_prompt(question, chunks, notes))`, then finish.

**Learner writes:**
1. `decompose_prompt(question, max_hops)`, tagged `decompose`.
2. `multihop.answer(question, retriever, model) -> Result` with `PATTERN = "4-multihop"`, importing `HOP_K` (2) from `config.py`.
3. The registry entry `"4-multihop"` and its import.

**Review checklist (tutor):**
- Hops are capped (`multihop.py:19`).
- `search` gets `k=HOP_K` (`:26`).
- Each hop answer counts as a model call (`:28`).
- The final answer gets the notes (`:30`).
- The fallback note and `[question]` are present (`:20-22`).

**Common mistakes:**
- Calling `search` without `k=HOP_K`, so each hop returns `RETRIEVAL_K` chunks.
- Passing the notes but not the chunks to the final answer, or the reverse.
- Looping over `plan.queries` before the cap.

**Verify:** `python -m pytest "tests/test_patterns.py::test_multihop_stops_at_the_hop_limit" -q` prints `1 passed`, with `retrieval_calls == 3`.

**Known reference issues:** resolved in the fix pass. `HOP_K` moved to `config.py` and `multihop.py` imports it, so the caps live in one place as ADR-004 says. Check the learner's version does the same.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Five sub-questions come back. How many searches run? Points: 3.
2. How many model calls at most? Points: 5 (decompose, three hop answers, final), DESIGN section 11.
3. Why does each hop note name its sub-question? Points: the trace and the final prompt both show what each hop answered.

</details>

**Done when:** the hop-limit test passes.

### Stage 4.2: Pattern 7, HyDE

**Goal:** a hypothetical passage is the search query. The answer is written from real chunks and the question.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `hyde_prompt`), `app/patterns/hyde.py`, `app/patterns/__init__.py` (add `7-hyde` and its import).

**Reference:** `code/app/patterns/hyde.py:14-23`. `code/app/llm/prompts.py:67-73` (`hyde_prompt`). Fixture test: `code/tests/test_patterns.py:24-35`.

**Concepts to look up:** `str.strip`, the fallback to the question, `passage[:120]` for the trace, `!r` formatting.

**Concept questions before coding:**
1. Why must the answer never be written from the passage?
2. What happens when the passage is wrong?
3. Why does `hyde_prompt` forbid citations?

<details><summary>Answer key (tutor only)</summary>

1. The passage is invented. Only real chunks can be cited (DESIGN D9).
2. The wrong chunks come back. The answer then abstains or cites weak evidence, and the groundedness judge may fail it.
3. A passage has no real chunk ids. A citation there would be unknown to the gate.

</details>

**Pseudocode:**
1. `passage = run.ask(hyde_prompt(question)).strip()`.
2. If the passage is empty, add a note and use the question.
3. Add a note with the first 120 characters of the passage.
4. `chunks = run.search(passage)`.
5. `text = run.ask(answer_prompt(question, chunks))`, then finish.

**Learner writes:**
1. `hyde_prompt(question)`, tagged `hyde`.
2. `hyde.answer(question, retriever, model) -> Result` with `PATTERN = "7-hyde"`.
3. The registry entry `"7-hyde"` and its import.

**Review checklist (tutor):**
- The passage is used only for search (`hyde.py:21`).
- The answer prompt gets the question and the real chunks (`:22`).
- The empty-passage fallback is present (`:17-19`).
- The note is truncated to 120 characters (`:20`).
- There are exactly two model calls (`:16` and `:22`).

**Common mistakes:**
- Passing the passage to `answer_prompt` as the question.
- No `strip()`, so a whitespace-only passage counts as non-empty.
- An extra search or call added "to be safe". The count is two.

**Verify:** `python -m pytest "tests/test_patterns.py::test_pattern_returns_a_result_on_the_fixture[7-hyde]" -q` prints `1 passed`.

**Known reference issues:** `code/app/patterns/hyde.py:21` searches the model's passage without a length cap. The passage is model output, so ask the learner what a long passage costs.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Which text is searched, and which text is answered from? Points: the passage is searched; the question and the real chunks are answered.
2. How many model calls does HyDE make? Points: 2.
3. Why does a wrong passage hurt a compliance answer? Points: wrong evidence leads to a bad answer or an abstention; ADR-004 prefers the abstention.

</details>

**Done when:** both pattern tests for `4-multihop` and `7-hyde` pass.

### Phase 4 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the hop-limit test and the `7-hyde` fixture case), *Read statically* (the rest), and *Untested* (live decomposition quality).

<details><summary>Senior interview questions (answer hints)</summary>

1. Why bound multi-hop in code? Hint: cost and latency are known in advance (DESIGN section 11).
2. What is the trade-off in HyDE? Hint: a recall gain against the risk of a wrong passage (D9).
3. When would you prefer decomposition over rewriting? Hint: multi-part questions where each part lives in a different policy.
4. How do you prove the answer comes from the chunks and not the passage? Hint: check `contexts` for the passage text, and rely on the citation gate.

</details>

## Phase 5: Self-reflective and corrective (extra)

Delivers: pattern 5 (grader, query rewrite, attempt cap, abstain at the cap) and pattern 6 (per-chunk grades, web fallback gate, outage handling).
Done when (PHASES.md): `test_self_reflective.py` and `test_corrective.py` pass, including the loop cap, the web gate and the outage case.

### Stage 5.1: Pattern 5, self-reflective retry

**Goal:** grade the evidence. On a failed grade, rewrite the query and retry, up to `MAX_ATTEMPTS`. Abstain at the cap.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `grade_evidence_prompt` and `retry_query_prompt`), `app/patterns/self_reflective.py`, `app/patterns/__init__.py` (add `5-self-reflective` and its import).

**Reference:** `code/app/patterns/self_reflective.py:15-37` (`answer`), `:18-19` (guard), `:24-32` (loop), `:33-36` (abstain), `:37` (final answer). `code/app/llm/prompts.py:85-101`. `code/app/llm/outputs.py:19-21` (`EvidenceGrade`). Acceptance tests: `code/tests/test_self_reflective.py:10-36`.

**Concepts to look up:** `range(1, n + 1)`, `break`, `ValueError`, `is not None and`, a default parameter `max_attempts = MAX_ATTEMPTS`.

**Concept questions before coding:**
1. Why a bounded `for` loop and not `while True`?
2. At the cap, why abstain instead of answering from the last chunks?
3. What is the call count at the cap, and what is the worst case?

<details><summary>Answer key (tutor only)</summary>

1. The cost is known in advance, and the loop cannot run away (ADR-004).
2. In compliance a confident guess is worse than an abstention (ADR-004).
3. Worst case is 6: three grades, two retry queries and one answer. At the cap with no sufficient grade it is 5, because no answer is written.

</details>

**Pseudocode:**
1. Guard `max_attempts < 1` with a `ValueError` that names `max_attempts`.
2. `query = question`, `sufficient = False`.
3. For each attempt from 1 to `max_attempts`: `chunks = search(query)`. `grade = ask_json(grade_evidence_prompt(...), EvidenceGrade)`. `sufficient = grade is not None and grade.sufficient`. Add a note with the attempt number. Break if sufficient, or on the last attempt. Take the reason from the grade, or a fixed phrase if the grade is `None`. `query = ask(retry_query_prompt(...)).strip()`, or the question if that is empty.
4. If not sufficient: add a note about the cap. Build an abstain text that starts with `ABSTAIN_TOKEN`, then finish.
5. Otherwise, answer from the chunks and finish.

**Learner writes:**
1. `grade_evidence_prompt(question, chunks)` (tag `grade_evidence`) and `retry_query_prompt(question, previous_query, reason)` (tag `retry_query`).
2. `self_reflective.answer(question, retriever, model, max_attempts=MAX_ATTEMPTS) -> Result` with `PATTERN = "5-self-reflective"`.
3. The registry entry and its import.

**Review checklist (tutor):**
- The guard raises `ValueError` (`self_reflective.py:18-19`).
- The loop is bounded by `range` (`:24`).
- The loop breaks on success or on the last attempt (`:29-30`).
- The abstain text starts with `ABSTAIN_TOKEN` (`:35`), so `is_abstention` sees it.
- The retry query falls back to the question (`:32`).
- The abstain path makes no answer call (`:33-36`).

**Common mistakes:**
- Reading `grade.reason` when `grade` is `None`. That raises `AttributeError`. Spot it at line 31 without the `None` check.
- An abstain text that does not start with the token. `is_abstention` then misses it.
- Not updating `query` between attempts. The same search repeats.
- Writing an answer on the abstain path.

**Verify:** `python -m pytest tests/test_self_reflective.py -q` prints `4 passed`.

**Known reference issues:** none specific. `code/tests/test_self_reflective.py:17` checks `result.steps[-1].startswith("stopped after 3 attempts")`, so keep the note wording at `self_reflective.py:34`.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does a failed grade feed? Points: the grader's reason goes into the retry prompt, which makes a new query for another search.
2. Why is `retrieval_calls` the key test number? Points: it proves the cap is exact.
3. What does an early stop save? Points: the remaining grades, the retries and the answer call.

</details>

**Done when:** all four self-reflective tests pass.

### Stage 5.2: Pattern 6, corrective RAG with web fallback

**Goal:** grade each retrieved chunk. Call the web only when fewer than `MIN_RELEVANT` chunks are relevant. Abstain on a web outage or an unreadable reply.

**Files the learner creates or edits:** `app/web/__init__.py` (docstring), `app/web/search.py`, `app/llm/prompts.py` (add `grade_chunk_prompt`), `app/patterns/corrective.py`, `tests/fakes.py` (add `FakeWebSearch`), `tests/conftest.py` (add the `web` fixture), `app/patterns/__init__.py` (add `CORRECTIVE = "6-corrective"`, its `run_pattern` branch and its import).

**Reference:** `code/app/web/search.py:12` (`TAVILY_URL`), `:15-16` (`WebSearch`), `:19-20` (`_text`), `:23-50` (`parse_tavily_results`), `:53-71` (`TavilyWebSearch`: `:54-58` init, `:60-62` `from_env`, `:64-71` `search`). `code/app/patterns/corrective.py:17-33` (`answer`), `:36-47` (`_web_fallback`). `code/app/llm/prompts.py:76-82` (`grade_chunk_prompt`). `code/app/llm/outputs.py:15-16` (`ChunkGrade`). `code/tests/fakes.py:73-93` (`FakeWebSearch`). Tests: `code/tests/test_corrective.py:12-55`, `code/tests/test_web.py:11-73`.

**Concepts to look up:** `typing.Protocol`, a `classmethod` factory, `os.getenv`, `httpx.Client(timeout=...)`, `client.post(url, json=..., headers=...)`, `raise_for_status`, `httpx.HTTPError`, `isinstance`, `httpx.MockTransport`.

**Concept questions before coding:**
1. Why does the web call use httpx while the model calls use LangChain?
2. Why gate on `len(relevant) < MIN_RELEVANT`?
3. Why abstain on a web outage instead of answering from the model's memory?

<details><summary>Answer key (tutor only)</summary>

1. The project rule is LangChain for LLM and embedding calls. A REST search is neither, so httpx is allowed (AGENTS.md; ADR-003).
2. The web runs only when the corpus is weak (ADR-003).
3. Model memory is not evidence. The answer would have no valid citation, so abstaining is the honest result.

</details>

**Pseudocode:**
1. Define the `WebSearch` Protocol with `search(query, k)`.
2. `_text`: return the stripped string, or `""` for any other type.
3. `parse_tavily_results`: require a dict with a `results` list, or raise `ValueError`. For items up to `k`: skip non-dicts and items with empty content. Build a `Chunk` with id `web:n` and domain `web`.
4. `TavilyWebSearch.__init__`: raise `ValueError` that names `TAVILY_API_KEY` if the key is empty. Create the client with a timeout.
5. `from_env`: read `TAVILY_API_KEY` from the environment and strip it.
6. `search`: POST to the Tavily URL with the query, `max_results` and a Bearer header. Call `raise_for_status`. Parse the JSON.
7. `corrective.answer`: search. Grade each chunk with `ask_json(ChunkGrade)`. Collect the relevant ones. If there are fewer than `MIN_RELEVANT`, add the web fallback. If the context is empty, abstain. Otherwise answer from the context.
8. `_web_fallback`: with no web tool, add a note and return `[]`. Otherwise count the web call, then try the search. Catch `httpx.HTTPError` and `ValueError`, add a note, and return `[]`. On success, add a note and return the hits.

**Learner writes:**
1. `WebSearch`, `_text` and `parse_tavily_results`.
2. `TavilyWebSearch` with `__init__`, `from_env` and `search`.
3. `grade_chunk_prompt(question, chunk)`, tagged `grade_chunk`.
4. `corrective.answer` and `_web_fallback`, and the `CORRECTIVE` registry entry.
5. `FakeWebSearch` in `fakes.py` and the `web` fixture in `conftest.py`.

**Review checklist (tutor):**
- `parse_tavily_results` raises `ValueError` for a non-dict or a missing `results` list (`web/search.py:27-31`).
- Null fields become `""` (`_text`). Items with no text are skipped (`:36-40`).
- Parsing stops at `k` (`:34-35`).
- `web_calls` is counted before the `try` (`corrective.py:40`), so failed calls still count.
- Only `httpx.HTTPError` and `ValueError` are caught (`corrective.py:43`).
- The constructor error names `TAVILY_API_KEY` and never its value (`search.py:56`).
- The gate uses `< MIN_RELEVANT` (`corrective.py:29`).

**Common mistakes:**
- Calling the web when relevant is at or above `MIN_RELEVANT`. `test_web_is_not_called_when_the_evidence_is_strong` fails.
- `payload.get("results", [])`, which hides a bad shape instead of raising.
- Catching `Exception` broadly, so a bug looks like an outage.
- Printing the API key in an error or a note.

**Verify:** `python -m pytest tests/test_corrective.py tests/test_web.py -q` prints `15 passed` (5 corrective tests, and 10 web cases counting the four parametrised shapes).

**Known reference issues:**
- The Tavily request and reply shapes were written from memory (`code/README.md` "Verify on first install"; the open-items row "P5, P12, P20, P7" in `excersices/AWS-Capstone-Projects/README.md`). Run one live search and compare the reply with the current Tavily docs. P12 uses no LangGraph, so only the Tavily part of that row applies. ADR-003 lists the same check.
- `code/tests/test_web.py:63` uses `httpx.MockTransport`. Check it exists in the installed httpx.
- Fixed in the 28 Nov build pass: `code/app/web/search.py` now sets `Chunk.doc_id` to a stem-style `web-<n>` and puts the URL in `Chunk.url` (`code/app/schemas.py`). `Document.doc_id` stays the file stem.
- Web text leaves the network for a third party (DESIGN section 8; ADR-003). Keep customer data out of questions.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Which conditions make pattern 6 abstain? Points: no web tool when the gate opens; a web outage or HTTP error; an unreadable web reply; or no evidence at all after grading.
2. Why label web text `EXTERNAL, UNVERIFIED WEB`? Points: injected instructions are a real risk; the label and the groundedness judge reduce it, and nothing removes it (ADR-003).
3. Why does the parser raise instead of returning `[]`? Points: a bad shape should show in the trace as a failure, not as "no web hits".

</details>

**Done when:** `test_corrective.py` and `test_web.py` pass.

### Phase 5 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the self-reflective and corrective tests), *Read statically* (the Tavily request and reply, from memory), and *Untested* (the live Tavily shape and the web fallback in practice).

<details><summary>Senior interview questions (answer hints)</summary>

1. Why abstain at the cap instead of answering? Hint: DESIGN section 13.3. A confident wrong answer is worse than an abstention, and the false-abstention rate must be measured.
2. Why is web fallback a compliance decision? Hint: question text leaves the bank's network (DESIGN section 12.3).
3. Where can prompt injection enter through web text? Hint: DESIGN section 13.4. Label, no tools, the citation gate and the groundedness judge reduce it; none removes it.
4. What does the weak-evidence gate measure, and what does a lenient grader do to it? Hint: it counts relevant chunks, not their quality. A lenient grader suppresses the fallback when it is needed (ADR-003).

</details>

## Phase 6: Planner and checker (extra)

Delivers: pattern 8, with a planner, a researcher, a writer, a checker and one revision, then abstain.
Done when (PHASES.md): `test_checker_sends_the_draft_back_once_then_abstains` passes.

### Stage 6.1: Pattern 8, planner, searches and draft

**Goal:** the planner proposes up to `MAX_QUERIES` steps, each step is searched once, the pooled chunks are deduplicated, and a draft answer is written from them. The checker and the revision loop are in Stage 6.2.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `plan_prompt`), `app/patterns/planner_checker.py` (the start of `answer`, and `PATTERN = "8-planner-checker"`).

**Reference:** `code/app/patterns/planner_checker.py:16-27` (`answer` through the planner `:18-19`, the researcher `:23-25`, and the draft call). `code/app/llm/prompts.py:104-128` (`plan_prompt`, with `check_prompt` and `revise_prompt`, which Stage 6.2 adds).

**Concepts to look up:** `usable_queries`, `dedupe`, `Run.search`, `Run.ask`, `Run.ask_json`, `answer_prompt(question, chunks)`.

**Concept questions before coding:**
1. Why does the planner's list go through `usable_queries` before any search?
2. Why is the planner a plain function and not a class?
3. Why does the draft use the deduplicated chunks?

<details><summary>Answer key (tutor only)</summary>

1. It caps the number of searches at `MAX_QUERIES`, the same cap as Stage 3.2, so a long plan cannot raise the cost or the loop size.
2. Fewer moving parts, one `Run` for the trace, and the calls are easy to count (Phase 6 senior question 1).
3. Each chunk id appears once, so the draft and the citation check see one entry per source. `dedupe` keeps the first chunk for each `chunk_id`.

</details>

**Pseudocode:**
1. `plan = run.ask_json(plan_prompt(question, MAX_QUERIES), QueryList)`. `steps = usable_queries(plan.queries or [], MAX_QUERIES)`. If `steps` is empty, add a note and use `[question]`.
2. For each step: `pooled.extend(run.search(step))`.
3. `chunks = dedupe(pooled)`. `draft = ask(answer_prompt(question, chunks))`.
4. Stop here. The abstain shortcut, the checker and the finish call are in Stage 6.2.

**Learner writes:**
1. `plan_prompt(question, max_steps)`, tagged `plan`.
2. The start of `planner_checker.answer(question, retriever, model)`: the planner, the searches, the dedupe and the draft, with `PATTERN = "8-planner-checker"`.

**Review checklist (tutor):**
- The planner is capped with `usable_queries` (`planner_checker.py:19`).
- An empty plan adds a note and falls back to `[question]`.
- Each step is searched once and the results are pooled (`:23-25`).
- The draft call sees the deduplicated chunks, not the raw pool.
- `plan_prompt` is tagged `plan`, so the scripted model answers it (`prompts.py:104-128`).

**Common mistakes:**
- Looping over the raw plan without `usable_queries`. Spot it by a loop over `plan.queries` with no cap.
- No fallback for an empty plan, so there are zero searches and no note in the trace. Spot it in the trace.
- Deduping by text instead of `chunk_id`.

**Verify:** by hand, from the learner folder, `python -c "import app.patterns.planner_checker as p; print(p.PATTERN)"` prints `8-planner-checker`. The `8-planner-checker` case in `tests/test_patterns.py` cannot pass until Stage 6.2 adds the checker and the registry entry, which is expected.

**Known reference issues:** none specific to the planner and draft steps. The checker and registry issues are in Stage 6.2.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What is the most searches the planner can run? Points: `MAX_QUERIES`, enforced by `usable_queries`.
2. What does a planner give that one search does not? Points: coverage of a multi-part question across several policies.
3. What does the trace show for each planned search? Points: a `search[...]` note with the query and the chunk ids.

</details>

**Done when:** the import check prints `8-planner-checker`, and the learner can name the line that caps the plan.

### Stage 6.2: Checker, revision loop and registry

**Goal:** the checker runs up to `MAX_REVISIONS + 1` times, the reviser runs at most `MAX_REVISIONS` times, and the pattern abstains if the draft is still not approved. The registry lists all eight patterns, and `tests/test_patterns.py` passes.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `check_prompt` and `revise_prompt`), `app/patterns/planner_checker.py` (the abstain shortcut, the checker loop and the final abstain), `app/patterns/__init__.py` (add `8-planner-checker`, its import, and the full eight-entry registry in order).

**Reference:** `code/app/patterns/planner_checker.py:28-40` (abstain shortcut `:28-29`, checker loop `:30-39`, final abstain `:40`). `code/app/llm/prompts.py:104-128` (`check_prompt`, `revise_prompt`). `code/app/llm/outputs.py:24-26` (`Check`). Acceptance tests: `code/tests/test_patterns.py:56-61` (the `8-planner-checker` case) and `:64-70`.

**Concepts to look up:** `range(MAX_REVISIONS + 1)`, early return, role-as-function design, `Check`, `ask_json` with `Check`, `is_abstention` on a draft.

**Concept questions before coding:**
1. Why one revision and not more?
2. Why skip the checker when the draft abstains?
3. What do you lose when the checker and the writer are the same model?

<details><summary>Answer key (tutor only)</summary>

1. The revision count bounds cost and latency (ADR-004). The test asserts the count.
2. There is nothing to check. An abstention is already a refusal.
3. An independent view. The same-family bias in DESIGN section 12.1 applies to a checker too.

</details>

**Pseudocode:**
1. If `is_abstention(draft)`: finish with the draft. The checker is skipped.
2. For `revision` in `range(MAX_REVISIONS + 1)`: `check = ask_json(check_prompt(...), Check)`. `approved = check is not None and check.approved`. Add a note. If approved, finish with the draft. If `revision == MAX_REVISIONS`, break. Take the issues from the check, or a fixed phrase if it is `None`. `draft = ask(revise_prompt(...))`.
3. Finish with the abstain text that starts with `ABSTAIN_TOKEN`.

**Learner writes:**
1. `check_prompt(question, draft, chunks)` (tag `check`) and `revise_prompt(question, draft, issues, chunks)` (tag `revise`).
2. The abstain shortcut, the checker loop and the abstain text in `planner_checker.answer`, finishing through `run.finish`.
3. The registry with all eight entries, in the order the test lists them, and an import for each pattern module.

**Review checklist (tutor):**
- The abstaining draft returns early (`:28-29`).
- The check runs `MAX_REVISIONS + 1` times (`:30`). Revise runs `MAX_REVISIONS` times.
- The loop breaks before the last revision (`:36-37`).
- The abstain text starts with `ABSTAIN_TOKEN` (`:40`).
- The registry key order matches the test. At this stage the learner's registry has eight names, so the shipped ten-name list fails until Stages 8.2 and 8.3 add `10-rerank` and `9-tool-agent`. Cut the test's list to eight here.

**Common mistakes:**
- One check and no revision. The test asserts two checks and one revise.
- A revise after the last check. The revise call is wasted.
- Forgetting `chunks` in `revise_prompt`. The reviser then has no context.

**Verify:** `python -m pytest tests/test_patterns.py -q` passes every case, including the registry order, the checker test and both cap tests. Then `python -m pytest -q` runs the offline suite for Phases 0 to 6.

**Known reference issues:** `code/app/patterns/planner_checker.py:38-39` does not check a revised draft for abstention before the next check. The next check handles it. Ask the learner whether that is enough.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What is the worst-case model call count for pattern 8? Points: plan 1, draft 1, checks 2, revise 1, which is 5 (DESIGN section 11).
2. What does an abstention look like in the trace? Points: the checker's refusal is noted, so the analyst sees "did not approve".
3. What does the loop return when the first check approves? Points: the draft, finished after one check call and with no revise call.

</details>

**Done when:** the whole `tests/test_patterns.py` file passes.

### Phase 6 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (`tests/test_patterns.py`, all cases), *Read statically* (the checker's semantics), and *Untested* (live planner and checker quality).

<details><summary>Senior interview questions (answer hints)</summary>

1. Are plain functions better than an agent framework for these roles? Hint: fewer moving parts, one `Run` for the trace, and the calls are easy to count.
2. What does a checker add over a single draft, and what does it cost? Hint: an independent pass over the claims, at a cost of two extra calls per attempt (DESIGN section 11).
3. How would you tell the checker is too strict? Hint: the abstention rate on answerable questions in Phase 10.
4. What does pattern 8 cost compared with naive? Hint: five calls against one, plus up to three searches (DESIGN section 11).

</details>

## Phase 7: RAG triad and harness (extra)

Delivers: three JSON judges, threshold aggregation in plain Python, the citation gate, a CLI table for all eight patterns, and model helpers that fail fast.
Done when (PHASES.md): `test_triad.py` passes, and `test_citation_gate.py` rejects a cited id that is not in the contexts.

### Stage 7.1: Triad judges and threshold aggregation

**Goal:** three JSON judges score context relevance, groundedness and answer relevance. Plain Python compares each score with its threshold.

**Files the learner creates or edits:** `app/evaluation/__init__.py` (docstring), `app/evaluation/triad.py` (`TriadScores`, `TriadThresholds`, `TriadReport`, `JUDGES`, `_judge`, `evaluate_triad`, `aggregate`), `app/llm/prompts.py` (add `judge_prompt`).

**Reference:** `code/app/evaluation/triad.py:14-18` (`TriadScores`), `:21-25` (`TriadThresholds`), `:28-35` (`TriadReport`), `:39-52` (`JUDGES`), `:55-59` (`_judge`), `:62-67` (`evaluate_triad`), `:70-74` (`aggregate`). `code/app/llm/prompts.py:131-138` (`judge_prompt`). Acceptance tests: `code/tests/test_triad.py:7-44`.

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `getattr`, tuples, dict comprehensions, `<` against `>=`.

**Concept questions before coding:**
1. Why keep the thresholds in Python and not in the judge's answer?
2. Why score an unreadable judge as 0.0 and not skip it?
3. What bias should you expect when the judge and the answerer are the same model?

<details><summary>Answer key (tutor only)</summary>

1. The decision is code, so the model cannot move its own bar.
2. It fails closed, and the failed judge shows in the report.
3. Lenient scores on the answerer's own output (DESIGN section 12.1).

</details>

**Pseudocode:**
1. Three frozen dataclasses: scores (three floats), thresholds (defaults 0.7, 0.8 and 0.7), and a report with `scores` and a `failed` tuple, plus a `passed` property.
2. `JUDGES`: maps each name to its task tag (`judge_context_relevance`, `judge_groundedness`, `judge_answer_relevance`) and its criterion text.
3. `_judge`: call the model with `judge_prompt`, parse a `JudgeVerdict`, and return its score or `0.0`.
4. `evaluate_triad`: run each judge and build a `TriadScores`.
5. `aggregate`: list the names in `JUDGES` order whose score is below the threshold.

**Learner writes:**
1. `TriadScores`, `TriadThresholds` and `TriadReport`.
2. `JUDGES` with the three `judge_*` tags.
3. `_judge`, `evaluate_triad` and `aggregate`.
4. `judge_prompt(tag, criterion, question, contexts, answer)`.

**Review checklist (tutor):**
- Failure is a score below the threshold, so a score equal to the threshold passes (`triad.py:73`).
- An unreadable verdict returns `0.0` (`triad.py:58-59`).
- The tags match the scripted names, all starting with `judge_`.
- Failed names come out in `JUDGES` order. The test compares a tuple in that order.
- Both dataclasses are `frozen=True`.

**Common mistakes:**
- Using `<=`. The equal-to-threshold test then fails.
- Returning `None` for an unreadable verdict instead of `0.0`.
- A tag that does not start with `judge_`. The scripted model then raises.

**Verify:** `python -m pytest tests/test_triad.py -q` prints `6 passed`.

**Known reference issues:** `code/tests/test_triad.py:31-36` checks the judge task names, so the tags are part of the contract. Keep them stable.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does a context-relevance score of exactly 0.7 do? Points: it passes.
2. Why are the three judges separate calls? Points: each criterion is scored on its own; three calls per answer (DESIGN section 11).
3. Why is the threshold a dataclass and not a dict? Points: typed, named, with defaults; the tests pass custom values.

</details>

**Done when:** `test_triad.py` shows `6 passed`.

### Stage 7.2: Figure gate and the verdict

**Goal:** `unsupported_figures` lists every number in a non-abstaining answer that no context text contains. `Run.finish` stores the list, and `verdict` names `figures` when it is not empty.

**Files the learner creates or edits:** `app/evaluation/figures.py` (new), `app/schemas.py` (add `unsupported_figures` to `Result`), `app/patterns/common.py` (the `_CITATION` regex gains `calc:\d+`, and `finish` fills the list), `app/evaluation/triad.py` (`verdict`), `tests/test_figures.py` (new), `tests/test_citation_gate.py` (add the figure test and change the verdict expectation).

**Reference:** `code/app/evaluation/figures.py:10` (`_CITATION`), `:12` (`_NUMBER`), `:26-38` (`_word_value`, `_figures`), `:40-48` (`unsupported_figures`). `code/app/schemas.py:32` (`unsupported_figures` field). `code/app/patterns/common.py:17` (`_CITATION` with `calc:`), `:96-116` (`finish`, which skips the check when abstaining). `code/app/evaluation/triad.py:77-83` (`verdict`). `code/tests/test_figures.py:1-24`. The two gate tests at the end of `code/tests/test_citation_gate.py` (`test_failed_gate_fails_the_verdict_even_when_the_judges_pass` and `test_a_number_in_no_retrieved_context_fails_the_figure_gate`).

**Concepts to look up:** `re.compile` with a negative lookbehind `(?<![A-Za-z0-9.])`, `re.sub`, `decimal.Decimal` (comparison and hashing by value), a list that keeps its first-seen order, `tuple` concatenation, `Field(default_factory=list)`.

**Concept questions before coding:**
1. Why compare the numbers as `Decimal`, not as text?
2. Why is the check skipped when the answer abstains?
3. What does the gate not prove?

<details><summary>Answer key (tutor only)</summary>

1. Decimal compares by value and hashes by value, so `Decimal("1.0") == Decimal("1.00")`. Text does not.
2. Abstention text such as "within 3 attempts" uses the loop cap, not a figure from a source.
3. It proves presence only. Whether the figure answers the question is the judges' job and the labelled set's (DESIGN section 8).

</details>

**Pseudocode:**
1. Remove every bracketed citation from the answer before reading numbers, so `#1` and `web:1` are not read as figures.
2. Read every number in the answer with a regex that refuses letters or digits on either side (so `FY2024` is not read).
3. Read every number in every context text into one set of `Decimal` values.
4. Walk the answer's numbers in order, keep the ones not in the set, and skip repeats.
5. In `Run.finish`, set the list to empty when the answer is an abstention, otherwise call step 1 to 4.
6. In `verdict`, after the citation name, append `"figures"` when the list is not empty.

**Learner writes:**
- A `_numbers(text)` helper and an `unsupported_figures(answer, contexts)` function in `app/evaluation/figures.py`.
- The `unsupported_figures` field on `Result`.
- The `calc:` alternative in `_CITATION` in `common.py`, and the `finish` change.
- The `verdict` change in `triad.py`.
- `tests/test_figures.py` with five tests: citations not read, a missing number reported, decimals equal by value, a year inside a word not read, repeats reported once.

**Review checklist (tutor):**
- Citations are removed before any number is read (`figures.py:16-24`).
- The context set is built from every context text, not only the cited ones.
- The number regex has lookbehind and lookahead guards, so `FY2024` is not matched.
- `Decimal(token)` is used for membership, so `1.0` and `1.00` match.
- `finish` skips the check when `abstained` is true.
- `verdict` returns the judge names first, then `citations`, then `figures`.

**Common mistakes:**
- Comparing strings, so "1.0" fails against "1.00". Fix: convert to `Decimal` first.
- Forgetting to strip citations, so `[trade-surveillance-policy#1]` adds the number 1. Fix: strip before the number regex runs.
- Checking the answer against the question text instead of the contexts.

**Verify:** from the learner folder, `python -m pytest tests/test_figures.py -q` prints `5 passed`. Then `python -m pytest tests/test_citation_gate.py -q` prints `10 passed`.

**Known reference issues:**
- The gate reads digits only. A "two business days" answer fails when the source says "2" (DESIGN open question 7). Retro item.
- The verdict expectation in `test_failed_gate_fails_the_verdict_even_when_the_judges_pass` changed from `("citations",)` to `("citations", "figures")`, because the number 2 has no context. The test comment says so.

**Recall questions after the stage:**
1. Which number formats does the regex read, and which does it skip?
2. Why does `finish` need the contexts and not the question?
3. Why is the figure gate deterministic?

<details><summary>Answer key (tutor only)</summary>

1. Plain integers and decimals are read. Digits glued to a letter (FY2024) or to another digit are not.
2. A figure is only supported by evidence the model was given. The question has no evidence.
3. It is a set lookup in code. There is no model call, so the result is repeatable and names the number that failed.

</details>

**Done when:** `test_figures.py` shows `5 passed`, and the two figure gate tests in `test_citation_gate.py` pass.

### Stage 7.3: Model helpers and the CLI

**Goal:** the model helpers fail fast on missing settings. The CLI runs the patterns and prints the triad and the figure gate. Claim and cost columns come later, in Stage 9.2.

**Files the learner creates or edits:** `app/core/__init__.py` (docstring), `app/core/llminfo.py`, `app/cli.py`, and `app/evaluation/triad.py` (no change here, `verdict` is in Stage 7.2).

**Reference:** `code/app/core/llminfo.py:9` (`load_dotenv`), `:12-13` (`_env`), `:16-28` (`get_llm`), `:31-32` (`enquire_llm`), `:35-47` (`get_embeddings`). `code/app/cli.py:16` (`FIXTURES`), `:19-58` (`main`, including the `--only` option at its argument list).

**Concepts to look up:** `argparse.ArgumentParser`, `nargs="+"` with `choices=`, `Path(__file__).resolve()`, `langchain_anthropic.ChatAnthropic`, `langchain_openai.AzureOpenAIEmbeddings`, `os.getenv`, `str.removesuffix`.

**Concept questions before coding:**
1. Why fail in `get_llm` and not return a fallback reply?
2. Why does the CLI build the web client before the model?
3. Which model should judge the answers?

<details><summary>Answer key (tutor only)</summary>

1. A fallback is indistinguishable from a real answer in the table. The raise makes the missing setting visible.
2. Missing keys stop the run before any model call.
3. A different deployment is better. Until one exists, record the bias in the retro.

</details>

**Pseudocode:**
1. `get_llm(max_tokens)`: read endpoint, model name and key with `_env`; strip the trailing `/v1/messages` from the endpoint; if any value is empty, `raise ValueError` naming the variables; return `ChatAnthropic` with `temperature=0`.
2. `get_embeddings(dim)`: same pattern with the Azure OpenAI endpoint, deployment and key; return `AzureOpenAIEmbeddings`.
3. `main(argv)`: parse `--policies`, `--question`, `--dim` and `--only`; load the question; build the retriever; build `TavilyWebSearch.from_env()`; get the model and the judge.
4. For each pattern name in `--only` or all patterns: run it, run `evaluate_triad` and `aggregate`, compute `verdict`, and print one line with the counts and the triad result.

**Learner writes:**
- `get_llm`, `get_embeddings`, and `enquire_llm` in `llminfo.py`.
- `main` in `cli.py`, with the four arguments.
- Print the figure names when `unsupported_figures` is not empty.

**Review checklist (tutor):**
- Each `ValueError` names the variables and never prints a value (`llminfo.py:21` and `:40`).
- `get_llm` removes the `/v1/messages` suffix before it is used as `base_url`.
- The web client is built before the model (`cli.py:30`).
- `FIXTURES` resolves from the file location, not the working directory (`cli.py:16`).
- `--only` accepts only names in `PATTERNS` (`choices=`).

**Common mistakes:**
- Returning a default string when a setting is missing. Spot it by a `return` before the `raise`.
- Reading `.env` values into a printed error. Spot it by a `print` or an f-string that includes the value.

**Verify:** offline only: `python -m pytest tests/test_citation_gate.py tests/test_triad.py tests/test_figures.py -q` prints `21 passed`. Do not run `python -m app.cli` yet. It needs your own `.env` and live services, which belong to Phase 10.

**Known reference issues:**
- `code/app/cli.py:32` uses the same chat deployment to judge as to answer (`judge = get_llm(max_tokens=200)`). DESIGN section 12.1 flags this. Fix it with a second deployment, or record it in the retro.
- `code/app/core/llminfo.py:17` strips `/v1/messages` and passes the result as `base_url` to `ChatAnthropic`. Whether Azure AI Foundry accepts that base URL is untested. Add it to the README verify list.
- `code/app/core/llminfo.py:46` passes `dimensions=dim` to `AzureOpenAIEmbeddings`. Check it against the deployment.

**Recall questions after the stage:**
1. What happens when `AZURE_API_KEY` is missing?
2. Why is `--only` restricted with `choices`?
3. Who judges the answers, and what is the risk?

<details><summary>Answer key (tutor only)</summary>

1. `get_llm` or `get_embeddings` raises `ValueError` that names the missing variables. No call is made.
2. A typo fails at argument parsing. The choices come from `PATTERNS`, so the list cannot drift.
3. The same deployment judges its own answers, which can flatter them. Use a second deployment or record it.

</details>

**Done when:** the three offline files pass (21 tests), and the learner can say which line stops a missing key from becoming a fake answer.

### Phase 7 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the 21 offline tests in Stages 7.1 to 7.3), *Read statically* (the CLI, the model helpers and the figure gate's regex), and *Untested* (the live CLI, Azure, and whether the judges agree with a human).

<details><summary>Senior interview questions (answer hints)</summary>

1. **Why is a number that appears in no context a stronger signal than a low judge score?**
   Hint: the figure gate is a set lookup, so it always gives the same answer and names the number. A judge score is a model's opinion and does not say where the problem is.
2. **Why does the figure gate not prove the answer is right?**
   Hint: it proves the number is in the evidence, not that it answers the question. The 1.25 covenant is in the 10-K, so a quick-ratio answer that quotes it passes the gate. The judges and the labelled set cover the rest.
3. **Why does the CLI print a failure instead of blocking the answer?**
   Hint: this is a measurement harness. Blocking hides the failure rate that Phase 10 needs to see.
4. **What would you change first if the judges and the figure gate disagreed on a run?**
   Hint: check the figure gate first, because it is deterministic. A judge disagreement is a calibration question (Phase 10, judge calibration).

</details>

## Phase 8: Reranker and tool-using agent (extra)

This phase adds the finance maths, the LLM reranker with pattern 10, and the JSON action agent with pattern 9. Done when `test_finance_math.py`, `test_rerank.py` and `test_tool_agent.py` pass.

### Stage 8.1: Finance maths and policy checks

**Goal:** quick and current ratios in `Decimal`, the liquidity rules of policy 2.1 to 2.3, and the 40 percent concentration rule of policy 3.2. All use the site's worked figures.

**Files the learner creates or edits:** `app/tools/__init__.py` (docstring), `app/tools/finance_math.py`, `tests/test_finance_math.py` (or copy the reference as the acceptance spec).

**Reference:** `code/app/tools/finance_math.py:6-11` (constants, each with its policy section), `:14-18` (`quick_ratio`), `:21-24` (`current_ratio`), `:27-38` (`liquidity_findings`), `:41-45` (`concentration_finding`). `code/tests/test_finance_math.py:1-46`.

**Concepts to look up:** `decimal.Decimal` (construct from strings), `Decimal.quantize`, `decimal.ROUND_HALF_UP`, comparison operators on `Decimal`, `pytest.raises(match=...)`.

**Concept questions before coding:**
1. Why `Decimal("0.1")` and not `Decimal(0.1)`?
2. What does `quantize(Decimal("0.01"))` do?
3. Why is a current ratio of exactly 1.25 a Risk Committee exception and not a prohibition?

<details><summary>Answer key (tutor only)</summary>

1. The float is already rounded in binary, so `Decimal(0.1)` carries the error into the result. Strings are exact.
2. It rounds to two places with the rounding rule given. The site shows 1.23 and 1.62.
3. "Below 1.25" is strict. 1.25 is in the band "between 1.25 and 1.50", which needs an exception.

</details>

**Pseudocode:**
1. Store the policy thresholds as `Decimal` strings, one constant per clause, with the clause number in a comment.
2. `quick_ratio(assets, inventories, liabilities)`: refuse liabilities at or below zero with a `ValueError`; return (assets minus inventories) divided by liabilities, quantized to two places.
3. `current_ratio(assets, liabilities)`: the same guard, then assets divided by liabilities, quantized.
4. `liquidity_findings(quick, current, leverage)`: add a finding for quick below the minimum (2.1); for current below 1.25 add "prohibited" (2.2); for current below 1.50 but not below 1.25 add "exception" (2.2); for leverage above the maximum add a 2.3 finding. Return the list.
5. `concentration_finding(percent)`: return a message when the percent is strictly above 40, otherwise `None`.

**Learner writes:**
- The constants in `finance_math.py`.
- `quick_ratio` and `current_ratio`.
- `liquidity_findings` and `concentration_finding`.
- `tests/test_finance_math.py` with eight tests (the reference has them).

**Review checklist (tutor):**
- Every constant is built from a string, not a float.
- Both ratio functions reject zero or negative liabilities before dividing.
- The current ratio boundary uses `<` at 1.25 and at 1.50, so 1.25 is an exception and not a prohibition.
- The concentration rule uses `>`, so exactly 40 passes.
- Each finding names its policy section.

**Common mistakes:**
- `Decimal(0.1)` from a float. Spot it by a float literal in the constants.
- `<=` at the 1.25 boundary, which turns an exception into a prohibition.
- Rounding before comparing. Spot it by a `quantize` call inside `liquidity_findings`.

**Verify:** `python -m pytest tests/test_finance_math.py -q` prints `8 passed`.

**Known reference issues:**
- The calculator in Stage 8.3 handles only the two ratios. The site's quick ratio of 1.18 is a transcript figure, so it is not computed here.

**Recall questions after the stage:**
1. Why does `liquidity_findings` return a list and not raise?
2. Which policy rule is the site's router mistake about?
3. Why keep thresholds as module constants?

<details><summary>Answer key (tutor only)</summary>

1. Several rules can fail at once, and the analyst needs all of them.
2. The 10-K covenant of 1.25 is a different rule from the policy's quick-ratio minimum of 1.00. The router answered with the covenant.
3. A policy version change touches one place, and the tests refer to the names.

</details>

**Done when:** `test_finance_math.py` shows `8 passed`.

### Stage 8.2: Listwise reranker and pattern 10

**Goal:** `rerank` returns the top `top_n` chunks by relevance from batched JSON scores. Pattern 10 takes a hybrid pool of `RERANK_POOL` chunks and answers from the best `RERANK_TOP_N`.

**Files the learner creates or edits:** `app/llm/outputs.py` (`RelevanceScore`, `RerankScores`), `app/llm/prompts_agent.py` (`rerank_prompt`, and the module docstring), `app/retrieval/rerank.py`, `app/patterns/rerank_answer.py`, `app/patterns/__init__.py` (add `"10-rerank"`), `tests/fakes.py` (callable replies and `rerank_reply`), `tests/test_rerank.py`.

**Reference:** `code/app/llm/outputs.py:37-40` (`RelevanceScore`), `:42-43` (`RerankScores`). `code/app/llm/prompts_agent.py:7-14` (`rerank_prompt`). `code/app/retrieval/rerank.py:11` (`AskJson`), `:14-20` (`_score_batch`), `:23-40` (`rerank`). `code/app/patterns/rerank_answer.py:12` (`PATTERN`), `:15-23` (`answer`). `code/tests/fakes.py:57-61` (`rerank_reply`), and the callable branch in `ScriptedChatModel._generate`. `code/tests/test_rerank.py:1-77`.

**Concepts to look up:** `collections.abc.Callable`, a type alias, `sorted` with a tuple key, a stable sort, `enumerate` with an offset (`start + offset`), a dict comprehension with a filter, `range(0, n, step)` slicing.

**Concept questions before coding:**
1. Why sort by `(-relevance, original position)`?
2. Why drop a candidate the model did not score?
3. Why score in batches of 10?

<details><summary>Answer key (tutor only)</summary>

1. Ties then keep the order the hybrid search gave, so reruns match.
2. A chunk the model did not score has no evidence of relevance. Dropping it is the safe choice.
3. A batch has to fit in one prompt. The batch size is a cost and context trade-off.

</details>

**Pseudocode:**
1. `rerank(question, chunks, ask_json, top_n, batch_size)`: refuse `top_n` or `batch_size` below 1.
2. Split the chunks into consecutive batches of `batch_size`.
3. For each batch, ask the model for `RerankScores`. If the reply is unreadable, add a note and score nothing for that batch.
4. Keep only scores whose `chunk_id` is in this batch. Store each chunk with its score and its original position.
5. Sort by the score descending, then by the position ascending. Keep the first `top_n`. Add a note naming the kept ids.
6. Pattern 10: take `RERANK_POOL` candidates with `run.search`, call `rerank`, copy the notes into the run's trace, abstain if nothing was kept, otherwise answer from the kept chunks only.

**Learner writes:**
- The two Pydantic models in `outputs.py`.
- `rerank_prompt`, listing the candidates with `format_context`.
- `rerank` with its helper.
- `answer` in `rerank_answer.py`.
- The callable branch in `ScriptedChatModel` and `rerank_reply` in `fakes.py`.
- `tests/test_rerank.py` with seven tests.

**Review checklist (tutor):**
- `top_n` and `batch_size` are checked before any model call.
- Scores are kept only when their id is in the batch (`rerank.py:19-20`).
- An unreadable batch adds a note and does not raise (`rerank.py:16-17`).
- The sort key is `(-relevance, position)`.
- Pattern 10 searches with `k=RERANK_POOL`, not `RETRIEVAL_K`.
- The answer receives `kept`, never the whole pool.

**Common mistakes:**
- Sorting by relevance alone, which makes ties unstable. Spot it by a `sort(key=...)` with one element.
- Keeping ids the model invented. Spot it by a missing `if chunk_id in wanted` check.
- Answering from the pool instead of `kept`. Spot it by `run.ask(answer_prompt(question, pool))`.

**Verify:** `python -m pytest tests/test_rerank.py -q` prints `7 passed`. Then `python -m pytest tests/test_patterns.py -q -k 10-rerank` passes the fixture case.

**Known reference issues:**
- The reranker uses JSON, not the site's "Doc: n, Relevance: s" text (ADR-006). Retro item.
- No cross-encoder. It needs a local model download, which the offline suite cannot run.
- Pool 6 and keep 2 follow the site's single-document rerank step. The site's hybrid_rerank uses 5 and 3.

**Recall questions after the stage:**
1. Where does the reranker sit in the pipeline?
2. What does a failed batch cost the answer?
3. Why does the reranker only score and not answer?

<details><summary>Answer key (tutor only)</summary>

1. After the hybrid retrieval (the wide net) and before the answer (the precise pick).
2. Those chunks are not kept. If all batches fail, the pattern abstains.
3. The scoring step cannot invent an answer, and the answer step sees only the chosen chunks.

</details>

**Done when:** `test_rerank.py` shows `7 passed`, and the pattern 10 case passes.

### Stage 8.3: Tool-using agent and pattern 9

**Goal:** a JSON action loop. Each step searches one corpus domain, runs a calculation, or answers. Unknown domains are rejected. The loop stops after `AGENT_MAX_STEPS` and abstains at the cap. Calculator results are citable as `calc:n`.

**Files the learner creates or edits:** `app/llm/outputs.py` (`AgentAction`), `app/llm/prompts_agent.py` (`agent_step_prompt`), `app/patterns/agent_tools.py` (new), `app/patterns/tool_agent.py` (new), `app/patterns/__init__.py` (add `"9-tool-agent"`), `tests/fakes.py` (the `agent_step` default), `tests/test_tool_agent.py`, and the Acme fixtures in `tests/fixtures/acme/` (copy the reference files).

**Reference:** `code/app/llm/outputs.py:46-56` (`AgentAction`). `code/app/llm/prompts_agent.py:17-30` (`agent_step_prompt`). `code/app/patterns/agent_tools.py:8` (`CALC_NAMES`), `:11-38` (`calculation_chunk`). `code/app/patterns/tool_agent.py:20` (`PATTERN`), `:23-69` (`answer`, with the `for ... else` cap at 55-66). `code/tests/test_tool_agent.py:1-105`. ADR-004, ADR-006.

**Concepts to look up:** `typing.Literal`, Pydantic `Decimal | None` fields, `for ... else`, `continue` and `break` inside a loop, `Chunk` construction, `dedupe`.

**Concept questions before coding:**
1. What does the `else` on the `for` loop do here?
2. Why check the domain in code when the prompt lists the domains?
3. Why abstain at the cap instead of answering?

<details><summary>Answer key (tutor only)</summary>

1. It is the cap branch. A `break` (answer or unreadable step) skips it.
2. The model may name a domain that is not in the corpus. The check keeps the search inside the corpus.
3. The site writes a best answer labelled incomplete. A compliance reader may still act on it, so the design abstains.

</details>

**Pseudocode:**
1. `answer(question, retriever, model, max_steps)`: refuse `max_steps` below 1. Read the known domains from the retriever.
2. For each step from 1 to `max_steps`: ask for an `AgentAction`. If it is unreadable, note it and stop the loop.
3. On `answer`, stop the loop.
4. On `search`, reject an unknown domain or an empty query with a note, and go on to the next step. Otherwise run the search with that one domain and merge the chunks with `dedupe`.
5. On `calculate`, count it, build a calculation chunk with `calculation_chunk`. Add the chunk to the evidence, or note the reason it was rejected.
6. If the loop ends without a `break`, note the cap and finish with an abstention, making no further model call.
7. If there is no evidence, finish with an abstention. Otherwise ask for the final answer from the evidence and finish.

**Learner writes:**
- `AgentAction` with the `Literal` action and the optional decimal fields.
- `agent_step_prompt`, listing the domains and the evidence.
- `calculation_chunk`, returning `(chunk, "")` or `(None, reason)`.
- `answer` in `tool_agent.py`, with the `for ... else`.
- The `agent_step` default in `fakes.py`, a list of a search and an answer.
- `tests/test_tool_agent.py` with eight tests.

**Review checklist (tutor):**
- The domain check runs before `run.search` (`tool_agent.py:38-41` in the reference).
- A rejected step still counts as a step, because the loop variable advances (no infinite loop).
- An unreadable step breaks the loop and skips the `else`.
- The cap branch returns an abstention with no extra model call.
- The calculation counter gives unique ids `calc:1`, `calc:2`.
- The final answer call happens only when there is evidence.

**Common mistakes:**
- Making a rejected step free, which can loop forever. Spot it by `continue` before the counter advances.
- Calling the model after the cap. Spot it by a model call inside the `else` branch.
- Forgetting `dedupe`, so the same chunk appears twice. Spot it by a duplicate id in `result.contexts`.

**Verify:** `python -m pytest tests/test_tool_agent.py -q` prints `8 passed`. The step cap test should show `llm_calls == 8` and no final answer call.

**Known reference issues:**
- The agent sees domain names only, not descriptions. The routing lesson (Stage 3.1) says descriptions are the signal. Retro item.
- The calculator handles two ratios only. Other figures are found by search.
- At the cap the reference abstains. The site answers and labels the answer incomplete (DESIGN D15).

**Recall questions after the stage:**
1. Which tool result can be cited, and why?
2. Why does a calculation not need a model call?
3. What bounds the cost of a run?

<details><summary>Answer key (tutor only)</summary>

1. `calc:n`. The calculation is evidence, and the citation gate checks it like a chunk.
2. `finance_math.py` does the arithmetic in Decimal. The model names the inputs and nothing else.
3. The step cap plus one answer call, so at most nine model calls.

</details>

**Done when:** `test_tool_agent.py` shows `8 passed`, and the learner can point at the line where the cap is enforced.

### Phase 8 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the 8 finance tests, 7 rerank tests and 8 tool agent tests), *Read statically* (the cap branch and the domain check), and *Untested* (live model behaviour on JSON actions, and the real reranker quality).

<details><summary>Senior interview questions (answer hints)</summary>

1. **Why give an agent a step cap when it can already stop?**
   Hint: a confused model can loop forever and cost money. The cap bounds cost and latency. The abstention at the cap is the fail-safe.
2. **Why is the reranker a second model call and not a better embedding?**
   Hint: the embedding is fast and wide. The reranker reads the question with each chunk, so it is more precise on a small pool. The trade is cost and latency.
3. **Why does the agent use JSON actions instead of provider tool calling?**
   Hint: the same parser runs offline and live, so the tests cover the live path's parsing. The cost is that prose replies must be detected.
4. **What would make you distrust a finance figure from the calculator?**
   Hint: a wrong input. The calculator is correct arithmetic on whatever figures the model names, so the check is that each input appears in the cited evidence.

</details>

## Phase 9: Claim faithfulness and cost (extra)

This phase adds claim-level faithfulness and the Decimal cost of a question, then wires both into the CLI. Done when `test_claims.py` and `test_cost.py` pass.

### Stage 9.1: Claim-level faithfulness

**Goal:** a judge splits the answer into claims and marks each supported or not. The score is supported over total. An unreadable reply scores 0.0.

**Files the learner creates or edits:** `app/llm/outputs.py` (`ClaimCheck`, `ClaimList`), `app/llm/prompts_agent.py` (`claims_prompt`), `app/evaluation/claims.py` (new), `tests/fakes.py` (the `claims` default), `tests/test_claims.py`.

**Reference:** `code/app/llm/outputs.py:58-60` (`ClaimCheck`), `:63-64` (`ClaimList`). `code/app/llm/prompts_agent.py:33-40` (`claims_prompt`). `code/app/evaluation/claims.py:11-16` (`score_claims`), `:18-20` (`claim_faithfulness`). `code/tests/test_claims.py:1-29`.

**Concepts to look up:** `sum` with a generator, a guard against division by zero, reuse of `parse_json_output`, `float` return values.

**Concept questions before coding:**
1. Why is an unreadable claim list 0.0 and not 1.0?
2. Why is this score not a gate yet?
3. What does a 0.9 score mean on an answer with ten claims?

<details><summary>Answer key (tutor only)</summary>

1. An unreadable reply is no check at all. 0.0 makes it visible.
2. The judge's claim split has not been measured against a human. Gating on it would fail answers for the judge's errors.
3. One of ten claims is unsupported, but the score cannot tell you which. That is why the figure gate names the number.

</details>

**Pseudocode:**
1. `score_claims(parsed)`: if the parsed list is missing or empty, return 0.0.
2. Count the claims marked supported. Return that count divided by the total number of claims, as a float.
3. `claim_faithfulness(contexts, answer, model)`: ask the model with `claims_prompt`, parse it with `ClaimList`, and return `score_claims` of the result.

**Learner writes:**
- The two Pydantic models and `claims_prompt`.
- `score_claims` and `claim_faithfulness`.
- The `claims` default in `fakes.py` (one supported claim).
- `tests/test_claims.py` with four tests.

**Review checklist (tutor):**
- An empty claim list returns 0.0 and does not divide by zero.
- The supported count uses the model's `supported` boolean, not the text.
- `claim_faithfulness` uses the same `parse_json_output` path as the other judges.
- Nothing here changes the triad or the verdict.

**Common mistakes:**
- Dividing without the empty-list guard. Spot it by a `len(...)` in the denominator with no `if`.
- Counting unsupported claims as supported. Spot it by `if not claim.supported`.

**Verify:** `python -m pytest tests/test_claims.py -q` prints `4 passed`.

**Known reference issues:**
- The judge may split the same answer into different claims on different runs. P10 measures it.
- The claim score is printed by the CLI and does not gate (ADR-007).

**Recall questions after the stage:**
1. What does the claim score not capture?
2. Why is the claim score a float and not a Decimal?
3. What must P10 measure before the claim score can gate?

<details><summary>Answer key (tutor only)</summary>

1. The identity of the unsupported claim.
2. It is a ratio of judgments, not money, so a float is fine here.
3. Agreement with a human-marked sample, with the judge's error rate recorded.

</details>

**Done when:** `test_claims.py` shows `4 passed`.

### Stage 9.2: Cost in Decimal and the CLI

**Goal:** the cost of a question in INR, in `Decimal`, from estimated tokens and two prices read from the environment. The cap check is `cost <= COST_CAP_INR`. The CLI prints the claim score, the cost and whether it is within the cap.

**Files the learner creates or edits:** `app/config.py` (`TOKEN_CHARS`, `COST_CAP_INR`), `app/patterns/common.py` (`estimate_tokens`, the `in_chars` and `out_chars` counters, the estimate fields in `finish`), `app/schemas.py` (`est_input_tokens`, `est_output_tokens`), `app/evaluation/cost.py` (new), `app/cli.py` (the claim and cost columns), `.env.example` (the two price names), `tests/test_cost.py`.

**Reference:** `code/app/config.py:24-25` (`TOKEN_CHARS`, `COST_CAP_INR`). `code/app/patterns/common.py:53-55` (`estimate_tokens`), `:68-69` (counters), `:74-79` (`ask` counts characters), `:113-114` (estimate fields). `code/app/schemas.py:38-39`. `code/app/evaluation/cost.py:10-12` (constants), `:15-21` (`cost_inr`), `:23-24` (`result_cost_inr`), `:27-28` (`within_cap`), `:31-39` (`price_from_env`). `code/app/cli.py:19-58` (`main`). `code/tests/test_cost.py:1-52`.

**Concepts to look up:** `decimal.Decimal`, `Decimal.quantize`, `ROUND_HALF_UP`, `os.getenv`, `math.ceil`, `pytest` `monkeypatch.setenv` and `monkeypatch.delenv`.

**Concept questions before coding:**
1. Why divide by a million only at the end?
2. Why label the token count as an estimate?
3. Why does the cap print instead of block?

<details><summary>Answer key (tutor only)</summary>

1. Dividing per call would round at each step. One division at the end keeps the total exact.
2. It is a stand-in until real usage is recorded. It must not be quoted as a bill.
3. Blocking hides the cost of a run from the person who needs to see it. The printed "over cap" is the measurement.

</details>

**Pseudocode:**
1. `estimate_tokens(chars)`: characters divided by `TOKEN_CHARS`, rounded up.
2. In `Run.ask`, add the prompt length to the input counter and the reply length to the output counter.
3. In `finish`, put the two estimates on the `Result`.
4. `cost_inr(in_tokens, out_tokens, price_in, price_out)`: refuse negatives; compute (in times price in plus out times price out) divided by one million, in `Decimal`, quantized to four places with half-up rounding.
5. `price_from_env()`: read both names; if either is empty, raise `ValueError` naming it; return both as `Decimal`.
6. In `main`, call `price_from_env()` before building any model. Print the claim score, the cost, and whether it is within the cap for each pattern.

**Learner writes:**
- The two constants in `config.py` and `estimate_tokens`.
- The counters in `Run` and the estimate fields in `finish`.
- `cost_inr`, `result_cost_inr`, `within_cap` and `price_from_env`.
- The claim and cost columns in the CLI, and the two price names in `.env.example`.
- `tests/test_cost.py` with seven tests.

**Review checklist (tutor):**
- The prices are read from the environment, and the code has no price literal.
- `price_from_env` runs before any model call in `main`.
- `cost_inr` refuses negative tokens and prices.
- Rounding is `ROUND_HALF_UP` at four places.
- The CLI prints "over cap" and does not stop the run.

**Common mistakes:**
- Floats for prices, which make the cost drift. Spot it by `float(` in `cost.py`.
- Counting only the answer call, not the step calls. Spot it by estimates that are much lower than the call count suggests.
- Reading prices after the model is built, so a missing price wastes a call. Spot it by the order in `main`.

**Verify:** `python -m pytest tests/test_cost.py -q` prints `7 passed`.

**Known reference issues:**
- The claim judge's calls are not in the pattern's cost. The CLI prints the pattern cost only, so the judge calls must be added in Phase 10.
- Token counts are characters divided by four. Replace them with provider usage in Phase 10.

**Recall questions after the stage:**
1. Which two numbers does the cost depend on?
2. Where do the prices come from, and what happens if one is missing?
3. What is the difference between the cap and the budget?

<details><summary>Answer key (tutor only)</summary>

1. Input tokens times the input price, and output tokens times the output price, summed and divided by a million.
2. From `PRICE_INR_PER_MTOK_INPUT` and `PRICE_INR_PER_MTOK_OUTPUT`. A missing name raises `ValueError`.
3. The cap is a limit on one question. A budget is a team decision that this project does not make.

</details>

**Done when:** `test_cost.py` shows `7 passed`, and the CLI reads both prices before any model call.

### Phase 9 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the four claim tests and the seven cost tests), *Read statically* (the cost order in `main` and the token counters), and *Untested* (live cost against the real price sheet, and the judge's claim calls, which the pattern cost does not include).

<details><summary>Senior interview questions (answer hints)</summary>

1. **Why do you keep money in Decimal when the model's answer is text anyway?**
   Hint: a float turns 0.1 into a value that is almost 0.1. A cost check on a rounded float can pass when the real cost is over the cap.
2. **Why is a per-question cap useful when the provider bills per token?**
   Hint: it turns a per-token price into a per-answer limit that a reviewer can check against the step cap.
3. **What does a claim score tell you that a judge score does not?**
   Hint: it counts supported claims, so it shows how much of the answer has evidence behind it. It still does not name the unsupported claim.
4. **Your estimate says the run is under the cap, and the bill says it is over. What do you check first?**
   Hint: the estimate counts characters divided by four, so the first check is whether the real token counts and the judge calls were left out.

</details>

## Phase 10: Live measurement, ship and retro (extra)

Delivers: a labelled set of 20 answerable and 5 unanswerable questions, per-pattern metrics (Recall@4, triad pass rate, abstention accuracy, key-fact hits, calls, latency), judge calibration on 20 hand-scored answers, README run steps, and a retro with measured numbers.
Done when (PHASES.md): the metrics table holds measured values, not targets. Judge agreement is recorded. The retro lists what changed in the design.

### Stage 10.1: Labelled set and offline metric functions

**Goal:** a labelled set of 25 questions (20 answerable, 5 unanswerable) and pure-Python metric functions with offline tests.

**Files the learner creates or edits:** `data/labelled_questions.json` (25 items, outside `tests/` so it is not a test fixture), `app/evaluation/metrics.py`, `tests/test_metrics.py`.

**Reference:** none. The reference does not build this (DESIGN section 10, "Live (not built yet)"; PHASES P10 row). Use these as the shape to copy: `code/app/schemas.py:45-50` (`QuestionCase`), `code/app/ingest/loader.py:39-40` (`load_question`), `code/app/cli.py:31-44` (the per-pattern loop). DESIGN section 10 is at lines 182-186 of `docs/DESIGN.md`.

**Concepts to look up:** `time.perf_counter`, `math.ceil`, sorted lists for p95, set intersection for recall, `QuestionCase`.

**Concept questions before coding:**
1. Why score Recall@4 from the retrieved ids and not from the answer's citations?
2. Why include five unanswerable questions?
3. Why report p95 latency and not the average?

<details><summary>Answer key (tutor only)</summary>

1. Retrieval is measured apart from generation. A bad answer cannot hide good retrieval, and good prose cannot hide bad retrieval.
2. Abstention accuracy needs them. A system that always answers scores badly on this set, which is the point.
3. Users feel the slow tail. The average hides the slow pattern.

</details>

**Pseudocode:**
1. Write 20 answerable items in the `QuestionCase` shape, with `expected_doc_ids` from the eight policies and `key_facts`. Write 5 unanswerable items with empty `expected_doc_ids`, marked unanswerable.
2. `recall_at_k(retrieved_ids, expected_ids, k)`: the fraction of expected ids in the first `k` retrieved ids.
3. `abstention_accuracy(items)`: among the unanswerable items, the fraction where the answer abstained.
4. `key_fact_rate(answer, facts)`: the fraction of facts found as a lowercase substring.
5. `p95(latencies)`: sort the list, then take the value at index `ceil(0.95 * n) - 1`. State the rule in a comment.

**Learner writes:**
1. `data/labelled_questions.json` with 20 answerable and 5 unanswerable items.
2. `recall_at_k`, `abstention_accuracy`, `key_fact_rate` and `p95` in `app/evaluation/metrics.py`.
3. `tests/test_metrics.py` with small hand-made inputs.

**Review checklist (tutor):**
- Recall uses retrieved ids only, not `citations`.
- Unanswerable items are kept apart from answerable ones.
- The p95 rule is stated, and with few samples it is the maximum.
- No measured number is typed into the code.
- The labelled set uses only the eight fictional policies and no real names or customer data.

**Common mistakes:**
- Computing recall from `result.citations`. The score then depends on the answer.
- Averaging the latencies and calling the result p95.
- Mixing unanswerable questions into the recall average.

**Verify:** `python -m pytest tests/test_metrics.py -q` passes. Then the learner checks by hand that the fixture question gets a recall of 1.0 when its three expected documents are retrieved.

**Known reference issues:** none for this stage, since it is not built in the reference. DESIGN section 12.4 says the 500-character chunk size is a guess, so measure it here rather than trust it.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Why is Recall@4 the first metric for retrieval? Points: pattern answers depend on the chunks; the DESIGN target is 0.85 on the labelled set.
2. What is a false abstention, and how is it counted? Points: an answerable question that abstained. ADR-004 names the trade-off.
3. What makes a question unanswerable in your set? Points: the policies do not say. Its expected documents are empty.

</details>

**Done when:** `test_metrics.py` passes.

### Stage 10.2: Live run, judge calibration, ADR and retro

**Goal:** measured numbers for all eight patterns on the labelled set, judge agreement on 20 hand-scored answers, and a retro that says what changed.

**Files the learner creates or edits:** the learner's `README.md` (run steps), `data/judge_calibration.json`, `docs/retro.md`, and a new ADR in `docs/adr/` only where a new trade-off was chosen.

**Reference:** `code/README.md:42-52` (live run), `:54-60` (verify on first install), `:62-66` (not tested), `:79-82` (open issues). DESIGN section 10 (`docs/DESIGN.md:182-186`), section 11 (`:188-205`), section 12 (`:207-213`), section 13 (`:215-224`).

**Concepts to look up:** judge agreement (percent agreement, and Cohen's kappa if the learner wants it), `time.perf_counter`, token counts from the provider response, the current Azure price sheet.

**Concept questions before coding:**
1. Why calibrate the judges before trusting the triad?
2. How do you tell a false abstention from a correct one?
3. What do you quote as cost per question, and from where?

<details><summary>Answer key (tutor only)</summary>

1. The judge and the answerer share a model family, so the judge may be lenient. Measure agreement with hand scores first (DESIGN section 12.1).
2. Check the labelled answer. An answerable question that abstained is a false abstention.
3. Token counts from the response times the current price. No hard-coded prices (DESIGN section 11).

</details>

**Pseudocode:**
1. From the learner folder, run the labelled set through each pattern. Save per-question results to a JSON file: answer, citations, calls, searches, latency and triad result.
2. Compute the Stage 10.1 metrics per pattern. Fill the table with measured values only.
3. Hand-score 20 answers as support or no support. Compare them with the judges' verdicts. Record the agreement.
4. Quote cost per question as the measured token counts times the current price, for the most expensive pattern.
5. Write the retro: the measured table against the DESIGN section 2 targets, the design changes, and the ADRs that changed.

**Learner writes:**
1. A saved run file from `python -m app.cli` or from the learner's own harness.
2. `data/judge_calibration.json` with 20 hand-scored items.
3. The metrics table in the learner's README, measured values only.
4. `docs/retro.md` with targets against measured values, and the open questions answered or still open.

**Review checklist (tutor):**
- Every number in the table traces to a saved run file.
- DESIGN targets are labelled as targets. Results are labelled as measured.
- The hand scores are the learner's, not the judges' output.
- No `.env` values appear in any markdown file. Keys are named, never printed.
- The retro lists at least one design change with its reason.

**Common mistakes:**
- Quoting the DESIGN targets as results.
- Running the live suite inside pytest or CI. Live calls cost money, and the offline suite must stay offline.
- Using the judges' own scores as the calibration ground truth.
- Writing key values into the README or a shell history note.

**Verify:** from the learner folder, with the offline suite green (`python -m pytest -q`), run `python -m app.cli` using the learner's own `.env`. Pass means eight pattern rows print and are saved to a file, and the agreement figure is recorded. Then `python -m pytest tests/test_metrics.py -q` still passes.

**Known reference issues:**
- The Tavily reply shape still needs one live search (`code/README.md` "Verify on first install"; ADR-003 Evidence). The first live run settles it.
- The ChatAnthropic base URL on Azure Foundry is untested (see Stage 7.3).
- The judges are the same model family as the answerer (DESIGN section 12.1). Calibrate before trusting a pass rate.
- The web tool sends question text to a third party (DESIGN sections 8 and 12.3). Keep the labelled questions free of customer data.
- Latency and cost are estimates until measured (DESIGN sections 2 and 11). `code/README.md` lists latency as untested.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does a passing triad mean, and what does it not mean? Points: a model scored relevance and support. It is not a human check, and calibration shows how far to trust it.
2. Why must the numbers come from a saved run? Points: reproducibility and audit. A number without a file is a claim, not evidence.
3. Which pattern would you ship for this use case, and which number decides it? Points: decide on measured triad pass rate, abstention accuracy and cost together. Compliance prefers abstention to a guess (DESIGN section 13.3).

</details>

**Done when:** the metrics table, the calibration file and the retro all hold measured values, and the learner has named the open items that are still untested.

### Phase 10 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the offline suite, the metrics tests and the live CLI run), *Read statically* (the code the live run did not exercise), and *Untested* (anything the live run did not cover, such as latency tails and judge bias beyond the calibration set).

<details><summary>Senior interview questions (answer hints)</summary>

1. What does abstention cost you, and how would you measure it? Hint: DESIGN section 13.3. Count false abstentions on the answerable set, and weigh them against the wrong answers that abstention prevents.
2. What would make you distrust a 90 percent triad pass rate? Hint: DESIGN section 13.2. A same-family judge, and no calibration against hand scores.
3. What can the labelled set not test? Hint: DESIGN section 13.4. It does not test prompt injection through web text, or whether a supported claim is actually right.
4. Your p95 for the slowest pattern is 12 s, against a 15 s target. What do you do next? Hint: count the calls on that path (pattern 8 makes five), then cut calls or run the chunk grades in parallel (DESIGN section 11, extra).

</details>

## Appendix: the site's quiz and interview questions

These come from the site page (Section 10). Use them as recall after the stage named in each row. Ask the question first, then reveal the answer.

### Quiz (ten questions)

| # | Question (from the site) | Stage |
|---|---|---|
| 1 | Naive top-3 returns three policy chunks for the compliance question. Best fix? | 3.1, 8.3 |
| 2 | What does a router's selector read when it chooses a tool? | 3.1 |
| 3 | Which question does a sub-question engine handle worst? | 4.1, 8.3 |
| 4 | Why give the agent a max-iterations cap? | 8.3 |
| 5 | Chunk X is rank 0 in dense search only. Chunk Y is rank 1 in both lists. With k = 60, which wins under RRF? | 1.3 |
| 6 | Why does RRF ignore raw scores? | 1.3 |
| 7 | Which search finds "ACME 4.25% notes due 2031" most reliably? | 1.2 |
| 8 | Context relevancy 0.9, faithfulness 0.5, answer relevancy 0.9. What is broken? | 7.1, 9.1 |
| 9 | Where does an LLM reranker plug into a query engine? | 8.2 |
| 10 | The 10-K says 1.23, the Q3 call says 1.18. What should the system do? | 7.2, 10.1 |

<details><summary>Answers and why (tutor only)</summary>

1. **Route per source or decompose the question.** The problem is which documents are searched, not how many chunks. Raising k adds noise and competing figures.
2. **The tools' names and descriptions.** Only the descriptions. Vague or overlapping ones break routing.
3. **"Find Acme's largest customer, then that customer's credit rating".** The second step needs the first answer, but all sub-questions are written before any retrieval. Use an agent.
4. **To stop a confused agent looping forever.** A hard step cap, and an explicit abstention at the cap (this design; the site writes a labelled best answer).
5. **Y.** Two places at rank 1 give 1/61 + 1/61 ≈ 0.033. X alone gives 1/60 ≈ 0.017. Agreement between the two lists beats topping one.
6. **Cosine similarity and BM25 are on different scales.** Adding them lets BM25 dominate. Ranks are scale-free.
7. **BM25 keyword search.** Exact identifiers and numbers are its strength and the dense search's blind spot.
8. **The generator.** Good context with unsupported claims means the generation step is hallucinating. Fix generation, then gate on faithfulness.
9. **As a node postprocessor, between retrieval and the answer.** In this project the equivalent is `rerank()` called by pattern 10.
10. **Apply the written source hierarchy, show both values with their periods, flag the decline.** Never choose silently. Policy 2.4 names the 10-K as controlling.

</details>

### Interview questions (twelve)

| # | Question (from the site) | Stage |
|---|---|---|
| 1 | What is agentic RAG, and how is it different from naive RAG? | Phase 8 end |
| 2 | Router, sub-question decomposition, or agent: how do you choose? | 3.1, 4.1, 8.3 |
| 3 | Why do tool descriptions matter so much, and how do you validate routing? | 3.1 |
| 4 | What can't a sub-question engine do? | 4.1 |
| 5 | How do you stop an agentic loop from running forever or making things up? | 8.3 |
| 6 | Dense versus sparse retrieval: why use both in finance? | 1.2 |
| 7 | Explain reciprocal rank fusion. Why ranks and not scores? | 1.3 |
| 8 | Bi-encoder, cross-encoder, LLM reranker: what is the difference? | 8.2 |
| 9 | Explain the RAG triad and how you would use it to debug. | 7.1 |
| 10 | Faithfulness is 0.9. Is that good enough for a compliance answer? | 9.1, 7.2 |
| 11 | Two documents give different numbers for the same metric. What should the system do? | 10.1 |
| 12 | How would you cut the cost and latency of an agentic RAG system? | 9.2, 8.2 |

<details><summary>Hints (tutor only)</summary>

1. Naive RAG is a fixed retrieve-then-generate step. Agentic RAG puts a model in charge of retrieval: it picks sources, rewrites, checks the evidence and retrieves again if needed. The cost is more calls and less predictable latency.
2. Use the least autonomy that answers. One source: router. Independent parts: decomposition. Dependent steps, or answers that must be checked: agent with a cap and citation rules.
3. The selector sees only names and descriptions. Each description should say what is unique about its source. Validate with a labelled set and log the choice.
4. It writes all sub-questions before retrieving, so it cannot handle a second step that needs the first answer.
5. A step cap, a citation for every figure, an explicit "insufficient evidence", a cost budget and a logged trajectory. The figure gate adds a second line of defence.
6. Dense search matches meaning and misses exact identifiers. Sparse search matches exact words and misses synonyms. Finance text has both, so hybrid improves recall.
7. Each chunk gets the sum of 1/(k + rank) over the lists it appears in, with rank from 0 and k = 60. Raw scores are not comparable, so ranks are used.
8. A bi-encoder embeds query and chunk separately. A cross-encoder reads both together and gives one score. An LLM reranker ranks a batch in one prompt. A typical stack uses hybrid search for 20 to 50 candidates, then a reranker down to 3 to 5.
9. Context relevancy judges the retriever. Faithfulness judges the generator against the context. Answer relevancy judges whether the question was answered. Fix the part the low score points at.
10. No. A score of 0.9 means about one claim in ten has no support, and you do not know which. Require every figure to be supported (the figure gate), and block or escalate otherwise. Pin and calibrate the judge.
11. Never pick one silently. Apply a written source hierarchy, report both values with their periods, apply the rule to the controlling figure, flag the change, and escalate if a limit is breached. Keep a regression test where the sources disagree.
12. Route easy questions to plain RAG. Cap agent steps. Use a cheap listwise reranker on a small pool. Keep query rewriting off unless recall needs it. Use metadata filters. Cache. Use a smaller model for selection and reranking.

</details>

## Phase 14: 27 Nov open-items pass (extra)

Delivers: the figure gate for numbers written as words, the site's cap rule for the tool agent (an `INCOMPLETE:` answer only when the figure gate passes), and a reranker interface with a fake cross-encoder. Done when (PHASES P14): `test_figure_words.py`, `test_cross_encoder.py`, and the three cap tests in `test_tool_agent.py` pass; the two older tests `test_figures.py` and `test_rerank.py` still pass.

**Banner for older stages:** Stage 7.2 (figure gate) describes digits only. Stage 8.2 (reranker) has no interface. Stage 8.3 (pattern 9) says the cap abstains and makes no call after the cap, and its `8 passed` count and `llm_calls == 8` expectation are out of date. Use this phase for the current behaviour.

### Stage 14.1: Number words and the cap rule

**Goal:** the figure gate compares numbers by value whether they are digits or words. At the pattern 9 cap, the agent writes one labelled answer only if every figure in it is in the evidence; otherwise it abstains.

**Files the learner creates or edits:** `app/evaluation/figures.py` (`_WORD`, `_word_value`, `_figures`, `unsupported_figures`), `app/patterns/tool_agent.py` (the `else` branch of the loop and `CAP_NOTE`). Copy `code/tests/test_figure_words.py` and the three cap tests in `code/tests/test_tool_agent.py` unchanged.

**Reference:** `code/app/evaluation/figures.py:14-23` (word tables and `_WORD`), `:25-29` (`_word_value`), `:32-36` (`_figures`), `:39-48` (`unsupported_figures`). `code/app/patterns/tool_agent.py:16` (`CAP_NOTE`), `:55-63` (the cap branch: evidence check at 58, draft at 59, abstain test at 60-62, `INCOMPLETE:` at 63).

**Concepts to look up:** `re` alternation with `|` and `\b`, `re.Match.group`, `Decimal` equality and hashing (`1.0 == 1.00`), `sorted` on tuples, the `for ... else` clause.

**Concept questions before coding:**
1. Why compare numbers as `Decimal` values and not strings?
2. Why is the word `one` not checked?
3. At the cap, why is the figure gate the condition, not the step count?

<details><summary>Answer key (tutor only)</summary>

1. `two`, `2` and `2.0` are one value. A string compare says they differ, so a correct answer fails the gate.
2. As a pronoun ("one of the policies") it would fail nearly every answer. The gap is written down (DESIGN section 12, item 7).
3. The site allows a labelled best answer. ADR-004 says a partial answer shown as an answer must not carry a figure the evidence does not contain. The gate checks exactly that.

</details>

**Pseudocode:**
1. `_WORD`: tens, optional hyphen or space and a unit (one to nine), or one small word; whole words only.
2. `_word_value(match)`: small word value, or tens value plus unit value.
3. `_figures(text)`: digit matches and word matches, as `(position, as written, value)`, sorted by position.
4. `unsupported_figures`: allowed values come from every context; for each figure in the citation-free answer, report its text if its value is not allowed, once.
5. Tool agent, after the loop finishes without a `break`: if there is no evidence, abstain with no call; otherwise make one answer call with `CAP_NOTE`.
6. If the draft starts with the abstain token or has an unsupported figure, abstain; otherwise return `INCOMPLETE:` plus the draft.

**Learner writes:**
- [ ] `_WORD`, `_word_value`, `_figures`, and the change to `unsupported_figures`.
- [ ] The cap branch in `tool_agent.py`, with `CAP_NOTE`.

**Review checklist (tutor):**
- The word regex has `\b` on both ends, so `tenant` is not a number.
- The `for ... else` branch makes at most one call after the cap, and none when there is no evidence.
- The figure gate reads the draft, not the `INCOMPLETE:` text.
- The draft is abstained on when it starts with the token or fails the gate; otherwise it is returned with the `INCOMPLETE:` prefix.
- `CAP_NOTE` (`tool_agent.py:16`) is the one text sent to the answer call.

**Common mistakes:**
- Matching `one` in `_WORD`, which flags pronouns. Spot it in the unit table.
- Comparing the draft's figures to the evidence after the `INCOMPLETE:` prefix is added. Check the gate on the draft.
- Making the cap answer call when there is no evidence. Spot it by an answer call on the no-evidence path.

**Verify (not run in the reference):** from the learner folder, `python -m pytest tests/test_figure_words.py tests/test_figures.py tests/test_tool_agent.py -q`. Pass: the word tests and the three cap tests pass, and `test_figures.py` still passes.

**Known reference issues:** `1.25` in the cap test is assumed to be absent from the policy chunks the search returns. Check it on the first run; if the chunk is retrieved, pick another figure. Read statically.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. Why does an `INCOMPLETE:` answer still pass through the figure gate? Points: the draft is written from partial evidence, so its figures are the risk. The gate is the only check that the draft does not invent a number.
2. What does the cap branch do when there is no evidence? Points: it abstains with no model call, so the answer call is skipped.
3. Which two checks decide between an abstention and an `INCOMPLETE:` answer? Points: the draft's abstain prefix, and the figure gate on the draft.

</details>

**Done when:** the word tests and the three cap tests pass, and the learner can point at the cap branch and the gate line.

### Stage 14.2: Reranker interface with a fake cross-encoder

**Goal:** `CrossEncoderReranker` ranks chunks with a local scorer and makes no LLM call, and pattern 10 takes a `reranker` argument that replaces the LLM rerank call.

**Files the learner creates or edits:** `app/retrieval/reranker.py` (`Reranker`, `CrossEncoderReranker`), `app/patterns/rerank_answer.py` (the `reranker` argument). Copy `code/tests/test_cross_encoder.py` unchanged.

**Reference:** `code/app/retrieval/reranker.py:17-18` (`Reranker`), `:21-34` (`CrossEncoderReranker.rank`). `code/app/patterns/rerank_answer.py:17-27`.

**Concepts to look up:** `typing.Protocol`, a callable scorer, `sorted` on tuples (`(-score, position)`), a length check before sorting, the `for ... else` clause not needed here.

**Concept questions before coding:**
1. Why is the scorer's output count checked before any sort?
2. Why does the reranker return `top_n` chunks and not the full sorted list?
3. Why does the test use a fake cross-encoder instead of a real model?

<details><summary>Answer key (tutor only)</summary>

1. A scorer that returns a different number of scores from the pairs cannot be matched to the chunks. Sorting would attach scores to the wrong chunks, so the length check fails at the cause.
2. The answer step sees only the kept chunks, so the pattern never answers from the whole pool (Stage 8.2).
3. A fake scorer stands in for the model, so the offline suite needs no model download and no network (the offline rule in the phase header).

</details>

**Pseudocode:**
1. `CrossEncoderReranker.rank`: check `top_n`; score every (question, chunk text) pair with the scorer; check the count; sort by minus score, then position; keep `top_n`.
2. Pattern 10: when a reranker is given, use it; the LLM rerank call is skipped.

**Learner writes:**
- [ ] `Reranker` and `CrossEncoderReranker`.
- [ ] The `reranker` argument in `rerank_answer.py`.

**Review checklist (tutor):**
- `CrossEncoderReranker` never calls a model.
- `top_n` is checked before any scoring.
- The scorer's output count is checked before any sort.
- The sort key is minus score, then position.
- With a reranker given, pattern 10 makes no LLM rerank call.

**Common mistakes:**
- Returning a partial list when the scorer returns the wrong count. Spot it in the length check.
- Calling the LLM rerank when a reranker is passed. Spot it by a `rerank(` call still on that path.

**Verify:** from the learner folder, `python -m pytest tests/test_cross_encoder.py tests/test_rerank.py -q`. Pass: the cross-encoder tests pass, and the old pattern 10 test still shows one rerank call and two answer contexts.

**Known reference issues:** none listed for the interface. The offline test uses a fake scorer, so no model is downloaded. The real cross-encoder is read statically only.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does a cross-encoder give that the LLM reranker does not? Points: a score per (question, chunk) pair from a small local model, with no LLM call and a fixed output count. The price is a model download and a latency that is not measured.
2. Why does pattern 10 skip the LLM rerank call when a reranker is given? Points: the reranker replaces that call, so the reranker's cost takes its place.
3. Why does a wrong scorer count stop the ranking instead of returning a partial list? Points: a partial list would look like a normal ranking, so the mismatch would be hidden.

</details>

**Done when:** `test_cross_encoder.py` and `test_rerank.py` pass, and the learner can say why `CrossEncoderReranker` makes no model call.

### Phase 14 end

- **Evidence Ledger prompt:** *Ran & Passed* (nothing: this pass ran no tests), *Read statically* (the word table, the cap branch and the reranker interface), *Untested* (everything in Phase 14, the live cross-encoder, judge calibration and the Tavily shape).
- **Four senior interview questions:**
  1. Your agent hit its step cap. What does the user see, and why? <details><summary>Answer hint</summary>A labelled incomplete answer only if every figure is in the evidence, else an abstention. The figure gate is the condition, not the count.</details>
  2. How do you check a number the model wrote as "two" against a source that says "2"? <details><summary>Answer hint</summary>Parse both into one value type (Decimal), and compare values, not strings.</details>
  3. When is a cross-encoder better than an LLM reranker? <details><summary>Answer hint</summary>When the pool is large, the latency budget is tight, and a local model can score pairs. An LLM reranker is better when the judgment needs reasoning across the whole list.</details>
  4. What would make you trust a judge's score? <details><summary>Answer hint</summary>A fixed labelled set, a pinned judge version, and agreement with human grades on a sample. Until then the score is a number, not a gate.</details>

## Phase 15: 28 Nov build pass: judge calibration (offline harness)

One line: the judges are compared with ten hand labels on a fixed set, so the harness and the judges can be measured offline. Done when: `pytest -q` passes `tests/test_calibration.py` and the existing triad tests. The live judge run stays Stage 10.2.

### Stage 15.1: The labelled set and its loader

**Goal:** `load_calibration` reads the ten items, refuses a set under `MIN_ITEMS`, and refuses an item with no label for a judge.

**Files the learner creates or edits:** `tests/fixtures/calibration/judge_calibration.json` (reference data, copy it), `app/evaluation/calibration.py` (new: `MIN_ITEMS`, `CalibrationItem`, `load_calibration`), `tests/test_calibration.py` (new: the fixture check and the loader tests).

**Reference:** `code/app/evaluation/calibration.py:15` (`MIN_ITEMS`), `:19-25` (`CalibrationItem`), `:27-37` (`load_calibration`). `code/tests/fixtures/calibration/judge_calibration.json` (items cal-01 to cal-10).

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `getattr` on a dataclass, `tmp_path`, `set` comparison for label keys.

**Concept questions before coding:**
1. Why does `load_calibration` refuse fewer than `MIN_ITEMS` items?
2. Why must every item carry a label for every judge?
3. Why keep the labels in a fixture file and not in the test code?

<details><summary>Answer key (tutor only)</summary>

1. A set that small cannot support an agreement figure. Failing at load time stops a misleading number before the harness runs.
2. A judge with no label has nothing to agree with. The gap is caught at load time, not as a short count later.
3. The labels are the ground truth. Keeping them in a file means the harness reads them, and the judges' output is never used as a label (see Stage 15.2, common mistakes).

</details>

**Pseudocode:**
1. `load_calibration(path)`: read `items`; refuse fewer than `MIN_ITEMS`; build a `CalibrationItem` for each; refuse any item without a label for each judge.
2. In the fixture test, read the file and check that every judge has at least one pass label and at least one fail label.
3. In `tests/test_calibration.py`, add a test that writes a short file to `tmp_path` and checks that `load_calibration` refuses it.

**Learner writes:**
1. `MIN_ITEMS`, `CalibrationItem` (a frozen dataclass) and `load_calibration` in `app/evaluation/calibration.py`.
2. Copy the fixture.
3. `tests/test_calibration.py` with the fixture check and the loader refusal tests.

**Review checklist (tutor):**
- The loader refuses a set under `MIN_ITEMS`, and it uses the constant, not a literal ten.
- An item with a missing judge label is refused.
- The fixture has both pass and fail labels for every judge (the first test checks this).
- `CalibrationItem` is a `frozen=True` dataclass.

**Common mistakes:**
- Hard-coding ten in the loader. Spot it by a literal `10` in `calibration.py`.
- Accepting an item with a missing judge key. Spot it by a loader that never checks the judge keys.

**Verify:** from the learner folder, `python -m pytest tests/test_calibration.py -q` passes the loader tests written in this stage. The agreement test comes in Stage 15.2.

**Known reference issues:** the labels are hand-written for the harness, not a live human study (DESIGN section 12, item 1).

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. A set has nine items. What does the loader do, and why? Points: it refuses the set at load time, because it is under `MIN_ITEMS`.
2. Where do the labels come from? Points: the fixture file, written by a person. The judges never supply them.
3. What does the fixture check look for? Points: every judge has at least one pass label and one fail label, so the agreement can show both outcomes.

</details>

**Done when:** the loader tests and the fixture check pass offline.

### Stage 15.2: The agreement harness

**Goal:** `judge_agreement` runs the triad on each item and reports, per judge, the share of items where the judge's pass or fail matches the human label.

**Files the learner creates or edits:** `app/evaluation/calibration.py` (add `judge_agreement`), `tests/test_calibration.py` (add the agreement test with scripted judges).

**Reference:** `code/app/evaluation/calibration.py:40-48` (`judge_agreement`). `code/tests/test_calibration.py:16-29` (`reply`, `model_for`, and the scripted judges by label).

**Concepts to look up:** `evaluate_triad` (Stage 7.1), `pytest.approx`, a threshold that a score must reach (`>=`).

**Concept questions before coding:**
1. Why compare pass or fail and not the raw score?
2. What does 100 percent agreement on this set prove?

<details><summary>Answer key (tutor only)</summary>

1. Humans grade at a threshold, and the triad passes or fails at a threshold. Agreement on the side of the threshold is the question the triad answers. A raw score gap of 0.1 near the line does not change a decision.
2. It proves that the harness and the scripted judges agree with the labels. It does not show that a live model agrees. Ten items are too few for a claim about a live judge.

</details>

**Pseudocode:**
1. `judge_agreement(items, model)`: for each item, run `evaluate_triad`; a judge passes when its score is at or above its threshold; count the matches; divide by the item count.
2. In the test, build a scripted model per judge tag: score 0.9 for a label of pass, 0.3 for fail; flip positions to test disagreement.

**Learner writes:**
1. `judge_agreement` in `app/evaluation/calibration.py`.
2. The scripted-judge agreement test in `tests/test_calibration.py`.

**Review checklist (tutor):**
- The threshold test uses `>=`, the same rule as `aggregate` in `triad.py`.
- `judge_agreement` divides by `len(items)`, not by a hard-coded ten.
- The unreadable-output test expects a fail: `0.0` is below every threshold.
- The labels come from the file, and `model_for` never reads a judge's score as a label.

**Common mistakes:**
- Using `>` instead of `>=` at the threshold. Spot it in a score of exactly 0.7 for context relevance.
- Counting the judges' own scores as the labels. Spot it in the reasoning of `model_for`: the labels come from the file.

**Verify:** from the learner folder, `python -m pytest -q tests/test_calibration.py tests/test_triad.py`. Pass: all green.

**Known reference issues:** the same model family judges the answers (DESIGN section 12, item 1). Calibrate before trusting a pass rate.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. A judge agrees on 9 of 10 items. What does that tell you, and what does it not? Points: 90 percent on ten items is a small sample; it shows the judge is not random on this set.
2. Why does an unreadable judge reply count as a fail in the agreement? Points: the triad fails closed, so that is what the pipeline does; the calibration must match the pipeline.
3. What would a bigger set need? Points: more items per judge, labels from more than one person, and a record of who labelled what.

</details>

**Done when:** the calibration and triad tests pass offline, and the agreement numbers in the test match the labels.

### Phase 15 end

- **Evidence Ledger prompt:** *Ran & Passed*: the calibration tests and the triad tests. *Read statically*: the fixture labels against the thresholds in `triad.py`. *Untested*: a live judge against the same labels (Stage 10.2).

<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why calibrate a judge before you trust its pass rate? Hint: a judge that is always lenient passes everything; agreement with labels is what makes the number mean something.
2. What does a labelled set of ten prove, and what would you need before quoting it? Hint: sample size, label quality, and a second labeller.
3. Why should the judge fail closed? Hint: an unreadable reply that passes would hide a broken judge.
4. How do you keep the judge and the answerer from being the same model family? Hint: a different deployment for the judge, and a record of the choice in an ADR.

</details>
