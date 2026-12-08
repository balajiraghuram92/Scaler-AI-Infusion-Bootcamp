# Capstone tracker: 22 projects, 3 Dec 2026 → 1 Mar 2027

Status: ☐ not started · ◐ in progress · ☑ done (reviewed) · ⏭ timeboxed (core done, extras left; say which in Notes).
Fill in **Evidence** with what was actually *run* (for example `pytest -q: 41 passed` or "Azure smoke OK, teardown done"), not just written.
Order, reasons and dependencies: [ROADMAP_TO_MARCH.md](ROADMAP_TO_MARCH.md). Your code goes in `excersices/Capstone-Practice/pNN-<slug>/`, grouping `docs/STAGES.md` into **at most 10 cohesive parts per project** in each project's `TRACKER.md` (so every diff stays readable without 25–50+ tiny steps).

**Now:** Trip Buddy close-out (live verify/teardown) + Track A Universal Help Bots (#1 P3 ☑ Done; **Active: #2 P2 Finance Agent Turn 1** in `Practice/api/bots/finance_agent/`) · See unified [Practice/TRACKER.md](../Lab-project/Practice/TRACKER.md)

## Active Focus: Track A (Universal Help Bot Suite — PostgreSQL + `pgvector` only)
Strictly **PostgreSQL + `pgvector`** (zero SQLite, ChromaDB, or FAISS). All Track A bots are built **directly inside `excersices/Lab-project/Practice/api/bots/<bot_slug>/`** (tracked in [Practice/TRACKER.md](../Lab-project/Practice/TRACKER.md)):
`P1 Trip Buddy` → `P3 NPS Analyst (☑)` → `P2 Finance` → `P11 Teams` → `P4 Prod RAG` → `P5 Agentic RAG` → `P6 Deep Search` → `P12 Finance RAG` → `P22 ClaimSense` → `P21 AI Tutor` → `P7 Vendor Risk` → `S7/S8 Unified Supervisor`.
**Deferred to Track B (`excersices/Capstone-Practice/`, build later):** `P10`, `P13` *(eval gates folded into P22/P7/P21)*, `P14`, `P15–P18`, `P19`, `P20`, `P23`, `P8`/`P9`.

## Progress

| Done | Remaining | Next milestone |
|---|---|---|
| 1 / 22 | 21 | Track A: P2 Finance Agent next (`Practice/api/bots/finance_agent/`) |

## Projects (easiest → hardest)

| # | Project | Tier | Stages | Planned | Status | Started | Finished | Offline tests | Live Azure | Evidence / notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | P1 Trip Buddy close-out: R5 eval (tutor), DB DDL + integration test, `npm run build`, deploy, teardown | — | — | 3–6 Dec | ◐ | 30 Nov | | 32 passed, 1 skipped (3 Dec) | ☐ | See handoff §10, 3 Dec entry |
| 1 | P3 NPS analyst | Easy | 10 parts (25 ref stages) | 7 Dec | ☑ | 4 Dec | 8 Dec | 86 passed (84 unit + 2 SSE mount) | — | Done (PostgreSQL-only, unified in `Lab-project/Practice/api/bots/nps_analyst/`); see [Practice/TRACKER.md](../Lab-project/Practice/TRACKER.md) |
| 2 | P2 Finance part 1 (agents) | Easy | 2-turn Track A | 8 Dec | ◐ | 8 Dec | | | — | Turn 1 in `Lab-project/Practice/api/bots/finance_agent/`; see [Practice/TRACKER.md](../Lab-project/Practice/TRACKER.md) |
| 3 | P15 Inventory: start here | Easy | 22 | 9–10 Dec | ☐ | | | | batch 1 | |
| 4 | P16 Understand the system | Easy | 18 | 11 Dec | ☐ | | | | batch 1 | needs P15 |
| 5 | P17 Deploy by hand | Easy | 31 | 12–13 Dec | ☐ | | | | batch 1 | needs P16 |
| 6 | P18 GitHub Actions CI/CD | Easy | 21 | 14 Dec | ☐ | | | | batch 1 | needs P17; teardown after |
| 7 | P23 Mini Cursor | Easy–Med | 26 | 15–16 Dec | ☐ | | | | — | |
| 8 | P10 Reasoning paradigms | Easy–Med | 30 | 17–18 Dec | ☐ | | | | — | |
| 9 | P11 Teams of agents | Medium | 40 | 19–21 Dec | ☐ | | | | — | |
| 10 | P13 Eval harness + release gate | Medium | 27 | 22–24 Dec | ☐ | | | | batch 2 | shared harness for P7, P22 |
| 11 | P4 Production RAG | Medium | 26 | 25–28 Dec | ☐ | | | | batch 3 | |
| 12 | P5 Agentic RAG | Medium | 26 | 29 Dec–1 Jan | ☐ | | | | batch 3 | needs P4 |
| 13 | P8 Fundamental analysis | Medium | 31 | 2–5 Jan | ☐ | | | | — | needs P2 |
| 14 | P6 Deep search agents | Med–Hard | 30 | 6–9 Jan | ☐ | | | | — | |
| 15 | P9 Deep search research | Med–Hard | 31 | 10–13 Jan | ☐ | | | | — | needs P8, P6 |
| 16 | P12 Agentic RAG in finance | Med–Hard | 30 | 14–18 Jan | ☐ | | | | batch 3 | needs P5 |
| 17 | P19 Live Auction House | Hard | 41 | 19–23 Jan | ☐ | | | | — | |
| 18 | P14 Adaptive learning design | Hard | 31 | 24–29 Jan | ☐ | | | | — | |
| 19 | P20 Nova + Brown blog writer | Hard | 29 | 30 Jan–4 Feb | ☐ | | | | — | needs P6 (MCP) |
| 20 | P22 ClaimSense | Hard | 39 | 5–11 Feb | ☐ | | | | batch 4 | needs P13 |
| 21 | P7 Vendor risk (final capstone) | Hard | 29 | 12–16 Feb | ☐ | | | | batch 4 | needs P4, P5, P6, P13 |
| 22 | P21 AI Tutor (agentic RAG) | Hardest | 40 | 17–25 Feb | ☐ | | | | batch 4 | needs P4, P5, P13 |
| Finale | Unified Multi-Bot LangGraph Supervisor + Selective Cross-Bot Memory (`S7`/`S8` in `PLATFORM.md`) | Capstone+ | — | Post-#22 | ☐ | | | | optional | Parent router → specialist subgraphs (isolated `AsyncPostgresSaver` working state) + shared Postgres `AsyncPostgresStore` namespaces (`("profile", uid)`, `("memories", uid, "shared")`, `("memories", uid, "<bot>")`) |
| — | Buffer: leftovers, live batch 4, retro | — | — | 26 Feb–1 Mar | ☐ | | | | | |

"Stages" is the number of stage headings in each project's `docs/STAGES.md`, a rough size guide.

## Milestones

| By | Projects | Status |
|---|---|---|
| 14 Dec | #1–#6: P3, P2, P15, P16, P17, P18 | ☐ |
| 24 Dec | #7–#10: P23, P10, P11, P13 | ☐ |
| 18 Jan | #11–#16: P4, P5, P8, P6, P9, P12 | ☐ |
| 11 Feb | #17–#20: P19, P14, P20, P22 | ☐ |
| 25 Feb | #21–#22: P7, P21 | ☐ |

If a milestone slips by more than 2 days, cut the extra phases of the next Hard project instead of moving every date.

## Azure live batches (run teardown right after each one)

| Batch | When | Projects | Status | Teardown done |
|---|---|---|---|---|
| 1 | 14 Dec | P15–P18 deploy + smoke | ☐ | ☐ |
| 2 | 24 Dec | P13 gate against one live model | ☐ | ☐ |
| 3 | 18 Jan | RAGAS run: P4, P5, P12 | ☐ | ☐ |
| 4 | Buffer week | P7, P21, P22 | ☐ | ☐ |

## How to update this file
1. When you start a project: Status ◐, fill in Started, and update the **Now / Next** line at the top.
2. When it's reviewed: Status ☑ (or ⏭ if timeboxed), Finished date, the offline test result, and evidence. Add 1 to **Done** in the Progress table.
3. Add one line under the capstone bullet in `AGENTS.md` "Progress", saying what you ran.
