# P12 Agentic RAG for finance compliance: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Read a stage's "Known reference issues" before the learner starts it, because several reference traps are about import order, not logic.

Setup (once, before Stage 0.1): create `excersices/Capstone-Practice/p12-agentic-rag-finance/` (it does not exist yet). The learner runs `python -m venv .venv`, activates it, and runs `pip install -r requirements.txt` there. The tutor never reads `.env` or `.env.txt`. The learner keeps keys in `.env`, and the tutor never prints them.

Learner folder: `excersices/Capstone-Practice/p12-agentic-rag-finance/`. Reference: `excersices/AWS-Capstone-Projects/p12-agentic-rag-finance/code/`. Paths in "Files" are relative to the learner folder. Paths in "Reference" are relative to the project folder.

Offline tests need no keys and no network. Live runs belong to Phase 8 only. Run every verify command from the learner folder.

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

**Reference:** `code/app/config.py:1-15` (constants), `code/app/schemas.py:6-10` (Document), `:13-18` (Chunk), `:21-23` (RetrievedChunk), `:26-42` (Result, with `citations_valid` at `:39-42`), `:45-50` (QuestionCase).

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
1. In `config.py`, write one constant per cap and threshold: `ABSTAIN_TOKEN`, `CHUNK_MAX_CHARS`, `RETRIEVAL_K`, `CANDIDATE_POOL`, `RRF_K`, `MAX_QUERIES`, `MAX_HOPS`, `MAX_ATTEMPTS`, `MIN_RELEVANT`, `WEB_K`, `MAX_REVISIONS`.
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
- The `Chunk.chunk_id` comment names both shapes: `<doc_id>#<n>` and `web:<n>`.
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
2. What does `QuestionCase.expected_doc_ids` drive later? Points: Recall@k in Phase 8.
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
2. Why keep `expected_doc_ids` in the question file? Points: it is the labelled truth for Recall@k in Phase 8.
3. Why strip the body before chunking? Points: blank edges would make an empty first chunk or a chunk with only a newline.

</details>

**Done when:** the manual check prints `8 8` and the case id.

### Stage 0.3: Scripted model, fakes and test harness

**Goal:** a `ScriptedChatModel` that answers by the `[[TASK: name]]` tag, a `conftest.py` with the first fixtures, and the pytest settings.

**Files the learner creates or edits:** `app/llm/__init__.py` (one-line docstring), `app/llm/prompts.py` (only `TASK_TAG`, `TASK_PATTERN` and `tagged` for now), `tests/fakes.py` (`ScriptedChatModel` and `DEFAULT_RESPONSES` now; `HashingEmbeddings` in Stage 1.3; `FakeWebSearch` in Stage 5.2), `tests/conftest.py` (fixtures `docs`, `case`, `model` now; `retriever` in Stage 1.3; `web` in Stage 5.2), `pytest.ini`, `requirements.txt`.

**Reference:** `code/app/llm/prompts.py:8-13` (tag, pattern and `tagged`). `code/tests/fakes.py:1-18` (imports and `UNSUPPORTED` at line 17), `:20-51` (`ScriptedChatModel`), `:96-115` (`DEFAULT_RESPONSES`). `code/tests/conftest.py:1-38`. `code/pytest.ini:1-3`. `code/requirements.txt:1-7`.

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
- `code/tests/conftest.py:9-10` imports `build_retriever` and `FakeWebSearch` at the top. Copying that file as it is breaks every test until Stages 1.3 and 5.2 add those names. The staged `conftest.py` above avoids this.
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

**Reference:** `code/app/retrieval/base.py:9-20` (`ChunkStore`), `:23-28` (`Retriever`). `code/app/retrieval/bm25.py:6` (`_TOKEN`), `:9-10` (`tokenize`), `:13-28` (`BM25Index.__init__`), `:30-45` (`scores`). `code/app/retrieval/store.py:10-13` (`_cosine`), `:16-18` (`_top_k`), `:21-25` (init), `:27-39` (`add`), `:41-44` (`_allowed`), `:46-53` (`keyword_search`), `:55-59` (`vector_search`), `:61-62` (`domains`).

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
- `scores` skips zero term frequencies (`bm25.py:37-38`).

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

### Stage 1.3: RRF fusion, hybrid retriever and build

**Goal:** `build_retriever` chunks, embeds and stores the corpus. `HybridRetriever.retrieve` fuses the BM25 and cosine ranks with RRF and returns `RetrievedChunk`s. `tests/test_retrieval.py` passes.

**Files the learner creates or edits:** `app/retrieval/hybrid.py`, `app/retrieval/build.py`, `tests/fakes.py` (add `HashingEmbeddings`), `tests/conftest.py` (add the `retriever` fixture), `tests/test_retrieval.py` (copy the reference as the acceptance spec, or write equivalents first and compare).

**Reference:** `code/app/retrieval/hybrid.py:10-16` (`rrf_fuse`), `:19-26` (class init and `domains`), `:28-44` (`retrieve`). `code/app/retrieval/build.py:12-21` (`build_retriever`). `code/tests/fakes.py:54-70` (`HashingEmbeddings`). `code/tests/conftest.py:25-28` (`retriever` fixture). Tests: `code/tests/test_retrieval.py:20-24`, `:27-30`, `:33-34`, `:37-41`, `:44-47`, `:50-55`, `:58-61`.

**Concepts to look up:** `langchain_core.embeddings.Embeddings`, `embed_documents`, `embed_query`, `langchain_core.embeddings.DeterministicFakeEmbedding(size=...)`, the RRF term `1 / (k + rank)`, `dict.get`, `sorted` with a negated key.

**Concept questions before coding:**
1. Why does RRF use ranks, not scores?
2. With k = 60, how much does rank 1 beat rank 2 by?
3. Why take a pool of 10 candidates from each signal before fusing?

<details><summary>Answer key (tutor only)</summary>

1. BM25 and cosine are on different scales, and the BM25 scale changes with each query (ADR-001).
2. 1/61 minus 1/62, about 0.00026. The top rank is damped, so the gap is small.
3. A chunk ranked lower by one signal can still reach the top if the other signal ranks it high. The pool is `max(pool, k)`.

</details>

**Pseudocode:**
1. `rrf_fuse(rankings, k)`: for each ranking, enumerate from rank 1. Add `1 / (k + rank)` to each item's score.
2. `HybridRetriever.__init__`: keep the store, the embeddings and the pool size.
3. `retrieve`: reject `k < 1`. Set `pool = max(self._pool, k)`. Get keyword hits from the store. Embed the query once. Get vector hits from the store. Build a `by_id` map from both lists. Fuse the two id rankings. Sort by `(-score, chunk_id)`, cut to k, and wrap each as `RetrievedChunk`.
4. `build_retriever`: chunk the documents. Raise if there are no chunks. Embed all chunk texts in one call. Create a store, add the chunks and vectors, and return a `HybridRetriever`.

**Learner writes:**
1. `rrf_fuse(rankings: list[list[str]], k: int = RRF_K) -> dict[str, float]`.
2. `class HybridRetriever` with `domains()` and `retrieve(query, k, domains)`.
3. `build_retriever(docs, embeddings, max_chars) -> HybridRetriever`.
4. `HashingEmbeddings` in `tests/fakes.py`. The `retriever` fixture in `tests/conftest.py`.

**Review checklist (tutor):**
- Rank starts at 1 (`enumerate(..., start=1)`, `hybrid.py:14`). Starting at 0 gives the top item `1/60`.
- `pool = max(self._pool, k)` (`:33`).
- The query is embedded once (`:35`).
- The sort key is `(-score, chunk_id)` (`:43`).
- `build_retriever` raises `no chunks to index` (`build.py:16-17`).
- Embeddings get the chunk text, not the title (`build.py:18`).

**Common mistakes:**
- Zero-based rank. Spot it by `enumerate(ranking)` with no start value.
- The domain filter passed to one signal only. Spot it by a vector search call with no `domains` argument.
- Returning plain `Chunk`s and dropping the scores.
- Embedding the query once per signal. That doubles the embedding calls.

**Verify:** `python -m pytest tests/test_retrieval.py tests/test_ingest.py -q` prints `14 passed` (7 in each file).

**Known reference issues:**
- `code/tests/test_retrieval.py:27-30`: the first assertion compares two items that tie by construction, so it does not show that agreement wins. The second assertion does the real check. The test name claims more than the test does.
- `code/tests/fakes.py:54-70` (`HashingEmbeddings`) is test plumbing. Its word-count vectors are why the hybrid top-hit test passes, and the live embedding model shares none of that.
- `DeterministicFakeEmbedding` in `langchain_core.embeddings` (`conftest.py:6`, `test_retrieval.py:4`) is on the "Verify on first install" list. Check it on the installed version.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does RRF give up compared with a weighted sum? Points: score magnitude; ADR-001 consequence.
2. Why does one query embedding per search matter? Points: one embedding call per search; latency is roughly 1.5 s per model call (DESIGN section 11).
3. Why must the domain filter reach both signals? Points: otherwise one signal brings out-of-scope chunks into the fusion.

</details>

**Done when:** `test_retrieval.py` and `test_ingest.py` pass, 14 tests in all.

### Phase 1 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (14 tests in `test_ingest.py` and `test_retrieval.py`), *Read statically* (the RRF and hybrid code), and *Untested* (live embeddings, `DeterministicFakeEmbedding` on the installed version, and pgvector, which is out of scope).

<details><summary>Senior interview questions (answer hints)</summary>

1. Why RRF instead of a weighted sum? Hint: DESIGN section 13.1. Ranks only, so no per-corpus tuning; you give up score magnitude.
2. How would you swap the in-memory store for pgvector without touching the patterns? Hint: the `ChunkStore` Protocol keeps the same methods; the domain filter becomes a SQL `WHERE`.
3. Why does the domain filter run before ranking? Hint: a post-filter returns fewer than k and can drop the correct policy.
4. What would you measure to choose between BM25, vectors and hybrid? Hint: Recall@k per signal on a labelled set (Phase 8). Trip Buddy's `eval_rag.py` ran the same idea.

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

**Reference:** `code/app/patterns/common.py:15` (`_CITATION`), `:18-19` (`is_abstention`), `:22-27` (`extract_citations`), `:30-33` (`find_unknown_citations`), `:36-43` (`dedupe`), `:46-48` (`usable_queries`), `:51-98` (`Run`: `:52-60` init, `:62-63` note, `:65-67` ask, `:69-73` ask_json, `:75-82` search, `:84-98` finish). `code/app/patterns/naive.py:13-17`.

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
4. `app/patterns/__init__.py`: a registry holding only `"1-naive": naive.answer`, and a `run_pattern` that calls it. Each later phase adds one entry and one import.

**Review checklist (tutor):**
- `ask` increments `llm_calls` before the call (`common.py:66`).
- `search` adds the note `search[<scope>] <query> -> [ids]` (`common.py:80-81`). The Phase 3 test looks for `search[all]`.
- `finish` checks unknown citations against the `chunks` it was given (`common.py:91`).
- `abstained` comes from `is_abstention` (`common.py:97`).
- `naive.py` has no loop.
- `_CITATION` matches `doc#n` and `web:\d+` (`common.py:15`).

**Common mistakes:**
- Checking unknown citations against every retrieved chunk, not the context. Spot it by the list `finish` receives.
- `is_abstention` using `in` instead of `startswith`. An answer that merely mentions the token counts as an abstention.
- `extract_citations` keeping duplicates. The test expects first-seen order with no repeats.
- Counting search calls inside `ask`. Counts then mix model calls with retrieval calls.

**Verify:** `python -m pytest tests/test_json_and_citations.py "tests/test_patterns.py::test_pattern_returns_a_result_on_the_fixture[1-naive]" -q` prints `5 passed` (4 JSON and citation tests, plus the naive case).

**Known reference issues:**
- `code/app/patterns/__init__.py:7` imports all eight pattern modules, and every `from app.patterns.common import ...` runs that file first. Until every module exists, the learner's `__init__.py` must import only the modules it has. Add one import and one registry entry per pattern as each phase lands. The test `test_patterns.py:7` imports `PATTERNS` and will show only the registered patterns until Phase 6. This is an import-order trap, not a logic bug.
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

1. Why keep a naive baseline? Hint: every other pattern must beat it on Recall, calls and latency (PHASES P8).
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

**Reference:** `code/app/patterns/multihop.py:12-13` (`PATTERN`, `HOP_K`), `:16-31` (`answer`). `code/app/llm/prompts.py:58-64` (`decompose_prompt`). Acceptance test: `code/tests/test_patterns.py:49-53`.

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
2. `multihop.answer(question, retriever, model) -> Result` with `PATTERN = "4-multihop"` and `HOP_K = 2`.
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

**Known reference issues:** `code/app/patterns/multihop.py:13` sets `HOP_K = 2` locally, not in `config.py`. ADR-004 says caps live in `config.py`. `HOP_K` is a retrieval size, not a loop cap, so this is a minor inconsistency to raise with the learner.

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
- `code/app/web/search.py:44` puts the URL into `Chunk.doc_id`, but `code/app/schemas.py:14` defines `doc_id` as the file stem. Pick one meaning and fix the other.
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

### Stage 6.1: Pattern 8, planner, researcher, writer and checker

**Goal:** plan up to `MAX_QUERIES` steps and search each. Draft the answer. Check up to `MAX_REVISIONS + 1` times, revise at most `MAX_REVISIONS` times, and abstain if the draft is still not approved.

**Files the learner creates or edits:** `app/llm/prompts.py` (add `plan_prompt`, `check_prompt`, `revise_prompt`), `app/patterns/planner_checker.py`, `app/patterns/__init__.py` (add `8-planner-checker`, its import, and the full eight-entry registry in order).

**Reference:** `code/app/patterns/planner_checker.py:16-40` (`answer`), `:18-19` (planner), `:23-25` (researcher), `:27-29` (writer and abstain shortcut), `:30-39` (checker loop), `:40` (final abstain). `code/app/llm/prompts.py:104-128`. `code/app/llm/outputs.py:24-26` (`Check`). Acceptance tests: `code/tests/test_patterns.py:56-61` (the `8-planner-checker` case) and `:64-70`.

**Concepts to look up:** `range(MAX_REVISIONS + 1)`, early return, role-as-function design, `Check`, `is_abstention` on a draft.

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
1. `plan = ask_json(plan_prompt(question, MAX_QUERIES), QueryList)`. `steps = usable_queries(...)`. If empty, add a note and use `[question]`.
2. For each step: `pooled.extend(run.search(step))`.
3. `chunks = dedupe(pooled)`. `draft = ask(answer_prompt(question, chunks))`.
4. If `is_abstention(draft)`: finish with the draft.
5. For `revision` in `range(MAX_REVISIONS + 1)`: `check = ask_json(check_prompt(...), Check)`. `approved = check is not None and check.approved`. Add a note. If approved, finish with the draft. If `revision == MAX_REVISIONS`, break. Take the issues from the check, or a fixed phrase if it is `None`. `draft = ask(revise_prompt(...))`.
6. Finish with the abstain text that starts with `ABSTAIN_TOKEN`.

**Learner writes:**
1. `plan_prompt(question, max_steps)` (tag `plan`), `check_prompt(question, draft, chunks)` (tag `check`) and `revise_prompt(question, draft, issues, chunks)` (tag `revise`).
2. `planner_checker.answer(question, retriever, model) -> Result` with `PATTERN = "8-planner-checker"`.
3. The registry with all eight entries, in the order the test lists them, and an import for each pattern module.

**Review checklist (tutor):**
- The planner is capped (`planner_checker.py:19`).
- The abstaining draft returns early (`:28-29`).
- The check runs `MAX_REVISIONS + 1` times (`:30`). Revise runs `MAX_REVISIONS` times.
- The loop breaks before the last revision (`:36-37`).
- The abstain text starts with `ABSTAIN_TOKEN` (`:40`).
- The registry key order matches `test_registry_holds_the_eight_patterns_in_order`.

**Common mistakes:**
- One check and no revision. The test asserts two checks and one revise.
- A revise after the last check. The revise call is wasted.
- Forgetting `chunks` in `revise_prompt`. The reviser then has no context.

**Verify:** `python -m pytest tests/test_patterns.py -q` passes every case, including the registry order, the checker test and both cap tests. Then `python -m pytest -q` runs the offline suite for Phases 0 to 6.

**Known reference issues:** `code/app/patterns/planner_checker.py:38-39` does not check a revised draft for abstention before the next check. The next check handles it. Ask the learner whether that is enough.

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What is the worst-case model call count for pattern 8? Points: plan 1, draft 1, checks 2, revise 1, which is 5 (DESIGN section 11).
2. What does a planner give that one search does not? Points: coverage of a multi-part question across several policies.
3. What does an abstention look like in the trace? Points: the checker's refusal is noted, so the analyst sees "did not approve".

</details>

**Done when:** the whole `tests/test_patterns.py` file passes.

### Phase 6 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (`tests/test_patterns.py`, all cases), *Read statically* (the checker's semantics), and *Untested* (live planner and checker quality).

<details><summary>Senior interview questions (answer hints)</summary>

1. Are plain functions better than an agent framework for these roles? Hint: fewer moving parts, one `Run` for the trace, and the calls are easy to count.
2. What does a checker add over a single draft, and what does it cost? Hint: an independent pass over the claims, at a cost of two extra calls per attempt (DESIGN section 11).
3. How would you tell the checker is too strict? Hint: the abstention rate on answerable questions in Phase 8.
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

### Stage 7.2: Citation gate, model helpers and the CLI

**Goal:** a failed citation gate fails the verdict even when the judges pass. The model helpers fail fast on missing settings. The CLI runs all eight patterns and prints the table.

**Files the learner creates or edits:** `app/evaluation/triad.py` (add `verdict`), `app/core/__init__.py` (docstring), `app/core/llminfo.py`, `app/cli.py`, `tests/test_citation_gate.py` (copy the reference as the acceptance spec, or write equivalents first and compare).

**Reference:** `code/app/evaluation/triad.py:77-79` (`verdict`). `code/app/core/llminfo.py:9` (`load_dotenv`), `:12-13` (`_env`), `:16-28` (`get_llm`), `:31-32` (`enquire_llm`), `:35-47` (`get_embeddings`). `code/app/cli.py:14` (`FIXTURES`), `:17-45` (`main`), `:24-28` (wiring), `:31-44` (loop), `:33` (`aggregate`). Acceptance tests: `code/tests/test_citation_gate.py:12-81`.

**Concepts to look up:** `argparse.ArgumentParser`, `Path(__file__).resolve()`, tuple concatenation, `langchain_anthropic.ChatAnthropic`, `langchain_openai.AzureOpenAIEmbeddings`, `python-dotenv` `load_dotenv`, `str.removesuffix`, `raise SystemExit`.

**Concept questions before coding:**
1. Why does the citation gate check presence, and what does it not prove?
2. Why build the web tool before any model call in the CLI?
3. The judge uses the same deployment as the answerer (`cli.py:28`). What is the fix?

<details><summary>Answer key (tutor only)</summary>

1. It proves the cited id is in the context. It does not prove the chunk supports the claim. The groundedness judge scores support (DESIGN section 8).
2. A missing `TAVILY_API_KEY` then stops the run before any model call is spent (ADR-003, consequence 5).
3. Use a second deployment for the judge, or record the bias in the retro (DESIGN section 12.1).

</details>

**Pseudocode:**
1. `verdict(result, report)`: the failed judge names, then `"citations"` if `result.citations_valid` is false.
2. `llminfo._env`: read and strip the variable. `get_llm`: raise `ValueError` if the endpoint, model name or key is missing. The error names the variables and never their values. Strip any `/v1/messages` suffix from the endpoint. Return `ChatAnthropic` with `max_tokens` and `temperature=0`. `get_embeddings` follows the same pattern with `AzureOpenAIEmbeddings`, and passes `dimensions=dim`.
3. `cli.main(argv)`: parse `--policies`, `--question` and `--dim`. Load the question. Build the retriever. Create `TavilyWebSearch.from_env()` first, then the chat model and the judge model.
4. For each pattern name: `run_pattern`. Score with `evaluate_triad` and `aggregate`. Count the key facts with a lowercase substring check. Print one line with the llm, search, web and abstain counts, the key facts and the triad result. Print unknown citations if there are any. Print the answer.
5. Return `0`. Guard the script entry with `if __name__ == "__main__"`.

**Learner writes:**
1. `verdict(result, report) -> tuple[str, ...]`.
2. `app/core/llminfo.py` with `_env`, `get_llm`, `enquire_llm` and `get_embeddings`. The environment names are in the reference code (`AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`, `TAVILY_API_KEY`). The learner sets the values in `.env`. The tutor does not open `.env`.
3. `app/cli.py` with `main(argv)` and the `__main__` guard.

**Review checklist (tutor):**
- `verdict` appends `"citations"` last, and only when `citations_valid` is false (`triad.py:79`).
- `llminfo` error messages name variables and never print values (`llminfo.py:21` and `:40`).
- The CLI builds `TavilyWebSearch` before `get_llm` (`cli.py:26-27`).
- `FIXTURES` resolves from the file location (`cli.py:14`).
- The key-fact check is case-insensitive (`cli.py:34`).
- No `try` or `except` hides a failing pattern. A provider error should exit non-zero (DESIGN section 9).

**Common mistakes:**
- Printing an environment value in an error or in the table. Spot it in f-strings that include `os.getenv` output.
- `verdict` returning a list where the test compares to a tuple (`test_citation_gate.py:80-81`).
- Creating the chat model before the web tool, so a missing Tavily key spends model calls first.
- Passing the judge the answer but not the contexts. `evaluate_triad` needs both (`triad.py:62-67`).

**Verify:** offline only: `python -m pytest tests/test_citation_gate.py tests/test_triad.py -q` prints `15 passed` (9 gate tests and 6 triad tests). Do not run `python -m app.cli` yet. It needs the learner's own `.env` and live services, which belong to Phase 8.

**Known reference issues:**
- `code/app/cli.py:28` uses the same chat model to judge as to answer. DESIGN section 12.1 flags this. Fix it in the learner's version with a second deployment, or record it in the retro.
- `code/app/core/llminfo.py:17` strips `/v1/messages` and passes the result as `base_url` to `ChatAnthropic` (`llminfo.py:22-25`). Whether Azure AI Foundry accepts that base URL for `ChatAnthropic` is untested, and it is not on the README verify list. Add it to the first live check.
- `code/app/core/llminfo.py:46` passes `dimensions=dim` to `AzureOpenAIEmbeddings`. That parameter fits text-embedding-3 style deployments. Check it against the learner's deployment.
- The live CLI has never run (`code/README.md` "Not tested").

**Recall questions after the stage:**

<details><summary>Answer key (tutor only)</summary>

1. What does `verdict` return for a pattern whose judges fail and whose citation is invented? Points: the failed judge names in `JUDGES` order, then `"citations"` last.
2. Why count key facts by substring and not with a model? Points: it is deterministic and cheap. The known limit is wording: a correct answer phrased differently scores zero.
3. What must never appear in the printed table? Points: secret values, and anything from `.env`.

</details>

**Done when:** the 15 offline tests pass, and the learner can explain why the CLI waits for Phase 8.

### Phase 7 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (15 offline tests), *Read statically* (the CLI and the model helpers), and *Untested* (the live CLI, Azure, and the judge's bias).

<details><summary>Senior interview questions (answer hints)</summary>

1. Why both a triad and a citation gate? Hint: the judges score support, the gate scores presence. Both fail closed.
2. How do you calibrate the judges? Hint: hand-score 20 answers and record agreement (Phase 8; DESIGN section 10).
3. What does three judge calls per answer cost? Hint: DESIGN section 11. Price the tokens on the day, and never hard-code a price.
4. Why print every pattern instead of the best one? Hint: DESIGN section 1. Comparing cost and behaviour per pattern is the point of the project.

</details>

## Phase 8: Live measurement, ship and retro (extra)

Delivers: a labelled set of 20 answerable and 5 unanswerable questions, per-pattern metrics (Recall@4, triad pass rate, abstention accuracy, key-fact hits, calls, latency), judge calibration on 20 hand-scored answers, README run steps, and a retro with measured numbers.
Done when (PHASES.md): the metrics table holds measured values, not targets. Judge agreement is recorded. The retro lists what changed in the design.

### Stage 8.1: Labelled set and offline metric functions

**Goal:** a labelled set of 25 questions (20 answerable, 5 unanswerable) and pure-Python metric functions with offline tests.

**Files the learner creates or edits:** `data/labelled_questions.json` (25 items, outside `tests/` so it is not a test fixture), `app/evaluation/metrics.py`, `tests/test_metrics.py`.

**Reference:** none. The reference does not build this (DESIGN section 10, "Live (not built yet)"; PHASES P8 row). Use these as the shape to copy: `code/app/schemas.py:45-50` (`QuestionCase`), `code/app/ingest/loader.py:39-40` (`load_question`), `code/app/cli.py:31-44` (the per-pattern loop). DESIGN section 10 is at lines 182-186 of `docs/DESIGN.md`.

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

### Stage 8.2: Live run, judge calibration, ADR and retro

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
2. Compute the Stage 8.1 metrics per pattern. Fill the table with measured values only.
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
- The ChatAnthropic base URL on Azure Foundry is untested (see Stage 7.2).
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

### Phase 8 end

**Evidence Ledger prompt:** ask for *Ran & Passed* (the offline suite, the metrics tests and the live CLI run), *Read statically* (the code the live run did not exercise), and *Untested* (anything the live run did not cover, such as latency tails and judge bias beyond the calibration set).

<details><summary>Senior interview questions (answer hints)</summary>

1. What does abstention cost you, and how would you measure it? Hint: DESIGN section 13.3. Count false abstentions on the answerable set, and weigh them against the wrong answers that abstention prevents.
2. What would make you distrust a 90 percent triad pass rate? Hint: DESIGN section 13.2. A same-family judge, and no calibration against hand scores.
3. What can the labelled set not test? Hint: DESIGN section 13.4. It does not test prompt injection through web text, or whether a supported claim is actually right.
4. Your p95 for the slowest pattern is 12 s, against a 15 s target. What do you do next? Hint: count the calls on that path (pattern 8 makes five), then cut calls or run the chunk grades in parallel (DESIGN section 11, extra).

</details>
