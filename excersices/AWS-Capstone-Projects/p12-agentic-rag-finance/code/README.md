# P12: Agentic RAG for finance compliance (code)

Eight agentic RAG patterns answer one compliance question over eight fictional Harbour Bank policies. Each pattern returns the same `Result`. A RAG triad (three LLM judges) scores each answer. Everything here is fictional.

**Status:** written, not run. The offline tests have not been executed.

## What is in here

| Path | What it does |
|---|---|
| `app/ingest/` | Loads policies (front matter gives `domain`) and splits them into chunks |
| `app/retrieval/` | BM25, an in-memory `ChunkStore`, RRF fusion, `HybridRetriever` |
| `app/llm/` | Prompts (each starts with `[[TASK: name]]`), JSON output schemas, fail-closed JSON parsing |
| `app/patterns/` | Patterns 1 to 8. `PATTERNS` and `run_pattern` in `__init__.py` |
| `app/evaluation/triad.py` | Three judges (context relevance, groundedness, answer relevance), threshold aggregation, and the verdict (judges plus the citation gate) |
| `app/web/search.py` | Web fallback for pattern 6 (Tavily REST via `httpx`) and the parser for its reply |
| `app/core/llminfo.py` | `get_llm`, `enquire_llm`, `get_embeddings`. Fail fast on missing settings |
| `app/cli.py` | Runs all eight patterns on the fixture question and prints the table |
| `tests/` | Offline pytest: scripted model, hashing and deterministic embeddings, fake web tool |
| `tests/fixtures/` | Eight fictional policy files and one question |

The eight patterns: 1 naive, 2 routing, 3 query rewriting, 4 multi-hop decomposition, 5 self-reflective retry, 6 corrective RAG with web fallback, 7 HyDE, 8 planner and checker.

## Setup

Run these from the `code/` folder.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests (no network, no keys)

```bash
python -m pytest -q
```

Tests use `ScriptedChatModel` (answers by task tag), `HashingEmbeddings` and `DeterministicFakeEmbedding` (plumbing only), and `FakeWebSearch`. They check structure, loop limits, the web gate, routing scope, triad thresholds, the citation gate and the Tavily reply parser. They do not check answer quality, because the model is scripted.

## Live run (needs Azure and Tavily settings)

1. Copy `.env.example` to `.env` and fill in the values. The names are in `.env.example`. Do not commit `.env`.
2. Run:

```bash
python -m app.cli                    # all eight patterns on tests/fixtures/question.json
python -m app.cli --dim 512          # embedding dimensions (must match your deployment)
```

The CLI prints, for each pattern: model calls, searches, web calls, abstention, key-fact hits (out of 3) and the triad result (PASS, or FAIL naming the failing judges and `citations` when a cited id is not in the retrieved context). It fails fast if the chat, embedding or Tavily settings are missing.

## Verify on first install

Nothing here has been run. Check these before you trust a result:

- **Tavily REST shape** (`app/web/search.py`): the request (`POST https://api.tavily.com/search`, `Authorization: Bearer <key>`, body `query` and `max_results`) and the reply (`results` with `title`, `url`, `content`) were written from memory. Compare them with Tavily's current docs and run one live search. A reply without a `results` list raises `ValueError`, and pattern 6 then abstains.
- **Import paths**: `langchain_core.embeddings.DeterministicFakeEmbedding` (tests), `langchain_core.language_models.BaseChatModel`, `langchain_anthropic.ChatAnthropic` and `langchain_openai.AzureOpenAIEmbeddings`. Check each against the versions that `pip install -r requirements.txt` gives you.
- **`httpx.MockTransport`** (`tests/test_web.py`): check it exists in your installed httpx.

## Not tested

- No UI and no HTTP API. This project is a CLI only.
- Live model behaviour, the Tavily response shape, and latency are untested. See `docs/PHASES.md` (P8) for the measurement plan.
- Nothing has been run yet. Treat the first `pytest` run as the first test of this code.

## Review pass

Static review by reading only. Nothing was run.

- Citation gate: a cited id that is not a chunk id in the retrieved context now fails the answer (`find_unknown_citations` in `app/patterns/common.py`, `Result.citations_valid`, `verdict` in `app/evaluation/triad.py`). Tests: `tests/test_citation_gate.py`.
- Citation regex: now reads any `[id#n]` form, so a misspelt id is seen by the gate instead of ignored.
- Tavily reply: `parse_tavily_results` in `app/web/search.py` tolerates null and missing fields and skips items with no text. A reply without a results list raises `ValueError`. Tests: `tests/test_web.py`.
- Pattern 6: an unreadable web reply abstains, as an outage does. Test: `tests/test_corrective.py::test_unreadable_web_reply_abstains_like_an_outage`.
- Loop caps: patterns 3, 4, 5, 6 and 8 read their caps from `app/config.py`. Patterns 1, 2 and 7 have no loop. Added `test_patterns.py::test_query_lists_are_cut_to_the_query_cap` for patterns 3 and 8. Pattern 5 was already covered by `tests/test_self_reflective.py`.
- Docs: DESIGN §2, §5, §6, §8, §9, §10, §13, PHASES P7, ADR-003 and ADR-004 updated to match. No DESIGN number changed.

Open issues:

- The citation gate proves that a cited id is in the retrieved context, not that the chunk supports the claim. Only the groundedness judge scores support (DESIGN §8).
- Not run: the offline pytest suite, the Tavily shape against the live API, the import paths on the installed versions, and the CLI.
