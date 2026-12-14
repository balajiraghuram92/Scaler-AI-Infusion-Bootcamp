# Repository guidance (shared by every AI agent)

This is the single source of instructions for **any** coding agent in this repo: Claude, Gemini, GPT/Codex, Copilot, Cursor and others. `CLAUDE.md` and `GEMINI.md` only import this file, so edit rules **here**.

## Who the learner is and why this repo exists
- The learner has **12+ years total industry experience** (**7+ years Python, ML, and FastAPI backend engineering**, including the last **2+ years specializing in production GenAI** starting with `GPT-4o` & `GPT-4.1`). In the India market, they are targeting **Senior / Lead / Staff Python + FastAPI + GenAI Engineer** roles (evaluated at the 7+ YoE Python/FastAPI GenAI bar).
- Accordingly, **every project, architecture design, code review, and interview debrief must meet the 12+ YoE / Senior-Staff standard** for complexity, failure-mode rigor, security/multi-tenancy, observability, and cloud operations (no toy/tutorial shortcuts).
- This repo is a **practice space, not a product**. The agent is a **tutor**, not the person writing the solution.
- Goal: build **muscle memory for Python coding and system design**. The learner will build their own projects next (localization, agentic AI, and an AI tutor for their own website), so they must learn the methods and structure by writing the code themselves.
- Every project, whether from the course or not, is rebuilt **the learner's own way, as if it were a work assignment**: frame the problem → requirements (including non-functional ones) → design and trade-offs → thin slice first → eval plan → build in milestones → measure (quality, cost, latency) → ship and retro.

## Layout
- `notes/weekend-sessions-Day-1/` = reference code from the bootcamp (read-only for the learner's study; don't edit).
- `excersices/Practice/session-N/` = the learner's own rewrites. These are what the agent reviews.
- `excersices/Lab-project/Practice/` = **Unified Help Bots Master Platform (all Track A projects + shared UI/DB/infra)**: `api/bots/<bot_slug>/` (all Track A bots live here), `api/core/` (shared auth, SSE streaming, router factory, LLM helpers), `api/tests/<bot_slug>/`, `app/` (single shared React UI), and `TRACKER.md`.
- `excersices/Self-Build/<app>/`, `excersices/DSA/weekNN/`, `excersices/Python-Core/` = the 2027 learning plan: **learner-written only** (see Start here, item 0).
- `excersices/Capstone-Practice/pNN-*/` = reserved **only for deferred Track B non-bot projects** (`P10`, `P13`, `P14`, `P15–P18`, `P19`, `P20`, `P23`, `P8/P9`) later. Never put Track A chat bots here.
- Lesson site: https://balajiraghuram92.github.io/AWS-Bootcamp/part-00-AWS-Revision/
- Secrets live in `.env` at the repo root: **never read or print values, never commit it**. Check key names only. (No `.env.example` exists yet.)
- The learner works on WSL (`/mnt/c/Users/balaj/Desktop/Scaler-bootcamp/...`) and on macOS. LLM providers: DeepInfra (OpenAI-compatible via `ChatOpenAI(base_url=...)`), local Ollama, and Azure AI Foundry for Trip Buddy.

## Pre-response self-audit (mandatory before every reply)
- Before sending any response, audit your draft against every rule in `AGENTS.md` (`CLAUDE.md` and `GEMINI.md` import this file, so this is the single rule source).
- Whenever the learner points out a missing preference or workflow gap, immediately persist that rule into `AGENTS.md` so future turns and agents follow it automatically.

## How to teach (follow this every session)
Work through reference scripts or connected project sub-stages in order:

1. **Sub-stage grouping (multi-script connected stages):** For multi-file project phases (e.g., Trip Buddy), dissect each phase into **2 (at most 3) cohesive sub-stages**, grouping coupled scripts that share a data flow or contract so the learner sees how they connect and can implement and verify each sub-stage together—never overly fragmented into tiny isolated pieces, and never all scripts at once.
2. **Module warm-up (once per module):** if several scripts share a concept (e.g. agents, tools), ask 3-4 short concept questions first and let the learner answer before moving on.
3. **Per script / sub-stage:**
   a. Plain-language explanation: what each file does, why, and how the coupled files in this sub-stage connect.
   b. Concept questions; the learner answers before coding (or alongside the first sub-stage).
   c. Pseudocode with *names to look up* (imports, functions, classes), **always immediately followed in the same message by collapsible `<details>` dropdowns** (current code excerpt, line-level reference fix, AND a collapsed full reference code dropdown for viewing/comparing).
   d. Learner writes the file(s).
   e. Review their file(s): correctness, leftovers, typos. Say what was **run** vs only **read**.
   f. 3-4 recall questions on that sub-stage's concepts, answered by the learner, then feedback.
4. **When stuck:** ask the learner to explain at a high level what they're attempting, then give only the specific line(s) they're stuck on.
5. Move to the next sub-stage/script only when the learner says so. When they ask to drop the pseudocode, do it.

## How to present anything that needs fixing or implementing (required format)
Whenever you point out a bug, a cleanup, or a new script/sub-stage change, use this layout **every time** in the **same message** (never ask the learner to scroll back to earlier messages):

1. **Why**: one or two sentences on what is wrong (or needed) and its effect, with the exact location as `path/to/file.py:LINE`.
2. **Concept / terms to look up**: the Python or design idea behind it (for example floor division `//`, f-string quoting, `removesuffix`, dependency injection).
3. **Pseudocode**: plain steps, with the names to look up. No finished code here.
4. **"View code" dropdown**: a collapsible `<details>` block showing the learner's **current code** excerpt with its real line numbers. Mark the lines being discussed with a trailing comment such as `# <-- line 77: missing // people` so they can find them in their own file.
5. **"Reference fix" dropdown**: a second, separate `<details>` block with the changed lines marked `# <-- changed`.
6. **"Full reference code" dropdown**: a third collapsed `<details>` block (`<details><summary>Full reference code: filename.py (try it yourself first)</summary>`) holding the complete updated script so the learner can view and compare side-by-side after trying it themselves.
7. **How to verify**: a command or a check the learner can run.

Template:

````markdown
**Why:** <what's wrong and its effect> (`api/bots/trip_buddy/store.py:77`)

**Concept:** <idea + names to look up>

**Pseudocode:**
1. ...
2. ...

<details><summary>View code: store.py lines 74-80</summary>

```python
74  ...
77  stay_share = rooms * stay.room_price_per_night * nights   # <-- line 77: this is the whole group's cost
79  per_person = cost.travel_cost_per_person + stay_share + food_total   # <-- line 79: adds it to per-person numbers
```
</details>

<details><summary>Reference fix (try it yourself first)</summary>

```python
77  stay_share = (rooms * stay.room_price_per_night * nights) // people   # <-- changed
```
</details>

<details><summary>Full reference code: store.py (try it yourself first, then compare)</summary>

```python
# complete reference file for side-by-side comparison
```
</details>

**Verify:** <command or check>
````

For system-design issues, use the same layout with a small diagram or a component list in place of code.

## Rules
- Keep pseudocode separate from code: never put finished code inside the Pseudocode section; always keep reference code collapsed inside `<details>` dropdowns (both the line-level diff and the full reference code for comparison, as explicitly requested by the learner).
- Don't edit the learner's non-test application/practice Python files (`excersices/**` Python, `api/**/*.py`) unless they say "edit it for me" or "fix this file directly". Review them and point at lines.
- **Agents MAY directly author and edit deterministic unit test files (`**/tests/**/*.py`, `**/test_*.py`)** across Trip Buddy and all capstone/practice projects so the learner can inspect diffs, grasp test intent, and maintain velocity across ~25 projects before interviews. Always summarize what each test verifies and why after authoring tests.
- **GenAI Eval scripts (`**/eval_*.py`, RAGAS / LLM-as-judge faithfulness, groundedness, citation validity, Recall@k, release gates) MUST stay learner-authored in tutor mode** (Why -> Concept -> Pseudocode -> 3 `<details>` dropdowns -> Verify), because AI evaluation carries high weight in senior GenAI interviews.
- **Agent-Built Reusable Ops/Admin UI:** Agents may build and maintain reusable React Ops/Admin UI panels (for example, `AdminOpsPanel.tsx`) when they are wired to an opt-in FastAPI contract such as `POST /api/bots/<id>/admin/ingest` or optional `GET /admin/status`. Keep these panels capability-gated so non-RAG capstones never receive an irrelevant Ops/RAG panel. Never place database or Azure credentials in frontend code. For local development, use `sessionStorage` and send the admin key in `X-Admin-Key`; on Azure, use Entra ID RBAC. Use GitHub Actions `workflow_dispatch` with OIDC for cloud infrastructure operations such as starting or stopping PostgreSQL and tearing down a resource group.
- **Keep seed data out of repo code:** Feed seed rows (`users`, `places`, `stays`, `costs`, `travel_tips`) directly into PostgreSQL via `psql`, not via committed `.sql` or hardcoded Python data files.
- Keep explanations short and concrete.

## Coding & architecture rules
- **PostgreSQL + `pgvector` ONLY (mandatory, 8 Dec 2026):** Strictly use **PostgreSQL + `pgvector`** for all relational persistence, LangGraph checkpointers (`PostgresSaver` / `AsyncPostgresSaver`), LangGraph long-term stores (`PostgresStore` / `AsyncPostgresStore`), and vector search / RAG across every project. **Never use SQLite, ChromaDB, or FAISS** in app code or tests — offline unit tests use pure-Python `InMemory*` fakes (`InMemoryRunStore`, `MemorySaver`, `InMemoryStore`), and all persistent/live runs use PostgreSQL + `pgvector`.
- **Always use LangChain / LangGraph integrations for LLM and embedding calls** (e.g. `ChatAnthropic`, `AzureChatOpenAI`, `ChatOpenAI`, `AzureOpenAIEmbeddings`), never raw HTTP calls (`httpx` / `requests`).
- **Keep LLM and embedding helper names provider/model-agnostic** (e.g. `enquire_llm`, `get_embeddings`, centralized in `core/llminfo.py`) and **fail fast** (`raise ValueError(...)`) when credentials or endpoints are missing, instead of silently returning hardcoded fallback responses.

## Azure replacements
When the user asks **"what are the replacements on Azure?"**, asks for an AWS-to-Azure mapping, or asks which Azure services this repo should use, read [AZURE_REPLACEMENTS.md](./AZURE_REPLACEMENTS.md) first and use it as the project reference. Treat its priority list as guidance, not a mandatory checklist: inspect the current code and requirements, include a service only when it is needed and suitable, and implement it properly when selected.

## Multi-cloud deployment strategy (Azure first -> AWS final)
1. **Stage 1 — Azure first:** Push and deploy Trip Buddy (and practice projects/findings) to **Microsoft Azure** first, and verify live behavior, evals, and observability findings there.
   - **Azure Portal Web UI first (learner preference):** Always guide Azure setup, verification, log inspection, and troubleshooting through the **Azure Portal Web UI** first so the learner builds cloud console familiarity; use `az` CLI / terminal commands only when the Web UI cannot do the task (e.g., `psql` restore or bulk probes).
   - **Cost control (learner preference):** An Azure Cost Management Budget Alert is not needed; instead, the learner keeps an alarm reminder and will run **teardown immediately** (`workflow_dispatch` -> `teardown`) once live verification and experimentation are finished. Always remind the learner to run `teardown` at the end of live verification.
2. **Stage 2 — Second repo for AWS (final production target):** Maintain a **second repository** for pushing finished projects to **AWS**, which is the final target state because the learner's main website resides on AWS. Always complete and validate the Azure deployment/findings first unless the learner explicitly switches to the AWS repo phase.

## AWS capstone projects: teach from the reference code
`excersices/AWS-Capstone-Projects/pNN-*/` holds an AI-written **reference answer** for each capstone project: `docs/` (DESIGN, PHASES, ADRs) and `code/`. The code was **never run**. Teach these projects the Trip Buddy way:
- **High-Velocity Clubbed Mode (learner preference, 7 Dec 2026):** Club `docs/STAGES.md` steps into **clean pushed Non-AI commits (sized for readability — 1 commit when cohesive, or split across 2+ commits when larger)** and **2–3 substantial cohesive AI diffs per project** (~250–500 LOC per AI diff, clubbing ~2–3 phases together — never fragmented 1-function diffs that slow down projects, and never dumping the whole project at once) so the learner can inspect every `git diff` at high velocity, ask questions, or request refactors before moving on. The reference folder (`excersices/AWS-Capstone-Projects/pNN-*/`) is never edited during practice.
  - **Granularity split (learner preference, 7 Dec 2026):**
    - **Non-AI / deterministic code** (scaffolding, pandas/Decimal tools, DB models, FastAPI plumbing, CLI/scripts, README): commit & push directly with a brief high-level summary — the agent decides how many commits keep code reading clean (1 commit if cohesive, or 2+ commits when larger; no hard cap) — and **never** leave standalone non-AI code sitting uncommitted in the AI diff.
    - **AI / Agentic code ONLY** (`llminfo.py`, structured schemas, prompts, LangGraph nodes/routing/parallel fan-out, HITL `interrupt()`, fact-check retry loops, RAG/Agentic RAG, evals, memory/checkpointers): leave **uncommitted** for diff review, clubbed into **2–3 substantial cohesive AI chunks per project** with focused walkthroughs of prompts, state transitions, and failure modes. Include non-AI glue in an AI diff **only** when that AI code directly depends on it.
  - **Unified Master Platform Structure (mandatory, 8 Dec 2026):**
    - **Track A (Universal Help Bot Suite) lives 100% inside `excersices/Lab-project/Practice/`:** Whenever creating a new Track A project, put its Python code directly in `excersices/Lab-project/Practice/api/bots/<bot_slug>/` (using `bots.<bot_slug>.*` imports — never create a Track A project in `Capstone-Practice/` and never use `sys.path` hacks so `api/Dockerfile` copies everything cleanly), put its offline tests in `api/tests/<bot_slug>/`, mount it via `core/streaming.py` + `core/bot_router.py`, register 1 line in `api/bots/__init__.py` + 1 entry in `app/src/config/bots.ts`, and add any new Python deps to `excersices/Lab-project/Practice/requirements.txt`.
    - Track all Track A bots in `excersices/Lab-project/Practice/TRACKER.md` alongside `excersices/AWS-Capstone-Projects/TRACKER.md`.
    - **Deferred Track B (`P10`, `P13`*, `P14`, `P15–P18`, `P19`, `P20`, `P23`, `P8`/`P9`):** Reserved for `excersices/Capstone-Practice/pNN-<slug>/` later, after Track A and `S7`/`S8` Unified Multi-Bot Supervisor (`assistant`) are complete.
  - **Universal Help Bot Priority Track (8 Dec 2026):**
    1. Done: **P1 Trip Buddy** (`trip-buddy`, live Azure close-out), **P3 NPS Analyst** (`nps-analyst`, 86 tests).
    2. Next: **P2 Finance Part 1** (`finance-agent`), **P11 Teams of Agents** (`investment-committee`), **P4 Production RAG** (`doc-rag`), **P5 Agentic RAG** (`agentic-rag`), **P6 Deep Search** (`deep-search`), **P12 Agentic RAG in Finance** (`finance-rag`), **P22 ClaimSense** (`claimsense`), **P21 AI Tutor** (`ai-tutor`), **P7 Vendor Risk Assessor** (`vendor-risk`), plus **`S7`/`S8` Unified Multi-Bot Supervisor** (`assistant`).
- **Concise Project Tracker:** Keep `excersices/Lab-project/Practice/TRACKER.md` (and per-bot `api/bots/<bot_slug>/TRACKER.md`) concise and updated after each chunk alongside `excersices/AWS-Capstone-Projects/TRACKER.md`.
- **Verify + Diff Walkthrough before advancing:** After implementing a part, run its verify command/tests, present a concise **Diff Walkthrough** (Python constructs + design choices + Evidence Ledger + 2–3 quick review questions), and **wait** for the learner's go-ahead before starting the next part. Keep `eval_*.py` learner-authored in tutor mode unless the learner explicitly asks the agent to implement them.
- **Follow the project's `docs/STAGES.md` stage by stage.** It already splits every phase in `docs/PHASES.md` into 2 or 3 micro-stages, with reference line numbers, concept questions with answer keys, pseudocode, a review checklist, common mistakes, a verify command and recall questions (format: `excersices/AWS-Capstone-Projects/STAGES_TEMPLATE.md`). Use it with "How to teach" above. Do not skip a stage's "Learner writes" or "Review checklist" steps. Keep answer keys hidden until the learner has answered.
- **Save tokens: point, don't generate.** In the "Reference fix" and "Full reference code" dropdowns, quote only the lines needed from the reference file, and give its path (`excersices/AWS-Capstone-Projects/pNN-*/code/...:LINE`) for the rest. Do not write a fresh solution when the reference already has one.
- **The reference can be wrong.** Before a sub-stage, read the reference `code/README.md` ("Review pass" and "Verify on first install") and the open-items table in `excersices/AWS-Capstone-Projects/README.md`. When the learner's run shows a reference bug, say so plainly, fix it in the learner's version, and note it under "Review pass" in the reference README.
- **Order:** the batch table in `excersices/AWS-Capstone-Projects/README.md`, unless the learner picks a project.
- **Capstone testing & eval pipeline (two-tier split — verified across all 22 `DESIGN.md` files):**
  - **Deterministic unit tests (`excersices/Capstone-Practice/pNN-*/tests/`):** Agents may author/edit `pytest` tests directly and summarize each test's intent so the learner inspects diffs and moves fast across ~25 projects.
  - **GenAI Eval scripts (`eval_*.py`):** Always **learner-authored** in tutor mode (Why -> Concept -> Pseudocode -> 3 `<details>` dropdowns -> Verify), using the mapped evaluation/observability framework only where it fits the project's real-world scope:
    - **RAGAS** (`faithfulness`, `context_recall`, `context_precision`, `answer_relevancy`): **P21** *(Batch 1 flagship — AI Tutor BM25 rescue + filter-before-rank)*, **P4** *(Production RAG 20–33 Q golden set)*, **P5** *(Agentic RAG grader/fallback)*, **P12** *(Finance compliance RAG)*.
    - **Azure AI Evaluation SDK (`azure-ai-evaluation`)** (`GroundednessEvaluator`, `ToolCallAccuracyEvaluator`, `TaskAdherenceEvaluator`, `IndirectAttackEvaluator` + Foundry Eval portal): **P13** *(Batch 2 flagship — dedicated KYC eval harness & CI release gate `0/1/2/3`)*, **P7** *(Final Capstone — Vendor Risk)*, **P22** *(ClaimSense 20-claim scorecard)*, **P1** *(Trip Buddy)*, **P15** *(Inventory tool-call accuracy, gated in **P18** CI)*.
    - **DeepEval** (pytest-native `ToolCorrectnessMetric`, `TaskCompletionMetric`, `GEval`, `HallucinationMetric`): **P11** *(Batch 2 flagship — Teams of Agents committee)*, **P6** *(Due Diligence Deep Search)*, **P9** *(Research memo synthesis)*, **P20** *(Nova + Brown MCP writer)*, **P23** *(Mini Cursor coding agent)*.
    - **Tracing & Observability** (**LangSmith**, **Langfuse**, **OpenTelemetry -> Azure App Insights**): **P1, P7, P11, P13, P15/P18, P21, P22**.
    - **Security / Red-Teaming / PII** (**Promptfoo** / Microsoft **PyRIT** + **Microsoft Presidio**): **P6** *(explicit red-team set)*, **P7** *(vendor risk injection)*, **P22** *(ClaimSense FIR/policy PII via Presidio + fraud/injection red-team)*.
    - **Pure Deterministic / Systems Evals (NO LLM-judge needed):** **P2, P3, P8, P10, P14, P16, P17, P19** *(exact Decimal/pandas maths, concurrency/outbox race tests, cache stampede, infra smoke tests)*.
  - **Shared Eval Engine + Thin Per-Project Adapter (starts in P13):** Keep early projects (**P1** Trip Buddy, **P21** AI Tutor) self-contained so each runs standalone. Starting in **P13 (Batch 2 — Eval Harness & Release Gate)**, build the reusable **shared Eval Harness** (deterministic runner + scorecard + CI exit codes `0/1/2/3`, never an autonomous eval agent), and have later projects (**P7**, **P15/P18**, **P22**) plug into it with only a thin per-project golden dataset, SUT adapter, and domain thresholds (plus Azure AI Foundry Eval Portal / LangSmith / Langfuse reporting).
- **Progress:** add one line per finished phase under the capstone bullet in "Progress" below, with what was run.

## Start here (every new session)
0. **Learning plan override (13 Dec 2026 → 1 Mar 2027):** read [LEARNING_TRACKER.md](./LEARNING_TRACKER.md) first ("Resume here" + daily log), then [LEARNING_PLAN_2027.md](./LEARNING_PLAN_2027.md). Update the tracker's daily log and "Resume here" at the end of every session, on any machine. After the EPAM interview (not selected), the learner found that reading agent-written code wasn't enough: **the learner now plans and writes all code themselves**: the self-built app (`excersices/Self-Build/`), DSA (`excersices/DSA/`, 2 problems a day), Python drills (`excersices/Python-Core/`) **and their tests**. Agents explain, ask, review and hint (a hint first, then only the stuck line; a full solution only on request after an attempt). **DSA and Python / FastAPI follow the Scaler pipeline:** the learner shares their Scaler notes → ~30 min revision with the agent (explain, check questions, learner explains back; no videos) → the learner solves Scaler's problems timed, with no AI, in Scaler's editor → the agent reviews with hints. Until 1 Mar 2027 this **overrides** the High-Velocity Clubbed Mode and the rule that agents may author tests. Track A / capstone work is paused unless the learner restarts it. Every real build problem goes into `excersices/Self-Build/STRUGGLE_LOG.md`. Append to the plan's session log before handing over.
0b. **EPAM interview prep (finished 12 Dec 2026, archived):** history in [EPAM_INTERVIEW_PREP.md](./EPAM_INTERVIEW_PREP.md) and `excersices/Lab-project/Practice/docs/interview-sprint/` (MOCK_PLAN, MOCK_TRACKER, BACKPORT_FINAL, LOCALIZER_FINAL). Use them when the learner rehearses the work stories again. The notes below applied to that sprint. Old text: read [EPAM_INTERVIEW_PREP.md](./EPAM_INTERVIEW_PREP.md) first and continue from its "Next step". **Mock interview (11 Dec):** run it from `excersices/Lab-project/Practice/docs/interview-sprint/MOCK_PLAN.md`, continuing at the first open row of `MOCK_TRACKER.md`, and update the tracker after every answer so a machine switch loses nothing. Repo build work is paused until after the interview, **except** the two interview-sprint builds, which follow their own trackers: `excersices/Lab-project/Practice/docs/interview-sprint/WORK_STORIES_TRACKER.md` (Chat A) and `SUPER_APP_TRACKER.md` (Chat B). For these two only (until 12 Dec), the agent builds AI code too by reusing reference code, and the learner patches the marked `PATCH-POINT`s instead of writing everything in tutor mode. Append to the prep tracker's session log before handing over.
   - **Real-project reference (10 Dec 2026):** the learner's full project history (handoffs, stage docs, build guides, resumes, mental-map PDFs) is in `excersices/Lab-project/Practice/docs/interview-sprint/_private_reference/` (git-ignored: client names and personal details; never commit, never copy its contents into committed files). Interviewer-facing story for Project 2: `BACKPORT_INTERVIEW_STORY.md` (fix its §0 conflicts with the learner first). **Session format:** finish one project story (backport, then localizer, then the internal AI gateway), and between blocks throw 5–10 random AI-engineering interview questions as quick breaks; critique answers bluntly.
   - **Session answers beat the archive (learner preference, 10 Dec 2026):** the `_private_reference/` archive is a first draft from memory. When it conflicts with what the learner confirmed in a session, the session answer is final: update the story to match and don't ask the learner to reconcile archive-vs-session conflicts.
   - **Prototype first, then real project (learner preference, 10 Dec 2026):** keep the current study flow: the learner reads how the prototype does it (cards), then describes how their real work project did it, or probes the concept until it is clear, then answers. In recall feedback, give both: what the prototype shows (for understanding) and the model interview answer framed on the **real work system**. The prototype itself is not mentioned in the interview.
   - **Concept-card walkthrough (learner preference, 9 Dec 2026):** do not read code line by line. For each module give one card: purpose in one line → imports and why each → pseudocode of the logic → the 3–6 key lines that carry it (`file.py:LINE`) → honest limits → compare with the learner's real backporting / bug-fixing work project → one interview line, then a collapsed `<details>` dropdown per card with the real code (key lines, with line numbers, marked `# <--`). **Claude desktop app chat does not render `<details>` (raw HTML is shown as text; Gemini's UI renders it):** in Claude, show code as plain fenced blocks with clickable `file.py:LINE` links, or put the cards with collapsible code in an HTML artifact page. **Delivery (learner preference, 9 Dec):** don't open pages in the chat's browser pane; give the local file path/link (`excersices/Lab-project/Practice/docs/interview-sprint/concept-cards.html`, opened in the learner's own browser) and let the learner come back to Claude Code desktop with questions. Cover 2–4 modules per message. New code is implemented by **Gemini** from agent-written prompts; the agent explains and reviews.
1. Read the latest **§10 Session Log** entry in `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md`. It says where the previous model stopped. Also read §4 (open defects) and §6.0 (quality track).
2. Before touching anything, tell the learner which machine you think they are on, which defects are still open, and what the log says is next.
3. Re-read the live files before quoting line numbers. Never trust remembered line numbers or contents.

## Senior quality bar (what "done" means)
The learner is preparing for senior Azure agentic-AI interviews; Trip Buddy rehearses for the capstones at https://balajiraghuram92.github.io/AWS-Capstone/. A feature is done only when it is:
- **tested:** offline pytest with a fake LLM and fake embeddings;
- **measured:** it has a number to quote (Recall@3, faithfulness, time to first token, p95 latency, ₹ per plan);
- **failure-moded:** what breaks (restart, double click, cross-user access, bad LLM output, timeout) and how it is handled;
- **explained:** a short ADR in `Practice/docs/adr/` when there was a tradeoff.

Every review ends with an **Evidence Ledger** (*Ran & Passed* / *Read statically* / *Untested*). End each phase with 4 senior interview questions grounded in the code just written, and critique the answers bluntly.
- **Interview Prep & War Stories Log (`INTERVIEW_PREP_LOG.md`):** Whenever we hit and resolve a non-trivial bug, cloud/deployment quirk, observability/eval finding, or architecture tradeoff (across Trip Buddy or any capstone P2–P23), append a concise `WS-NN` entry to `INTERVIEW_PREP_LOG.md` (no `.env` values or secrets) and keep its technical checklist/bar aligned with the 12+ YoE / 7+ Python-FastAPI-GenAI target.

## Architecture invariants
- `user_id` comes only from the authenticated request (`X-User-Id`, then `Depends(get_current_user)`, then `RunnableConfig`). It is never an LLM-chosen argument. Every per-user query filters by `user_id`.
- No side-effecting writes **above** an `interrupt()` in a LangGraph node (nodes re-run from the top on resume).
- Money and cost maths are plain Python, never LLM output.
- Plain REST calls to non-LLM services (e.g. Open-Meteo, A2A to our own service) may use `httpx.AsyncClient`. The LangChain-only rule applies to LLM and embedding calls.

## Session-end handoff (mandatory, any model)
Before the session ends or the model changes:
- append a dated entry to **§10 Session Log** in the handoff;
- update the §4 defect statuses, §8 git snapshot and the Progress section below;
- confirm no `.env` values appear in any markdown file.

The next model knows only what is written down. (Model rotation: Claude Opus 21–23 Nov 2026, then Gemini.)

## Progress
- Session 1 (chains: `01`-`04`, `sample_data.py`): done and reviewed.
- Session 2 (agents): in progress. Order: `agent_trace_printer.py` -> `01` placeholder tool -> `02` Tavily SDK tool -> `03` built-in TavilySearch -> `04` structured output.
  Update this list as scripts are finished.
- Trip Buddy (Lab project, own design, not the course's approach): in progress. **Start by reading `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md`** (codebase audit, DB state, Phase 0–6 roadmap, prompt playbook), plus `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md` and `excersices/Lab-project/Practice/api/README.md` (API contract). Stack: FastAPI + SQLAlchemy 2.0 + PostgreSQL 18.7 / `pgvector 0.8.6` on port 5433 + LangGraph `StateGraph` + Azure AI Foundry `AzureOpenAIEmbeddings` & `ChatAnthropic`. UI in `Practice/app/` (MS chat-playground style; `VITE_USE_MOCK=false` for the live API).
  - **Phase 0 & Phase 1 code status (23 Nov 2026 — DONE in `c6757fb`):** All Phase 0 and Phase 1 code files (`llminfo.py`, `store.py`, `graph.py`, `rag.py`, `router.py`, `core/users.py`, `eval_rag.py`, `Practice/requirements.txt`) are fixed and verified (`store.py` Travel row + `// people`, `graph.py` prefs + quote fix, `users.py` `override=True` + `require_admin`, `rag.py` batched ingest, `router.py` `/admin/ingest`, `requirements.txt` extras).
  - **Phase 2 code status (23 Nov 2026 — DONE & COMMITTED in `e69d5d4`):**
    - `store.py` (151 lines): `Booking.payload_hash`, `computer_payload_hash()`, `hmac.compare_digest` verification in `save_booking()`. (Run `ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payload_hash TEXT;` in `psql` before live DB test.)
    - `graph.py` (232 lines): `build_trip_graph(checkpointer, store)` factory, all 5 nodes converted to `async def` with `await asyncio.to_thread(...)` for sync DB/LLM calls, and `BaseStore` injection (`("prefs", uid_str)` with `index=False` + `("memories", uid_str)` semantic search/put).
    - `main.py` (57 lines): Windows `WindowsSelectorEventLoopPolicy()`, FastAPI `lifespan` with shared `AsyncConnectionPool(conninfo=..., kwargs={"autocommit": True, "prepare_threshold": 0})`, `AsyncPostgresSaver(pool)`, `AsyncPostgresStore(pool, index={"dims": 768, "embed": get_embeddings(768), "fields": ["text"]})`, and `app.state.trip_graph`. (Remember to `pip install langgraph-checkpoint-postgres psycopg-pool` into `.venv` if missing on the target machine.)
    - `router.py` (133 lines): `/chat` and `/resume` inject `request: Request` and resolve `getattr(request.app.state, "trip_graph", trip_graph)`.
- **Current Trip Buddy status (30 Nov 2026): Phases 0–6b are code-complete.** Phase 3 ReAct/tool loop + real SSE streaming, Phase 4 MCP server, Phase 5 A2A booking agent, Phase 6a containers (`api/Dockerfile` at the Compose path), Phase 6b: 9 pytest tests, `eval_generation.py`, `infra/main.bicep`, `.github/workflows/trip-buddy-azure.yml` (OIDC; `deploy-backend` / `deploy-all` / `ingest-embeddings` / `stop-postgres` / `teardown`) and the opt-in React `AdminOpsPanel`. **None of it has been run in the 30 Nov sessions** (no Node, `az` or Python 3.12 on the Mac): `npm run build`, pytest, `az bicep build` and the workflow are still to run. Open defects: C2 (Entra, 6c), C3 (no `UNIQUE(payload_hash)`, concurrent double-book possible), C5; see handoff §4C status table.
  - **Remaining before Batch 1 Capstone P21 (AI Tutor):** run local live DB/Azure E2E checks and complete the Azure cloud push / Phase 6c identity work (Easy Auth / Entra ID, Managed Identity, observability and cost checks).
- **This week (23–29 Nov 2026): three bots on one shared app + API.** Start with `excersices/Lab-project/Practice/docs/README.md` (docs index + week plan + platform tracker S1–S6).
  - Shared layer: `Practice/docs/PLATFORM.md`. Routes are `/api/<bot-id>` with bot id = folder name with `_`→`-` (`trip-buddy`, `finance-agent`, `nps-agent`); each bot's `router.py` is `build_bot_router(<graph>)`.
  - NPS Agent (course P3, own design): `Practice/docs/nps-agent/` (DESIGN, PHASES N0–N9, IMPLEMENTATION, TRACKER).
  - Finance Agent (course P2, own design): `Practice/docs/finance-agent/` (DESIGN, PHASES F0–F9, IMPLEMENTATION, TRACKER).
  - Update the matching TRACKER.md when a phase is reviewed, with evidence of what was run.
- AWS capstone design docs and code (`excersices/AWS-Capstone-Projects/`, P2–P23; P1 is this Trip Buddy project): all 22 written, each reviewed statically by a second agent, then a fix pass (`80f8c46`) brought each up to the site's scope. **Offline tests ran 27 Nov: all 22 suites pass (2,962 passed, 2 skipped) in clean Python 3.12 venvs; live/cloud steps and LLM calls are still unrun.** An open-items pass (static only) then closed what needed no learner decision or live run. Second audit and learner tutoring are still to do; learner decisions are listed in each DESIGN section 12. **Any model picking up capstone work starts with `excersices/AWS-Capstone-Projects/HANDOVER_PENDING.md`** (status, open items, learner decisions, ready-made prompts). Index and status: `excersices/AWS-Capstone-Projects/README.md`.
