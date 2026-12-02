# AWS AI Capstone: system design docs and code

Written 26 Nov 2026. Source: https://balajiraghuram92.github.io/AWS-Capstone/ (23 projects).

- Each project gets a **system design doc** (`docs/DESIGN.md`), a **phase plan** (`docs/PHASES.md`), **ADRs** for real trade-offs, and **working Python code** with offline tests (`code/`). The design shape is in [TEMPLATE.md](TEMPLATE.md).
- **Not run yet.** Nothing here has been built or tested. The learner tests all of it after the last batch.
- **Reference design:** Trip Buddy (`excersices/Lab-project/Practice/`) is the base. P1 is that project, so it is not rebuilt here.
- **Cloud target: Azure**, per the learner's decision in `TRIP_BUDDY_HANDOFF.md`. The AWS-specific projects (P15–P18) are rebuilt on Azure equivalents, and each DESIGN.md shows the mapping.
- **Batch order:** the learner's own priorities from `TRIP_BUDDY_DESIGN_SUMMARY.md` §10 ("Do fully", then "Do, but deploy on Azure", then the rest). P7 (the capstone) comes last because it joins P4, P5 and P6.

## Batches

| Batch | Projects | Status |
|---|---|---|
| 1 | P21 AI Tutor, P15 to P18 inventory agent on Azure | built and reviewed, not run |
| 2 | P11 Teams of agents, P13 Eval harness, P12 Agentic RAG in finance | built and reviewed, not run |
| 3 | P2 Finance part 1, P8 Finance part 2, P9 Finance part 3 | built and reviewed, not run |
| 4 | P4 Production RAG, P5 Agentic RAG, P6 Deep search | built and reviewed, not run |
| 5 | P3 NPS analyst, P10 Reasoning paradigms, P14 Adaptive learning design | built and reviewed, not run |
| 6 | P20 Nova + Brown blog writer, P22 ClaimSense, P23 Mini Cursor | built and reviewed, not run |
| 7 | P7 Capstone (vendor risk assessor), P19 Live Auction House | built and reviewed, not run |

## Project folders

| # | Project | Folder |
|---|---|---|
| P2 | AI agents in finance, Part 1 | `p02-finance-part1-agents/` |
| P3 | NPS analyst in a box | `p03-nps-analyst/` |
| P4 | Production RAG from scratch | `p04-production-rag/` |
| P5 | Agentic RAG | `p05-agentic-rag/` |
| P6 | Deep search agents | `p06-deep-search-agents/` |
| P7 | AI vendor risk assessor (capstone) | `p07-capstone-vendor-risk/` |
| P8 | Agent frameworks and fundamental analysis | `p08-fundamental-analysis/` |
| P9 | Deep search research agents | `p09-deep-search-research/` |
| P10 | Reasoning paradigms | `p10-reasoning-paradigms/` |
| P11 | Teams of agents | `p11-teams-of-agents/` |
| P12 | Agentic RAG in finance | `p12-agentic-rag-finance/` |
| P13 | Prove it, then run it (eval harness, release gate) | `p13-eval-harness-release-gate/` |
| P14 | Designing an adaptive learning app | `p14-adaptive-learning-design/` |
| P15 | Ship an AI agent to the cloud (start here) | `p15-inventory-start-here/` |
| P16 | Understand the system before you deploy it | `p16-inventory-understand-system/` |
| P17 | Deploy it yourself, one command at a time | `p17-inventory-deploy-by-hand/` |
| P18 | Automate it with CI/CD | `p18-inventory-github-actions/` |
| P19 | Live Auction House (concurrency and outbox) | `p19-live-auction-house/` |
| P20 | Nova + Brown: multi-agent blog writer (MCP) | `p20-nova-brown-blog-writer/` |
| P21 | AI Tutor with agentic RAG | `p21-ai-tutor-agentic-rag/` |
| P22 | ClaimSense: insurance claims agent | `p22-claimsense-claims-agent/` |
| P23 | Mini Cursor: coding agent in the terminal | `p23-mini-cursor/` |

P1 (Trip Buddy) is the reference in `excersices/Lab-project/Practice/`.

## Status (27 Nov 2026)

- **Build order and dates (3 Dec): [ROADMAP_TO_MARCH.md](ROADMAP_TO_MARCH.md)**, easiest to hardest, to 1 Mar 2027. **Track progress in [TRACKER.md](TRACKER.md).**
- **Next model: read [HANDOVER_PENDING.md](HANDOVER_PENDING.md) first.** It has the full open-items list per project, the learner decisions, and the prompts for the second audit, closing open items and tutoring.
- 27 Nov (later): an open-items pass closed everything that needed no learner decision or live run, in all 22 projects (parallel agents, static only, nothing run; only a syntax parse of the 273 changed Python files was done, 0 errors). Each `code/README.md` lists what closed; each DESIGN section 12 lists what is still open. Notable: P11 per-user reads filtered, P22 motor path wired, P6 MCP server and client, P19 import order fixed, P18 smoke-test bug fixed. P13 exit codes are now 0 SHIP, 1 CONDITIONAL, 2 could not run, 3 BLOCK.
- 29 Nov: stage guides restructured to 2-3 stages per phase with phase-end blocks in all 22 projects; code gaps closed (P7 retry, freshness and server-side groups; P8 and P9 timeouts; P16 strict numbers; P23 web_search wired; P14 scan tests). Merged stages may exceed the template per-block question limits. Live steps still unrun.
- 28 Nov: decisions recorded as reference defaults in each DESIGN section 12 (prices, thresholds, P6 different-city rule, P11 caps and confidence-50 gate, P22 signed tokens); skipped build items done; second audit done (see QUALITY_AUDIT.md). Live, cloud and LLM steps are still unrun.
- 27 Nov: a fix pass (`80f8c46`) brought all 22 projects up to the site's scope (scope tables, missing pieces, audited bugs, STAGES.md). The second audit has not been done. The table below is the short list; the handover has the full one.
- All 22 projects are written. Each one had a second, static review pass by a separate agent. P7 also had a cross-part review, because its three parts were written in parallel.
- **Offline tests ran on 27 Nov: all 22 suites pass** (2,962 passed, 2 skipped, rerun after the 28 Nov build and audit passes; clean Python 3.12 venvs built from each `requirements*.txt`). The run found and fixed real bugs (for example P11 `user_id` not reaching graph nodes, P18 smoke test, missing `numpy`/`gradio`/`mcp<2` pins). **Still not run:** builds, deploys, live model calls and any database or cloud step. The first real check is each project's offline tests, then the live steps in its `docs/PHASES.md`.
- Each `code/README.md` ends with a "Review pass" section (what the reviewer changed) and a "Verify on first install" list (import paths and API shapes that were written from memory).

### Open items (not fixed; each needs a decision or a live run)

| Project | Open item |
|---|---|
| P22 ClaimSense | The owner cannot approve their own rejection, but only for their own user ID. Roles come from request headers, which can be forged, until tokens are validated. Storage is in memory. |
| P15 inventory | The app connects as the PostgreSQL admin. It needs a least-privilege role. |
| P19 auction | The outbox relay and the scheduler have a worker entry point, but no broker is connected. |
| P13 eval gate | Gate thresholds and prices are placeholders and need your sign-off. |
| P10 paradigms | Prices are placeholders, so cost figures are estimates. |
| P14 adaptive learning | Cross-replica cache invalidation is untested. The per-key lock only works inside one process. |
| P23 mini cursor | `run_tests` runs the workspace's code with no sandbox. There is a warning, but no isolation. |
| P11 teams | The single-prompt comparison arm is written but not measured. |
| P4 production RAG | The pgvector store, OCR and PDF paths are untested against real data. |
| P5, P12, P20, P7 | Tavily reply shapes and the LangGraph and langchain-tavily import paths are from memory. Check them on first install. |
| P7 capstone | The API's policy store is empty, so a live run gives `unknown` until a loader is wired. `max_pages` is not used yet. |
| P21 tutor | Five unanswerable questions and the planned unit tests are not written. |

### Tutoring guides (`docs/STAGES.md`)

Every project has a `docs/STAGES.md` (format: [STAGES_TEMPLATE.md](STAGES_TEMPLATE.md)). It splits each phase into 2 or 3 micro-stages, each with reference line ranges, concept questions with answer keys, pseudocode, a review checklist, common mistakes, a verify command and recall questions. The tutor model follows it stage by stage (see "AWS capstone projects" in `AGENTS.md`). You write the code in `excersices/Capstone-Practice/pNN-<slug>/`.

**The issue seen in most projects:** the reference tests import later-phase modules at the top of `conftest.py`, helpers or `app/run.py`. Early-phase tests then cannot be collected until the whole project exists. The guides tell you to keep each test's imports to the modules of its own phase. Where PHASES.md put a module later than its first use (for example P8, P16, P23), the guide moves it earlier and says so.

## How to read a project

1. `docs/DESIGN.md`: the problem, the requirements, and the trade-offs. Try the design yourself before you read the code.
2. `docs/PHASES.md`: the build order. The **(extra)** rows show what goes beyond Trip Buddy.
3. `code/README.md`: how to set it up later, and how to run the offline tests.
4. `code/`: the reference implementation. Compare it with your own build, not the other way round.
