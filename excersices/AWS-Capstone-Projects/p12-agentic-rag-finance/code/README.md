# P12: Agentic RAG for finance compliance (code)

Ten agentic RAG patterns answer one compliance question. Eight run over eight fictional Harbour Bank policies. Patterns 9 and 10 (a tool-using agent and hybrid-then-rerank) also run over the site's fictional Acme corpus (10-K excerpt, Q3 call, risk policy). Each pattern returns the same `Result`. Three judges score relevance and groundedness, a deterministic figure gate and citation gate check every number and id, and a Decimal cost is printed per question. Everything here is fictional.

**Status:** written. The offline suite last ran on 28 Nov (133 passed, see the notes at the end). The live models, the Tavily search and the CLI have not been run.

## What is in here

| Path | What it does |
|---|---|
| `app/ingest/` | Loads policies (front matter gives `domain`) and splits them into chunks |
| `app/retrieval/` | BM25 (decimal numbers kept whole), an in-memory `ChunkStore`, RRF fusion from rank 0, `HybridRetriever`, and the listwise LLM reranker (`rerank.py`) |
| `app/llm/` | Prompts (each starts with `[[TASK: name]]`), `prompts_agent.py` for rerank, agent steps and claims, JSON output schemas, fail-closed JSON parsing |
| `app/patterns/` | Patterns 1 to 10. `PATTERNS` (name to module path) and `run_pattern` in `__init__.py`; `tool_agent.py` and `agent_tools.py` for pattern 9 |
| `app/tools/finance_math.py` | Quick and current ratios in `Decimal`, and the policy 2.1 to 2.3 and 3.2 checks |
| `app/evaluation/triad.py` | Three judges, threshold aggregation, and the verdict (judges, citation gate, figure gate) |
| `app/evaluation/figures.py` | Figure gate: every number in an answer must appear in the context it was written from |
| `app/evaluation/claims.py` | Claim-level faithfulness: supported claims divided by all claims (reported, not gating) |
| `app/evaluation/cost.py` | Cost per question in INR with `Decimal`; prices from the environment; cap check |
| `app/web/search.py` | Web fallback for pattern 6 (Tavily REST via `httpx`) and the parser for its reply |
| `app/core/llminfo.py` | `get_llm`, `enquire_llm`, `get_embeddings`. Fail fast on missing settings |
| `app/cli.py` | Runs all ten patterns (or `--only NAME`) on a question and prints one line per pattern |
| `tests/` | Offline pytest: scripted model (text, list or function replies), hashing and deterministic embeddings, fake web tool |
| `tests/fixtures/` | `policies/` (eight fictional policy files), `question.json`, and `acme/` (the site's three documents and its question) |

The ten patterns: 1 naive, 2 routing, 3 query rewriting, 4 multi-hop decomposition, 5 self-reflective retry, 6 corrective RAG with web fallback, 7 HyDE, 8 planner and checker, 9 tool-using agent (search one domain, calculate, or answer; step cap 8), 10 hybrid then rerank (pool 6, keep 2).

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

Tests use `ScriptedChatModel` (answers by task tag; a reply can be a string, a list in call order, or a function of the prompt), `HashingEmbeddings` and `DeterministicFakeEmbedding` (plumbing only), and `FakeWebSearch`. They check structure, loop limits, the web gate, routing scope, triad thresholds, the citation and figure gates, the reranker, the agent's step cap, claim scoring, the Decimal cost, and the site's numbers in the Acme fixtures. They do not check answer quality, because the model is scripted.

## Live run (needs Azure and Tavily settings)

1. Copy `.env.example` to `.env` and fill in the values. The names are in `.env.example`. Do not commit `.env`.
2. Run:

```bash
python -m app.cli                                              # all ten patterns on tests/fixtures/question.json
python -m app.cli --only 9-tool-agent 10-rerank                # just these patterns
python -m app.cli --policies tests/fixtures/acme --question tests/fixtures/acme/question.json   # the site's Acme corpus
python -m app.cli --dim 512                                    # embedding dimensions (must match your deployment)
```

The CLI prints, for each pattern: model calls, searches, web calls, abstention, key-fact hits, the claim score, the estimated cost in INR (and whether it is within the cap), and the triad result. Failures name the failing judges, `citations` (a cited id is not in the retrieved context) and `figures` (a number is in no context). It fails fast if the chat, embedding, Tavily or price settings are missing.

## Fix pass (27 Nov 2026)

One line per change, against `excersices/AWS-Capstone-Projects/FIX_BRIEF.md`.

- Scope: DESIGN section 0 maps all 58 items of the site page to code, docs or an out-of-scope reason.
- Import order: `app/patterns/__init__.py` holds module paths and loads them with `importlib`. `tests/conftest.py` imports `build_retriever` inside its fixture. `app/patterns/__init__.py` imports `WebSearch` only for type checking.
- BM25: decimal numbers stay one token (`1.18`), `app/retrieval/bm25.py`.
- RRF: rank starts at 0, as on the site (`app/retrieval/hybrid.py`). Test: `test_rank_starts_at_zero_so_the_first_place_adds_one_over_k`.
- Pattern 9, tool agent: `app/patterns/tool_agent.py`, `agent_tools.py`, `app/llm/prompts_agent.py`. Tests: `tests/test_tool_agent.py`.
- Pattern 10, reranker: `app/retrieval/rerank.py`, `app/patterns/rerank_answer.py`. Tests: `tests/test_rerank.py`.
- Finance maths: `app/tools/finance_math.py`. Tests: `tests/test_finance_math.py`.
- Figure gate: `app/evaluation/figures.py`, `Result.unsupported_figures`, `verdict` names `figures`. Tests: `tests/test_figures.py`, `tests/test_citation_gate.py`.
- Claim faithfulness: `app/evaluation/claims.py`. Tests: `tests/test_claims.py`.
- Cost: `app/evaluation/cost.py`, token estimates on `Run` and `Result`, prices from the environment. Tests: `tests/test_cost.py`.
- Acme corpus: `tests/fixtures/acme/`. Tests: `tests/test_site_corpus.py`.
- `HOP_K` moved to `config.py` (the caps live in one place).
- CLI: prints claims, cost and figures; `--only` runs a subset.
- Docs: `docs/DESIGN.md` (section 0, decisions D11 to D15, failure modes, cost), `docs/PHASES.md` (P8 to P10), `docs/adr/ADR-001` (rank from 0), `ADR-005` (LangChain and Azure), `ADR-006` (JSON actions), `ADR-007` (figure gate and Decimal cost), `docs/STAGES.md` (fixes below).
- STAGES: every hint and answer now sits inside a `<details>` block (checked by a line scan); phase-end blocks in every phase; stages for Phase 1.4, Phase 7.2 and 7.3, Phases 8 and 9; the live phase renumbered from 8 to 10; the site quiz and interview questions in the appendix; stale line references and test counts updated.

## Verify on first install

Nothing live has been run. Check these before you trust a live result:

- **Tavily REST shape** (`app/web/search.py`): the request (`POST https://api.tavily.com/search`, `Authorization: Bearer <key>`, body `query` and `max_results`) and the reply (`results` with `title`, `url`, `content`) were written from memory. Compare them with Tavily's current docs and run one live search. A reply without a `results` list raises `ValueError`, and pattern 6 then abstains.
- **Import paths**: `langchain_core.embeddings.DeterministicFakeEmbedding` (tests), `langchain_core.language_models.BaseChatModel`, `langchain_anthropic.ChatAnthropic` and `langchain_openai.AzureOpenAIEmbeddings`. Check each against the versions that `pip install -r requirements.txt` gives you.
- **`httpx.MockTransport`** (`tests/test_web.py`): check it exists in your installed httpx.
- **JSON actions**: the agent (pattern 9) and the reranker (pattern 10) need the chat model to return JSON. Count how often the reply is unreadable in a live run (ADR-006).
- **Pydantic `Decimal` from JSON floats**: `AgentAction` reads `498.0` as a `Decimal`. Confirm `Decimal("498.0")` is what the calculator's trace shows.
- **Price variables**: `PRICE_INR_PER_MTOK_INPUT` and `PRICE_INR_PER_MTOK_OUTPUT` are required before the CLI runs (see `.env.example`).

## Not tested

- No UI and no HTTP API. This project is a CLI only.
- Live model behaviour, the Tavily response shape, latency, and the real cost are untested. See `docs/PHASES.md` (P10) for the measurement plan.
- Reference code not written: the labelled live set, routing accuracy, judge calibration, provider-usage token counts, and the conflict cases (DESIGN section 0, rows 15, 44, 53, 56). They need Azure access and a labelled set, so they have design rows and P10 stages, and no code.
- Not built: a live cross-encoder model (the interface is in `app/retrieval/reranker.py`), Self-RAG, FLARE, RAG-Fusion query rewrites, and the site's concurrent sub-questions (DESIGN section 0).
- Nothing live has been run. Treat the first live CLI run as the first test of the Azure and Tavily paths.

## Closed in the 27 Nov open-items pass

Nothing live has been run. Each item names its test; the test would fail on the pre-27 Nov code.

- **Figure gate reads number words.** `app/evaluation/figures.py` maps "two" to 2, "twenty-one" to 21 and "hundred" to 100 by value, in both the answer and the context. The pronoun "one" is not checked. Tests: `tests/test_figure_words.py` (five tests).
- **Abstain at the cap, aligned to the site.** `app/patterns/tool_agent.py`: at `AGENT_MAX_STEPS`, one answer call from the evidence. The answer is `INCOMPLETE: ...` only if every figure is in the evidence and the draft is not an abstention. Otherwise `INSUFFICIENT_EVIDENCE`. With no evidence, no draft call. ADR-004 and DESIGN D15 and section 12 items 6 and 7 updated. Tests: `tests/test_tool_agent.py` (three cap tests; the old cap test was replaced).
- **Reranker interface.** `app/retrieval/reranker.py`: a `Reranker` protocol and `CrossEncoderReranker`, which takes any scorer over (question, chunk text) pairs. Ties keep the original order. A scorer with the wrong number of scores is refused. `answer(..., reranker=...)` in `app/patterns/rerank_answer.py` skips the LLM rerank call when a reranker is given. Tests: `tests/test_cross_encoder.py` (five tests, fake scorer).

**Still open after this pass:** the live models, judge calibration (DESIGN section 12, item 1), the Tavily request and response shape (`app/web/search.py`), a live cross-encoder model and its latency, the claim-level faithfulness gate (P10), and the golden set. "One and a quarter" as 1.25 is not mapped. The figure gate checks values only; it does not check which unit or period a figure belongs to.

## Open items

- The citation gate proves that a cited id is in the retrieved context, not that the chunk supports the claim. The groundedness judge scores support, and the claim score is reported but does not gate yet (ADR-007).
- The agent sees domain names only. Descriptions are the routing lesson and are not in the prompt yet.
- The judge is the same chat deployment as the answerer (`cli.py`). DESIGN open question 1.
- Not run: the Tavily shape against the live API, the import paths on a fresh install, the CLI, and the live models.

## Review pass (earlier, static)

Static review by reading only. Nothing was run.

- Citation gate: a cited id that is not a chunk id in the retrieved context fails the answer (`find_unknown_citations` in `app/patterns/common.py`, `Result.citations_valid`, `verdict` in `app/evaluation/triad.py`). Tests: `tests/test_citation_gate.py`.
- Citation regex: reads any `[id#n]` form, so a misspelt id is seen by the gate instead of ignored. Since the fix pass it also reads `[calc:n]`.
- Tavily reply: `parse_tavily_results` in `app/web/search.py` tolerates null and missing fields and skips items with no text. A reply without a results list raises `ValueError`. Tests: `tests/test_web.py`.
- Pattern 6: an unreadable web reply abstains, as an outage does. Test: `tests/test_corrective.py::test_unreadable_web_reply_abstains_like_an_outage`.
- Loop caps: patterns 3, 4, 5, 6, 8 and 9 read their caps from `app/config.py`. Patterns 1, 2, 7 and 10 have no loop. Test: `test_patterns.py::test_query_lists_are_cut_to_the_query_cap` for patterns 3 and 8.
Test run 27 Nov: 127 passed. Fixed: added numpy to requirements (langchain DeterministicFakeEmbedding needs it, caused 47 errors); figures.py now checks single-digit number words (two..nine); tool_agent abstain-on-figure keeps unsupported_figures; test_tool_agent step-cap test now uses 1.31 (1.25 is in the policy text, so it was wrong).

## Closed in the 28 Nov build pass

- Judge calibration harness: `app/evaluation/calibration.py` (`load_calibration`, `judge_agreement`, `MIN_ITEMS = 10`). Labelled fixture: `tests/fixtures/calibration/judge_calibration.json` (ten fictional items, hand-written labels, not a live human study). Offline test: `tests/test_calibration.py` (six tests, scripted judges).
- The live judge run on the fixture stays reference not written (Stage 10.2).
- Learner decisions recorded in `docs/DESIGN.md` section 12, each marked "Decided 28 Nov: reference default; learner may change".

Test run on 28 Nov: `pytest -q -p no:cacheprovider .` from `code/`, 133 passed.

- `Chunk.doc_id` is stem-style again (`web-<n>` for web results); the URL moved to the new `Chunk.url` field. Tests: `tests/test_web.py`. Test run: 133 passed (`pytest -q -p no:cacheprovider .`).
