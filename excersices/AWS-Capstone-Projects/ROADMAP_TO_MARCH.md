# Capstone roadmap: easiest to hardest, 3 Dec 2026 → 1 Mar 2027

Track status in [TRACKER.md](TRACKER.md). Written 3 Dec 2026. Covers the 22 capstone projects P2–P23 (P1 is Trip Buddy). You build each one in `excersices/Capstone-Practice/pNN-<slug>/`, following its `docs/STAGES.md` (see "AWS capstone projects" in `AGENTS.md`).

## How the ranking was made
- **Hours:** the sum of the "Time" column in each project's `docs/PHASES.md`, with 1 day counted as 6 h. These are design estimates for building from scratch.
- **Size:** non-test Python lines in the reference `code/` folder.
- **Concept load:** single agent < multi-agent / RAG < agentic RAG < concurrency, outboxes, or several services in one project.
- **Dependencies decide ties:** P2 → P8 → P9 · P4 → P5 → P12 · P15 → P16 → P17 → P18 · P13 (shared eval harness) before P7 and P22 · P4, P5, P6 and P13 before P7.

## The time budget
The design estimates add up to about **1,420 h**. That leaves **81 working days** after Trip Buddy closes, with a 4-day buffer before 1 Mar. Building every phase of every project as written would take about 17 h a day, so it is not realistic.

Three things make a ~5–6 h/day pace realistic:
1. **STAGES.md grouped into ≤10 cohesive parts per project.** Each practice `TRACKER.md` groups the finer reference `docs/STAGES.md` steps into **at most 10 parts** (~1 phase / ~100–250 readable LOC per part), so every `git diff` stays digestible without stretching a project into 25–50+ tiny turns. You compare with reference code that has passing offline tests.
2. **Each slot is a timebox.** When a project's dates end, stop at the last finished stage and write what is left in that project's `README`/tracker. The buffer and the time after 1 Mar are for leftovers.
3. **"Done" for a slot** means: core phases built by you, offline tests pass, one Evidence Ledger, and 4 interview questions answered. Live Azure runs are batched (below), not done for every project.

## Ranked list and calendar

| Rank | Project | Tier | Design h | Ref LOC | Why it sits here | Needs first | Eval type (AGENTS.md) | Slot (days) | Dates |
|---|---|---|---|---|---|---|---|---|---|
| — | **Trip Buddy close-out** | — | — | — | Finish R5 (tutor), DB DDL + integration test, `npm run build`, first Azure deploy, then teardown | — | Azure AI Eval | 4 | 3–6 Dec |
| 1 | P3 NPS analyst | Easy | 17.5 | 1,255 | Deterministic NPS maths and pandas; you already designed the NPS bot | — | Deterministic | 1 | 7 Dec |
| 2 | P2 Finance part 1 (agents) | Easy | 22 | 1,392 | Single tool-calling agent, the same pattern as Trip Buddy's planner | — | Deterministic | 1 | 8 Dec |
| 3 | P15 Inventory: start here | Easy | 30 | 661 | Small agent + Postgres; it is the start of the P15–P18 cloud track | — | Azure AI Eval (tool-call accuracy) | 2 | 9–10 Dec |
| 4 | P16 Understand the system | Easy | 15 | 179 | Mostly reading and tracing P15 before you deploy it | P15 | Deterministic | 1 | 11 Dec |
| 5 | P17 Deploy by hand | Easy | 36 | 0 (CLI) | Azure CLI one command at a time; you have done this in Trip Buddy's Bicep | P16 | Infra smoke tests | 2 | 12–13 Dec |
| 6 | P18 GitHub Actions CI/CD | Easy | 13 | 0 (YAML) | OIDC workflow, the same shape as `trip-buddy-azure.yml` | P17 | Infra smoke + tool-call gate | 1 | 14 Dec |
| 7 | P23 Mini Cursor | Easy–Med | 29 | 895 | Terminal coding agent, a small tool loop; watch the no-sandbox risk | — | DeepEval | 2 | 15–16 Dec |
| 8 | P10 Reasoning paradigms | Easy–Med | 31.5 | 1,353 | CoT / ReAct / plan-and-execute side by side; cost comparison | — | Deterministic | 2 | 17–18 Dec |
| 9 | P11 Teams of agents | Medium | 47 | 2,312 | First real multi-agent supervisor; user-scoped reads | — | DeepEval | 3 | 19–21 Dec |
| 10 | P13 Eval harness + release gate | Medium | 51 | 1,090 | Builds the **shared** eval harness (exit codes 0/1/2/3) that later projects plug into | — | Azure AI Eval | 3 | 22–24 Dec |
| 11 | P4 Production RAG | Medium | 64 | 2,306 | Chunking, pgvector, hybrid retrieval, Recall@k; OCR/PDF paths are untested | — | RAGAS | 4 | 25–28 Dec |
| 12 | P5 Agentic RAG | Medium | 75 | 1,192 | Grader + rewrite + web fallback on top of P4 | P4 | RAGAS | 4 | 29 Dec–1 Jan |
| 13 | P8 Fundamental analysis | Medium | 72 | 1,387 | Finance part 2: frameworks + exact Decimal maths | P2 | Deterministic | 4 | 2–5 Jan |
| 14 | P6 Deep search agents | Med–Hard | 72 | 2,373 | Search fan-out, MCP server/client, red-team set | — | DeepEval + red-team | 4 | 6–9 Jan |
| 15 | P9 Deep search research | Med–Hard | 79 | 1,431 | Finance part 3: research-memo synthesis using P6 patterns | P8, P6 | DeepEval | 4 | 10–13 Jan |
| 16 | P12 Agentic RAG in finance | Med–Hard | 84 | 1,382 | P5 applied to compliance, with stricter citations | P5 | RAGAS | 5 | 14–18 Jan |
| 17 | P19 Live Auction House | Hard | 92 | 1,761 | Concurrency, transactional outbox, idempotent checkout; no broker is wired yet | — | Deterministic race tests | 5 | 19–23 Jan |
| 18 | P14 Adaptive learning design | Hard | 102 | 2,657 | Biggest design surface; cache invalidation across replicas | — | Deterministic | 6 | 24–29 Jan |
| 19 | P20 Nova + Brown blog writer | Hard | 102 | 1,714 | Multi-agent writer over MCP | P6 (MCP) | DeepEval | 6 | 30 Jan–4 Feb |
| 20 | P22 ClaimSense | Hard | 132 | 1,796 | Claims workflow, signed tokens, PII (Presidio), fraud/injection red-team | P13 | Azure AI Eval + Presidio | 7 | 5–11 Feb |
| 21 | P7 Vendor risk (final capstone) | Hard | 84 | 2,536 | Joins P4 + P5 + P6 and plugs into the P13 harness; policy loader still empty | P4, P5, P6, P13 | Azure AI Eval + red-team | 5 | 12–16 Feb |
| 22 | P21 AI Tutor (agentic RAG) | Hardest | 171 | 2,225 | Largest plan (BM25 rescue, filter-before-rank, your own website's tutor); it reuses everything above | P4, P5, P13 | RAGAS | 9 | 17–25 Feb |
| — | **Buffer** | — | — | — | Leftover stages, the batched Azure runs, final retro | — | — | 4 | 26 Feb–1 Mar |

### Deliberate departures from the old batch order
- **P21 moved from first to last.** The old order (`README.md` batch 1) had it first as the flagship. By hours it is the hardest, and it reuses RAG, agentic RAG and eval skills from P4, P5 and P13. Doing it last means you build it with all of that already in hand. If you would rather start your website's tutor early, swap P21 with P11–P13 and accept a steeper first month.
- **P13 is early (rank 10)** so that P7 and P22 can use the shared harness, as `AGENTS.md` says.

## Milestones to check against
| By | You should have finished |
|---|---|
| 14 Dec | Easy tier: P3, P2, P15–P18 (the whole inventory cloud track) |
| 24 Dec | P23, P10, P11, P13 (shared eval harness ready) |
| 18 Jan | All RAG and deep-search projects: P4, P5, P8, P6, P9, P12 |
| 11 Feb | P19, P14, P20, P22 |
| 25 Feb | P7 and P21 |

If a milestone slips by more than 2 days, cut the "extra" phases of the next Hard-tier project instead of moving every date.

## Azure live runs (cost control)
Per `AGENTS.md`: Azure first, AWS later in the second repo; no budget alert, and you run **teardown** as soon as live checks finish. Batch the live runs to keep cost and setup time down:
1. **14 Dec:** P15–P18 deploy, smoke test, teardown.
2. **24 Dec:** P13 gate against one live model.
3. **18 Jan:** one live RAGAS run each for P4, P5 and P12.
4. **Buffer week:** P7, P21 and P22 live runs, then teardown.

## Before you start
- Create `excersices/Capstone-Practice/` (it does not exist yet).
- Open learner decisions are in `HANDOVER_PENDING.md` §5 (gate thresholds, placeholder prices, open items). Answer the ones for a project before its slot starts.
- After each project, add one line under the capstone bullet in `AGENTS.md` "Progress", saying what you ran.
