# Finance Agent: tracker

Status: ☐ not started · ◐ in progress · ☑ done (reviewed). Fill in **Evidence** with what was actually *run*.
Target: F0–F3 by **Fri 27 Nov 2026**, F4–F5 by **Sat 28 Nov 2026** if time allows (see [../README.md](../README.md)).

## Phases

| Phase | Task | Status | Date | Evidence |
|---|---|---|---|---|
| F0 | `bots/finance_agent/` package + 3-line router + hello graph | ☐ | | |
| F0 | Registered in `bots/__init__.py` (`finance-agent`) and `bots.ts` | ☐ | | |
| F1 | `config.py` (TTLs, ratio families, sectors, defaults) | ☐ | | |
| F1 | `tools.py`: `validate_ticker`, `get_latest_price`, `ratios_from_info`, `get_fundamentals` | ☐ | | |
| F1 | `store.py` + `cache.py`: `fin_market_cache`; live → cache → fixture verified | ☐ | | |
| F1 | Fixtures for AAPL, NVDA, MSFT | ☐ | | |
| F1 | `tests/test_finance_tools.py` passes (pure functions) | ☐ | | |
| F2 | `Intent` schema + `router` node | ☐ | | |
| F2 | `research_agent` with tools; the reply has the `as_of` date | ☐ | | |
| F2 | `scope_reply` + `respond` (code-added disclaimer) | ☐ | | |
| F3 | `retrieve_fundamentals` + facts table rendered by code | ☐ | | |
| F3 | `analysis` → `AnalysisReport`; `decision` → `Decision` | ☐ | | |
| F3 | `memo_fact_check` catches a planted wrong number | ☐ | | |
| F4 | `search_news` (Tavily, reuters.com) + `news_digest` | ☐ | | |
| F4 | `check_digest` (code) + `NewsVerdict` judge + max 3 rounds | ☐ | | |
| F5 | `fin_profiles` + profile input card | ☐ | | |
| F5 | `parse_portfolio`, `check_rules`, `apply_trades`, `propose_rebalance`, `validate_rules` | ☐ | | |
| F5 | Approval card → `fin_paper_trades` with matching `payload_hash` | ☐ | | |
| F5 | Reject with feedback → a new valid proposal | ☐ | | |
| F6 | Episodic journal + per-user retrieval + isolation test | ☐ | | |
| F7 | `evals/intents.jsonl` (20) + `run_evals.py` | ☐ | | |
| F8 | Stretch: | ☐ | | |
| F9 | README with diagram, decisions, numbers | ☐ | | |

## Numbers for the README (fill in from real runs)

| Metric | Value | How measured |
|---|---|---|
| Router accuracy | /20 | `run_evals.py` |
| Memo numeric fidelity | /5 tickers | `memo_fact_check` |
| News items valid after the loop | % | `check_digest` |
| Average news rounds | | steps / LangSmith |
| Rebalance proposals passing the rules on the 1st try | /5 | `validate_rules` |
| Latency: quote / memo / news / rebalance | s / s / s / s | LangSmith |
| Cost per memo | ₹ | LangSmith |

## Times code caught the LLM (interview gold)

| Date | Skill | What the LLM did | What code caught | Fix |
|---|---|---|---|---|
| | | | | |

## Decisions I can defend in an interview
1. One bot with an intent router, not 6 bots. Why:
2. Retrieval in code, interpretation by the LLM, the numbers table printed by code. Why:
3. Code checks before the LLM judge in the news loop. Why:
4. Paper trade bound to `payload_hash` after a human approves. Why:

## Issues log

| Date | Problem | Cause | Fix |
|---|---|---|---|
| | | | |
