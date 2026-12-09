# EPAM AI Engineer Interview Prep — Tracker (any agent: read this first)

> **Current focus (9 Dec 2026):** all repo work (P2 Finance AI Chunk 1 etc.) is **paused** until after the EPAM interview on **Saturday 12 Dec 2026**. Any agent (Claude, Gemini, GPT/Codex) picking up this repo should continue from the **Next step** below.
> No phone numbers, emails or credential IDs belong in this file (the repo may be public).

## 1. The interview
| Item | Detail |
|---|---|
| Company / role | EPAM Systems — Senior / Lead AI Engineer (posting: Senior 5+ yrs, Lead 9+ yrs; opening aimed at 7–8 yrs, 10+ accepted) |
| Format | Face-to-face hiring drive, Hyderabad, Sat 12 Dec 2026. Via recruiter Ifinsol Global (Naukri). |
| JD must-haves | Azure AI Foundry / Azure OpenAI, strong Python, GenAI/LLMs/RAG, Agentic & multi-agent (LangChain/LangGraph), Docker/K8s, CI/CD, API integration, full-stack, Responsible AI / AgentOps |
| Full JD (recruiter mail, 9 Dec) | "5+ yrs in AI/ML/GenAI, 2+ yrs hands-on LLM/RAG/agentic". Responsibilities: design/deploy LLM, RAG and agentic solutions; **lead multi-agent design**; optimise for performance/scale/reliability; integrate with cloud, APIs, backends; **use AI SDLC tools (GitHub Copilot, Claude Code, Codex)**; CI/CD deployments; **AI governance, AgentOps, ethics, security, compliance**; cross-functional delivery. Platforms named: Databricks Agent Bricks / Mosaic AI, AWS Bedrock + AgentCore, Microsoft Foundry, Gemini Enterprise Agent Platform / Agent Studio, Snowflake Cortex Agents. Soft skills: communication, **stakeholder management**. Preferred: data-engineering / data-science background, **2+ yrs data-focused projects**, responsible AI. |
| Likely level | Senior (team of 1–2, no people management). Aim for Lead signals in answers, accept Senior placement. |

## 2. What candidates reported (researched 9 Dec 2026; LeetCode Discuss Apr 2026, Dataford guide, two anonymous reports)
- **Rounds:** HR screen → (sometimes) Python/OOP/CS quiz → technical deep dive on past RAG/agent projects → hands-on coding + system design → managerial → HR (compensation, notice period; immediate / ≤30 days preferred).
- **Deep dive:** multi-hop queries, cross-document retrieval, table handling, Graph RAG; adaptive retrieval by query complexity; agent implementation + HITL; retrieval metrics (recall, precision, MRR) and generation metrics (faithfulness, grounding).
- **Hands-on:** async Python problem; FastAPI service with Pydantic validation, retry, timeout, error handling. **Coding may be pen-and-paper** (no machines at one drive).
- **Concepts:** Transformer, self-attention, KV cache, LSTM vs Transformer; LangChain vs LangGraph; LangGraph ReAct + reducers; MLflow; LangSmith; serverless vs AKS; precise definitions of **Graph RAG vs multi-hop vs cross-document querying**.
- **Logistics:** expect a long wait (one report: ~50 candidates, ~3 h). Bring printed resumes, water, one-page notes.
- **Reported online coding test (shared by learner 9 Dec):** two parts. (a) Easy list/array problems: reverse a char array in place (two pointers, O(n)/O(1)); merge two sorted arrays without `sort` (two pointers); keep the first of each consecutive run; keep at most 2 of each run; count strict increases vs the previous value. (b) **LangGraph "Parsons" puzzles**: put shuffled lines of a working graph in order. Seen twice: a food-delivery router (classifier node → `add_conditional_edges` → payment/general handler → END) and a Twitter agent retry loop (generate → check length → loop back if too long, else END). Fix: write both graphs from memory until the order `imports → TypedDict state → node fns → router fn → StateGraph(State) → add_node → add_edge(START, …) → add_conditional_edges(node, router, {label: node}) → add_edge(…, END) → compile() → invoke({...})` is automatic.
- **Recruiter focus email (generic template, shared 9 Dec):** 4 screening Qs: (1) POC only or production? (2) hands-on agentic / multi-agent: which use cases, what role? (3) enterprise AI frameworks/libraries used? (4) clouds used and key orchestration services? High priority: agentic & multi-agent (LangGraph, MCP, tool calling, memory, orchestration), advanced RAG (chunking, embeddings, hybrid, reranking, eval), AI eval & observability, CI/CD + MLOps + AI SDLC, Python coding, **classical ML fundamentals**. Additional: LLM fundamentals, LangChain/LangGraph, security/RBAC/governance, **AWS Bedrock, ECS/EKS, ECR, API Gateway**, Docker/K8s basics, enterprise platforms (Databricks Agent Bricks, AWS Bedrock AgentCore, Azure AI Foundry, Snowflake Cortex). Coding list: dedupe keeping order, string manipulation, char frequency, first non-repeating char, Two Sum, palindrome, anagram. Architecture answers must walk the lifecycle **business requirement → architecture → model/RAG → security → evaluation → CI/CD → deployment → monitoring → continuous improvement**. Email says to put extra time into **Python coding, CI/CD/MLOps and ML fundamentals** (GenAI/RAG/agentic seen as strengths).
- Extra question bank: "Azure AI Foundry Engineer — 50 interview questions" (AI Engineering Insider, Dec 2026). Tier 1 to prepare: Q2, Q3, Q9, Q10/25, Q11, Q13, Q15, Q16/42, Q17, Q21, Q23, Q24, Q26/35/40, Q27, Q31, Q32, Q34, Q41, Q43, Q47, Q49. Tier 2 (one-liners): Q1, Q7, Q8, Q12, Q19, Q22, Q29, Q30, Q36, Q37. Skip: Q4–6, Q14, Q18, Q20, Q33, Q38, Q39, Q44–46, Q50.

## 3. Learner profile and honest framing (use exactly this)
- **12+ years total software; 9+ years Python/.NET** (iCube Logics 2017–19, Coforge/Rythmos 2019–now); **computer-vision ML since 2018; production GenAI 2+ years** (Azure OpenAI GPT-4o → GPT-4.1, Batch API). Never say "9 years of GenAI".
- Earlier: game programming in C++/C# (2014–17).
- Coforge: one entry, "Senior Engineer, Jun 2019 – Present" (joined as Associate Consultant; exit letter says Senior Engineer L3 — learner's decision to show one title).
- **Facts settled by the learner (9 Dec) — the final resume is the source of truth** (older project docs were early drafts; the resume was finalised later from Teams/Outlook messages). Where docs and resume disagree on dates, stack or numbers, **the resume wins**.
  - Bug-fix impact: **2–3 weeks saved per case on an ~8-week fix cycle** (resume). **Drop** "$120 → <$25 per fix", "6 wks → 2–3 wks" and "~43%". (Handoff also says 20–30% cost saving; not on the resume, so don't volunteer it.)
  - Users: pilot **18 → +40 → ~1,100** (~700 + ~350 + ~50 across three orgs) — true; rollout was decided and pushed before the learner's last day.
  - Issue Intelligence **is multi-agent**; it **started as backporting automation**. Exact agent story to be finalised after the Chat A build + a debate in this chat.
  - Clients: no client names on the printed resume (NDA).
- Work stories: RAG defect-investigation platform (Jira/Slack/Git, pgvector, source-level access controls, 18-engineer pilot → ~1,100 users); multi-agent issue-intelligence / backporting automation (2–3 weeks saved per case on an ~8-week cycle); LLM localization pipeline (Azure Translator → GPT-4o mini → GPT-4o Batch, linguist golden set).
- Repo stories: Trip Buddy (LangGraph ReAct, HITL `interrupt()`, Postgres checkpointer/store, MCP, A2A, ACA + Bicep + GitHub Actions OIDC + App Insights), NPS Analyst, shared Help Bots platform (212 offline tests).
- **Certifications:** Microsoft Certified: Azure AI Apps and Agents Developer Associate (6 Dec 2026); Azure AI Fundamentals (5 Dec 2026). Expect questions on cert topics (Foundry Agent Service, AI Search, content safety, managed identity) — claim hands-on only where real.
- Not used hands-on (do not claim): Kubernetes/AKS, Azure AI Search in production, MLflow, fine-tuning (unconfirmed — ask learner).

## 4. Resume — DONE (9 Dec 2026)
- Final ATS resume (2 pages, single column, thin rules for B/W print) is on the learner's Windows machine: `Downloads/Raghuram_B_Resume_ATS.pdf` (print) and `.docx` (upload). Build script backup: `Downloads/resume-build/build.js` (docx-js). **Not committed** (contains contact details).
- Fixed: wrong "~80% time" claim, dead goo.gl link, ATS date parsing, added Help Bots project + JD keywords (LangGraph, Microsoft Foundry, Docker, CI/CD, LLMOps), certifications section, "Senior AI Engineer" headline.
- To do by learner: carry 3–4 printed copies; update Naukri headline, key skills and certifications.

## 5. Study plan and mock style
- Learner has ~18 h/day Wed–Fri.
- **Coaching mode** (learner answers → agent gives model answer + fixes) until **Friday midday**; **strict mocks** Friday second half (one question at a time, follow-ups, blunt scoring, no hints).
- Answer pattern for every senior question: clarify → design → trade-offs → failure modes → how to measure (numbers).

**Revised 9 Dec after the reported test + recruiter email** (weight shifted to coding, LangGraph line-ordering, ML fundamentals, CI/CD/MLOps; Azure-only depth reduced, AWS mapping added).

| Day / block | Focus | Status |
|---|---|---|
| Wed 9 · A (2 h) | 4 screening answers (production vs POC, agentic use cases + role, frameworks, cloud + orchestration services) → these become the 2-min intro | ☐ |
| Wed 9 · B (4 h) | Python drill set on paper, 10 min each, say complexity aloud: reverse in place, merge sorted, run dedupe (first / at most k), count increases, dedupe keeping order, char frequency (`Counter`), first non-repeating, Two Sum (dict), palindrome (incl. alnum-only), anagram (+ group anagrams), reverse words, longest substring w/o repeat | ☐ |
| Wed 9 · C (2 h) | LangGraph from memory ×3: router graph (food delivery) and retry-loop graph (tweet); then 4 Parsons puzzles | ☐ |
| Wed 9 · D (2 h) | async Python (`gather`, `Semaphore`, `wait_for`), decorators, generators, GIL; FastAPI + Pydantic + retry + timeout + error handling | ☐ |
| Thu 10 · AM (5 h) | **Classical ML**: bias/variance, over/underfitting, L1/L2, train/val/test, CV, leakage, imbalance; metrics (confusion matrix, precision/recall/F1, ROC-AUC vs PR-AUC, RMSE/MAE); linear/logistic regression, trees, RF vs gradient boosting, kNN, SVM, k-means, PCA; gradient descent | ☐ |
| Thu 10 · PM (6 h) | LLM fundamentals (transformer, attention, KV cache, tokenisation, decoding); advanced RAG + eval (chunking, hybrid + RRF, rerank, tables, Graph RAG vs multi-hop vs cross-doc, Recall@k/MRR/nDCG, faithfulness, RAGAS); agentic (LangGraph state/reducers/ReAct/HITL/checkpointer, MCP, tool calling, memory, supervisor/swarm/hierarchical) | ☐ |
| Fri 11 · AM (5 h) | **CI/CD + MLOps + AI SDLC** (GitHub Actions stages, OIDC, eval gate, prompt/model versioning, MLflow registry concepts, canary/blue-green, rollback); Docker (multi-stage, layers) + K8s basics (pod/deployment/service/HPA/ingress); **AWS ↔ Azure map** (Bedrock↔Foundry, ECS↔ACA, EKS↔AKS, ECR↔ACR, API Gateway↔APIM, AgentCore↔Foundry Agent Service); security/RBAC/governance; observability + cost | ☐ |
| Fri 11 · AM add-ons (from JD) | **AI SDLC story**: how you use Claude Code / Codex / Gemini / Copilot day to day (one shared `AGENTS.md` across agents, tutor rules, diff review before commit, tests written by agent, evals kept human-owned, guarding secrets) + risks (hallucinated APIs, licence/secret leakage, review discipline). **AgentOps & governance**: tracing every tool call, eval gates, cost/latency budgets, HITL on side effects, Responsible AI principles, content safety, PII, audit logs, model/prompt registry. **Platforms**: one line each on Agent Bricks, Bedrock AgentCore, Gemini Enterprise Agent Platform, Snowflake Cortex Agents vs Foundry Agent Service (what you'd pick and why) | ☐ |
| Fri 11 · PM (5 h) | Strict mocks: lifecycle system design (enterprise RAG + multi-agent), timed coding (paper), 1 Parsons puzzle, screening Qs, managerial/HR | ☐ |
| Sat 12 | One-page cheat sheet, 3 warm-up problems, LangGraph skeleton once; interview | ☐ |

## 5b. Three parallel chats (set up 9 Dec)
| Chat | Purpose | Tracker (source of truth) |
|---|---|---|
| **This chat: Interview** (Claude) | prep plan, coding drills from photos, theory, mocks, overall tracking | this file |
| **Chat A: Work Stories** (Gemini builds) | simulated rebuilds of the 2 work projects: Issue Intelligence RAG + fix/backport agents (`issue-intel`) and 3-pass localization + LLM-as-judge (`localizer`). **Main focus.** | `excersices/Lab-project/Practice/docs/interview-sprint/WORK_STORIES_TRACKER.md` |
| **Chat B: Super App** (Gemini builds) | `assistant` supervisor routing to interview-relevant bots ported from capstones (doc-rag, agentic-rag, investment-committee, eval gate) | `excersices/Lab-project/Practice/docs/interview-sprint/SUPER_APP_TRACKER.md` |
- Learner time on A + B: ~1.5 h/day reviewing diffs and doing PATCH-POINTs; the rest goes to the §5 plan.
- Chats A and B share one checkout: each owns its folders (see each tracker §rules), stages explicit paths only, never `git add -A`.
- Coding drills: agent gives a timed set → learner writes on paper → posts a photo → agent reviews (correctness, edge cases, complexity, naming, interviewer pushback).

## 6. Next step
**Resume here (any machine, any model):** open [SESSION_HANDOFF.md](SESSION_HANDOFF.md) first (paste-ready prompt + exact stopping point), then the newest Session log entry below.
1. **Continue the code walkthrough** of `excersices/Lab-project/Practice/api/bots/issue_intel/` at **stage 3 (`ast_map.py`)**. Learner wants: one stage per message, block by block with line numbers, **Python code only (skip tests)**, plain language, wait for "next". Plan: 1 repo_fixture+gitops ✓, 2 branch_select+schemas ✓, **3 ast_map**, 4 backport.py, 5 state+graph+MCP servers. Then the same for `localizer/` (hashing/models/syntax/masking → translator/validators/scoring → batching/pipeline → calibration/exporters). Then **recall questions** on what the learner understood. Then walk through the AI code agy built in CA1–CA6 (adapter, judge, agents, RAG, eval).
2. Still open from the plan: Wed block A (answers to the 4 screening questions → 2-min intro), coding drills by photo, LangGraph Parsons puzzles, classical ML, CI/CD/MLOps, mocks. Open learner questions: fine-tuning hands-on? which project is "data-focused"? two stakeholder stories (disagreement; scope/priority trade-off).

## 7. Repo state when prep started (for after the interview)
- Gemini's 4–8 Dec work verified by Claude on 8 Dec: unified Track A platform, P3 NPS done, P2 Finance non-AI committed; `pytest api/tests` = **212 passed, 1 skipped** (fresh venv).
- Open: P2 **AI Chunk 1 not written** (tracker says "uncommitted for diff review" but files don't exist); `yfinance` missing from `requirements.txt`; Trip Buddy R5 eval + Azure `teardown` pending.

## Session log (append newest at bottom)
- **2026-12-08/09 — Claude Opus 5.5 (Windows, Claude Code desktop):** audited Gemini's work (above), researched EPAM interviews, built final ATS resume, agreed plan and mock style. Day 1 not started yet.
- **2026-12-09 — Claude Opus 5.5 (macOS, Claude Code desktop), long session:**
  - **Plan revised** from the reported online test (easy arrays + LangGraph Parsons puzzles), the recruiter focus email and the full JD (§1, §2, §5). Learner settled facts (§3): resume numbers final (2–3 weeks saved per case on an ~8-week cycle); Issue Intelligence is multi-agent and *started as backporting automation* (final story after the II5 debate); final resume is the source of truth; no client names; 18 → +40 → ~1,100 users is true.
  - **Three workstreams:** this chat = interview prep + tracking + coding drills (learner writes on paper, posts photos). Chat A = work-story prototypes (`issue-intel`, `localizer`). Chat B = super app (Gemini/agy). Trackers: `excersices/Lab-project/Practice/docs/interview-sprint/{WORK_STORIES_TRACKER,SUPER_APP_TRACKER}.md`.
  - **Old .NET localization mock-up** in `~/Documents/GitHub/scaler-education-journey` audited: wrong design (Google MT, unimplemented 0–100 QPS, marketplace, no batch/validators/XLIFF/done-guard). Not reused. No backport mock-up existed.
  - **Foundations built by Claude + Haiku** (`8fcce51`, pushed): `api/bots/issue_intel/` (fake acme git repo, gitops, branch selection, AST counterpart match, backport with fail-before/pass-after regression gate, LangGraph approval interrupt, dummy Jira/Slack FastMCP servers) and `api/bots/localizer/` (masking with ID parity, validators V001–V012 + cap at 2, Azure Translator client via httpx + fake, CJK-aware batching, simulated batch queue, done-guard pipeline, kappa, XLIFF/CSV with formula guard, golden sets with 6 semantic flaws per locale). Walkthrough of every script: `docs/interview-sprint/FOUNDATIONS_WALKTHROUGH.md` (`5d314f7`).
  - **Prompts:** super app SA0–SA7 in `SUPER_APP_TRACKER.md` §4; remaining Chat A work CA1–CA6 in `docs/interview-sprint/CHAT_A_REMAINING_PROMPTS.md` (`772f3eb`).
  - **agy has already run everything:** Gemini committed `6ea8028` (super app SA1–SA7: doc-rag, investment-committee, assistant supervisor, agentic-rag, eval gate, UI registry, claimsense) and `8843002`..`47826f6` (CA1 LLM hunk adapter, CA2 localizer judge + calibration + review interrupt, CA3 multi-agent supervisor, CA4 RAG with scopes + approval token, CA5 eval scorecard, CA6 routers + Postgres repo). Commits are tagged `[AI, unreviewed]`: the learner still has to review them (`git show <sha>`) and do the PATCH-POINTs. Bot registration lines for issue-intel/localizer: check CA6's report / `api/bots/__init__.py`.
  - **Verified by Claude at session end:** full suite `cd excersices/Lab-project/Practice/api && python -m pytest -q -p no:cacheprovider tests` → **407 passed, 3 skipped** (Python 3.12 venv; skips need `TEST_DATABASE_URL`). Everything pushed to `origin/main`.
  - **New machine setup:** `git pull`; create a Python 3.12 venv; `pip install -r excersices/Lab-project/Practice/requirements.txt`; run the pytest command above. Never commit `.env`; never `git add -A` while another agent shares the checkout.

