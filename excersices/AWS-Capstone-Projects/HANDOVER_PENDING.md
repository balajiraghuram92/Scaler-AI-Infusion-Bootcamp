# Handover: pending work and prompts for the next model

Written 27 Nov 2026 by Claude Haiku 5.5, at the end of the 27 Nov fix pass. Branch `capstone-projects-all-22`, head `80f8c46` when this was written. Check `git log -1` before you start, because later commits may have landed.

Use this file when another model (Gemini, Luna or any other) takes over. You do not have the earlier conversation, so everything you need is here or in the files it points to.

---

## 1. Read first (any model)

1. `AGENTS.md` at the repo root. The rules: the learner writes the code, you tutor from `STAGES.md`, do not paste reference code as the answer, do not skip the "Learner writes" and "Review checklist" steps, and end every review with an Evidence Ledger.
2. `excersices/AWS-Capstone-Projects/README.md`: batch table, the open-items table, and the tutoring guide note.
3. `excersices/AWS-Capstone-Projects/QUALITY_AUDIT.md`: the scorecard from the first audit, the bug table, the scope gaps per project, and the fix-pass note at the end.
4. `excersices/AWS-Capstone-Projects/FIX_BRIEF.md`: how a fix must be done (scope table first, then the code, then the stage guide).
5. `excersices/AWS-Capstone-Projects/TEMPLATE.md` and `STAGES_TEMPLATE.md`: the required document and stage formats.
6. For the project you are working on: `docs/DESIGN.md` (section 0 is the scope table), `docs/PHASES.md`, `docs/STAGES.md`, and `code/README.md` (the "Fix pass (27 Nov)" section lists what is open).
7. The site page for that project, the scope source of truth: `/Users/raghuram/Documents/GitHub/balajiraghuram92.github.io/AWS-Capstone/<site-folder>/index.html`. Read it as text: `sed -e 's/<[^>]*>/ /g' FILE | tr -s ' \n' | head -c 40000`, then the rest with `tail -c +40001`.

## 2. Hard rules for every model

- **Run nothing.** No `pytest`, `python`, `python3` (not even one-line checks), `pip`, `docker`, `az`, `terraform`, `npm`. Earlier agents broke this rule several times; do not repeat it. Reading and editing files is fine.
- **Edit only inside the project folder named in your task.** Never edit another project, the index README (unless the task says so), or `TEMPLATE.md`.
- **Never read `.env` or `.env.txt`.** Never print a secret value. Names only.
- **Git:** commit only on branch `capstone-projects-all-22`. Never push to `main`. Never force-push. Stage only the paths you changed, never `.DS_Store`.
- **Commit trailer**, at the end of every commit message: `Co-Authored-By: <your model name> <your vendor's noreply address>` (Claude models use `noreply@anthropic.com`; Gemini, GPT and others use their own vendor's address, not Anthropic's).
- **`.DS_Store`** is untracked and ignored (`**/.DS_Store`) since the commit after `eff8156`. Never re-add it.
- **Pronouns:** write about the learner as "you" or "the learner". Never a gendered pronoun.
- **Evidence Ledger** at the end of every report: *Ran & Passed* (always "none" here), *Read statically* (the files you read), *Untested* (everything).

## 3. Status

| Stage | State |
|---|---|
| First build (P2 to P23) | Done, committed (`e7fd065`) |
| First audit (scorecard) | Done. 2 minor fixes (P3, P15), 20 needs work. Scorecard in `QUALITY_AUDIT.md` |
| Fix pass (scope, bugs, stage guides) | Done for all 22 (`80f8c46`). Offline tests were run on 27 Nov after the open-items pass and all 22 suites pass; live steps unrun |
| **Second audit (re-audit)** | **Not done.** See prompt A |
| Close each project's open items | **Pass done 27 Nov (all 22, static only).** Each `code/README.md` has a "Closed in the 27 Nov open-items pass" list; what is still open is in each DESIGN section 12. Section 4 below is the list as it stood before this pass |
| Learner tutoring | Not started. P21 is the first project. See prompt C |

## 4. Open items by project

Each item says where it is. Close the ones marked **priority** first.

**P2 finance part 1.** Not built: the vector cabinet, decay scoring, and a live news adapter. `app/finance/ratios.py` is 161 lines, over the 150 guideline. Split it.

**P3 NPS analyst.** Not built: Postgres checkpointer, `BaseStore`, and follow-up Q&A (site N7). Not run: the live run, the trace file, the eval table, latency and cost. `X-User-Id` is trusted, and provider timeouts are not set. Label anchors are heuristic. The churn thresholds are house assumptions and need the learner's sign-off. The three stretch picks are not chosen.

**P4 production RAG.** Seven design-only items: chunk quarantine, cache wiring, in-memory jobs (move to a database queue), URL from filename, the digit-blind line removal, retry of corrupt files, and the golden set (the site has 33 questions, we have 20). The pgvector SQL and the PDF and OCR paths are untested.

**P5 agentic RAG.** Word forms still miss "passes" against "pass". No run deadline. Live numbers are unmeasured. The 429 handling assumes the SDK's `status_code`. **Decision needed:** `MAX_RPM` defaults to 60, the site uses 10.

**P6 deep search.** Not built: the validate-and-repair loop, the plan lens and priority, four dates per claim, value-containment dedup, weighted reliability, the LLM plan reviewer, retries, robots.txt, the MCP server and client, the red-team set, a gold set with more than one case, cross-run memory, a USD cap, model routing, CI, and DNS-rebinding protection. **Priority:** the MCP server and client are part of the site scope.

**P7 capstone vendor risk.** Live items are out of scope and need a decision: should they be built? The rules split and the fakes are done. Stage line numbers must be re-checked after the learner edits files.

**P8 fundamental analysis.** Hand-check the DCF value (30.92) and the peer multiple (16.9); both are unverified. The growth cap and the other rule thresholds are our choices (DESIGN section 12, item 9). Not built: live data, retries, and the narrative number check.

**P9 deep search research.** The live API clients and `run.py` exist but are never called. The finance track has no cap on tool calls. `SubTask` has no ticker field. Footnote amounts are not handled. The golden set is the learner's work. Storage is open.

**P10 reasoning paradigms.** Not built: the live market tools (design only), the hedge task and the 13-call tree-of-thoughts variant, and the AAPL thesis task. Top-k and top-p knobs are missing. `tree_lines` is unused.

**P11 teams of agents.** Not built: contract-net, negotiation, live seats and adapters, devil and judge, the fraud debate wiring, PM sizing, retention, and OTel export. **Priority (security, AGENTS invariant):** reads are not filtered by user. Every per-user read must filter on `user_id`. Callback propagation to nested calls is unverified.

**P12 agentic RAG finance.** Live runs, judge calibration, a cross-encoder reranker, the figure gate for numbers written as words, and abstain-at-cap versus the site. Verify the Tavily request and response shape.

**P13 eval harness and release gate.** **Decision needed:** the thresholds and prices are placeholders; the learner signs off. Not done: a blind second labeller, Cohen's kappa on the 5 samples, `default_request_timeout` verification, SDK exceptions retried, a durable checkpointer, and the phase-10 live items. Update the capstone README row to the new exit codes (BLOCK exits 3).

**P14 adaptive learning.** Known issues: a batch can get stuck "running"; the gateway's half-open probe on cancellation; no per-call provider timeout; the breaker trips after 5 failures in a row, not the site's "20% over 60 seconds" rule; sequencing costs about ₹2.5M a day at site scale. Cross-replica invalidation is untested. The scale path (shared cache, sharded progress store) is designed but not built.

**P15 inventory start here.** Not done: a least-privilege database role; `sslmode` is not enforced in code; `ChatAnthropic` attribute names (`temperature`, `max_retries`, `default_request_timeout`) to check on first install; the six-read step count; `ToolNode` and `add_messages` imports; the `gr.Error` message match; Azure seeding; a `chat_log` retention job; `POST /inventory` and the Lookup button.

**P16 understand the system.** The zero-demand error is our choice (the site is silent). TOUR Part 3 was only read-checked.

**P17 deploy by hand.** A residual `--admin-password` flag: the Azure CLI accepts it only on create, which is documented. The restart test uses revision health as a proxy. An API created before the fix keeps external ingress. The same-tag rollout and the `az` flags are unverified. Day-2 secret rotation is not written.

**P18 GitHub Actions.** The identity step needs a Graph permission that is unverified. The `az` flags are unchecked. Azure cost figures are estimates. The webhook is not created. The test job, environment reviewer and SHA pins are phase-7 exercises.

**P19 live auction house.** Import order: Phase 1 API tests and `bidding.py` still import later phases. Trace context is only on outbox rows. PubSub sends the full payload, not a doorbell. No dead-letter queue and no retry limit. No role-based payment view. The webhook HTTP route and the hosted session are not wired. `SKIP LOCKED` and the PostgreSQL race are live-only.

**P20 Nova and Brown.** Not built: GitHub and YouTube ingestion, the terminal client, the composed server, the `.nova/` folder. The judge scores whole articles, not per-section. Relevance uses term overlap. The httpx fetcher is not closed. `style_guide.md` is unused. ADR-006 is out of date.

**P21 AI tutor.** `app/kbshell/guard.py` is 188 lines and `app/pipeline/chunking.py` is 161 lines, both over 150. No `.gitignore`. Live steps are not written. Lesson-extension open items remain. Some STAGES pointers are approximate: re-check them on the first read.

**P22 ClaimSense.** **Priority:** the new motor modules (`normalise`, `motor`, `policy_check`, `motor_fraud`, `motor_route`, `letter`, `scorecard`) are written but **not wired into the graph**. **Priority (security):** the owner approval check holds only for the owner's own user ID, because roles come from request headers that can be forged until tokens are validated. Also not built: the override note in the resume route, PDF and FIR reading, the 20-claim data pack, the scorecard runner, a teardown script, the portal, the rupee price table, the claims list endpoint. Verify the `langgraph-checkpoint-sqlite` version.

**P23 mini cursor.** No live runs. Web search is live-only (phase 8, reference not written). `run_tests` executes the workspace's own code with no sandbox (a warning only). `test_loop.py` is about 165 lines. CRLF is not handled. The Windows timeout can hang on a grandchild process. Consecutive human messages after the step limit are untested.

## 5. Decisions the learner must make (a model cannot decide these)

1. **P21 scope:** the fix pass follows the site (its six acceptance tests). The learner's own neuralascent.top tutor is kept as a labelled extension. Confirm this.
2. **P5 `MAX_RPM`:** 60 or the site's 10.
3. **P13 gate thresholds and prices**, and P10 prices: sign-off needed.
4. **P7 and P9 live items:** build them, or mark them out of scope for good.
5. **P22 owner approval:** a real fix needs signed tokens, a larger change than a model should make alone.
6. **`excersices/.env.txt`:** it is untracked now (`c8c1fb3`) but still in git history on `origin/main`. If its DeepInfra and LangSmith keys are real, rotate them. Purging history needs a force-push to `main`, which is the learner's decision.
7. **Scope choices already made:** the Azure swap (for the AWS projects), LangChain or LangGraph instead of vendor SDKs, and Claude instead of OpenAI. These are recorded in ADRs; confirm them or reverse them.

## 6. Prompts

Copy a prompt block into a fresh session. Each one is self-contained.

### Prompt A: second audit (one project)

```text
You are auditing one AWS AI Capstone project. Do NOT run anything: no pytest, python, python3, pip, docker, az or git writes. Read and grep only.

Repo: /Users/raghuram/Documents/GitHub/Scaler-AI-Infusion-Bootcamp
Site (scope source of truth): /Users/raghuram/Documents/GitHub/balajiraghuram92.github.io/AWS-Capstone/
Project folder: excersices/AWS-Capstone-Projects/<PROJECT_FOLDER>/
Site page: AWS-Capstone/<SITE_FOLDER>/index.html

Read first: excersices/AWS-Capstone-Projects/QUALITY_AUDIT.md (the five checks and this project's row), excersices/AWS-Capstone-Projects/TEMPLATE.md and STAGES_TEMPLATE.md.

Score the project out of 10 on five checks:
1. Scope: every deliverable on the site page is in the DESIGN.md scope table (section 0) as covered, or out of scope with a reason. Count rows that are marked covered but have no code file, test or phase. Name them.
2. Design depth: requirements with numbers, a decisions table with alternatives, failure modes with tests, an eval plan with targets, cost and latency, 4 interview questions.
3. Stage guide: every phase in PHASES.md has 2 or 3 stages with all 13 blocks; every answer, hint and recall point is inside <details>; every phase has a phase-end block; 6 sampled line ranges point at the named code.
4. Code against docs: 3 claims from DESIGN (a function, a test name, a number) match the code.
5. Writing: plain and concrete; no gendered pronouns.

Report: verdict (PASS / MINOR FIXES / NEEDS WORK), the five scores, then the gaps ranked by severity with file:line. Under 200 words. End with the Evidence Ledger (Ran & Passed: none; Read statically: files; Untested: everything).

Do not edit any file. Do not write the report to a file.
```

Run it once per project, 22 times. Use a background agent per project if your tool supports it, and collect the reports. Then compare the scores with the first audit in `QUALITY_AUDIT.md`.

### Prompt B: close one project's open items

```text
Close the open items for one AWS AI Capstone project. Do NOT run anything: no pytest, python, python3, pip, docker, az or git writes. Read and edit files only, and only inside the project folder.

Project folder: excersices/AWS-Capstone-Projects/<PROJECT_FOLDER>/
Site page (scope source): AWS-Capstone/<SITE_FOLDER>/index.html in /Users/raghuram/Documents/GitHub/balajiraghuram92.github.io

Read first: excersices/AWS-Capstone-Projects/FIX_BRIEF.md (follow it exactly), then the project's DESIGN.md (section 0), PHASES.md, STAGES.md, and code/README.md ("Fix pass (27 Nov)").

Close these open items, in this order (priority first):
<OPEN_ITEMS>

For each item: change the code or the doc, add a test that would fail without the change, and update the STAGES.md stage that teaches it (answers and hints inside <details>, real line numbers from the files as they are now). Where an item needs a decision the learner has not made, do not guess: write it in DESIGN section 12 as an open question and leave the code as it is.

Final report under 200 words: items closed, items left open with the reason, and the Evidence Ledger (Ran & Passed: none; Read statically: files; Untested: everything).

Commit (last step), on branch capstone-projects-all-22 only:
  git add <project folder only>
  git commit -F <message file>   (message ends with: Co-Authored-By: <your model name> <your vendor noreply address>)
  git push origin capstone-projects-all-22
Never push main. Never force-push. Never stage .DS_Store.
```

Filled-in example for P22 (the security item first):

```text
Project folder: excersices/AWS-Capstone-Projects/p22-claimsense-claims-agent/
Site page: AWS-Capstone/claimsense-problem/index.html and claimsense-solution/index.html

<OPEN_ITEMS>
1. Wire the new motor modules (normalise, motor, policy_check, motor_fraud, motor_route, letter) into the graph. Show the path in the test.
2. Add the override note to the resume route, and require it for a reviewer's override.
3. Document the header-role limit in DESIGN and README, and add a test that the owner's own ID is refused at the resume route and in the graph.
4. Add the claims list endpoint, filtered by user_id.
5. Add the 20-claim labelled data pack (site) and the scorecard runner.
```

### Prompt C: tutor the learner (Gemini or Luna) through P21

Use this to start tutoring. The learner writes all code.

```text
You are the tutor for the learner, under the rules in AGENTS.md (read the "AWS capstone projects" section and "How to teach" first). You do not write the solution. The learner writes all code.

Project: P21, the AI tutor with agentic RAG.
Learner folder (the learner creates it; you do not write code there): excersices/Capstone-Practice/p21-ai-tutor-agentic-rag/
Reference (read only, never paste as the answer): excersices/AWS-Capstone-Projects/p21-ai-tutor-agentic-rag/
Stage guide: excersices/AWS-Capstone-Projects/p21-ai-tutor-agentic-rag/docs/STAGES.md

Before the first stage:
1. Read the reference code/README.md ("Fix pass" and "Verify on first install") and the open-items table in excersices/AWS-Capstone-Projects/README.md. Warn the learner about the known issues in the first stage that touches them.
2. Tell the learner which machine you think they are on, which items are open, and what comes first.

Then go stage by stage through docs/STAGES.md. For each stage:
- Give the goal, the files the learner creates, the reference line ranges (re-read them first, they can drift), the concepts to look up, and the concept questions. Keep the answer keys hidden.
- Give pseudocode only, with the names to look up. Do not write finished code.
- Wait for the learner to write the code. Then run the review checklist from the stage, and say what you read and what was run. You may not run code yourself.
- Ask the recall questions. Keep the answers hidden until the learner answers.
- Move on only when the learner says so.

Use the "View code" and "Reference fix" dropdown format from AGENTS.md for every fix. Quote only the lines you need from the reference, and give its path for the rest.
```

### Prompt D: finish the fix pass for one project (if a fix agent stopped)

```text
Resume the fix pass for one project. Do NOT run anything.

Read excersices/AWS-Capstone-Projects/FIX_BRIEF.md and follow it exactly. Check the project's files on disk first (what the earlier agent already changed), then finish every remaining step. Project folder: excersices/AWS-Capstone-Projects/<PROJECT_FOLDER>/. Site page: AWS-Capstone/<SITE_FOLDER>/index.html in /Users/raghuram/Documents/GitHub/balajiraghuram92.github.io.

Final report under 200 words, with the Evidence Ledger.
```

## 7. What to do next, in order

1. **Learner decisions (section 5).** Items 1 to 3 unblock the rest. Get answers before the next build.
2. **Prompt A, all 22 projects.** Run the second audit and compare with `QUALITY_AUDIT.md`. Expect the scores to rise where the fix pass closed gaps.
3. **Priority open items (section 4):** P22 wiring and owner approval, P11 user-scoped reads, P6 MCP server and client, P19 import order.
4. **Prompt B** for the rest of the open items, project by project. Keep the commit and push steps.
5. **Prompt C**: start the learner's tutoring with P21, once the learner has created `excersices/Capstone-Practice/`.
6. Update the capstone README's status table after each step, and record each finished phase under "Progress" in `AGENTS.md`.
