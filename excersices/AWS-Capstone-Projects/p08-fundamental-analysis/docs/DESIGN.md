# p08 Fundamental analysis: five lenses and a portfolio manager in one analyst box (design)

Written 26 Nov 2026. Fix pass 27 Nov 2026 (scope from the site page added; DCF, peers, news, rating, brief and costs added). A work assignment, done the learner's way. The company is fictional (Kestrel Components Ltd). Not investment advice.

## Scope from the site page

Source: `balajiraghuram92.github.io/AWS-Capstone/finance-part-2-frameworks/index.html` (Project 8, Sections 3 and 4). Every deliverable, lab, number, rule, sample and homework item on the page has a row. Status values:

- **Already**: existed before the fix pass (P0 to P6).
- **Added**: new code with an offline test, or a new design row with a stage (named in the Where column).
- **Changed**: built, but differently from the site, for the reason given (an ADR covers each swap).
- **Later**: needs live infrastructure or a human step we do not fake offline. It has a design row, a phase row (P13, "Later") and a stage in STAGES.md. The reference code is not written.
- **Out of scope**: UI, a paid service we cannot fake, a learner decision already in `AGENTS.md`, reading text with no build deliverable, or a page sample we cannot reproduce offline. Each row gives the reason.

| # | Site item (section) | Status | Where we cover it, or why not |
|---|---|---|---|
| 1 | Banks already run agents, bank examples (3.1) | Out of scope | Reading context. No build deliverable. |
| 2 | Ten frameworks, one superpower each (3.2) | Out of scope | Framework tour. ADR-001 compares the four we weighed. |
| 3 | Table-stakes list: tool calling, loop, state, retries, RAG, JSON, logging (3.2) | Out of scope | The site says these are already covered in the AWS module. |
| 4 | Same task in OpenAI Agents SDK, LangChain, AutoGen, PydanticAI code (3.3) | Out of scope | Four vendor SDKs. The learner's stack is LangGraph on Claude Haiku via Azure (`AGENTS.md`, ADR-001). |
| 5 | Token totals 2,651 / 2,805 / 27,948 / 2,382 (3.3) | Out of scope | Needs four paid live runs. The per-question split the site measured (1,606 + 1,045 and 20,373 + 7,575) is used in `app/costs.py` (P11). |
| 6 | Token bill calculator: per question, per month, tiers, batch, caching (3.4) | Added | `app/costs.py` (P11). `tests/test_costs.py` checks $747.45, $343.6125 and $30,364.875 a month. |
| 7 | Calculator slider UI (3.4) | Out of scope | UI. |
| 8 | Six levers that cut the bill (3.4) | Added | Design only, §11 table. Only the calculator is coded. Budget alerts need live spend data: Later. |
| 9 | Layers: orchestration, grounding, schema, model, tools, MCP and A2A (3.5) | Out of scope | v1 has no external tools (MCP) and no other agents (A2A). ADR-001 revisit trigger. |
| 10 | Prototype to production journey (3.5) | Out of scope | Process advice. Covered by the P12 retro. |
| 11 | Pick-the-framework game, eight situations (3.6) | Out of scope | UI game. |
| 12 | Five specialist agents plus an orchestrator (4 intro, 4.2) | Changed | Five lenses plus a portfolio manager (P9, P10). LangGraph fan-out replaces the orchestrator (ADR-001). |
| 13 | Eight tools on free Yahoo Finance data (4 intro) | Changed | Payload contract replaces the tools (rows 14 to 17). Live fetch is row 18. ADR-004. |
| 14 | Income statement, balance sheet and cash-flow tools, four years (4.3) | Already | `app/schemas.py` (P0 to P2, extended P7). Input is a file, not a fetch. |
| 15 | `compute_key_ratios`: the 21 ratio names in the dictionary (4.1, 4.3) | Added | P/E trailing and forward, P/B, P/S, EV/EBITDA, EV/revenue, gross, operating and net margin, ROE, ROA, current and quick ratio, D/E, revenue YoY, revenue CAGR (the 3-year growth), EPS CAGR, FCF, FCF yield, dividend yield, payout. `app/metrics.py` (P2, P7). Golden values in `tests/test_metrics_stance.py` and `tests/test_extra_ratios.py`. |
| 16 | Tools return JSON and never crash (4.3) | Changed | Failures become error reports (`app/analysts.py`, P5). Not JSON: no tool calls in v1 (ADR-003). |
| 17 | Tool cache keyed by (tool, ticker) (4.3) | Out of scope | No tool calls. The payload is read once per run, so no cache is needed. |
| 18 | Live yfinance fetch for every tool (4.3, 4.5) | Later | Phase P13 row and STAGES stage. Reference code not written. |
| 19 | `_extract_row` fallback row names for Yahoo tables (4.3) | Out of scope | Parses Yahoo's pandas layout. Replaced by named input fields (ADR-004). |
| 20 | Gross-margin `and` / `or` default returns 0.0 (4.3) | Added | `ratios.divide` refuses a zero denominator instead of defaulting (`tests/test_ratios.py`). |
| 21 | Debt/equity unit trap (percent versus ratio) (4.3) | Added | D/E is computed from raw totals as a ratio. Golden 0.3273 in `tests/test_metrics_stance.py`. |
| 22 | Revenue growth from newest-first columns (4.3) | Already | `growth_metrics` uses ascending years (P2). |
| 23 | `run_dcf_model`: project, discount, terminal, per share (4.4) | Added | `app/dcf.py` (P8). |
| 24 | DCF baseline 8% growth, 9% discount, 3% terminal (4.4) | Added | `app/dcf.py` constants. `tests/test_dcf.py`. |
| 25 | DCF input adjustment rules, chosen by the LLM (4.4) | Changed | `dcf.choose_inputs` applies the same rules in Python, with reasons (ADR-003). |
| 26 | Terminal growth never above 3% (4.4) | Added | `dcf.dcf_value` refuses it. Test in `tests/test_dcf.py`. |
| 27 | DCF verdict bands +/-15 and +/-30 (4.4) | Added | `verdicts.dcf_verdict` (P10). |
| 28 | Mirror trap: DCF upside and peer premium mean opposite things (4.4) | Added | `verdicts.rank` and `combine_valuation`. Test `test_mirror_trap_opposite_directions_give_low_confidence`. |
| 29 | DCF simulator with sliders (4.4) | Out of scope | UI. |
| 30 | About three-quarters of value from the terminal value (4.4, quiz) | Added | `DcfResult.terminal_share`, fixture 0.784. Test `test_fixture_dcf_value_is_hand_worked`. |
| 31 | Apple sample: DCF $133.92, price $258.95 (4 intro) | Out of scope | Live Yahoo inputs. Cannot reproduce offline. The layout is covered by row 42. |
| 32 | `get_peer_multiples`: sector peer lists, averages skipping missing values (4.4) | Changed | `app/peers.py` (P8) takes a fictional peer block from the file. Live sector lists: Later (row 18). |
| 33 | Peer weights 30 / 25 / 20 / 15 / 10 (4.4) | Added | `peers.WEIGHTS`. Test `test_fixture_weighted_premium_uses_all_five_multiples`. |
| 34 | Missing multiple skipped and weights rescaled (4.4) | Added | `peers.weighted_premium`. Test `test_missing_forward_pe_drops_its_weight`. |
| 35 | Peer verdict bands and "report exactly as returned" (4.4) | Added | `verdicts.peer_verdict` (P10). The LLM relays the label. |
| 36 | Premium string format such as "+16.2%" (4.4) | Out of scope | Presentation string. Values stay Decimal. |
| 37 | One extreme P/B (+242.7%) can decide the verdict (4.4) | Added | Each premium is capped at +/-100% before weighting (our choice, ADR-003). Test `test_an_extreme_premium_is_capped_before_weighting`. |
| 38 | Valuation confidence HIGH, MEDIUM, LOW from method agreement (4.6) | Added | `verdicts.combine_valuation` (P10). |
| 39 | Use the more conservative of DCF and peers (4.6) | Added | `combine_valuation` returns the more expensive reading. |
| 40 | Valuation narrative: key assumptions and risks (4.6) | Added | Lens instructions in `app/analysts.py` (P8). The LLM writes words only. |
| 41 | `search_recent_news`: live headlines, scored (4.5) | Later | Live fetch. Reference code not written. Headlines come from the file (ADR-004). |
| 42 | Headline clamp to 1 to 20 (4.5) | Added | `news.clamp_limit` (P9). Test `test_the_headline_count_is_clamped`. |
| 43 | Bullish and bearish keyword lists (4.5) | Added | `news.BULLISH_SIGNALS`, `news.BEARISH_SIGNALS` (P9), copied from the site. |
| 44 | Headline score (bull minus bear) / (bull plus bear) (4.5) | Added | `news.score_headline`. Test `test_headline_scores`. |
| 45 | `analyze_sentiment`: average, themes, top headlines (4.5) | Added | `news.summarise` and `news.themes` (P9). Brief shows themes (P11). |
| 46 | Five-level sentiment labels (4.5, 4.1) | Added | `news.sentiment_label`. Test `test_sentiment_label_bands`. |
| 47 | Risk headline keywords, listed separately (4.5) | Added | `news.has_risk_keyword`. Brief lists them (P11). |
| 48 | Sentiment confidence: LOW under 5 articles, else by volume and recency (4.6) | Added | `news.sentiment_confidence`. Our recency rule: 7 of 10 within 30 days. Test `test_sentiment_confidence_rule`. |
| 49 | Substring false alarm: "redefines" contains "fine" (4.5) | Added | Whole-word matching. Test `test_redefines_is_not_a_fine`. |
| 50 | Raw news sources, numbered and mandatory (4.6) | Added | `brief._sources` (P11): title, publisher, date, lean, link. |
| 51 | Five prompt tricks: persona, numbered steps, fixed sections, grounding, if-then rules (4.6) | Added | `app/prompts.py` RULES and the lens instructions (P3, P8, P9). Not testable offline. |
| 52 | Financial health STRONG, SOLID, MIXED, WEAK (4.1, 4.6) | Added | `verdicts.financial_health` (P10). Test `test_financial_health_rule`. |
| 53 | Risk register: risk, category, severity, evidence (4.6) | Added | `risk.register` (P10). Test `test_register_severities_for_the_fixture`. |
| 54 | Stress test: revenue down 20%, debt service, cash runway (4.6) | Added | `risk.stress_metrics` (P10). Test `test_stress_test_golden`. |
| 55 | Risk verdict LOW, MODERATE, ELEVATED, HIGH (4.1, 4.6) | Added | `verdicts.risk_verdict` (P10). Test `test_risk_verdict_bands`. |
| 56 | Rating table, five valuation rows by four risk columns (4.6) | Added | `verdicts.RATING_TABLE` (P10). All 20 cells tested in `tests/test_verdicts.py`. |
| 57 | Rating derivation written before the rating (4.6, 4.8 bug 2) | Added | `brief.render_brief` prints "Applying rating table => ..." (P11). |
| 58 | Report writer uses no tools (4.6) | Added | The portfolio manager node makes one LLM call and binds no tools (`app/synthesis.py`). |
| 59 | Brief under 800 words (4.6) | Added | Checked on the fixture in `tests/test_cli.py`. Not enforced on live output. |
| 60 | Orchestrator returns the writer's output verbatim (4.6) | Changed | The brief is rendered by code, so no copy step can alter it (ADR-001). |
| 61 | Orchestrator notes errors and does not stop (4.6) | Already | Error reports (P5). |
| 62 | FINANCIAL CONTEXT hand-off block from the financial agent to valuation (4.6) | Changed | Python derives DCF inputs from the payload (ADR-003). No hand-off. |
| 63 | Three phases: data in parallel, valuation waits, writer last (4.2) | Changed | All five lenses run in one superstep, because valuation does not wait for them (ADR-003). Fan-in still runs the PM last. |
| 64 | `--trace` proves the calls ran together (4.7) | Added | `app/cli.py` `--trace` prints the finish order. Test `test_trace_shows_all_five_lenses_before_the_pm`. |
| 65 | Project layout: `agents/`, `tools/`, `main.py` (4.2) | Changed | Flat `app/` modules. Entry point `python -m app.cli` (learner stack, `AGENTS.md`). |
| 66 | `analyze_ticker(ticker)` entry point (4.7) | Changed | The CLI takes a company file. Ticker-only input needs live data (row 18). |
| 67 | `--stream` token streaming (4.7) | Later | Needs a live model. Reference code not written. |
| 68 | `--verbose` per-specialist report (4.7) | Later | The JSON already carries every report. No separate printer is written. |
| 69 | `--log-dir` one file per agent (4.7) | Later | Run logs. DESIGN N6 keeps run history out of the repo. |
| 70 | `--watchlist` several tickers (4.7) | Later | Multi-company run. DESIGN §4 chooses one company per run in v1 (homework 3). |
| 71 | Bug 1: the LLM classified numbers (4.8) | Added | Verdicts are computed in `verdicts.py`, not by the LLM. |
| 72 | Bug 3: sections must use their own data (4.8) | Added | Test `test_each_lens_prompt_shows_only_its_own_metrics`. |
| 73 | Bug 4: unsourced opinions (4.8) | Added | RULES in `app/prompts.py`: "Use only the numbers you are given". Not testable offline. |
| 74 | Bug 5: shared tools double the API calls (4.8) | Out of scope | No tools in v1 (row 17). |
| 75 | Bug 6: parallel must be verified (4.8) | Added | `--trace` (row 64). |
| 76 | Bug 7: write the reasoning steps into the prompt (4.8) | Added | Lens instructions and the brief derivation. |
| 77 | Humans validate DCF assumptions (4.9) | Later | Needs a pause for approval (LangGraph `interrupt()`) and a UI. Homework 2. Design row, stage in P13. |
| 78 | Homework 1: SQLite memory and a historical comparison agent (4.9) | Later | Design row only. Homework. |
| 79 | Homework 3: portfolio ranking across a watchlist (4.9) | Later | Design row only. Homework. |
| 80 | Homework 4: a paid or better data source (4.9) | Later | Live data. ADR-004 names the swap. |
| 81 | Homework 5: a FastAPI and Streamlit web app (4.9) | Out of scope | UI. |
| 82 | Humans-versus-agents split (4.9) | Out of scope | Judgement text. The brief states which parts a human decides. |
| 83 | "What to remember" bullets (wrap-up) | Added | `docs/REMEMBER.md` updated (P12). |
| 84 | Disclaimer (wrap-up, page footer) | Already | Every `PortfolioView` and brief carries it (F8). |
| 85 | Six-question quiz (wrap-up) | Out of scope | UI quiz. Its facts are tested: rows 30, 35, 56 and 62. |
| 86 | Setup: `OPENAI_API_KEY`, `openai-agents`, `yfinance` (Section 4 intro) | Out of scope | AGENTS requires Azure AI Foundry with Claude Haiku. ADR-001. |
| 87 | Model names gpt-4o and gpt-5-mini (4.6, 3.3) | Out of scope | AGENTS: the learner's Azure stack. |
| 88 | Target 30 to 60 s per stock (4 intro) | Changed | N1: p95 at or below 12 s, stricter. Measured in P12, not yet measured. |
| 89 | Token budget 15k to 25k per analysis (4 intro) | Changed | DESIGN §11 estimates about 4.5k tokens for five calls. The gap is the smaller prompts. |
| 90 | Cost $0.15 to $0.25 per analysis at gpt-4o prices (4 intro) | Changed | N2: at or below $0.01 on Haiku. Measured in P12. |
| 91 | Sample brief layout: verdict, health, valuation, sentiment, risk, thesis (4.7) | Added | `brief.render_brief` (P11). Numbers differ (fictional data). |
| 92 | Cost reading: "10x" meeting versus single agent (3.3, 3.4) | Added | `costs.AGENT_MEETING` against `costs.SINGLE_AGENT` (P11). |

Count of rows: 92. Totals are in the final report, not here.

## 1. Problem framing

A small team needs a one-page fundamental view of a company before a review meeting. The asker is a portfolio manager, played here by the learner. A good result has three properties. Every number can be reproduced from the statements by a test. The narrative reads well and cannot change a number, a stance, a label or a rating. Missing or bad data gives a clear error for the affected lens, not a crash and not an invented figure.

## 2. Requirements

**Functional**

| # | Requirement |
|---|---|
| F1 | Accept one company payload: ticker, name, two or more fiscal years (target three), optional market data (share price, shares outstanding, optional forward EPS), optional peer multiples, optional news items. |
| F2 | Compute margins, growth (CAGR), balance-sheet ratios, valuation multiples and a quality score in Python with `Decimal`. |
| F3 | Five lenses: ratio, growth, valuation (DCF and peers), risk and quality (with stress test), and news and sentiment. Plus a synthesis portfolio manager. |
| F4 | Run the five lenses in parallel (LangGraph fan-out), then the portfolio manager once (fan-in). |
| F5 | Each lens returns a Pydantic `AnalystReport`: Python metrics plus an LLM narrative parsed from JSON text. |
| F6 | The portfolio manager receives all five reports and returns a `PortfolioView`: verdict, five-level labels, rating, thesis, what would change the view. |
| F7 | Missing or invalid input returns error reports, does not crash, and makes no LLM call for a lens it cannot compute. |
| F8 | Every output carries the disclaimer: "Educational output on FICTIONAL data. Not investment advice." |
| F9 | A CLI prints the `PortfolioView` as JSON, or the text brief with `--brief`, and prints the finish order with `--trace`. |
| F10 | DCF value per share in three cases (bear, base, bull), with the reason for each input. |
| F11 | Weighted peer premium over five multiples, each capped at +/-100%, with missing multiples skipped. |
| F12 | Five-level labels and the 5 by 4 rating table. A rating is issued only for a complete view. |
| F13 | Token bill for a design, computed in Python (site calculator arithmetic). |

**Non-functional (numbers to hold the design to)**

| # | Target | How we check it |
|---|---|---|
| N1 | Live run p95 at or below 12 s end to end (six LLM calls, five in parallel) | P12: time 20 live runs. Not measured yet. |
| N2 | Cost at or below US$0.01 per run | §11 estimate, then token counts from P12. Not measured yet. |
| N3 | 100% of metric values match golden values; the LLM produces 0 numbers | Offline golden tests (P1, P2, P7 to P10) |
| N4 | Same payload gives the same metrics, stances and labels on every run | By construction (no randomness, no LLM in the maths); P12 compares two runs |
| N5 | One lens's failure leaves the other reports unchanged | Offline tests (P5, P8, P9) |
| N6 | No real company data, keys or run history in the repo or in v1 | Review at P12 |
| N7 | Every test runs offline with a scripted fake chat model; no network, no `.env` | `pytest` with no keys set |
| N8 | All 20 rating cells and all label bands match the site's tables | `tests/test_verdicts.py` (P10) |

## 3. What we reuse from Trip Buddy

Trip Buddy (`excersices/Lab-project/Practice/`) is the pattern source. This project does not import from it.

| Trip Buddy part | Status here | Note |
|---|---|---|
| `core/llminfo.py`: `ChatAnthropic` and the env names `AZURE_HAIKU_ENDPOINT`, `AZURE_API_KEY`, `AZURE_HAIKU_MODEL_NAME` | changed | Renamed `get_llm`. Returns a chat model and raises `ValueError` when config is missing. No embeddings, because there is no retrieval here. |
| LangGraph `StateGraph` with typed state | changed | Adds a list reducer for parallel writes and fan-out edges. No `interrupt()`, checkpointer or store. |
| Pydantic v2 contracts | reused (style) | New models: company input, news item, peer multiples, analyst report, portfolio view. |
| FastAPI with an SSE router | not used | v1 is a CLI. |
| pgvector hybrid RAG and `eval_rag.py` | not used | There is no document corpus. |
| `prefs` and `memories` in the Store | not used | There is no per-user data. |
| Booking payload hash and `hmac.compare_digest` | not used | No side-effecting writes, so no approval step. |
| `user_id` from the authenticated request | not applicable | Single operator. The rule applies as soon as an API exists (§8). |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Agent framework | CrewAI, OpenAI Agents SDK, AutoGen | **LangGraph** | Explicit typed state, fan-in semantics, LangChain model classes, offline fakes. See ADR-001. |
| Who computes numbers | The LLM computes from the statements; Python | **Python only** | Arithmetic cannot be unit-tested in an LLM. Golden tests need exact values. See ADR-002. |
| Who sets the stance, the labels and the rating | LLM judgement; fixed rules | **Rules** | Stable and testable. Rewording a prompt cannot flip a view. See ADR-003. |
| Who picks the DCF inputs (growth, discount) | The LLM, inside rules (the site); Python rules | **Python rules with reasons** | The site's LLM choice cannot be tested. The rules keep the same baseline and triggers. See ADR-003. |
| Where the data comes from in v1 | Live Yahoo Finance (the site); a company file | **Company file** | Offline tests need fixed numbers. Live data is a later phase. See ADR-004. |
| Valuation waits for the financial lens (site) | Valuation waits; all lenses in one superstep | **One superstep** | The DCF needs only the payload, so no hand-off is needed. See ADR-003. |
| Premium cap on each peer multiple | No cap (site); cap at +/-100%; use the peer median | **Cap at +/-100%** | One extreme P/B cannot decide the verdict. The median is an open question (§12). |
| Structured output | `with_structured_output` or tool calling; JSON text parsed into Pydantic | **JSON text** | Works with any provider and with the scripted fake. See ADR-002. |
| Number type | `float`; `Decimal` | **`Decimal`** | Exact for ratios and money. Ratios rounded to 4 dp, multiples to 2 dp, percentages to 1 dp, ROUND_HALF_EVEN. |
| Fan-out mechanism | `Send` API (dynamic); fixed parallel edges; `.as_tool()` (site) | **Fixed parallel edges** | The five lenses are fixed. `Send` fits a variable number of workers. See ADR-001. |
| CAGR on a negative start or end | Return 0 or a floor; raise | **Raise, then an error report** | A made-up rate is worse than a clear "cannot compute". |
| Analyst failure | Retry; crash; error report | **Error report, no retry in v1** | Isolation first. Retries with backoff and a cost cap come later. |
| Companies per run | Batch; one | **One** | Keeps the graph small. |
| Persistence | Postgres checkpointer and store; none | **None in v1** | One synchronous run needs no resume. Add the Trip Buddy pattern if that changes. |
| LLM provider | OpenAI-compatible; Azure OpenAI; Claude Haiku on Azure AI Foundry | **Claude Haiku on Azure AI Foundry** via `ChatAnthropic` | Same env names as Trip Buddy. The model name is config, so a swap is one env change. |

## 5. Architecture

```mermaid
flowchart LR
  IN[company JSON] --> P[prepare: Pydantic validation]
  P --> R[ratio_analyst]
  P --> G[growth_analyst]
  P --> V[valuation_analyst: DCF and peers]
  P --> K[risk_quality_analyst: stress test]
  P --> N[news_sentiment_analyst]
  R --> PM[portfolio_manager: rating]
  G --> PM
  V --> PM
  K --> PM
  N --> PM
  PM --> OUT[PortfolioView JSON or brief]
```

Components (all under `code/app/`):
- `schemas.py`: input contracts (`CompanyFinancials`, `YearStatement`, `MarketData`, `PeerMultiples`, `NewsItem`) and `MissingInputError`.
- `ratios.py`, `valuation.py`, `quality.py`: Decimal maths. Pure functions.
- `dcf.py`: input rules (`choose_inputs`), the five-year DCF (`dcf_value`), bear, base and bull (`scenarios`), upside (P8).
- `peers.py`: weighted peer premium with the cap (P8).
- `news.py`: headline scores, whole-word risk flags, themes, the aggregate and the confidence rule (P9).
- `risk.py`: stress test and the four-row risk register (P10).
- `verdicts.py`: five-level labels, the combine rule, risk verdict, financial health, the 5 by 4 rating table and `labels_from_reports` (P10).
- `metrics.py`: one metric builder per lens. Input is a validated company; output is named Decimals.
- `stance.py`: threshold rules that turn metrics into positive, neutral or negative.
- `prompts.py`: prompt text, including the `ROLE:` line that the test fake routes on.
- `narrative.py`: the LLM reply contract. JSON text parsed into Pydantic.
- `reports.py`: `AnalystReport`, `PortfolioView` (with the labels and rating), the disclaimer.
- `analysts.py`: one runner for the five lenses, and the `ANALYSTS` specs.
- `synthesis.py`: portfolio manager node. Score, verdict, labels, rating and thesis.
- `brief.py`: the text brief in the site's layout, filled by code (P11).
- `costs.py`: the token bill (P11).
- `state.py`: `AnalysisState` TypedDict with the reports reducer.
- `graph.py`: `build_graph(llm)`, the only wiring.
- `core/llminfo.py`: `get_llm()`, the only place the provider is named.
- `cli.py`: reads a file, runs the graph, prints JSON or the brief; `--trace` prints the finish order (P11).

## 6. State and contracts

Input (JSON; money as strings in USD millions):

```json
{
  "ticker": "KCMP",
  "name": "Kestrel Components Ltd (FICTIONAL)",
  "years": [
    {"fiscal_year": 2023, "revenue": "1000.00", "cost_of_sales": "600.00", "total_assets": "1800.00", "current_assets": "560.00", "current_liabilities": "320.00", "inventory": "140.00", "dividends_paid": "30.00", "...": "..."},
    {"fiscal_year": 2024, "revenue": "1100.00", "...": "..."},
    {"fiscal_year": 2025, "revenue": "1210.00", "...": "..."}
  ],
  "market": {"as_of": "2025-12-31", "share_price": "30.00", "shares_outstanding": "100.00", "eps_forward": "1.80"},
  "peers": {"name": "Peer average (FICTIONAL)", "pe": "15.00", "forward_pe": "16.00", "ev_ebitda": "9.00", "pb": "2.00", "ps": "2.00"},
  "news": [{"title": "Kestrel beats estimates as record orders surge", "publisher": "Fictional Wire", "published_at": "2025-12-20", "url": "https://example.invalid/kcmp/1"}]
}
```

Graph state (`state.py`):

```python
class AnalysisState(TypedDict, total=False):
    company: dict[str, Any]                                  # raw, untrusted payload
    financials: CompanyFinancials | None                     # set by prepare
    input_error: str | None                                  # set by prepare
    reports: Annotated[list[AnalystReport], operator.add]    # five parallel writes
    portfolio: PortfolioView                                 # set by the portfolio manager
```

Analyst output (`AnalystReport`): `role`, `title`, `status` ("ok" or "error"), `stance`, `metrics` (Decimal values), `narrative`, `key_points`, `error`.

Portfolio output (`PortfolioView`): `ticker`, `company`, `verdict` ("constructive", "mixed", "cautious" or "incomplete"), `score` (sum of +1, 0, -1), `complete`, `reports` (five, in fixed order), `thesis`, `what_would_change_our_mind`, `pm_error`, `disclaimer`, and the labels `valuation_verdict`, `valuation_confidence`, `risk_verdict`, `financial_health`, `sentiment_verdict`, and `rating` (issued only when `complete`).

Metric keys added in the fix pass (all Decimal):
- Ratio lens: `roa`, `current_ratio`, `quick_ratio`.
- Valuation lens: `ev_to_revenue`, `dividend_yield`, `payout_ratio`, `forward_pe` (only with `eps_forward`), `dcf_bear_per_share`, `dcf_base_per_share`, `dcf_bull_per_share`, `dcf_upside_pct`, `terminal_share`, `peer_premium_pct`.
- Risk lens: `stressed_operating_income`, `stressed_interest_cover`, `cash_runway_months`.
- News lens: `avg_score`, `article_count`, `bullish_count`, `bearish_count`, `risk_flag_count`, `recent_count`.

Labels (verdicts.py and news.py):
- Valuation: SIGNIFICANTLY UNDERVALUED, SLIGHTLY UNDERVALUED, FAIRLY VALUED, SLIGHTLY OVERVALUED, SIGNIFICANTLY OVERVALUED. Confidence HIGH, MEDIUM, LOW.
- Risk: LOW, MODERATE, ELEVATED, HIGH.
- Financial health: STRONG, SOLID, MIXED, WEAK.
- Sentiment: STRONGLY BULLISH, BULLISH, NEUTRAL, BEARISH, STRONGLY BEARISH.
- Rating: STRONG BUY, BUY, HOLD, SELL, STRONG SELL.

LLM reply contracts (JSON text only):
- Analyst: `{"narrative": str (1 to 1200 characters), "key_points": [1 to 5 strings]}`.
- Portfolio manager: `{"thesis": str (up to 1500 characters), "what_would_change_our_mind": [1 to 5 strings]}`.

Verdict rule: any lens in error gives "incomplete", and no rating is issued. Otherwise a score of 2 or more is "constructive", -2 or less is "cautious", and anything else is "mixed".

## 7. Data and memory

- No database. The input is one JSON file per run. The fixtures under `code/tests/fixtures/` are the only seed data, and they are fictional, including the peer block and the six headlines.
- State lives in one process for one run. Nothing is written back.
- No `user_id`: there is one operator and no login. If an API is added, the caller's identity comes only from the authenticated request, never from the LLM, and every per-user query filters on it (AGENTS invariant).
- Retention: the company file is the only input. The LLM provider receives the metrics, the labels, the rating and the company name. Check the provider's data terms before you use real company data.

## 8. Security and isolation

- **Validation.** `CompanyFinancials` checks types, ranges (debt, cash, interest, dividends at least 0; price, shares, total assets and current liabilities above 0), order (unique ascending years) and length. A bare JSON number for money is refused, because `json.loads` would make it a float first. Invalid input becomes `input_error`.
- **The LLM sets no numbers, stances, labels, ratings or tickers.** All of them are computed in Python. The LLM output is text only, parsed by a strict Pydantic model.
- **Prompt injection.** The company name, the headlines and the payload are untrusted text. They appear in the user prompt as data. No tools are bound, so the model cannot call anything. Residual risk: a crafted headline could bias the narrative. The stance, label and rating stay fixed by rules, and a narrative check is an open question (§12).
- **Secrets.** The code reads the env var names listed in `.env.example`. It never prints values. `.env` stays at the repo root and out of git.
- **Disclaimer.** Every `PortfolioView` carries it, the brief prints it, and the code README says it.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Missing or partial company payload | `prepare` sets `input_error`; five error reports; no LLM call; verdict "incomplete"; no rating | `test_graph::test_missing_input_gives_five_error_reports_and_no_llm_calls` |
| Market data missing | Valuation error only; the others run; no rating | `test_graph::test_missing_market_data_fails_only_the_valuation_analyst` |
| Peer block missing | Valuation error only | `test_graph::test_missing_peers_fails_only_the_valuation_analyst`, `test_peers::test_missing_peer_block_is_a_missing_input` |
| No news items | News error only | `test_graph::test_no_news_fails_only_the_news_analyst` |
| Years out of order or duplicated | Validation error at `prepare` | `test_metrics_stance::test_years_must_be_ascending` |
| Negative EPS (CAGR undefined) | Growth error report, not an invented rate | `test_metrics_stance::test_negative_eps_makes_eps_cagr_undefined` |
| Zero or negative denominator (equity, revenue, EBITDA, net income, total assets, peer multiple) | `ValueError` becomes an error report for that lens | `test_ratios::test_divide_refuses_zero_denominator`, `test_peers::test_a_zero_peer_multiple_is_refused`, `test_extra_ratios::test_zero_total_assets_is_refused` |
| Terminal growth above 3%, or discount not above terminal | `ValueError` becomes an error report for the valuation lens | `test_dcf::test_terminal_growth_above_three_percent_is_refused`, `test_dcf::test_discount_must_exceed_terminal_growth` |
| DCF inputs move on a leverage or revenue trigger | Rule-based, with the reason printed; no LLM choice | `test_dcf::test_high_leverage_with_falling_fcf_raises_the_discount_rate`, `test_dcf::test_revenue_falling_twice_sets_growth_to_three_percent` |
| One extreme peer premium dominates | Each premium capped at +/-100% before weighting | `test_peers::test_an_extreme_premium_is_capped_before_weighting` |
| Lens-level stance conflicts with labels | Labels come from the same numbers; the brief prints both | `test_verdicts::test_labels_from_reports_for_the_fixture` |
| LLM replies with prose, not JSON | Parse fails; error report for that lens | `test_graph::test_bad_json_from_one_analyst_is_an_error_report`, `test_narrative::test_rejects_prose_instead_of_json` |
| LLM provider raises (one lens) | Error report; others unaffected | `test_graph::test_provider_exception_in_one_analyst_is_isolated` |
| Portfolio manager call fails | Rule-based view and rating kept; `pm_error` set | `test_graph::test_pm_provider_failure_keeps_the_rule_based_view` |
| A lens's prompt carries another lens's numbers | Each prompt shows its own metrics only | `test_graph::test_each_lens_prompt_shows_only_its_own_metrics` |
| Money maths drift (float rounding) | `Decimal` throughout; ROUND_HALF_EVEN at output | `test_ratios::test_rounding_is_half_even`, golden tests |
| Money sent as a bare JSON number (a float before `Decimal`) | `DecimalStr` refuses a float; `prepare` sets `input_error` | `test_metrics_stance::test_money_as_a_json_number_is_refused`, `test_extra_ratios::test_eps_forward_as_a_json_number_is_refused` |
| Headline substring false alarm ("redefines" contains "fine") | Whole-word matching | `test_news::test_redefines_is_not_a_fine` |
| Headline count not bounded | Clamped to 1 to 20 | `test_news::test_the_headline_count_is_clamped` |
| Percent read as a ratio (debt/equity 102.63 versus 1.03) | D/E is a ratio from raw totals | `test_metrics_stance::test_golden_risk_metrics` |
| Double run or restart | No state is written; a rerun gives the same numbers | P12: two CLI runs compared |
| Analysts not running together | `--trace` prints the finish order | `test_cli::test_trace_shows_all_five_lenses_before_the_pm` |
| Cross-user access | Not applicable in v1 (no users) | Re-open when an API is added |
| Provider call hangs (no timeout) | `LLM_TIMEOUT_S` (default 60 s) is passed to `ChatAnthropic(timeout=)` and checked before the client is built. A timed-out call is one failed attempt: the analyst retries once, then shows an error report. The SDK's own `max_retries=2` also retries timeouts, so one call can take up to about three timeouts plus the backoff. Live timeout not run | `test_llm_timeout::test_get_llm_passes_the_timeout_to_the_client`; live run Untested |

## 10. Evaluation plan

**Offline (pytest, every run, no network)**
- Golden values: ratios to 4 dp, multiples to 2 dp, percentages to 1 dp, quality to 1 dp. Values come from the fixture and from hand-worked inputs. The DCF fixture value is hand-worked to about 0.001; the test asserts 30.92.
- Identity: with growth 0 and terminal 0, the DCF enterprise value equals FCF divided by the rate.
- Rating: all 20 cells of the site's table, and the label bands at their edges.
- News: the fixture aggregate is 0.000 on six headlines, with two bullish, two bearish and one risk flag.
- Fan-out: each lens is called once and the portfolio manager once (counted by the scripted fake).
- Synthesis: the portfolio manager's prompt contains all five lens reports and the rating.
- Brief: the fixture brief shows the rating derivation, the DCF inputs with reasons, the sources, and is under 800 words.
- Failure cases from §9.
- Target: all green, under 5 s. Not yet run.

**Live (later, needs keys, not in the offline suite)**
- Ten synthetic companies with hand-computed metrics, stored as fixture JSON. Target: 0 numeric mismatches in metric output.
- Narrative agreement: each narrative agrees with its stance and label, checked by a rubric or a small judge chosen in P12. Target: at least 9 of 10.
- Narrative numbers: no number in a narrative that is absent from the metrics. Target: 0 unexplained numbers, once the check exists (§12).
- Portfolio manager cites all five lenses: 10 of 10.

## 11. Cost and latency budget

Calls per run: five lenses plus one portfolio manager, so six. The news and risk lenses add no calls.

| Call | Input tokens (estimate) | Output tokens (estimate) |
|---|---|---|
| Each lens (times 5) | about 600 (system 180, metrics and stance 300, rules 120) | about 150 |
| Portfolio manager | about 1,400 (five reports and the rating) | about 250 |
| Run total | about 4,400 | about 1,000 |

Cost: the price is a placeholder of US$1 per million input tokens and US$5 per million output tokens, a Haiku-class list price. Check the current Azure price sheet before you quote it. At those rates a run costs about 4,400 x US$1/M + 1,000 x US$5/M, which is about US$0.0094. That is under the N2 target of US$0.01, with little room. Measure in P12.

Site comparison: the site's single-agent question costs 1,606 input and 1,045 output tokens on a small model, or $0.0024915. Its agent meeting costs 20,373 and 7,575, or $0.1012 on a flagship model. `app/costs.py` reproduces both (P11). Six cost levers from the site: tier the models (later), batch overnight runs (later, not needed for one run), cache the prompt prefix (later, the prompts are short), cache results in the app (the payload is read once per run), and set a budget with an alert (later, needs spend data). Only the calculator is coded.

Latency: prepare and maths take under 50 ms. The five lenses run in parallel, so their wait is the slowest one, about 2 to 4 s. The portfolio manager call follows, about 3 to 6 s. The expected p50 is 6 to 8 s, and the p95 target is 12 s (N1). Measure in P12. Do not trust this estimate.

## 12. Open questions

1. **Number check (closed 27 Nov; words and the PM thesis closed 28 Nov).** `app/numbercheck.py` pulls the numbers out of each narrative and key point and compares them with the metric values: each metric, the same metric times 100, the fiscal years and the 20% stress. A number the metrics do not hold fails that analyst's report with `narrative number not in the metrics: ...`. Other lenses still run. A rounded number is accepted at its own precision (17 matches 16.9).
   - Decided 28 Nov: reference default; learner may change. Number words (zero to ninety-nine, with a hyphen allowed) are checked only when a unit follows (percent, points, times, million, billion, years, quarters). "One of the reasons" is prose and passes. Hundreds and larger words are not checked.
   - Decided 28 Nov: reference default; learner may change. The PM thesis and its "what would change our mind" lines use the same check (`app/synthesis.py` `_thesis_numbers_missed`). A failure drops the thesis and keeps the rule-based view with `pm_error` set; there is no retry for the PM. Test: `tests/test_thesis_check.py`.
2. **Real data.** Which licensed source replaces the fixture (site: Yahoo Finance through `yfinance`, free but unofficial)? How are its currency, fiscal calendar and units handled? Sector peer lists come from the same source (row 32).
3. **Stance and label thresholds.** Are the teaching thresholds sensible across sectors? Banks and insurers need different ratios. The site's ±15 and ±30 bands and our risk and sentiment bands are all teaching values.
4. **Retries, backoff and a USD cap (27 Nov; closed 28 Nov, reference defaults).** Each lens gets one retry (`analysts.MAX_ATTEMPTS = 2`), covering a provider error, a bad JSON reply and a number the metrics do not hold.
   - Decided 28 Nov: reference default; learner may change. Exponential backoff: 1 s before the retry, doubling per retry (`app/retry.py` `BACKOFF_BASE_SECONDS = 1.0`). The sleep is injectable, and the test suite sets the base to zero. Test: `tests/test_analyst_retry.py`.
   - Decided 28 Nov: reference default; learner may change. USD cap of 0.05 per run (`app/budget.py` `DEFAULT_CAP_USD`), priced at the small tier in `app/costs.py`, from the token counts each reply reports. The cap is checked before each call, so one call can overshoot by its own cost. A call refused by the cap becomes an error report. Test: `tests/test_budget.py`.
   - Decided 29 Nov: reference default; learner may change. Per-call timeout `LLM_TIMEOUT_S` in seconds, default 60, in `app/core/llminfo.py` (`llm_timeout_seconds`, passed as `timeout=` to `ChatAnthropic`). Unset or blank means 60. A value that is not a finite positive number raises `ValueError` before any client is built. The SDK's default `max_retries=2` is kept, so the worst case per call is about three timeouts plus the analyst retry. Tests: `tests/test_llm_timeout.py` (offline). No tool timeout: v1 makes no search or HTTP call (the payload is read from the file), so `TOOL_TIMEOUT_S` is not added; add it with the live fetch (row 18).
5. **Verdict rule.** Should "incomplete" still show a partial verdict? Today the rating is withheld.
6. **PM inputs.** Should the portfolio manager also see the raw metrics, or only the reports and labels?
7. **Hosting.** Stay a CLI, or add a FastAPI router like Trip Buddy's? An API brings the `user_id` rules into scope.
8. **Peer weighting.** The ±100% cap stops one extreme multiple. Should the peer median replace the average instead? Compare the two on the fixture and on the live peer lists.
9. **Our own choices that the site does not give.** The growth cap at 12% and the floor at 6%, the 3% growth when revenue falls twice, the 10% discount rate when leverage and FCF both worsen, the recency rule for sentiment confidence, and the risk and register thresholds. Each needs a sensitivity check before a learner relies on it (ADR-003).
10. **Forward P/E and eps_forward.** The site's ratio dictionary includes forward P/E. Our fixture supplies it, but a live feed may not. The metric is optional, so the peer premium then drops that weight.

**Stated choices in item 9 (27 Nov, values as in the code).** Growth cap 12% and floor 6% (`dcf.py` `GROWTH_CAP`, `GROWTH_FLOOR`). Growth moves only when the FCF CAGR is more than 3 points from 8% (`CAGR_GAP`). Growth 3% when revenue fell in both latest years (`SHRINKING_GROWTH`). Discount 10% when debt/equity is above 3.0 and FCF fell (`LEVERAGE_TRIGGER`, `RAISED_DISCOUNT`). Base discount 9%, terminal growth fixed at 3% (`MAX_TERMINAL`). Bull and bear move growth by 2 points and discount by 1 point (`GROWTH_STEP`, `DISCOUNT_STEP`). Peer weights 30, 25, 20, 15 and 10. Peer premium cap ±100%. **Sensitivity: run 28 Nov** (`app/sensitivity.py`, `tests/test_sensitivity.py`). Each row changes one constant and reruns the base case on the fixture (stated default 30.92 USD per share):

| Constant | Values tried | Base value (USD/share) | Moved the inputs? |
|---|---|---|---|
| `GROWTH_CAP` | 0.10, **0.12**, 0.15 | 28.34, **30.92**, 35.13 | Yes at 0.10 and 0.15 (growth follows the cap) |
| `GROWTH_FLOOR` | 0.04, 0.06, 0.08 | 30.92 each | No: the FCF CAGR (20.2%) is above the floor |
| `CAGR_GAP` | 0.02, 0.03, 0.05 | 30.92 each | No: growth is capped at 12% for every gap |
| `SHRINKING_GROWTH` | 0.02, 0.03, 0.04 | 30.92 each | No: revenue did not fall twice |
| `LEVERAGE_TRIGGER` | 2.0, 3.0, 4.0 | 30.92 each | No: debt/equity is 0.33 |
| `RAISED_DISCOUNT` | 0.10, 0.11, 0.12 | 30.92 each | No: the leverage rule does not fire |

Reading: on this fixture only the growth cap changes the answer, so the cap is the choice a learner must defend. The other five constants show up only for a company that trips their rule. The leverage row is tested on a levered, falling-FCF variant (debt 4,000): at 3.0 the rule raises the discount to 10% (the stated default), and at 4.0 the discount returns to 9% and the value rises by a positive USD amount. A percent is not shown against a negative base (the variant's base is about minus 19.94 USD per share).

### Hand check of the golden values (27 Nov open-items pass)

Worked by hand from `tests/fixtures/kestrel_financials.json`. No code was run. Units: USD millions, per-share in USD.

**DCF (`test_fixture_dcf_value_is_hand_worked`, expects 30.92).**
- Inputs. FCF 130.00 (FY2025). Net debt 360 − 190 = 170. Shares 100. Growth 12%: FCF went from 90 to 130 over two years, a CAGR of √(130/90) − 1 = 20.2%, which is more than 3 points from 8% and so is capped at 12%. Discount 9%: debt/equity 360 / 1100 = 0.33 is below 3.0, so no raise. Terminal 3%.
- Five explicit years, FCF × 1.12 each year: 145.600, 163.072, 182.641, 204.558, 229.104.
- Discount factors 1.09¹ to 1.09⁵: 1.09, 1.1881, 1.2950, 1.4116, 1.5386.
- Present values: 133.578, 137.254, 141.033, 144.914, 148.902. Sum 705.681 (the test comment said 705.67; corrected).
- Terminal value at year 5: 229.104 × 1.03 / (0.09 − 0.03) = 3932.96. Present value 3932.96 / 1.5386 = 2556.15.
- Enterprise value 705.68 + 2556.15 = 3261.83. Equity 3261.83 − 170 = 3091.83. Per share 3091.83 / 100 = 30.92. Terminal share 2556.15 / 3261.83 = 78.4%, which is inside the test's 75% to 80% band.

**Peer premium (`test_fixture_weighted_premium_uses_all_five_multiples`, expects 16.9).**
- Company multiples at price 30.00, market cap 3000 (30 × 100). P/E 30 / 1.65 = 18.18. Forward P/E 30 / 1.80 = 16.67. EV 3000 + 360 − 190 = 3170, EBITDA 242 + 60 = 302, so EV/EBITDA 3170 / 302 = 10.50. P/B 3000 / 1100 = 2.73. P/S 3000 / 1210 = 2.48.
- Peer averages from the fixture: P/E 15, forward P/E 16, EV/EBITDA 9, P/B 2, P/S 2.
- Premiums: forward 16.67 / 16 − 1 = 4.19%. EV/EBITDA 10.50 / 9 − 1 = 16.67%. P/E 18.18 / 15 − 1 = 21.2%. P/S 2.48 / 2 − 1 = 24.0%. P/B 2.73 / 2 − 1 = 36.5%. None reaches the ±100% cap.
- Weighted: 0.30 × 4.19 + 0.25 × 16.67 + 0.20 × 21.2 + 0.15 × 24.0 + 0.10 × 36.5 = 1.26 + 4.17 + 4.24 + 3.60 + 3.65 = 16.91. Weights sum to 1.00, so the result is 16.9.

**Result.** Both expected values are correct, so no test value changed. The test comment for the DCF was corrected to 705.68.

## 13. Four senior interview questions

1. **Why does the LLM never compute a ratio, a label or a rating, and how would you prove the narrative did not drift from the numbers?**
   Hint: deterministic metrics and rules with golden tests; the LLM gets the numbers and labels as input only. A narrative number check and a judge are the next layers.
2. **Why LangGraph for this job, and when would you pick CrewAI instead?**
   Hint: explicit typed state, reducers and fan-in; LangChain model classes; offline fakes. CrewAI suits role-play crews with little branching. See ADR-001.
3. **One lens's model call times out. What does the user see, and what does the system cost you?**
   Hint: an error report for that lens; verdict "incomplete" and no rating; no silent retry without a cap, because retries multiply latency and cost. Talk about per-call timeouts.
4. **Why `Decimal` for ratios, and what do you do with a CAGR on negative earnings?**
   Hint: float drift and rounding in golden tests; ROUND_HALF_EVEN. CAGR is undefined, so raise and report. Do not invent a rate.
