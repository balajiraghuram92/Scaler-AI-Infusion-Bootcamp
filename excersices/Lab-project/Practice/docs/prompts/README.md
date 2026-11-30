# Agent prompts

Paste each prompt (the fenced block inside the file) into a fresh agent session, one at a time, in order. Review the diff and the Evidence Ledger before running the next one.

| # | File | Scope | Edits learner Python? |
|---|---|---|---|
| 01 | `01-admin-ops-panel.md` | React Admin Ops panel | No (done, `8d022e5`) |
| 02 | `02-phase6b-azure-bicep-cicd.md` | Bicep + GitHub Actions | No (done, `8d022e5`/`24ca949`) |
| 03 | `03-session-handoff-docs.md` | Handoff docs | No (done) |
| 04 | `04-r1-r2-plan-and-citation-correctness.md` | R1 approval card = LLM's stay, budget, cheaper re-plans; R2 streamed citation filter; single cost formula | Yes, learner-authorised for the listed files |
| 05 | `05-r3-r4-r9-durable-ownership-idempotent-booking.md` | R3 thread ownership in Postgres; R4/C3 `UNIQUE(user_id, payload_hash)` + `ON CONFLICT`; R9 typed `/resume`; optional signed approval token | Yes (needs `psql`) |
| 06 | `06-r6-r7-observability-and-mcp-auth.md` | R6 OpenTelemetry → App Insights, request id, tokens/₹/TTFT, `docs/metrics.md`; R7 MCP bearer auth + Bicep/workflow secret | Yes |
| 07 | `07-r8-r10-graph-tests-adrs-cleanups.md` | R8 fake-LLM end-to-end graph, restart-resume, HTTP and MCP contract tests; R10 cleanups; ADRs 001–006 | Tests + two small edits |
| 08 | `08-r5-release-gate-on-shipped-planner-TUTOR.md` | R5 eval gate on the shipped planner, 15–20 cases, separate judge | Tutor mode: the agent must not write `eval_generation.py` |

Findings R1–R10 are described in `../../TRIP_BUDDY_PLANNER_HANDOFF.md` §10 (entry dated 2026-11-30, enterprise-readiness review).
Line numbers in 04–08 were checked against commit `24ca949`; each prompt tells the agent to re-read the files first.
