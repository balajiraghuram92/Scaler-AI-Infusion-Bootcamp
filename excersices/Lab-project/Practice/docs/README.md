# Practice projects: index and this week's plan

Written 23 Nov 2026 (Monday). Goal: finish **Trip Buddy (Phase 0)**, **NPS Agent** and **Finance Agent** by **Sun 29 Nov 2026**, all on **one shared app + API**.

Each project is handled as a work assignment: frame → requirements → design → thin slice → eval plan → build → measure → ship.

## Docs map

| Project | Design | Phases | Implementation | Tracker |
|---|---|---|---|---|
| Shared platform | [PLATFORM.md](PLATFORM.md) | §3 there (S1–S6) | §4 there | below |
| Trip Buddy | [../TRIP_BUDDY_DESIGN_SUMMARY.md](../TRIP_BUDDY_DESIGN_SUMMARY.md) | [../TRIP_BUDDY_PLANNER_HANDOFF.md](../TRIP_BUDDY_PLANNER_HANDOFF.md) §6 | same file | `AGENTS.md` → Progress |
| NPS Agent | [nps-agent/DESIGN.md](nps-agent/DESIGN.md) | [nps-agent/PHASES.md](nps-agent/PHASES.md) | [nps-agent/IMPLEMENTATION.md](nps-agent/IMPLEMENTATION.md) | [nps-agent/TRACKER.md](nps-agent/TRACKER.md) |
| Finance Agent | [finance-agent/DESIGN.md](finance-agent/DESIGN.md) | [finance-agent/PHASES.md](finance-agent/PHASES.md) | [finance-agent/IMPLEMENTATION.md](finance-agent/IMPLEMENTATION.md) | [finance-agent/TRACKER.md](finance-agent/TRACKER.md) |

Course reference (read for ideas, don't copy the approach): Project 2 <https://balajiraghuram92.github.io/AWS-Capstone/finance-section-1/>, Project 3 <https://balajiraghuram92.github.io/AWS-Capstone/finance-nps-project/>.

## Why this order: NPS before Finance
- **NPS has no external APIs.** The data is one CSV and all the maths is pandas, so the results are deterministic and easy to test. It is the quickest one to finish fully.
- **Finance depends on live data** (Yahoo prices, Tavily news) that can rate-limit or change. It gets the later days, when the shared layer is already proven.
- Both reuse the platform built for Trip Buddy, so each new bot is "a graph plus tools", not a new app.

## Week plan (adjust to your evenings)

| Day | Work | Done when |
|---|---|---|
| Mon 23 | Trip Buddy Phase 0: Travel row, `users.py`, `requirements.txt`, Mac setup (`.venv`, Postgres 5433, `.env`), 5 live scenarios, commit | Trip Buddy works end to end on the Mac |
| Tue 24 | Platform S1–S5 · NPS N0–N2 | Trip Buddy still works at `/api/trip-buddy`; `try_tools.py` prints NPS +18.5 |
| Wed 25 | NPS N3–N4 | Steps show 3 parallel analyst nodes, then the planner and the writer |
| Thu 26 | NPS N5–N6 · Finance F0–F1 | Fact check passes on 3 runs; callback approval saves rows; Finance tools return AAPL numbers |
| Fri 27 | Finance F2–F3 | "What's NVDA trading at?" uses a tool; Buy/Hold/Sell memo with checked numbers |
| Sat 28 | Finance F4–F5 | Verified news loop stops on pass or at the limit; rebalance approval saves a paper trade |
| Sun 29 | Buffer · evals (N7/F7) · READMEs with real numbers · commit | Each project has a 1-page README with metrics and 3 design decisions |

**Weekend MVP** = Trip Buddy Phase 0 + NPS N0–N6 + Finance F0–F3. F4–F5 if time allows. F6+ and N7+ come after the weekend. That's honest scope: about 20 focused hours.

## Platform tracker (S1–S6)

| # | Task | Status | Evidence (what was run) |
|---|---|---|---|
| S1 | Routes `/api/<bot-id>` (main.py + httpClient.ts + README) | ☐ | |
| S2 | `core/streaming.py` (`stream_graph(graph, ...)`) | ☐ | |
| S3 | `core/bot_router.py` (`build_bot_router(graph)`); Trip Buddy router uses it | ☐ | |
| S4 | `get_chat_model(max_tokens=...)` in `core/llminfo.py` | ☐ | |
| S5 | `core/checkpoint.py` shared checkpointer | ☐ | |
| S6 | `bots.ts` entries for `finance-agent`, `nps-agent` (+ optional Markdown rendering) | ☐ | |
| S7 | Roadmap: Unified LangGraph Auto-Router (`Parent Router -> Specialist Subgraphs`, sticky handoff + `interrupt()` propagation) | ☐ | Planned after Trip Buddy + NPS + Finance subgraphs pass standalone |
| S8 | Roadmap: Selective Cross-Bot Memory (`AsyncPostgresStore` namespaces: `profile`, `shared`, per-bot + similarity threshold + PII gate) | ☐ | Planned with S7 after all standalone projects finish |
