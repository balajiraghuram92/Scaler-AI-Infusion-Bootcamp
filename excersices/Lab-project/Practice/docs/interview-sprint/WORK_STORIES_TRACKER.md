# Work-story prototypes (interview sprint) — tracker + Gemini prompts

> Owner chat: **Chat A: Work Stories**. Deadline: **Thu 10 Dec 2026, night** (Friday is for walking through them and mocks).
> Goal: simulated rebuilds of the learner's two real work projects, so deep-dive answers are fluent and concrete.
> **Main focus of the sprint.** Gemini builds by reusing reference code; the learner patches the PATCH-POINTs and reviews.
> Architecture below was taken (9 Dec) from the learner's own project docs (handoffs, stage docs, mental maps), **sanitised**: real company, client, vendor, module, ticket and person names are replaced.

**Honesty rules (non-negotiable):**
- Synthetic data, synthetic names only: engine vendor → **"Acme Engine"**, support org → **"Support Engineering"**, learner's company → **"Vendor A"**, second vendor → **"Vendor B"**, package id → `com.example.loc`, tickets `ACME-123`. Nothing copied from the real projects: no code, tickets, prompts, module names, channel ids, hosts.
- In the interview: "I rebuilt the architecture to show how it works", never "this is the production system".
- Prototype numbers are prototype numbers. Real numbers: only those marked confirmed in `EPAM_INTERVIEW_PREP.md` §3.
- Each part below is tagged **[REAL]** (confirmed in the learner's handoff/stage docs) or **[DESIGN]** (proposed / designed, not confirmed live). Build both, but the learner must present them with the same labels.

Status: `☐` not started · `◐` in progress · `☑` verified (tests run, learner reviewed)

## 1. What we are rebuilding

### A. Issue Intelligence + agentic fix/backport (`issue-intel`, folder `api/bots/issue_intel/`)
**Learner decision (9 Dec):** this system **is multi-agent** and it **started as backporting automation**, so the build starts with backporting (II1), then grows into the multi-agent fix flow (II2) and the issue-intelligence RAG (II3). The final interview story is written **after** the build and a debate in the interview chat. Impact numbers come **only** from the final resume (2–3 weeks saved per case on an ~8-week cycle; pilot 18 → ~1,100 users); the resume wins over these docs on dates and numbers.
Problem [REAL]: Support Engineering migrated trackers (legacy FogBugz-style → Jira/Zendesk), VCS (Mercurial → Git) and chat (Teams → Slack); knowledge of won't-fix cases, known regressions and departed developers was lost. Legacy data existed only as search dumps.
```
[REAL]  sources: legacy tracker dump, Jira, Zendesk, Slack, Git history, product docs
        → batch extraction (summaries for restricted sources) → Azure PostgreSQL + pgvector
        → Python/FastAPI service, GPT-4.1 (POC on GPT-4o)
[DESIGN] query → hybrid search (Postgres tsvector + pgvector, fused with RRF) → LLM rerank
        → lineage expansion (linked tickets / commits / threads) → synthesis with cited claims
        → ACL + redaction per source scope → human review → approved write-back (Jira comment)
[DESIGN] read-only MCP server (search/get), then write tools gated by approval tokens
[DESIGN] bounded fix agent: plan → patch → run tests, max 3 attempts → PR
[DESIGN] backport agent: after trunk fix merges → choose LTS branches from affected versions
        → cherry-pick → LLM resolves conflicts → CI per branch → one PR per branch → code-owner approval
[PROTOTYPE ADD] AST (Python `ast`) to map the changed function across branches when cherry-pick conflicts
        (not in the learner's docs — present as "how I'd harden it")
```
Backport workflow [REAL, learner 9 Dec]: input = Jira ticket (bug description, repro zip, affected versions/branches, trunk PR). Code mostly **C++ and C#**; the product is a 3D interactive app, so most bugs are **visual** (also compiler and runtime errors, which the codebase reports clearly).
1. Agent reads the trunk PR and checks whether tests were added → checks the test file/folder exists on the target branch → finds where the test goes → **compiles** to catch missing includes/usings/dependencies.
2. **Rename-lineage mining (offline, took months):** several Claude Code agents on several EC2 instances ran over the Git history and saved (a) **file renames**: which changeset, from/to path; (b) **function renames**: which changesets renamed or changed them, with the PR. Commit-message conventions said what was done, giving **~80% hit rate** on finding the right changesets.
3. **Visual reproduction on platform devices:** agent (Claude Code / Codex) reads the bug image → build → deploy to the device → capture before/after screenshots → **semantic segmentation + pixel mapping** to locate exactly which region shows the bug (reuses the learner's earlier OCR work from before localization).
4. All of this fed **automated test creation**; early on, developers wrote the trunk tests, which made backport tests easier.
So AST matching (prototype) maps to the real **precomputed rename index**; the real system adds a compile gate and a visual oracle.

Eval [DESIGN]: Recall@k, MRR, citation validity, PR attribution precision, wrong-module F1, outcome accuracy, **leakage = 0**, cost per run; fix benchmark of 30–50 historical low-priority bugs; reviewer feedback (useful / wrong / need info) becomes eval cases; per-stage traces in a `run_stages` table.
Failure modes to build tests for [DESIGN]: permission filter starving HNSW results; leakage when redacting after synthesis (fix: synthesise per scope); webhook loop from the bot's own comments; prompt injection inside tickets/Slack; model-written approval flags (approval must come from a human token); fix agent weakening tests.
Reuse: `p04-production-rag` (hybrid + RRF + citations + ACL), Trip Buddy `api/mcp_tools/server.py` (MCP + auth), `p20` servers (several MCP servers), `p23-mini-cursor/code/app/tools/` (file edit, run command, guards), `api/core/observability.py`.

### B. Build-time localization + LLM-as-judge (`localizer`, folder `api/bots/localizer/`)
Problem [REAL]: enterprise clients ship offline/certified builds, so localization is build-time. Vendors previously got whole projects or CSVs that corrupted CJK encoding, Smart-String placeholders and rich-text tags, and silently overwrote stale translations.
```
[REAL]  editor push → blob upload → worker (Celery) → diff review → accept → jobs → vendor team
[REAL]  pass 1: Azure Translator v3 (stock NMT), HTML mode with `notranslate` masking of tags/placeholders;
        complex plural/Smart strings skip MT → human
[REAL]  pass 2: small model (GPT-4o mini) scans every draft → score 1–5 + issues + optional correction
[REAL]  pass 3: GPT-4o via Global Batch, score only; chunks of 10k–50k words; batch every 30–60 min
[REAL]  dashboard groups by score; "done" is blocked until the pass-3 score exists; client approves or returns with reason
        → snapshot → editor pull. Formats: XLIFF for CAT-tool vendors, CSV for clients.
[REAL]  golden set: linguist-rated 1–5, generic text, used for scoring only (never training)
[DESIGN] deterministic validators V001–V012 (placeholder parity, tags, ICU, encoding, length) as a hard gate;
        any validator error caps the LLM score at 2; hashed immutable source versions stop stale overwrites
```
Not measured in the real docs: quality %, latency, velocity. Cost figures are list prices only. The prototype should **measure** its own: judge-vs-linguist agreement (Cohen's kappa), cost per 10k words, batch turnaround.
Reuse: `p13-eval-harness-release-gate/code/app/eval/` (judge, calibration, scorecard, cost), `p04` retrieval (glossary lookup).

## 2. Open questions for the learner (answer in Chat A or the interview chat; nothing confidential)
| # | Question | Answer |
|---|---|---|
| 1 | Backporting was the origin and the system is multi-agent (learner, 9 Dec). Still to settle in II5: which agents ran in production vs trials, and how many LTS branches | ◐ |
| 2 | Is the read-only MCP server live? | ☐ |
| 3 | Where did AST really come in, if anywhere? | ☑ Not AST: a precomputed rename-lineage index mined from Git history by agents (~80% hit rate); see "Backport workflow [REAL]" |
| 4 | Judge thresholds you actually used on the 1–5 scale (what went back to vendors?) | ☐ |
| 5 | Golden-set size and how judge scores were checked against linguists | ☐ |

## 3. Chunks

| # | Chunk | Status | Patch points for the learner |
|---|---|---|---|
| WS0 | Baseline (skip if Chat B ran SA0 today): `pytest -q api/tests` green | ☐ | — |
| II1 | ◐ **CA1 done (9 Dec, 40 issue_intel tests pass).** **Backporting automation (the origin):** temp git repo with `main`, `release/2022.3`, `release/2021.3` (function renamed/moved in one); trunk fix merged → pick target branches from affected versions → cherry-pick → on conflict: AST symbol mapping + `LLMHunkAdapter` with AST guards (`adapter.py`) + multi-function & dynamic test-porting (`backport.py`) → tests per branch → outcome clean / adapted / needs-human → one PR record per branch, code-owner approval (interrupt) | ☑ | branch selection rule; AST mapping; when to give up → human; CA1-a/b guards |
| II2 | ☑ **CA3 done (9 Dec, 45 issue_intel tests pass).** **Multi-agent fix flow:** supervisor (`Command(goto=...)` + step cap) → triage agent (Jira + Slack MCP) → fix agent (plan → patch → tests, max 3 attempts, test-weakening guard) → backport subgraph (II1 `graph.py`) → review interrupt; `stages` trace + cost per run (`agents.py`, `supervisor_graph.py`) | ☑ | supervisor routing (`CA3-a`); attempt cap + stop rule (`CA3-b`); test-weakening guard (`CA3-c`) |
| II3 | ☑ **CA4 done (9 Dec, 52 passed + 1 skipped Postgres test).** **Issue intelligence RAG:** 60-record synthetic corpus (`fixtures/corpus/records.json`; restricted = summary-only) → Postgres `pgvector` + `tsvector` / `InMemoryCorpusStore` → RRF + rerank + scope-checked lineage expansion → per-scope cited synthesis → `interrupt()` review → one-time approval token write-back (`rag/`); scoped MCP tools + wired into `TriageAgent` | ☑ | RRF (`CA4-a`); per-scope synthesis (`CA4-b`); approval-token check (`CA4-c`) |
| II4 | ☑ **CA5 + CA6 done (9 Dec, scorecard PASS exit 0 + SSE router ready; registration snippets delivered).** Eval: 8 seeded bugs (`eval/seeded_bugs.py`, clean/adapted/needs-human/fix-rate, cost/run, p50/p95), 10-question retrieval golden set (`eval/retrieval_eval.py`, Recall@5=0.9083, MRR=0.9500, citation validity=1.0, leakage=0), CLI scorecard (`eval/run_eval.py`, exit 0/1/2/3); async FastAPI SSE router (`router.py`) | ☑ | metric definitions (`CA5-a`); release thresholds (`CA5-b`) |
| II5 | **Story debate (interview chat, not Gemini):** walk through II1–II4, argue the design, then write the final 2-minute and 10-minute versions of the story | ☐ | — |
| LZ1 | ◐ **Foundation built (Claude + Haiku, 9 Dec, 54 tests pass; pass-2/3 LLM scorers and judge LZ2-a not built).** Pipeline: synthetic string catalog (en-US, 40 strings with `{name}` placeholders, ICU plurals, rich-text tags, CJK targets ja-JP/zh-CN), validators V001–V012, pass 1 Translator via `httpx` with masking (fake offline), pass 2 small-model scan, pass 3 batch queue (simulate Global Batch: submit, poll, collect), done-guard | ☐ | mask/unmask with ID parity; validator → cap at 2 |
| LZ2 | ☑ **CA2 + CA6 done (9 Dec, router + Postgres ItemResult store ready; registration snippets delivered).** Judge + calibration: rubric (accuracy, fluency, terminology, placeholders/tags, locale), structured 1–5 output (`judge.py`), synthetic linguist golden set (30 strings × 2 locales) → agreement % + Cohen's kappa + semantic catch count + cost/10k words (`calibration_run.py`), score-grouped review queue interrupt (`graph.py`), XLIFF + CSV export, Postgres/InMemory `ItemResult` repository (`store.py`), async FastAPI SSE router (`router.py`) | ☑ | rubric + score bands (`CA2-a`); kappa threshold (`CA2-b`); kappa calc |

## 4. Rules for every chunk (Gemini must follow)
1. Read `AGENTS.md`, this tracker and `excersices/Lab-project/Practice/TRACKER.md` first. Track A structure: `api/bots/<slug>/`, `bots.<slug>.*` imports, tests in `api/tests/<slug>/`, router via `core.bot_router.build_bot_router`.
2. PostgreSQL + pgvector only. Offline tests: fake LLM, fake embeddings, `InMemory*` fakes, no network. LLM calls only via `core/llminfo.py`. Azure Translator is plain REST via `httpx` (allowed: non-LLM service).
3. Fixtures in `api/bots/<slug>/fixtures/` (synthetic only, names per the honesty rules). The temp git repo is generated by a script at test time (no nested `.git` committed).
4. Run `pytest -q api/tests` after every chunk; don't hand over red tests.
5. **This chat owns:** `api/bots/issue_intel/`, `api/bots/localizer/`, `api/tests/{issue_intel,localizer}/`. **Do not touch** `api/core/` or other bots (Chat B). Registering a bot = one line in `api/bots/__init__.py` + one entry in `app/src/config/bots.ts`, as a tiny separate commit; `requirements.txt` append only.
6. Git: never `git add -A` / `git add .`. Stage explicit paths. Leave AI files uncommitted until the learner has done the patch points and said "commit".
7. Never edit `excersices/AWS-Capstone-Projects/` (reference).
8. End of chunk: files changed, tests ran vs not run, PATCH-POINT markers in code (`# PATCH-POINT II2-a: ...`) with 2 lines each, and **4 deep-dive interview questions** about this part with what a strong answer must mention (and which parts are [REAL] vs [DESIGN]). Update the status row above.

## 5. Prompts to paste into Gemini

> **Superseded (9 Dec):** II1 and LZ1 foundations are built. For the remaining work use [CHAT_A_REMAINING_PROMPTS.md](CHAT_A_REMAINING_PROMPTS.md) (CA1–CA6, run in order). The prompts below are kept for history.

**Kick-off (paste first in the new chat):**
```
You are working in the repo Scaler-AI-Infusion-Bootcamp. Read AGENTS.md, then
excersices/Lab-project/Practice/docs/interview-sprint/WORK_STORIES_TRACKER.md (task list + rules),
then excersices/Lab-project/Practice/TRACKER.md.
These are simulated rebuilds of two of my real work projects for an interview on Sat 12 Dec.
Synthetic data and synthetic names only. Keep the [REAL]/[DESIGN] labels in docstrings and READMEs.
You build by reusing the listed reference code; I patch only the PATCH-POINTs.
Start with II1 (backporting: that is where the real project started). Then stop and report.
```

**II1:** `Do chunk II1 from WORK_STORIES_TRACKER.md in api/bots/issue_intel/: backporting automation first. A script builds a temp git repo "acme-engine" with main, release/2022.3, release/2021.3 (one function renamed/moved in 2021.3) and a fix for bug ACME-123 merged to main with its test. Backport agent (LangGraph): choose target branches from the ticket's affected versions → git cherry-pick per branch → on conflict use Python ast to find the renamed function and let the LLM adapt only that hunk → run tests on the branch → outcome clean / adapted / needs-human → PR record per branch → interrupt() for code-owner approval (no side effects above it). Scripted fake LLM in tests; cover clean, adapted and needs-human. Leave PATCH-POINTs II1-a/b/c. Run pytest and stop.`

**II2:** `Do chunk II2: multi-agent flow. Dummy Jira and Slack MCP servers over JSON fixtures (reuse api/mcp_tools/server.py and p20 servers). Supervisor routes triage → fix → backport (II1 graph as a subgraph) → review. Triage reads the ticket + Slack thread via MCP. Fix agent: plan → patch (reuse p23 file/edit tools + guards) → run tests, max 3 attempts, reject any patch that edits or deletes tests. Record stages, tokens and cost per run in run_stages. Leave PATCH-POINTs II2-a/b/c. Run pytest and stop.`

**II3:** `Do chunk II3: issue-intelligence RAG. ~60 synthetic records across legacy tracker, Jira, Zendesk, Slack, Git commits and docs with cross-links and scopes (public / internal / restricted; restricted stored as summaries only), ingested into pgvector + tsvector (reuse p04). Hybrid retrieve filtered by the caller's scopes from get_current_user → RRF → LLM rerank → lineage expansion → per-scope synthesis with [n] citations → interrupt() human review → approved Jira comment through an MCP write tool needing a one-time approval token issued by the resume step (never the model). Read-only MCP server (search_issues, get_issue, search_slack, get_thread, get_commit). Wire the II2 triage agent to use it. Tests: leakage, citation validity, token required, injected instructions in ticket text ignored, no reply loop on the bot's own comments. Leave PATCH-POINTs II3-a/b/c. Run pytest and stop.`

**II4:** `Do chunk II4: eval runner over 8 seeded bugs (backport clean/adapted/needs-human counts, fix rate, cost per run, p50/p95 latency) and a 10-question retrieval golden set (Recall@5, MRR, citation validity, leakage must be 0); print a scorecard and exit non-zero if leakage > 0. Register bot id issue-intel. Run pytest and stop.`

**LZ1:** `Do chunk LZ1 in api/bots/localizer/: the catalog, validators V001–V012, pass 1 Translator client (httpx, HTML mode, notranslate masking with ID-parity unmask; fake in tests; complex plurals skip MT), pass 2 small-model scan (score 1–5, issues, optional correction; any validator error caps score at 2), pass 3 simulated Global Batch (chunk by word count, submit, poll, collect score-only), and the done-guard (not done until pass-3 score). Hashed immutable source versions so stale translations are flagged, not overwritten. Leave PATCH-POINTs LZ1-a/b. Run pytest and stop.`

**LZ2:** `Do chunk LZ2: judge reusing p13 judge/calibration/scorecard. Rubric: accuracy, fluency, terminology (glossary lookup), placeholders/tags, locale. Structured 1–5 output with reasons. Synthetic linguist golden set (30 strings × ja-JP, zh-CN). Report agreement %, Cohen's kappa, quality per locale, cost per 10k words. Score-grouped review queue with interrupt() (approve / return with reason). XLIFF 1.2 and CSV export. Register bot id localizer. Leave PATCH-POINTs LZ2-a/b. Run pytest and stop.`

## 6. Log (newest last)
- 2026-12-09: tracker created by Claude (interview chat).
- 2026-12-09: Claude (Haiku agents) built uncommitted foundations: `api/bots/issue_intel/` (synthetic git repo, cherry-pick, AST counterpart, regression proof before/after, branch selection, Jira/Slack MCP, LangGraph approval interrupt; 32 tests) and `api/bots/localizer/` (masking, V001–V012, Translator client, CJK-aware batching, simulated batch queue, done-guard, kappa, XLIFF/CSV, golden sets with 6 semantic flaws/locale; 54 tests). Not registered in the app yet. The old .NET localization mock-up in `scaler-education-journey` was audited: Google MT, 0–100 QPS (unimplemented), no batch/validators/XLIFF/done-guard, so it was not reused.
- 2026-12-09: learner decisions: resume is source of truth; multi-agent; started as backporting → chunks reordered (II1 backport, II2 multi-agent, II3 RAG, II4 eval, II5 story debate).
- 2026-12-09: rewritten from the learner's real project docs (sanitised). Bug-fix bot renamed `bugfix-agent` → `issue-intel`; localization flow changed to the real 3-pass design. Open questions in §2.
- 2026-12-09: CA1 completed (`adapter.py`, multi-function `locate_fixed_functions`, dynamic `port_regression_test`, 8 new tests; 94 passed across `issue_intel` + `localizer`).
- 2026-12-09: CA2 completed (`judge.py`, `calibration_run.py`, `graph.py`, 5 new tests; 99 passed across `issue_intel` + `localizer`).
- 2026-12-09: CA3 completed (`agents.py`, `supervisor_graph.py`, `graph.py` subgraph option, `backport.py` empty-commit guard, 5 new tests; 104 passed across `issue_intel` + `localizer`).
- 2026-12-09: CA4 completed (60-record corpus, `rag/` package with pgvector/InMemory stores, RRF, lineage ACLs, per-scope synthesis, approval-token writeback, scoped MCP + Triage wiring, 7 passed + 1 skipped Postgres test; 111 passed, 1 skipped).
- 2026-12-09: CA5 completed (`eval/` seeded 8-bug + 10-Q retrieval scorecard CLI exit 0/1/2/3, 3 new tests; `run_eval` exit 0 with Recall@5=0.9083, MRR=0.9500, Citations=1.0, Leakage=0).
- 2026-12-09: CA6 completed (async `issue_intel` & `localizer` SSE routers via `core.bot_router`, `localizer/store.py` PostgreSQL `ItemResultRow` + `InMemoryLocalizerStore`, `build_async_supervisor_graph`, `build_async_localizer_graph`, 2 passed + 1 skipped Postgres router/store tests).
