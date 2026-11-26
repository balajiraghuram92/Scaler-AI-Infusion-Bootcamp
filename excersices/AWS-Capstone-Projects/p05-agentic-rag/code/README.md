# p05 agentic RAG (code)

An agent team in one LangGraph graph. It routes each question to the handbook, the web or a direct answer. It grades the retrieved passages, drafts claims with citations, checks them (deterministic check, then two LLM graders), and retries with a web widen. After 3 generation rounds it says it could not find the answer.

**Status:** written, not run. Design and phases: `../docs/DESIGN.md` and `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

| Path | What it holds |
|---|---|
| `app/core/llminfo.py` | `get_llm()` (ChatOllama on your laptop, or Claude Haiku on Azure, chosen by `LLM_PROVIDER`), `enquire_llm()`, `get_embeddings()` (Azure). Raise `ValueError` when config is missing. |
| `app/core/config.py` | `Settings`: loop cap, top k, coverage threshold, web results. Read from env with defaults. |
| `app/core/text.py` | Tokens, stop words, word forms (plural `s`, then `ing` or `ed`), term coverage. Pure Python. |
| `app/ingest/readers.py` | `PageReader` interface. `MarkdownPageReader` (fixture), `PypdfPageReader` (optional adapter). |
| `app/ingest/chunker.py`, `ingest.py` | One passage per paragraph, ids like `p2-c1`. Load into a store. |
| `app/retrieval/` | `store.py` (`Passage`, `ChunkStore` protocol), `memory_store.py` (term-coverage ranking). |
| `app/tools/` | `web_search.py` (`WebSearch` protocol, `WebSearchError`), `tavily_search.py` (langchain-tavily adapter; `parse_tavily_rows` reads a list or a dict with `results`). |
| `app/graph/schemas.py` | Pydantic contracts for router, graders and draft. |
| `app/graph/parsing.py` | `parse_model`, plus `parse_route` (defaults to pdf) and `parse_grade` (defaults to no). |
| `app/graph/prompts.py` | Prompts, each with a `[role=...]` tag, and `ask()`, the one model call. |
| `app/graph/citations.py` | `find_citation_problems`: no citation, unknown id, low term coverage. |
| `app/graph/nodes_route.py`, `nodes_answer.py` | The node functions. |
| `app/graph/build.py` | `build_agent_graph(deps)`: every edge and the loop cap. Start here to read the control flow. |
| `app/graph/runner.py` | `answer_question()`: validates the question, runs the graph, returns `AnswerResult`. |
| `app/cli.py` | Command line: `--ping` and `--ask`. |
| `tests/` | Offline pytest. `helpers.py` holds the scripted model and the stub web search. |
| `tests/fixtures/` | `ardenvale_handbook.md`: a FICTIONAL 3-page handbook. `web_results.json`: FICTIONAL web result. |

## Offline tests (no network, no `.env`, no model server)

Needs Python 3.10 or newer (the code uses `X | None` type hints).

```bash
cd code
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

What they cover:
- **Routing:** handbook, web, and direct paths, with exact node traces. An unreadable router answer goes to the handbook. An empty or over-long question is rejected before any model call.
- **Graders:** the document grader keeps the relevant passage and drops the rest. Unreadable grader output counts as "no".
- **Web fallback:** runs when the handbook has no matching passage, and when every graded passage is rejected. A failed web search counts as no results.
- **Citation check:** flags an unsupported claim, an invented citation id, and a claim with no citation.
- **Loop:** stops at the round cap (1, 2 and 3 rounds tested). Refuses without generating when no evidence exists. An unreadable draft is retried.
- **Ingest and config:** page ids, ranking, empty-document errors, and fail-fast config errors.
- **Word forms:** "refunded" matches "refund", "reported" matches "report"; short words and "ss" endings stay whole (`tests/test_text.py`).
- **Web adapter:** the Tavily parser reads a list of result dicts and a dict with `results`; a failed call or an unknown shape raises `WebSearchError`. A stub tool stands in for langchain-tavily (`tests/test_tavily_parse.py`).

## Live run (after you set up Ollama or Azure)

```bash
cp .env.example .env          # fill in the values; never commit .env
python -m app.cli --ping      # the model answers "ok"
python -m app.cli --ask "How much is overtime for a Mark II bike?"
python -m app.cli --ask "Who won the 1998 chess championship?"   # web fallback; needs TAVILY_API_KEY
```

The CLI builds the Tavily adapter at start, so it fails fast when `TAVILY_API_KEY` is missing, even for a handbook question.

Variables (names only, see `.env.example`): `LLM_PROVIDER`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`, `TAVILY_API_KEY`, `AGENT_MAX_ROUNDS`, `AGENT_TOP_K`, `AGENT_MIN_COVERAGE`, `WEB_MAX_RESULTS`.

## Not tested

- `app/cli.py` (you run it by hand).
- `TavilyWebSearch` against the live service. The parser is tested with stubs in both shapes; confirm which shape `langchain-tavily` returns on the first live run.
- `PypdfPageReader` on a real PDF. Scanned PDFs have no text, so the ingest step raises "no text found".
- Live `ChatOllama` and `ChatAnthropic` calls, and `get_embeddings` against Azure.
- There is no UI (no Gradio, Streamlit or React screen), so nothing to test there.

## Known gaps (stated, not hidden)

- **Keyword retrieval:** word forms are matched by suffix stripping (plural `s`, then `ing` or `ed`). Irregular forms and synonyms still miss: "charged" does not match "charge", and "cancel" does not match "cancellation". The fix is embeddings (a later phase), and the eval in phase 8 measures the gap.
- **Thinking models:** a reasoning model such as deepseek-r1 can spend the whole `max_tokens` budget on its thinking. The output is then cut off, and the grader fails closed. Raise `max_tokens` for local models.
- **No run deadline:** a run makes at most 13 model calls at the default cap of 3 rounds (19 at the maximum of 5), each with a 30 s (Azure) or 120 s (Ollama) timeout. A slow provider can make one question take minutes.
- **No per-user data:** one shared handbook, no threads, no checkpointer. Add user filters before adding private documents.
- **pypdf text:** PDFs with single line breaks become one large passage per page, which dilutes coverage scores.

## Verify on first install

Nothing here was installed or run. These names were checked by reading the code, and they need one check each on your machine:

- `from langgraph.graph.state import CompiledStateGraph` (`app/graph/build.py`, `app/graph/runner.py`). The path follows the langgraph module layout as read. Confirm it with a plain import after `pip install -r requirements.txt`.
- `ChatOllama(base_url=..., client_kwargs=...)` (`app/core/llminfo.py`). `base_url` is the host argument. Confirm the installed langchain-ollama accepts `client_kwargs` for the 120 s timeout. If it does not, use the timeout option that version names and update ADR-002.
- `ChatAnthropic(timeout=...)` (`app/core/llminfo.py`). Confirm the installed langchain-anthropic takes `timeout` as the request timeout.
- `from langchain_tavily import TavilySearch` and `invoke({"query": ...})` (`app/tools/tavily_search.py`). Confirm the reply shape on the first live search. `parse_tavily_rows` takes a list of result dicts or a dict with `results`, and raises `WebSearchError` for anything else.
- `AzureOpenAIEmbeddings(dimensions=...)` (`get_embeddings`). No test builds it past the config check.
- Python 3.10 or newer.

## Review pass (26 Nov 2026, static read only; nothing run)

- `app/core/text.py`: word forms strip a plural `s`, then `ing` or `ed`, keeping at least 3 letters. "refunded" now matches "refund" (issue 4).
- `app/tools/tavily_search.py`: new `parse_tavily_rows` reads a list of result dicts or a dict with `results`. Unknown shapes raise `WebSearchError`. An optional `tool` argument lets tests pass a stub (issue 3).
- `tests/test_text.py` (new): word-form tests, including "refunded" against "refund" and a store search.
- `tests/test_tavily_parse.py` (new): both reply shapes, a failed call, an unknown shape, and the missing-key check.
- Import paths (issues 1 and 2): kept as they are, and marked for the first install above. Nothing else in the imports or names across modules needed a change.
- `docs/DESIGN.md`: the 13-call figure is stated for the default cap of 3 (19 at 5). The keyword-miss row, the test list and the section 11 note now match the code.
- `docs/PHASES.md`: status line added (phases 8 and 9 are planned, not built). Phases 2 and 5 name the new tests.
- `docs/adr/ADR-003`: the "refunded" cost and the revisit trigger now match the suffix stripping.
- Checked with no defect found: state keys against node names, every conditional-edge target, every key a node returns, test expectations traced by hand against the fixtures (top three overtime passages, the chess miss, the citation coverage), secrets (names only), and pronouns.

**Open issues**
- The four unverified names above, until the first install.
- Word forms still miss irregular and synonym pairs: "charged" vs "charge", "names" vs "named", "riding" vs "ride", "cancel" vs "cancellation". Embeddings are the fix (later phase).
- No run deadline (phase 9). Phases 8 and 9 are not built.
- Live numbers (Recall@3, latency, cost) are not measured.
