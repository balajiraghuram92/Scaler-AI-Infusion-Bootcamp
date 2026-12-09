# EPAM AI Engineer Interview Prep — Tracker (any agent: read this first)

> **Current focus (9 Dec 2026):** all repo work (P2 Finance AI Chunk 1 etc.) is **paused** until after the EPAM interview on **Saturday 12 Dec 2026**. Any agent (Claude, Gemini, GPT/Codex) picking up this repo should continue from the **Next step** below.
> No phone numbers, emails or credential IDs belong in this file (the repo may be public).

## 1. The interview
| Item | Detail |
|---|---|
| Company / role | EPAM Systems — Senior / Lead AI Engineer (posting: Senior 5+ yrs, Lead 9+ yrs; opening aimed at 7–8 yrs, 10+ accepted) |
| Format | Face-to-face hiring drive, Hyderabad, Sat 12 Dec 2026. Via recruiter Ifinsol Global (Naukri). |
| JD must-haves | Azure AI Foundry / Azure OpenAI, strong Python, GenAI/LLMs/RAG, Agentic & multi-agent (LangChain/LangGraph), Docker/K8s, CI/CD, API integration, full-stack, Responsible AI / AgentOps |
| Likely level | Senior (team of 1–2, no people management). Aim for Lead signals in answers, accept Senior placement. |

## 2. What candidates reported (researched 9 Dec 2026; LeetCode Discuss Apr 2026, Dataford guide, two anonymous reports)
- **Rounds:** HR screen → (sometimes) Python/OOP/CS quiz → technical deep dive on past RAG/agent projects → hands-on coding + system design → managerial → HR (compensation, notice period; immediate / ≤30 days preferred).
- **Deep dive:** multi-hop queries, cross-document retrieval, table handling, Graph RAG; adaptive retrieval by query complexity; agent implementation + HITL; retrieval metrics (recall, precision, MRR) and generation metrics (faithfulness, grounding).
- **Hands-on:** async Python problem; FastAPI service with Pydantic validation, retry, timeout, error handling. **Coding may be pen-and-paper** (no machines at one drive).
- **Concepts:** Transformer, self-attention, KV cache, LSTM vs Transformer; LangChain vs LangGraph; LangGraph ReAct + reducers; MLflow; LangSmith; serverless vs AKS; precise definitions of **Graph RAG vs multi-hop vs cross-document querying**.
- **Logistics:** expect a long wait (one report: ~50 candidates, ~3 h). Bring printed resumes, water, one-page notes.
- Extra question bank: "Azure AI Foundry Engineer — 50 interview questions" (AI Engineering Insider, Dec 2026). Tier 1 to prepare: Q2, Q3, Q9, Q10/25, Q11, Q13, Q15, Q16/42, Q17, Q21, Q23, Q24, Q26/35/40, Q27, Q31, Q32, Q34, Q41, Q43, Q47, Q49. Tier 2 (one-liners): Q1, Q7, Q8, Q12, Q19, Q22, Q29, Q30, Q36, Q37. Skip: Q4–6, Q14, Q18, Q20, Q33, Q38, Q39, Q44–46, Q50.

## 3. Learner profile and honest framing (use exactly this)
- **12+ years total software; 9+ years Python/.NET** (iCube Logics 2017–19, Coforge/Rythmos 2019–now); **computer-vision ML since 2018; production GenAI 2+ years** (Azure OpenAI GPT-4o → GPT-4.1, Batch API). Never say "9 years of GenAI".
- Earlier: game programming in C++/C# (2014–17).
- Coforge: one entry, "Senior Engineer, Jun 2019 – Present" (joined as Associate Consultant; exit letter says Senior Engineer L3 — learner's decision to show one title).
- Work stories: RAG defect-investigation platform (Jira/Slack/Git, pgvector, source-level access controls, 18-engineer pilot → ~1,100 users); multi-agent bug-fix orchestrator (cost per fix $120 → <$25, ~80%; time 6 wks → 2–3 wks, NOT 80%); LLM localization pipeline (Azure Translator → GPT-4o mini → GPT-4o Batch, linguist golden set).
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

| Day | Focus | Status |
|---|---|---|
| Wed 9 Dec | 2-minute intro; hand-written Python (async/gather/semaphore/timeout, decorators, generators, GIL, memory); FastAPI service with Pydantic validation + retry + timeout + error handling; 30-sec answer per resume bullet | ☐ not started |
| Thu 10 Dec | Transformers/attention/KV cache/tokenization/decoding; RAG end to end (chunking, hybrid, reranking, tables, Graph RAG vs multi-hop vs cross-doc, adaptive retrieval); RAG vs fine-tuning; evaluation metrics; LangGraph (state, reducers, ReAct, HITL, checkpointer); MLflow/LangSmith | ☐ |
| Fri 11 Dec AM | Azure: Foundry/Azure OpenAI deployment types, quotas/429, content filters, managed identity/Entra, AI Search, ACA vs AKS vs Functions, Bicep/OIDC, App Insights; Tier 1 questions | ☐ |
| Fri 11 Dec PM | Strict mocks: system design (Q47 enterprise assistant), deep dive, managerial/HR (notice period, compensation, why EPAM) | ☐ |
| Sat 12 Dec | Light revision from a one-page cheat sheet; interview | ☐ |

## 6. Next step
Start **Wed Day 1, block 1**: learner drafts the 2-minute intro (framing in §3); agent coaches. Then hand-written async Python, then the FastAPI resilience exercise.

## 7. Repo state when prep started (for after the interview)
- Gemini's 4–8 Dec work verified by Claude on 8 Dec: unified Track A platform, P3 NPS done, P2 Finance non-AI committed; `pytest api/tests` = **212 passed, 1 skipped** (fresh venv).
- Open: P2 **AI Chunk 1 not written** (tracker says "uncommitted for diff review" but files don't exist); `yfinance` missing from `requirements.txt`; Trip Buddy R5 eval + Azure `teardown` pending.

## Session log (append newest at bottom)
- **2026-12-08/09 — Claude Opus 5.5 (Windows, Claude Code desktop):** audited Gemini's work (above), researched EPAM interviews, built final ATS resume, agreed plan and mock style. Day 1 not started yet.
