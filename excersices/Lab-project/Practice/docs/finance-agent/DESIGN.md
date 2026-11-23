# Finance Agent: design doc

Bot id `finance-agent` · route `/api/finance-agent` · folder `api/bots/finance_agent/` · written 23 Nov 2026.
Course reference: Project 2, "AI agents in finance", Sections 1–2 (Labs 1A–2F, fictional Future with Shivank Bank). This doc is **my own design**, as one bot on the shared platform ([../PLATFORM.md](../PLATFORM.md)).

> Educational project with a fictional bank. Not investment advice. Trades are **paper trades** saved to a table, never real orders.

## 1. Problem framing (the work ask)
> "You've joined the bank's AI team. Analysts, fund managers and advisors keep walking up to your desk: *What's NVIDIA trading at? Give me Apple's ratios and what they mean. Buy, hold or sell on Apple, with reasons? Latest Eurozone news, Reuters only, with links? My portfolio is 40% tech; rebalance it within our rules.*"

- **User:** an analyst or PM in the playground. One desk, many asks.
- **Product:** **one "Research desk" bot** that routes each ask to the right skill, uses live data through tools, and never decides money moves without a human.
- **Success:** live numbers (never from model memory), every number in a memo matches the tool data, news items always carry a link and a date, and rebalances always satisfy the house rules and are approved by a human.

## 2. Requirements

**Functional (skills)**

| Skill | Example ask | Course lab it replaces |
|---|---|---|
| S-quote | "What is NVDA trading at, and as of when?" | 1C |
| S-fundamentals | "Apple's liquidity ratios, and what each one means" | 2A |
| S-recommend | "Buy, hold or sell Apple? What would change your mind?" | 2F |
| S-news | "Latest 5 Eurozone financial news, Reuters only, last 2 days, with links" | 2E |
| S-rebalance | "Tech 40, Healthcare 25, Financials 20, Energy 10, Industrials 5. Rebalance." | 2B + 2C |
| S-earnings *(stretch)* | Paste a transcript → a typed card | 1A |

**Non-functional**
- **Freshness:** price answers include the data date (the "lie detector").
- **Correctness:** ratios and prices come from tools; rule checks are Python; the LLM interprets only.
- **Resilience:** Yahoo can rate-limit, so use a cache in Postgres plus offline fixtures. Every tool result says `source: live | cache | fixture` and `as_of`.
- **Safety:** ticker validation, scope guardrail, a disclaimer appended **by code**, and a human approval before any (paper) trade.
- **Latency:** quote under 8 s, memo under 30 s, news under 45 s (at most 3 search rounds).
- **Testable:** tools and rule checks are plain functions with pytest; no LLM needed.

**Out of scope (v1):** real brokerage, intraday streaming prices, multi-currency portfolios, charts.

## 3. Course approach vs my design (decisions)

| # | Decision | Course | Mine | Why |
|---|---|---|---|---|
| D1 | Framework | OpenAI Agents SDK, `Runner` | LangGraph + `ChatAnthropic` (Azure Foundry) | Repo rule; same platform as Trip Buddy and NPS |
| D2 | One bot or many | A separate script per lab | **One bot, intent router** → conditional edges per skill | A desk has one door; shared profile, memory and guardrails; one entry in the UI |
| D3 | Market data | `yfinance` + `financetoolkit` (FMP key) | **`yfinance` only** (price + `Ticker.info` ratios), cache + fixtures | No extra API key; caching makes demos reliable. FMP/financetoolkit is a stretch if a ratio is missing. |
| D4 | Buy/Hold/Sell relay | 3 LLM agents pass a JSON string | **Retrieval in code**, then the analysis and decision LLM nodes with **Pydantic** contracts, then a number fact check | Fetching numbers doesn't need an LLM; typed batons; auditable |
| D5 | News verification | An LLM judge only | **Code checks first** (domain = reuters.com, date in window, item count, link present), **then** an LLM judge for relevance; max 3 rounds | Cheap, exact checks belong in code; the LLM judges only what code can't |
| D6 | Rebalancing | An LLM proposes; the user tweaks in chat | LLM proposes → **Python validates the rules** (sector cap, defensive minimum, sum = 100) → **approval card** → paper trade bound to the payload hash | Money moves need deterministic rules and a human. Same pattern as Trip Buddy booking. |
| D7 | Memory | `SQLiteSession` + ChromaDB | Working = shared LangGraph checkpointer; episodic = `fin_memories` (pgvector, per user) in F6 | One Postgres for everything, the same as Trip Buddy |
| D8 | Client profile | In the prompt | **Input card** onboarding (risk tolerance, horizon, max sector %, min defensive %), saved to `fin_profiles` | Reuses the platform card; rules become per client, not hard-coded |

## 4. Architecture

```mermaid
flowchart LR
    START((start)) --> router[router<br/>structured Intent]
    router -- quote / fundamentals --> research[research_agent<br/>tool calling]
    router -- recommend --> retrieve[retrieve_fundamentals<br/>python] --> analyse[analysis<br/>AnalysisReport] --> decide[decision<br/>Decision] --> memo_check[memo_fact_check<br/>python]
    router -- news --> search[news_search<br/>Tavily] --> digest[news_digest<br/>NewsDigest] --> ncheck[news_check<br/>python + LLM judge]
    ncheck -- "fail and rounds < 3" --> search
    router -- rebalance --> profile[load_profile<br/>input interrupt if missing] --> parse[parse_portfolio] --> propose[propose_rebalance] --> validate[validate_rules<br/>python]
    validate -- "invalid, once" --> propose
    validate -- valid --> approve[approval interrupt]
    approve -- "reject + feedback" --> propose
    approve -- approve --> trade[record_paper_trade]
    router -- other --> scope[scope_reply]
    research --> respond[respond<br/>adds disclaimer]
    memo_check --> respond
    ncheck -- "pass or limit" --> respond
    trade --> respond
    scope --> END((end))
    respond --> END
```

### Tools (plain Python, wrapped with `@tool` only where an LLM chooses them)

| Tool | Returns | Used by |
|---|---|---|
| `get_latest_price(ticker)` | `price, currency, as_of (date), source` | research_agent |
| `get_fundamentals(ticker, families)` | profitability / valuation / liquidity ratios, `missing[]`, `as_of`, `source` | research_agent, retrieve_fundamentals (called in code) |
| `search_news(query, region)` | Tavily results restricted to reuters.com | news_search (called in code) |
| `check_rules(weights, profile)` | `{ok, violations[]}`: sector cap, defensive minimum, sum | validate_rules (code) |
| `validate_ticker(symbol)` | ok / reason (pattern + restricted list) | a guard inside every ticker tool |

## 5. State and contracts

```python
class FinState(TypedDict, total=False):
    message: str
    intent: str                     # quote | fundamentals | recommend | news | rebalance | other
    tickers: list[str]
    region: str | None
    profile: dict[str, Any]         # from fin_profiles
    fundamentals: dict[str, Any]
    analysis: dict[str, Any]        # AnalysisReport
    decision: dict[str, Any]        # Decision
    news_digest: dict[str, Any]     # NewsDigest
    news_feedback: list[str]
    news_rounds: int
    portfolio: dict[str, float]     # current weights, %
    proposal: dict[str, Any]        # RebalanceProposal
    rule_errors: list[str]
    propose_attempts: int
    reply: str
```

**Pydantic hand-offs (`schemas.py`):** `Intent`, `AnalysisReport` (profitability and valuation ratings from fixed words `strong|neutral|weak`, `cheap|fair|expensive`, evidence[], risks[]), `Decision` (`stance: Literal["BUY", "HOLD", "SELL"]`, reasons[3], watchlist[3]), `NewsItem` (title, published_date, url, why_it_matters), `NewsDigest(items)`, `NewsVerdict(score: Literal["successful", "unsuccessful"], feedback)`, `Portfolio(weights)`, `Trade(sector, action: Literal["buy", "sell"], pct)`, `RebalanceProposal(trades, target_weights, rationale, assumptions[])`.

**Interrupts (existing platform cards only):**
- `input`: "Your investment profile", with fields `risk_tolerance` (select: Conservative / Balanced / Growth), `horizon` (select: < 3 yrs / 3–7 yrs / 7+ yrs), `max_sector_pct` (select: 25 / 30 / 35), `min_defensive_pct` (select: 20 / 30 / 40). `allow_skip` → Balanced defaults.
- `approval`: "Apply this rebalance (paper trade)?". `details` = one row per trade ("Sell Tech · 8%"), plus rows for the before → after defensive share and the largest sector. `total` = "Turnover 16%". `payload` = target weights + trades.

## 6. Data

| Table | Columns | Purpose |
|---|---|---|
| `fin_profiles` | `user_id` PK/FK users, `risk_tolerance`, `horizon`, `max_sector_pct`, `min_defensive_pct`, `updated_at` | Per-client rules (D8) |
| `fin_market_cache` | `ticker`, `kind` (price/fundamentals), `payload` JSONB, `fetched_at`; PK (`ticker`, `kind`) | TTL cache: price 15 min, fundamentals 24 h |
| `fin_paper_trades` | `id` PK, `user_id` FK, `thread_id`, `payload` JSONB, `payload_hash`, `approved_at` | What was approved, exactly |
| `fin_memories` (F6) | `id`, `user_id`, `content`, `embedding vector(768)`, `metadata` JSONB, `created_at` | Episodic "journal" per user, the Trip Buddy pattern |

Offline fixtures: `bots/finance_agent/fixtures/{AAPL,NVDA,MSFT}.json`, saved from one live run by a script, used when Yahoo fails.

## 7. Guardrails and security

| Guardrail | Where | Rule |
|---|---|---|
| Input / scope | `router` → `other` | Not a finance-desk ask → short polite reply, no tools |
| Tool | `validate_ticker` | `^[A-Z][A-Z0-9&-]{0,11}(\.[A-Z]{1,3})?$` (covers `AAPL`, `BRK.B`, `RELIANCE.NS`, `M&M.NS`) and not on `RESTRICTED_TICKERS` in config |
| Task | `memo_fact_check` | Every ratio quoted in the memo equals the tool value (rounded) |
| Output | `respond` | Appends "Educational demo, not investment advice." **in code** |
| Human | approval card | No paper trade without Approve; book the payload, not a regenerated plan |
| Secrets | `.env` | `TAVILY_API_KEY`; never printed; tools read config, never the LLM |

## 8. Eval plan

| Metric | How | Target |
|---|---|---|
| Router accuracy | 20 labelled asks in `evals/intents.jsonl` | ≥ 95% |
| Numeric fidelity | Memo numbers vs tool data (`memo_fact_check`) over 5 tickers | 100% |
| Freshness | Quote answers include an `as_of` within the last 5 trading days | 100% |
| News validity | Items with a reuters.com link and a date in the window, after the loop | 100% of shown items |
| Rebalance safety | Final proposals pass `check_rules` | 100% |
| Latency / cost | LangSmith per skill | Section 2 targets; ₹ per run recorded |

## 9. Risks and open questions
- **Yahoo field gaps:** some `Ticker.info` keys can be missing. The tool returns `missing[]` and the memo must say "not available", never guess.
- **Tavily dates:** result fields vary. If there's no published date, the item fails the code check and is dropped.
- **Haiku and long JSON:** keep the schemas small; set `max_tokens` per node (S4).
- **Disclaimer fatigue:** keep it to one line at the end, added in code.
