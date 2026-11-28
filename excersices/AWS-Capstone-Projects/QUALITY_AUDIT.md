# Quality audit: all 22 capstone projects

Written 26 Nov 2026. A read-only audit (nothing run) against two benchmarks: the full project pages on the learner's site (`balajiraghuram92.github.io/AWS-Capstone/<project>/`) for scope, and Trip Buddy plus `TEMPLATE.md` and `STAGES_TEMPLATE.md` for depth. Each score is out of 10.

## Scorecard

| # | Scope | Design depth | Stages | Code vs docs | Writing | Verdict |
|---|---|---|---|---|---|---|
| P2 | 4 | 7 | 7 | 8 | 8 | Needs work |
| P3 | 5 | 8 | 8 | 8 | 8 | Minor fixes |
| P4 | 3 | 7 | 6 | 8 | 8 | Needs work |
| P5 | 4 | 7 | 8 | 8 | 9 | Needs work |
| P6 | 4 | 7 | 8 | 8 | 8 | Needs work |
| P7 | 2 | 7 | 8 | 8 | 8 | Needs work |
| P8 | 3 | 7 | 7 | 8 | 8 | Needs work |
| P9 | 4 | 7 | 6 | 6 | 8 | Needs work |
| P10 | 4 | 8 | 7 | 7 | 8 | Needs work |
| P11 | 3 | 7 | 8 | 7 | 8 | Needs work |
| P12 | 5 | 7 | 8 | 9 | 8 | Needs work |
| P13 | 2 | 6 | 8 | 7 | 8 | Needs work |
| P14 | 3 | 8 | 8 | 9 | 8 | Needs work |
| P15 | 7 | 7 | 5 | 9 | 8 | Minor fixes |
| P16 | 4 | 6 | 5 | 7 | 8 | Needs work |
| P17 | 5 | 6 | 8 | 6 | 8 | Needs work |
| P18 | 5 | 5 | 7 | 5 | 8 | Needs work |
| P19 | 5 | 9 | 8 | 5 | 8 | Needs work |
| P20 | 3 | 7 | 9 | 8 | 8 | Needs work |
| P21 | 2 | 6 | 5 | 6 | 8 | Needs work |
| P22 | 3 | 7 | 8 | 7 | 8 | Needs work |
| P23 | 2 | 7 | 7 | 8 | 8 | Needs work |
| **Average** | **3.7** | **6.9** | **7.2** | **7.5** | **8.0** | 2 minor, 20 need work |

## Root cause

**Scope was built from the three-line summaries on the capstone index page, not from each project's full page.** The craft is mostly sound: designs have the template's sections, stage line references checked out in about 200 spot checks (with one wrong range), and the code matches its own docs. But the full pages ask for much more than the summaries said, and our docs rarely mark the missing parts as out of scope.

## Cross-cutting issues

1. **Scope gap (all 22).** Each project's top missing deliverables are below.
2. **Answers visible before the learner answers.** Recall points or phase-end hints sit outside `<details>` in P4 (69 places), P10, P15, P16 and P21.
3. **Phase-end block missing for early phases** (Evidence Ledger and four interview questions): P2, P8, P9, P10, P11.
4. **Import order breaks the phase-by-phase build** in most projects. `conftest.py`, helpers or `app/run.py` import later-phase modules at the top.
5. **The Azure and stack swaps sometimes have no ADR** (P12 LlamaIndex, P5 ChromaDB and bge-small, P9 PydanticAI).

## Bugs to fix in the reference code

| Project | Bug | Where |
|---|---|---|
| P13 | Accented names score below the sanctions threshold, so a sanctioned name can pass | `kyc/rules.py:15` |
| P19 | A no-bid auction records a winning amount; `test_closing` will fail | `services/closing.py:48-49` |
| P19 | The bid deadline uses a clock read taken before the lock wait, so late bids are accepted | `api/routes.py:72,98`, `services/bidding.py:94` |
| P18 | Deploys on every push to main with no paths filter. Destroy leaves the Entra app and federated credential behind | `deploy.yml:5-7`, `destroy.yml:42-45` |
| P17 | Passwords on the command line | `07-restart-test.sh:20`, `03-postgres.sh:57` |
| P6 | Live fetch in P7 comes before the SSRF guard in P8 | `tools/fetch.py:29-34`, PHASES |
| P5 | No injection defence. Web text goes raw into prompts | `graph/prompts.py:61-70` |
| P21 | The chunker drops every `# ` line (code comments) and can split code fences. Note text can close `<retrieved>` | `ingest/chunk.py:34-38`, `graph/answer.py:45-49` |
| P20 | Setting the App Insights variable makes every run raise | `tracing.py:29-33` |
| P4 | Re-ingest keeps stale chunks. No `embedding_model` per vector. Title unescaped | `ingest/indexer.py:52`, `pgvector_store.py:25-37`, `answer/prompt.py:19` |
| P3 | The fact check accepts a wrong figure if the same number appears elsewhere | `fact_check.py:33-34` |
| P22 | Pause and resume use `InMemorySaver`, so the site's M4 restart test fails | `main.py:39-40` |
| P23 | No approval gate for writes or test runs. Denylist lacks `.ssh` and `.aws` | `tools/dispatch.py:16-33`, `guards.py:11-15` |

## Top missing scope, per project (from the site pages)

- **P2:** 16+ ratios (we have 4). Labs 1A, 1B, 2B, 2D and 2E (news window, source and link rules), 2F watchlist, input and tool guardrails.
- **P3:** CLI with `--trace`, the chosen stretch goals, milestones M0 to M5 mapped to phases.
- **P4:** ingest queue, status, retries, dead-letter, dedupe, delete, PII redaction, access groups, versioning, model migration. 33-question golden set (we have 20).
- **P5:** a second fast LLM, MAX_RPM and 429 retries, answers log, plain-RAG baseline, chat mode, no-key simulator. Configurable PDF topic.
- **P6:** the site's eval scorecard (history recall, citation support, forbidden content, baselines, ablations, judge), identity gate, reviewer loop, per-field freshness, trace and evidence files.
- **P7:** the site's data pack (LedgerLens, QuillDesk, Parakeet, 23-page corpus, 8 Nimbu Mart documents), 11 tiered requirements, milestones M0 to M6, 100-point rubric, injection quarantine and 15-attack red team, BLOCKED, CONDITIONAL and READY outcomes, the site's 12-minute demo, restart-safe decisions.
- **P8:** DCF, weighted peer multiples, news and sentiment agent, 5-level rating, bull, base and bear cases, cost levers.
- **P9:** re-plan loop, SEC EDGAR and Financial Datasets tools, rate-limit gate, fiscal-calendar trap. Enforce the 500-character question limit.
- **P10:** self-consistency, CRITIC and LATS (3 of the site's paradigms are missing). ReAct with tools and live data.
- **P11:** health-analyzer lab, walk-forward backtest, least-privilege agent views, fraud-as-debate, config-driven human gates, tracing and cost controls.
- **P12:** reranker, the tool-using agent pattern, the 10-K, transcript and risk-policy corpus, the ₹1 cost cap computed.
- **P13:** 7-stage KYC pipeline, 12 metrics, SHIP, CONDITIONAL and BLOCK gate, Wilson CI, fairness tests, Cohen's kappa, PSI drift, canary, red team, governance. The baseline is circular.
- **P14:** async job API, LLM resilience (retry, breaker, fallback, router), real adaptivity, server-side grading, monitoring, the site's 50M-DAU scale (cut without a reason).
- **P15:** `temperature=0`, the site's step limit of 6, tests for the untested failure rows.
- **P16:** the site's reorder decision, quantity and days-left maths with its worked numbers. The service-by-service walkthrough.
- **P17:** troubleshooting method, update flows, pause and resume, test-from-inside, quick reference. Keep the API private.
- **P18:** diagnostics on failure, web smoke test, `workflow_dispatch`, full cleanup, day-2 operations, cost numbers.
- **P19:** proof of payment (signed webhook), trace propagation, broker confirms, notification consumers, out-of-scope list.
- **P20:** GitHub, YouTube and local ingestion, research.md and file hand-off, Brown profiles, Mermaid diagrams, edit modes, saved drafts, terminal client, MCP prompts and resources.
- **P21:** the site's six acceptance tests (LoRA, parallel SFT/DPO, handoff, KB shell, SageMaker refusal, injection refusal), KB shell, parallel search, `/api/tools`, URL citations. The current design follows the learner's own tutor brief instead (decision needed).
- **P22:** 20-claim labelled eval and scorecard, SIU queue and fraud thresholds, more fraud rules, the 75% total-loss rule, depreciation, a required override note, PDF extraction.
- **P23:** approval gate, `run_command` allow-list, `find_files`, `web_search`, the site's five acceptance tests (including the NOTES.md injection test), live steps printed during a run, chat memory.

## Fix pass (27 Nov 2026)

All 22 projects went through the fix pass in `FIX_BRIEF.md`. Each `DESIGN.md` now opens with a "Scope from the site page" table that maps every site deliverable to code, a phase, or out of scope with a reason. The bugs in the table above were fixed, each with a test. Every `STAGES.md` was updated: answers sit inside `<details>` blocks (balanced in all 22 files), each phase has its phase-end block, and the new phases have stages. Nothing was run. A second audit against this file has not been done yet. Each project's remaining open items are in its `code/README.md` under "Fix pass (27 Nov)".


## Second audit (28 Nov 2026, static, 22 projects)

Read-only audit by parallel agents against the same five checks; doc-only fixes were applied by the auditors (stale line pointers, wrong counts, overstated "covered" rows, answers outside `<details>`). Offline tests were run separately: all 22 suites pass in clean Python 3.12 venvs (2,870 passed).

| Verdict | Projects |
|---|---|
| MINOR FIXES | P2, P3, P5, P7, P8, P9, P10, P11, P12, P13, P14, P15, P16, P18, P20, P23 |
| NEEDS WORK | P4 (30 design-only scope rows), P6 (stages 9-12 lack phase-end blocks), P17, P19, P21, P22 (stage guides) |
| PASS | none |

**Shared remaining gap (open in every project):** `docs/STAGES.md` breaks the "2 or 3 stages per phase" rule in places (phases with one stage or four) and some phases lack a phase-end block. Fixing it means restructuring the guides, so it is left for the learner or a later pass.

**Other open items found:** P6 CI workflow sits in `code/.github/` and runs from the repo root only; P7 has no retry loop (S15), per-field freshness (rule 8) or server-side group derivation (S23); P8 and P9 have no per-call provider timeout; P14 `scan()` has no offline test; P15 Python health check script added but no Dockerfile exists; P17 admin password on the az command line (known); P18 destroy leaves the Entra app by default; P23 `web_search` is not wired into dispatch (live-only); P16 accepts numeric strings (decision pending).

**Security checks passed:** P11 every per-user read filters on `user_id` (and the owner filter is now tested through a graph path); P22 roles come only from the verified token, no route reads `X-User-Id` or `X-User-Roles`.

### Fix pass (29 Nov 2026)

Closed: the shared STAGES.md gap (every phase now has 2 or 3 stages and a phase-end block, all 22 projects) and the code gaps for P7 (retry, per-field freshness, server-side groups), P8 and P9 (per-call timeouts), P16 (strict numeric input, decided: numeric strings rejected), P23 (web_search wired) and P14 (scan tests). P18 destroy now deletes the Entra app by default. Offline suites: 2,962 passed, 2 skipped. Still open: merged stages exceed the per-block question limits; P17 admin password stays on the az command line (no CLI alternative); live steps unrun.
