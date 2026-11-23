# Finance Agent: phases

Each phase ends **working and committed**. Build tools before agents, and one skill at a time behind the router. Details are in [IMPLEMENTATION.md](IMPLEMENTATION.md); tick progress in [TRACKER.md](TRACKER.md).

**Prerequisite:** platform S1–S5 ([../PLATFORM.md](../PLATFORM.md)). NPS N0 done first is a bonus: you'll have added a bot once already.

| Phase | Build | Done when | Concepts you practise | Time | Weekend MVP |
|---|---|---|---|---|---|
| **F0 · Scaffold** | `bots/finance_agent/` package, 3-line router, hello graph, `bots/__init__.py` + `bots.ts` entries | The UI's Finance Agent replies at `/api/finance-agent/chat` | Platform reuse | 30 min | ✅ |
| **F1 · Market data tools** | `config.py`, `tools.py` (`validate_ticker`, `get_latest_price`, `get_fundamentals`), `store.py` cache table, fixtures + `scripts/snapshot_fixtures.py`, `scripts/try_tools.py`, pytest | AAPL/NVDA price with `as_of`; ratios in 3 families; a second call within 15 min says `source: cache`; with no network it says `source: fixture` | yfinance `history` / `info`, DataFrame indexing (`iloc[-1]`), TTL cache, graceful fallbacks | 2 h | ✅ |
| **F2 · Router + research agent** | `schemas.Intent`; `router` node (structured output); `research_agent` (tool-calling) for quote + fundamentals; `scope_reply`; `respond` (+ disclaimer) | "What's NVDA trading at, and as of when?" → a tool call shows in the steps, the answer has the date; "write me a poem" → scope reply | Structured output, `Literal`, conditional edges, `bind_tools` / `create_agent`, the date "lie detector" | 2 h | ✅ |
| **F3 · Buy/Hold/Sell relay** | `retrieve_fundamentals` (code), `analysis` → `AnalysisReport`, `decision` → `Decision`, `memo_fact_check`, memo formatting | "Buy, hold or sell Apple?" → a memo with stance, 3 reasons, a watchlist, and ratios that match the tools; a planted wrong ratio gets caught | Sequential multi-agent hand-offs, typed contracts, "facts only" vs "interpret" separation | 2 h | ✅ |
| **F4 · Verified news loop** | `search_news` (Tavily, reuters.com), `news_digest` → `NewsDigest`, `news_check` (code checks → LLM `NewsVerdict`), loop with max 3 rounds | 5 Eurozone items, each with a reuters.com link and a date in the window; the loop ends on pass or at round 3 and the steps show the rounds | Evaluator–optimizer, cycles in a graph, loop limits, code-first verification | 1.5 h | if time |
| **F5 · Rebalance with approval** | `fin_profiles` + profile input card; `parse_portfolio`; `check_rules` (python); `propose_rebalance`; `validate_rules` retry; approval card; `record_paper_trade` with `payload_hash` | The 40/25/20/10/5 example → proposal passes the rules → Approve → 1 row in `fin_paper_trades` whose hash matches; Reject with "exit Energy" → a new valid proposal | Human-in-the-loop, deterministic validation, payload binding, interrupt re-run safety | 2.5 h | if time |
| **F6 · Episodic memory** | After an approved rebalance, `write_journal` (structured `EpisodicMemory`) → `fin_memories`; `propose_rebalance` retrieves the top-1 past lesson for this user | A second session in a similar market quotes yesterday's lesson; another user never sees it | pgvector, embeddings, filtering by `user_id` (the Trip Buddy pattern) | 2 h | after |
| **F7 · Evals + polish** | `evals/intents.jsonl` (20) + `run_evals.py`; ticker restricted list; latency/cost table | Router ≥ 95%; fidelity 100%; table in the README | Eval harness, guardrails | 2 h | after |
| **F8 · Stretch (pick any)** | S-earnings typed card (units as numbers); self-consistency vote (5 samples → majority stance); FinBERT headline sentiment; FMP/financetoolkit fallback | Each stretch has a before/after note in the tracker | Structured outputs with units, sampling, specialised small models | 1.5 h each | after |
| **F9 · Ship** | README: problem, diagram, 3 decisions, eval numbers, demo script | Runs from the README in 10 minutes | Writing for reviewers | 1 h | Sun |

## Work-assignment checkpoints
- **Before F1:** list the 6 skills and pick the **one** you'd demo if you only had 5 minutes (likely F3). Build it first after F2.
- **After F2:** record the router's mistakes on 10 quick asks, then fix the prompt before adding skills.
- **After F3/F5:** write down one case where code caught the LLM (a wrong number, a broken rule). That's interview gold.
