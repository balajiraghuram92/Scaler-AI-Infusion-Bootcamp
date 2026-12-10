# Interview simulation guide (for any model running a mock, 10 Dec 2026)

**Interview:** Sat 12 Dec 2026, face to face, Hyderabad. Senior / Lead AI Engineer at a large Indian IT services company. Panel likely: technical screen (concepts + Python), technical deep-dive (projects + system design), managerial / client-fit.

## Sources of truth (read these first; nothing else is needed)
- **Project 2:** [BACKPORT_FINAL.md](BACKPORT_FINAL.md): AI issue intelligence + backport automation (final, scope = backporting only).
- **Project 1:** [LOCALIZER_FINAL.md](LOCALIZER_FINAL.md): localization platform + LLM-as-judge quality pipeline.
- Concept coverage plan: [CONCEPT_COVERAGE.md](CONCEPT_COVERAGE.md). Learner profile and framing: `EPAM_INTERVIEW_PREP.md` §3.
- `BACKPORT_INTERVIEW_STORY.md` and `LOCALIZER_INTERVIEW_STORY.md` are working history only. **Session answers beat the archive**; the finals already reflect them.

## Rules for the interviewer (the model)
1. **One question at a time.** Wait for the answer. Then: a blunt critique (what was strong, what was vague or wrong, what an interviewer would push on), the model answer framed on the real system, then the next question.
2. **Go 2–3 levels deep** on a project answer ("how did X work → why that and not Y → what broke"), then move on. Don't drill one pipeline for 30 minutes.
3. **Concepts first, tied to projects:** ask the concept, then "where did you use this?". The learner should answer concept → "in our backport system, we…".
4. **Interleave**: every 4–5 project or concept questions, one Python / FastAPI question (async, typing, testing, data structures) or a small coding task.
5. **One system-design question per mock** (e.g. "design a RAG assistant for a client's support team"; "design an agent that backports fixes"; "design an LLM quality gate for translations"). Expect requirements → architecture → data → model → eval → security → cost → operations.
6. **Enforce the don't-say lists** in both finals (no impact percentages; no internal tool or client names; no bug-fix automation as production; no 0–100 localizer scores; etc.). Flag any slip immediately.
7. **Score each answer 1–5** (structure, accuracy, depth, trade-offs, brevity) and keep a running list of weak spots; end each mock with the top 3 to fix.
8. Keep answers time-boxed: opener 30 s, project overview 2 min, follow-ups 30–60 s.

## Question bank by area (draw from all; equal weight)
- **Projects:** "walk me through your most recent project", "your role", "hardest bug", "what would you do differently", "why are you leaving" (answers in the finals §11 / §0).
- **RAG:** chunking, hybrid search + RRF, rerankers, embeddings and dimensions, filtered vector search (HNSW starvation, iterative scan), stale data, access control, evaluation (Recall@k, MRR, faithfulness).
- **Agents:** LangGraph (state, conditional edges, `interrupt()` and resume, checkpointers), multi-agent vs fixed graph, tools vs policy in code, MCP (tools / resources / prompts), A2A (agent cards, task lifecycle), timeouts and idempotency.
- **Evaluation:** golden sets, LLM-as-judge (biases, calibration), release gates, model upgrades, regression per category.
- **LLMOps / CI/CD:** model gateway (LiteLLM), versions pinning, tracing (Langfuse / OpenTelemetry), cost control, deployment on Azure Container Apps, secrets (managed identity, Key Vault).
- **Security:** prompt injection (direct / indirect), least privilege, PII redaction before embedding, data isolation, human approval on writes.
- **Python / FastAPI:** async vs threads, `asyncio.gather`, dependency injection, Pydantic models, error handling, pytest with fakes, generators, typing.
- **Classical ML (light):** precision / recall / F1, overfitting, train / validation / test, embeddings vs classic features.
- **Client / lead:** estimating, explaining trade-offs to a client, handling scope change, disagreement with a stakeholder, mentoring.

## Session format the learner prefers
- Short, concrete explanations; critique bluntly.
- Between blocks, 5–10 random rapid-fire AI-engineering questions as breaks.
- Saturday morning: light review only (numbers, don't-say lists, openers). No new material.
