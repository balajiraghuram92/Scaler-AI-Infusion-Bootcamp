# Finance Agent: implementation details

How to build each phase in [PHASES.md](PHASES.md). Format for each piece: **Why → names to look up → pseudocode → reference card (collapsed; try first)**. Cards show only the tricky parts.

## File layout (all under `Practice/api/`)

```
bots/finance_agent/
  __init__.py
  router.py              # 3 lines: build_bot_router(finance_graph)            (F0)
  graph.py               # FinState, nodes, edges, compile                      (F0, F2–F6)
  config.py              # TTLs, ratio families, sectors, restricted tickers, defaults (F1)
  schemas.py             # Intent, AnalysisReport, Decision, NewsDigest, ...    (F2–F5)
  prompts.py             # one prompt per LLM node                              (F2–F5)
  tools.py               # validate_ticker, get_latest_price, get_fundamentals, ratios_from_info (F1)
  cache.py               # cache_get / cache_put on fin_market_cache, load_fixture (F1)
  news.py                # search_news, check_digest                           (F4)
  rebalance.py           # parse helpers, check_rules, apply_trades, payload_hash (F5)
  store.py               # FinProfile, FinMarketCache, FinPaperTrade, FinMemory models
  fixtures/              # AAPL.json, NVDA.json, MSFT.json                      (F1)
  scripts/
    try_tools.py
    snapshot_fixtures.py
tests/
  test_finance_tools.py  # pure functions only: validate_ticker, ratios_from_info, check_rules, apply_trades, check_digest
```
**Split pure from impure:** `ratios_from_info(info_dict)`, `check_rules`, `apply_trades` and `check_digest` take plain data, so they're testable without the network, the DB or an LLM. `get_*` functions do the I/O and call the pure ones.

---

## F0 · Scaffold
Same as NPS N0: package, `router = build_bot_router(finance_graph)`, a hello node, `("finance-agent", finance_agent_router)` in `bots/__init__.py`, and a `bots.ts` entry with suggestions such as "What's NVDA trading at?" and "Buy, hold or sell Apple?".

---

## F1 · Market data tools

**Why:** the LLM's memory is stale (course Lab 1B). Every "now" fact comes through a tool, and the tool says how fresh it is.

### config.py
- `PRICE_TTL_MIN = 15`, `FUNDAMENTALS_TTL_H = 24`
- `RATIO_FAMILIES`: family → {display name → `Ticker.info` key} (card below)
- `SECTORS = ["Tech", "Healthcare", "Financials", "Energy", "Industrials", "Utilities", "Consumer", "Bonds", "Cash"]`, `DEFENSIVE = {"Healthcare", "Utilities"}`
- `DEFAULT_PROFILE = {"risk_tolerance": "Balanced", "horizon": "3–7 yrs", "max_sector_pct": 35, "min_defensive_pct": 30}`
- `RESTRICTED_TICKERS = set()` (add one to demo the guardrail)

### Pseudocode
1. `validate_ticker(symbol)` → uppercase and strip; regex check; not restricted → `(True, "")`, else `(False, reason)`.
2. `get_latest_price(ticker)`: validate → cache (15 min) → `yf.Ticker(t).history(period="5d")` → last `Close` + its index date → cache_put → `source: "live"`. On any exception: fixture → `source: "fixture"`; else `{"error": ...}`.
3. `ratios_from_info(info, families)` (pure): for each display name, read the key. Present → round to 4 places; missing → `None` and add it to `missing[]`.
4. `get_fundamentals(ticker, families=("profitability", "valuation", "liquidity"))`: validate → cache (24 h) → `yf.Ticker(t).info` → `ratios_from_info` → cache_put. Same fallbacks.
5. `snapshot_fixtures.py`: call both tools live for 3 tickers and write `fixtures/<T>.json`.

**Names:** `yfinance.Ticker`, `.history(period=...)`, `DataFrame["Close"].iloc[-1]`, `DatetimeIndex[-1].date()`, `.info` (a dict), `re.fullmatch`, `datetime.now(timezone.utc) - timedelta(...)`, `json.load`, SQLAlchemy `merge()` (an upsert by primary key).

<details><summary>Reference: ratio families and get_latest_price</summary>

```python
# config.py  (yfinance returns margins and returns as fractions, e.g. 0.469 = 46.9%)
RATIO_FAMILIES = {
    "profitability": {"Gross Margin": "grossMargins", "Operating Margin": "operatingMargins",
                      "Net Profit Margin": "profitMargins", "Return on Assets": "returnOnAssets",
                      "Return on Equity": "returnOnEquity"},
    "valuation": {"Price-to-Earnings": "trailingPE", "Forward P/E": "forwardPE",
                  "Price-to-Book": "priceToBook", "EV-to-EBITDA": "enterpriseToEbitda",
                  "EV-to-Sales": "enterpriseToRevenue"},
    "liquidity": {"Current Ratio": "currentRatio", "Quick Ratio": "quickRatio"},
}
PERCENT_RATIOS = {"Gross Margin", "Operating Margin", "Net Profit Margin", "Return on Assets", "Return on Equity"}
```

```python
# tools.py
import re
import yfinance as yf
from bots.finance_agent import config
from bots.finance_agent.cache import cache_get, cache_put, load_fixture

_TICKER = re.compile(r"[A-Z][A-Z0-9&-]{0,11}(\.[A-Z]{1,3})?")   # AAPL, BRK.B, RELIANCE.NS, M&M.NS


def validate_ticker(symbol: str) -> tuple[bool, str]:
    s = (symbol or "").strip().upper()
    if not _TICKER.fullmatch(s):
        return False, f"{symbol!r} doesn't look like a ticker"
    if s in config.RESTRICTED_TICKERS:
        return False, f"{s} is on the restricted list"
    return True, ""


def get_latest_price(ticker: str) -> dict:
    ok, reason = validate_ticker(ticker)
    if not ok:
        return {"error": reason}
    t = ticker.strip().upper()
    if cached := cache_get(t, "price", max_age_min=config.PRICE_TTL_MIN):
        return {**cached, "source": "cache"}
    try:
        hist = yf.Ticker(t).history(period="5d")
        if hist.empty:
            raise ValueError("no rows returned")
        data = {"ticker": t, "price": round(float(hist["Close"].iloc[-1]), 2),
                "as_of": str(hist.index[-1].date())}
        cache_put(t, "price", data)
        return {**data, "source": "live"}
    except Exception as e:
        if fx := load_fixture(t, "price"):
            return {**fx, "source": "fixture"}
        return {"error": f"price unavailable for {t}: {e}"}
```
Check the `info` key names against your installed yfinance version (`print(sorted(yf.Ticker("AAPL").info))`). Missing keys must come back as `None` plus a `missing[]` entry, never as a guess.
</details>

**Verify:** `python -m bots.finance_agent.scripts.try_tools` prints AAPL and NVDA. Run it twice: the second run says `cache`. Turn Wi-Fi off: it says `fixture`.

---

## F2 · Router + research agent

**Why:** one desk, many asks. Classify once, then send each ask down the path built for it.

**Pseudocode:**
1. `Intent(intent: Literal["quote", "fundamentals", "recommend", "news", "rebalance", "other"], tickers: list[str], region: str | None)`.
2. `router` node: `get_chat_model().with_structured_output(Intent)`, with a prompt that lists each intent with one example. Return the state fields.
3. `research_agent`: tools = `get_latest_price`, `get_fundamentals` wrapped with `@tool` (precise docstrings). The prompt includes **today's date** and "always state the as_of date; if a tool returns error or missing, say so". Return `{"reply": ...}`.
4. `scope_reply`: a fixed text, no LLM.
5. `respond`: append the disclaimer **in code** for recommend and rebalance replies.

**Names:** `with_structured_output`, `typing.Literal`, `add_conditional_edges("router", route_intent, {...})`, `langchain.agents.create_agent` (or `langgraph.prebuilt.create_react_agent`), `datetime.date.today().isoformat()`.

<details><summary>Reference: router wiring</summary>

```python
def route_intent(state: FinState) -> str:
    return state.get("intent", "other")

builder.add_edge(START, "router")
builder.add_conditional_edges("router", route_intent, {
    "quote": "research_agent",
    "fundamentals": "research_agent",
    "recommend": "retrieve_fundamentals",
    "news": "news_search",
    "rebalance": "load_profile",
    "other": "scope_reply",
})
builder.add_edge("research_agent", "respond")
builder.add_edge("scope_reply", END)
builder.add_edge("respond", END)
```
Until F3–F5 exist, map those intents to a `not_built_yet` node that replies "Coming in F3", so the graph always compiles.
</details>

**Verify:** "What's NVDA trading at, and as of when?" → steps show `router` → `research_agent`, and the reply has a price plus a date. "Tell me a joke" → `scope_reply`.

---

## F3 · Buy / Hold / Sell relay

**Why:** separate **facts** (code), **interpretation** (analysis LLM) and **decision** (decision LLM), so every claim can be traced to a number.

**Pseudocode:**
1. `retrieve_fundamentals` (code): `get_fundamentals(ticker, ("profitability", "valuation"))`. Build a **facts table in code**: display strings like "Gross Margin 46.9%" and "P/E 36.4". Store both the raw values and the display table.
2. `analysis` node: input = the facts table only. `AnalysisReport`: `profitability: {rating: Literal["strong", "neutral", "weak"], evidence[]}`, `valuation: {rating: Literal["cheap", "fair", "expensive"], evidence[]}`, `risks[2–3]`. Prompt rule: "quote numbers exactly as written in the facts table; compare with what's typical for the sector; note when a denominator distorts a ratio (e.g. ROE with small equity)".
3. `decision` node: input = the AnalysisReport only. `Decision(stance: Literal["BUY", "HOLD", "SELL"], reasons[3], watchlist[3])`.
4. `memo_fact_check` (code): extract every number with `%` or a decimal point from the evidence and reasons; each must appear in the facts table's display values. On failure: re-run `analysis` once with the failures, else add a ⚠️ line.
5. Format the memo **in code**: the stance headline, the facts table (rendered by code), the reasons, the watchlist, the risks, data `as_of` and `source`. Return it as `reply`.

**Names:** nested Pydantic models, `model_dump()`, `re.findall(r"\d+(?:\.\d+)?%?", text)`, string formatting `f"{v*100:.1f}%"`.

**Design note for interviews:** the numbers table is printed by code, so the LLM can't mis-copy it. The fact check only has to police the numbers the LLM quotes in its prose.

**Verify:** "Buy, hold or sell Apple?" → steps `router → retrieve_fundamentals → analysis → decision → memo_fact_check → respond`. Edit one evidence number by hand in a test and confirm the check flags it.

---

## F4 · Verified news loop (evaluator–optimizer)

**Why:** a hallucinated or week-old headline can trigger a wrong trade. Verify with code where possible, and with an LLM only for what code can't judge.

**Pseudocode:**
1. `search_news(query, region)`: `TavilySearch(max_results=10, topic="news", include_domains=["reuters.com"], time_range="week")`; return the raw results.
2. `news_digest` node: LLM → `NewsDigest(items[NewsItem(title, published_date, url, why_it_matters)])`, built **only from the given results**, n items; include the previous round's feedback if any.
3. `check_digest(digest, n, window_days=2)` (pure): every url host ends with `reuters.com`; `published_date` parses and is within the window; the item count is ≥ n. Return the error strings.
4. `news_check` node: code errors → `unsuccessful` with those errors (no LLM call). Else LLM `NewsVerdict` on "relevant to {region}?". `news_rounds += 1`.
5. Route: successful **or** `news_rounds >= 3` → `respond`, showing only items that passed the code check and noting how many were dropped; else → `news_search`.

**Names:** `langchain_tavily.TavilySearch`, `.invoke({"query": ...})`, `urllib.parse.urlparse(url).hostname`, `datetime.fromisoformat` / `dateutil.parser.parse`, cycles via `add_conditional_edges` back to an earlier node.

**Watch out:** the window comes from `datetime.now()` **at run time**, not at import time (the course's notebook gotcha).

---

## F5 · Rebalance with approval

**Why:** money moves need deterministic rules **and** a human. Same pattern as Trip Buddy's booking: propose → validate → approve → act on the exact payload.

**Pseudocode:**
1. `load_profile`: read `fin_profiles` for `user_id`. Missing → `interrupt(input card)` → save after resume (default on skip).
2. `parse_portfolio`: LLM → `Portfolio(weights: dict[str, float])` mapped to `config.SECTORS`; then **code** checks the sum (≈ 100).
3. `check_rules(weights, profile)` (pure): sum = 100 ± 0.5; no negatives; every sector ≤ `max_sector_pct`; Healthcare + Utilities ≥ `min_defensive_pct` → `{ok, violations[], defensive_pct}`.
4. `propose_rebalance`: LLM → `RebalanceProposal(trades, target_weights, rationale, assumptions)`. The prompt includes the current weights, the violations, the profile, and any reject feedback.
5. `validate_rules`: `apply_trades(current, trades)` must equal `target_weights`, **and** `check_rules(target)` must be ok. Invalid and attempts < 2 → back to propose with the errors.
6. `approval` node: card rows per trade, before/after defensive %, largest sector; `payload = {"current", "target", "trades"}`; `decision = interrupt(card)`.
7. Approve → `record_paper_trade(payload, payload_hash(payload))`. Reject with feedback → `propose_rebalance` (counts as an attempt).

**Names:** `interrupt`, `Command(resume=...)`, `hashlib.sha256`, `json.dumps(..., sort_keys=True)`, `math.isclose`, SQLAlchemy insert.

**Watch out (as in NPS N6):** the approval node re-runs from the top on resume. Build the card from state only (no LLM call, no `uuid4`, no DB write before `interrupt()`).

<details><summary>Reference: rebalance.py pure functions</summary>

```python
import hashlib
import json
from bots.finance_agent import config


def check_rules(weights: dict[str, float], max_sector_pct: float, min_defensive_pct: float) -> dict:
    violations = []
    total = sum(weights.values())
    if abs(total - 100) > 0.5:
        violations.append(f"weights sum to {total:.1f}%, not 100%")
    for sector, w in weights.items():
        if w < 0:
            violations.append(f"{sector} is negative ({w:.1f}%)")
        elif w > max_sector_pct:
            violations.append(f"{sector} {w:.1f}% is above the {max_sector_pct:.0f}% cap")
    defensive = sum(weights.get(s, 0.0) for s in config.DEFENSIVE)
    if defensive < min_defensive_pct:
        violations.append(f"defensive {defensive:.1f}% is below the {min_defensive_pct:.0f}% minimum")
    return {"ok": not violations, "violations": violations, "defensive_pct": round(defensive, 1)}


def apply_trades(current: dict[str, float], trades: list[dict]) -> dict[str, float]:
    result = dict(current)
    for t in trades:
        sign = -1 if t["action"] == "sell" else 1
        result[t["sector"]] = round(result.get(t["sector"], 0.0) + sign * t["pct"], 2)
    return {s: w for s, w in result.items() if w != 0}


def payload_hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
```
Test with the course example: Tech 40 / Healthcare 25 / Financials 20 / Energy 10 / Industrials 5 / Utilities 0, cap 35, defensive minimum 30 → 2 violations. Trades "sell Tech 8, buy Healthcare 6, buy Utilities 2" → ok.
</details>

**Verify:** approve → `SELECT payload_hash FROM fin_paper_trades ORDER BY approved_at DESC LIMIT 1` equals `payload_hash()` of the card payload.

---

## F6 · Episodic memory (after the weekend)
1. After `record_paper_trade`: LLM → `EpisodicMemory(summary, market_conditions, what_worked, what_to_avoid, client_preferences)`; embed the text with `get_embeddings()` and insert into `fin_memories` with `user_id`.
2. In `propose_rebalance`: embed "volatility + trend + current weights", fetch the top 1 by `cosine_distance`, **filtered by `user_id`**, and add it to the prompt as "Lesson from a past session".
3. **Verify** isolation: user B never sees user A's memory. This is the same test as Trip Buddy.

**Names:** the Trip Buddy `rag.py` pattern, `Vector(768)`, `.cosine_distance()`, `.where(FinMemory.user_id == uid)`.
