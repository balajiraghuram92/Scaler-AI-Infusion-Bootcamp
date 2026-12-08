# P02 Finance Agent (`bots.finance_agent`) — 2-Turn Tracker

Reference roadmap: [p02 PHASES.md](../../../../AWS-Capstone-Projects/p02-finance-part1-agents/docs/PHASES.md) · Design: [p02 DESIGN.md](../../../../AWS-Capstone-Projects/p02-finance-part1-agents/docs/DESIGN.md)

Status: `☐` not started · `◐` in progress · `☑` verified

| Turn / Chunk | Phases Covered | Scope | Status | Evidence (what was run) |
|---|---|---|---|---|
| **Turn 1 [Non-AI]** | P0, P2, P3, P9 | Config, `Decimal` ratios (18), retriever, guards, quotes, news rules, decision/rebalance/trend/surprise maths, market adapter, `EpisodicStore`/`decay`/`cabinet` | ☑ | Unified CI pytest: **212 passed, 1 skipped** (+91 P2 deterministic tests) |
| **Turn 1 [AI Chunk 1]** | P0, P1, P3, P4, P5, P9 | `llminfo.py`, `llm_calls.py` (`ask_json` retry), `prompts.py`, `summariser.py`, `news_loop.py`, `rebalance_chat.py`, `consistency.py` | ◐ | Uncommitted for diff review |
| **Turn 2 [Non-AI + Platform Mount]** | P7, P8, S2/S3 | `state.py`, `memo.py`, `cli.py`, `evals.py`, `README.md`, `router.py` (`bots/__init__.py` + `bots.ts`) | ☐ | Push first, then run full suite + `npm run build` |
| **Turn 2 [AI Chunk 2]** | P6, P7, P9 | `ratio_lookup.py` (3-step loop), `trade_call.py` (Bull/Bear/PM), `stance_vote.py`, `journal.py`, `graph.py` | ☐ | Final P2 diff review + Senior interview debrief |
