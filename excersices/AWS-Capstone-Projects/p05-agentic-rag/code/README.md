# p05 agentic RAG (code)

An agent team in one LangGraph graph. It routes each question to the handbook, the web or a direct answer. It grades the retrieved passages with a second, smaller model, drafts claims with citations, checks them (deterministic check, then two LLM graders), and retries with a web widen. After 3 generation rounds it says it could not find the answer.

**Status:** written, not run. Design and phases: `../docs/DESIGN.md` and `../docs/PHASES.md`. Decisions: `../docs/adr/`. Site scope: `../docs/DESIGN.md` section "Scope from the site page".

## Layout

| Path | What it holds |
|---|---|
| `app/core/llminfo.py` | `get_llm()` (main brain), `get_fast_llm()` (per-passage grader), `enquire_llm()`, `get_embeddings()` (Azure). Provider from `LLM_PROVIDER`. Raise `ValueError` when config is missing. |
| `app/core/config.py` | `Settings`: loop cap, top k, coverage threshold, web results, `MAX_RPM`, `PDF_TOPIC`, `ANSWERS_LOG`, `DOC_PATH`, `DOC_URL`. Read from env with defaults. |
| `app/core/text.py` | Tokens, stop words, word forms (plural `s`, then `ing` or `ed`), term coverage. Pure Python. |
| `app/core/ratelimit.py` | `RateGate`: spaces model calls at `MAX_RPM` for one run. |
| `app/core/answers_log.py` | `append_answer()`: appends each question and reply to `ANSWERS_LOG`. Empty path turns it off. |
| `app/ingest/readers.py` | `PageReader` interface. `MarkdownPageReader` (fixture), `PypdfPageReader` (optional adapter). |
| `app/ingest/chunker.py` | One passage per paragraph, ids like `p2-c1`. A paragraph over 1,500 characters is cut into overlapping pieces. |
| `app/ingest/download.py` | `download_if_missing()`: fetches a PDF from `DOC_URL` once. |
| `app/ingest/ingest.py` | Read, chunk and load one document into a store. |
| `app/retrieval/` | `store.py` (`Passage`, `ChunkStore` protocol), `memory_store.py` (term-coverage ranking). |
| `app/tools/` | `web_search.py` (`WebSearch` protocol, `WebSearchError`), `tavily_search.py` (langchain-tavily adapter; `parse_tavily_rows` reads a list or a dict with `results`). |
| `app/graph/schemas.py` | Pydantic contracts for router, graders and draft. |
| `app/graph/parsing.py` | `parse_model`, plus `parse_route` (defaults to pdf) and `parse_grade` (defaults to no). |
| `app/graph/prompts.py` | Prompts, each with a `[role=...]` tag. `ask()` is the one model call: it waits at the gate and retries a 429. `fence()` wraps passages in tags. |
| `app/graph/citations.py` | `find_citation_problems`: no citation, unknown id, low term coverage. |
| `app/graph/nodes_route.py`, `nodes_web.py`, `nodes_answer.py` | The node functions. |
| `app/graph/build.py` | `build_agent_graph(deps)`: every edge and the loop cap. Start here to read the control flow. |
| `app/graph/runner.py` | `answer_question()` (validates, runs the graph, times it) and `journey_line()`. |
| `app/baseline.py` | `plain_rag()`: the plain RAG baseline, one model call, no router, no web. |
| `app/simulate.py` | No-key simulator: the real graph with rule-based replies (`RulesChatModel`) and a canned web result. |
| `app/cli.py` | `--simulate`, `--ping`, `--ask`, `--chat`, `--plain`. |
| `tests/` | Offline pytest. `helpers.py` (constants, reply builders), `scripted.py` (per-role model), `stubs.py` (web stub), `world.py` (the full graph). |
| `tests/fixtures/` | `ardenvale_handbook.md`: a FICTIONAL 3-page handbook. `web_results.json`: FICTIONAL web result. |
| `.gitignore` | Keeps `.env` and `answers_log.md` out of git. |

## Offline tests (no network, no `.env`, no model server)

Needs Python 3.10 or newer (the code uses `X | None` type hints).

```bash
cd code
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

What they cover:
- **Config:** defaults, env reading, empty means unset, bad limits fail at construction (`test_config.py`).
- **Model helpers:** provider switch, main and fast model names, missing config named (`test_llminfo.py`).
- **Ingest:** page ids, ranking, empty-document errors, long-paragraph splitting, download only when missing (`test_ingest.py`, `test_chunker.py`, `test_download.py`).
- **Rate gate and retries:** calls spaced at `60 / MAX_RPM`; a 429 retried twice with backoff; other errors raised at once (`test_ratelimit.py`, `test_ask.py`).
- **Routing:** handbook, web and direct paths, with exact node traces. An unreadable router answer goes to the handbook. The router rules name the configured topic. An empty or over-long question is rejected before any model call (`test_routing.py`).
- **Graders:** the document grader runs on the fast model, keeps the relevant passage and drops the rest. Unreadable grader output counts as "no" (`test_graders.py`).
- **Web fallback:** runs when the handbook has no matching passage, and when every graded passage is rejected. A failed web search counts as no results (`test_routing.py`, `test_loop.py`).
- **Citation check:** flags an unsupported claim, an invented citation id, and a claim with no citation (`test_citations.py`).
- **Injection:** a passage that closes its own tag or gives orders stays inside its block (`test_injection.py`).
- **Loop:** stops at the round cap (1, 2 and 3 rounds tested). Refuses without generating when no evidence exists. An unreadable draft is retried (`test_loop.py`).
- **Baseline, simulator, log:** the plain baseline makes one call or none; the simulator runs the real graph with no keys; the answers log appends or does nothing (`test_baseline.py`, `test_simulate.py`, `test_answers_log.py`).
- **Word forms:** "refunded" matches "refund", "reported" matches "report"; short words and "ss" endings stay whole (`tests/test_text.py`).
- **Web adapter:** the Tavily parser reads a list of result dicts and a dict with `results`; a failed call or an unknown shape raises `WebSearchError`. A stub tool stands in for langchain-tavily (`tests/test_tavily_parse.py`).

## Run it

Step 0, no keys at all:

```bash
python -m app.cli --simulate
```

Live, after you set up Ollama or Azure:

```bash
cp .env.example .env          # fill in the values; never commit .env
python -m app.cli --ping      # the model answers "ok"
python -m app.cli --ask "How much is overtime for a Mark II bike?"
python -m app.cli --ask "Who won the 1998 chess championship?"   # web fallback; needs TAVILY_API_KEY
python -m app.cli --ask "How much is overtime for a Mark II bike?" --plain   # plain RAG baseline
python -m app.cli --chat      # keep asking; the document loads once
```

The CLI builds the Tavily adapter at start, so it fails fast when `TAVILY_API_KEY` is missing, even for a handbook question. Each answer ends with a journey line, for example `route=pdf relevant=yes grounded=yes rounds=1 time=3.2s`, and is appended to `answers_log.md` unless `ANSWERS_LOG` is empty.

For the real paper (site setup), set `DOC_PATH=data/attention_is_all_you_need.pdf`, `DOC_URL=https://arxiv.org/pdf/1706.03762` and `PDF_TOPIC` to one line about it. The PDF path needs `pypdf` and is not tested offline.

Variables (names only, see `.env.example`): `LLM_PROVIDER`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_FAST_MODEL`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_HAIKU_FAST_MODEL_NAME`, `AZURE_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`, `TAVILY_API_KEY`, `DOC_PATH`, `DOC_URL`, `PDF_TOPIC`, `AGENT_MAX_ROUNDS`, `AGENT_TOP_K`, `AGENT_MIN_COVERAGE`, `WEB_MAX_RESULTS`, `MAX_RPM`, `ANSWERS_LOG`.

## Not tested

- `app/cli.py` (you run it by hand). `app/simulate.py` is tested through `simulate()` only.
- `TavilyWebSearch` against the live service. The parser is tested with stubs in both shapes; confirm which shape `langchain-tavily` returns on the first live run.
- `PypdfPageReader` and `download_if_missing` on a real PDF. Scanned PDFs have no text, so the ingest step raises "no text found".
- Live `ChatOllama` and `ChatAnthropic` calls, the 429 path against a real provider, and `get_embeddings` against Azure.
- There is no UI (no Gradio, Streamlit or React screen), so nothing to test there.

## Known gaps (stated, not hidden)

- **Keyword retrieval:** word forms are matched by suffix stripping (plural `s`, then `ing` or `ed`). Irregular forms and synonyms still miss: "charged" does not match "charge", and "cancel" does not match "cancellation". The fix is embeddings (a later phase), and the eval in phase 8 measures the gap.
- **Thinking models:** a reasoning model such as deepseek-r1 can spend the whole `max_tokens` budget on its thinking. The output is then cut off, and the grader fails closed. Raise `max_tokens` for local models.
- **Run deadline (closed 28 Nov):** the default is 120 s per question (`RUN_DEADLINE_S`). The check runs before each model call, so one call already in flight can run past the budget until its own timeout ends it.
- **Pacing against latency:** `MAX_RPM` spaces calls, so a 7-call question waits about 6 seconds at 60 RPM and about 36 seconds at 10 RPM. The 8 s p95 target in the design holds only on a paid tier.
- **No per-user data:** one shared handbook, no threads, no checkpointer. Add user filters before adding private documents.
- **Injection:** fencing and "treat as data" rules lower the risk. They do not make it zero. A page can still mislead a claim that stays inside its own text (`../docs/adr/ADR-007`).

## Verify on first install

Nothing here was installed or run. These names were checked by reading the code, and they need one check each on your machine:

- `from langgraph.graph.state import CompiledStateGraph` (`app/graph/build.py`, `app/graph/runner.py`). The path follows the langgraph module layout as read. Confirm it with a plain import after `pip install -r requirements.txt`.
- `ChatOllama(base_url=..., client_kwargs=...)` (`app/core/llminfo.py`). `base_url` is the host argument. Confirm the installed langchain-ollama accepts `client_kwargs` for the 120 s timeout. If it does not, use the timeout option that version names and update ADR-002.
- `ChatAnthropic(timeout=...)` (`app/core/llminfo.py`). Confirm the installed langchain-anthropic takes `timeout` as the request timeout.
- `anthropic.RateLimitError` carries `status_code == 429` (`is_rate_limit` in `app/graph/prompts.py`). Confirm on the installed SDK. If it does not, the 429 retry never fires and the first 429 raises.
- `from langchain_tavily import TavilySearch` and `invoke({"query": ...})` (`app/tools/tavily_search.py`). Confirm the reply shape on the first live search. `parse_tavily_rows` takes a list of result dicts or a dict with `results`, and raises `WebSearchError` for anything else.
- `RulesChatModel(BaseChatModel)` (`app/simulate.py`) needs `_generate` and `_llm_type` on the installed langchain-core. Confirm with `python -m app.cli --simulate`.
- `AzureOpenAIEmbeddings(dimensions=...)` (`get_embeddings`). No test builds it past the config check.
- Python 3.10 or newer.

## Review pass (26 Nov 2026, static read only; nothing run)

- `app/core/text.py`: word forms strip a plural `s`, then `ing` or `ed`, keeping at least 3 letters. "refunded" now matches "refund" (issue 4).
- `app/tools/tavily_search.py`: new `parse_tavily_rows` reads a list of result dicts or a dict with `results`. Unknown shapes raise `WebSearchError`. An optional `tool` argument lets tests pass a stub (issue 3).
- `tests/test_text.py` (new): word-form tests, including "refunded" against "refund" and a store search.
- `tests/test_tavily_parse.py` (new): both reply shapes, a failed call, an unknown shape, and the missing-key check.
- Import paths (issues 1 and 2): kept as they are, and marked for the first install above.
- `docs/DESIGN.md`: the 13-call figure is stated for the default cap of 3 (19 at 5).

## Fix pass (27 Nov 2026, static read only; nothing run)

Scope and bugs from `../../QUALITY_AUDIT.md` and `../../FIX_BRIEF.md`. Each change has a test named in brackets.

- Bug: web and handbook text went into prompts raw. Passages are now wrapped in `<passage id=...>` tags, a closing tag inside a passage is escaped, and every grader and generator rule says passage text is data (`prompts.py` `fence`, `UNTRUSTED`) [`test_injection.py`].
- Site: a second, fast model for the per-passage grader. `get_fast_llm()` reads `OLLAMA_FAST_MODEL` or `AZURE_HAIKU_FAST_MODEL_NAME`, fails fast when unset. `Deps.fast_llm` [`test_llminfo.py`, `test_graders.py`]. Groq is replaced by this (`ADR-004`).
- Site: `MAX_RPM` and 429 retries. `RateGate` spaces calls; `ask()` waits at the gate and retries a 429 at 2 s and 4 s [`test_ratelimit.py`, `test_ask.py`].
- Site: chunks of about 1,500 characters with overlap. Long paragraphs are split at word boundaries, which also closes the pypdf known gap for long pages [`test_chunker.py`].
- Site: the document can be a PDF fetched once from `DOC_URL`. `download_if_missing` never replaces a file [`test_download.py`].
- Site: `PDF_TOPIC` is configurable and the router reads it. The router rules ask for meaning, not keyword matching, as the site's fix [`test_routing.py`, `test_config.py`].
- Site: plain RAG baseline in the same run, `--plain` [`test_baseline.py`].
- Site: no-key simulator, `--simulate`, running the real graph with rule replies [`test_simulate.py`].
- Site: every question and reply goes to `answers_log.md` by default, with a gitignore. Empty `ANSWERS_LOG` turns it off (`ADR-006`) [`test_answers_log.py`].
- Site: the journey line with route, relevant, grounded, rounds and time, and `--chat` mode [`test_routing.py`].
- Site: generator asks for 3 to 6 claims.
- Structure: web node moved to `nodes_web.py`, and test helpers split into `helpers.py`, `scripted.py`, `stubs.py` and `world.py`, so Phase 1 to 3 tests collect before later code exists.
- Structure: `Settings` gains `max_rpm`, `pdf_topic`, `answers_log`, `doc_path`, `doc_url`.

## Verify on first install (fix pass additions)

- `python -m app.cli --simulate` prints three replies (route, trace, reply) with no environment set.
- `pytest tests/test_chunker.py tests/test_ratelimit.py tests/test_ask.py` runs with no network and no keys.
- `python -m app.cli --ping` with `LLM_PROVIDER` set, and then one `--ask` with `--plain` to see one model call.

## Remaining open items

- The four unverified names above, until the first install.
- Word forms still miss irregular and synonym pairs: "charged" vs "charge", "names" vs "named", "riding" vs "ride", "cancel" vs "cancellation", "passes" vs "pass". Embeddings are the fix (phase 9 or later).
- Phase 9's pgvector store and retro are not built. The run deadline (`RUN_DEADLINE_S`) is built; see the 28 Nov entries above.
- Live numbers (Recall@3, latency, cost) are not measured.
- The site's chunk-size slider and the embedding and vector store (ChromaDB, bge-small) are not built (`ADR-005`).

Test run 27 Nov: 108 passed. Fixed `app/simulate.py`: the router receives the bare question as its payload, not a `Question:` line, so the simulator's rule router sent every question to `pdf`; it now falls back to the whole payload.

## Closed in the 28 Nov build pass

Written and run offline: `python -m pytest -q` in `code/` (131 passed in the new suite, 108 before this pass).

- Light stemming for "-es" plurals: `app/core/text.py` `_stem` strips "es" after s, x, ch or sh, so "passes" matches "pass" and "matches" matches "match". "bases" still becomes "base". Tests: `tests/test_text.py` (parametrized plurals, "bases", and a coverage case for "pass").
- Run deadline: `app/core/deadline.py` (`RunDeadline`, `RunDeadlineExceeded`, injected clock). `ask()` in `app/graph/prompts.py` checks it before each attempt and does not take a 429 retry pause that would outlast it. `answer_question` returns `AnswerResult(timed_out=True, route="timeout", reply=TIMEOUT_TEXT)`, never a partial answer. `RUN_DEADLINE_S` in `app/core/config.py` (120 by default; must be above 0). Tests: `tests/test_run_deadline.py` (a ticking fake clock ends the run before the generator), `tests/test_rate_limit_and_deadline.py`.
- 429 detection with no reliance on the SDK's `status_code`: `is_rate_limit` checks `status_code`, then `response.status_code` (httpx and requests style), then the class name (`RateLimit`, `TooManyRequests`), all through `getattr`. Tests: `tests/test_rate_limit_and_deadline.py` (each way of saying 429; 503 and non-HTTP errors are not retried).
- DESIGN section 12: "Decided 28 Nov" block; item 5 closed (120 s run deadline).

**Still open after this pass:** an in-flight model call is not cancelled at the deadline; the stemmer still misses synonyms and irregular forms; live numbers are not measured.

- HTTP 402 raises `ProviderCreditError` with no retry. HTTP 404 is not retried and `ask()` returns an empty reply with a logged note (`app/core/provider_errors.py`, `app/graph/prompts.py`). Tests: `tests/test_provider_status.py`. Added `tests/fixtures/eval_questions.json` (14 questions, checked by `tests/test_eval_questions.py`). PHASES phase 8, DESIGN row 24 and the 28 Nov dates in DESIGN and STAGES (now 27 Nov) updated. Test run: 143 passed (`pytest -q -p no:cacheprovider .`).
