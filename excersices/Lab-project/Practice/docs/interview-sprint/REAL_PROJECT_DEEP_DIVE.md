# Real-project deep dive, mapped to the interview brief (10 Dec 2026)

Purpose: turn each real project into answers that cover the recruiter's brief. The prototype cards (`concept-cards.html`) are for understanding concepts only; every answer here is about the **real** system.
Fill in the `A:` lines in your own words (short notes are fine). Claude turns them into 30–60 s answers.
Never name the client or its internal tools; say "the client's internal CI system", "the client's GUI test framework".

Order: **1 Backport/bug-fix agent → 2 internal AI platform gateway → 3 Localizer**, then mocks on the lifecycle.

---

## Tell every project in the lifecycle shape (the recruiter asked for this)
Business requirement → Architecture → Model/RAG → Security → Evaluation → CI/CD → Deployment → Monitoring → Continuous improvement.
For each project, have **one line per step**. Gaps in that chain are what interviewers find.

---

## 1. Backport / bug-fix agent

### 1.1 The four screening questions (answer for this project)
- POC or production? Who used it daily, since when, how many tickets/month?  A:
- Your role: what you designed, what you built, what the team built.  A:
- Frameworks/libraries (LangGraph? MCP SDK? tree-sitter, libclang, Roslyn?).  A:
- Cloud and orchestration services (EC2 for agents; what ran the pipeline: the client's CI, queues, schedulers?).  A:

### 1.2 Agentic / multi-agent
- Which agents existed (porter, rename-lineage, bisection, build, GUI verifier, judge)? Who orchestrates: a fixed pipeline, a supervisor graph, or CI jobs?  A:
- Which steps were deterministic and which used an LLM? (Your answer so far: the LLM only handles what breaks.)  A:
- MCP: which tools and resources existed (`check_rename_history`, the guide as a resource)? What transport (stdio or HTTP)? How was auth done?  A:
- Memory: what persisted between runs (checkpointer, DB tables of PRs/changesets, past fixes)?  A:
- HITL: what was in the evidence packet; how claim/lock worked; lease timeout?  A:

### 1.3 Retrieval: what was really searched, and how
These are your own questions, with the design answer to check against what you did:
- **Was a vector DB needed for the rename/changeset lookup?** Usually **no**. "Which changesets touched `ns::Class::fn`" is a structured, exact lookup (a relational table keyed by qualified symbol). Vectors help only for fuzzy needs: "a function in another class that does similar work", "a past ticket like this one", "the Slack thread about this crash".  A (what you used):
- **What was embedded, if anything?** Candidates: ticket summary + description, Slack threads, commit message + diff summary, function bodies with a code-embedding model. Raw ASTs are not embedded.  A:
- **Chunk size: how decided?** By the unit you need to retrieve and cite: one function (tree-sitter boundaries) with a small header (file, class, signature); one Slack thread; one ticket (split long comment chains); docs by heading. Then measure Recall@k on a golden set across 2–3 options. Mind the embedding model's token limit.  A:
- **BM25 / `ts_rank` on function names breaks with inheritance and overrides** (your point is correct). Term frequency of a common name like `Update()` means nothing, and BM25's IDF only down-weights it; it can't tell which `Update` you mean. The fix is a **symbol index**: fully-qualified symbol IDs (Clang USR / Roslyn symbol IDs), plus the **override graph** (base ↔ derived) for traversal. BM25 stays for free text (ticket text, error strings, log lines). Identifier splitting (`calcInvoiceTotal` → calc, invoice, total) is used only for fuzzy discovery.  A (how you solved it):
- Hybrid + rerank: did you fuse anything? Was there a reranker?  A:

### 1.4 Evaluation and observability
- What was measured: backport success rate, share sent to a human, time per case (2–3 weeks saved per case on an ~8-week cycle), build pass on first try?  A:
- The LLM-judge confidence: what it saw, and was it checked against human verdicts (precision at a threshold)?  A:
- Tracing: per-step logs, token cost per case, latency per step? Which tool (LangSmith, Langfuse, OpenTelemetry, custom)?  A:

### 1.5 CI/CD, MLOps, AI SDLC
- How was the agent itself released: prompt/version changes tested against a fixed set of past tickets before rollout (a regression gate)?  A:
- Docker images, where they ran, how secrets were handled?  A:
- Which AI coding tools did the team use (Claude Code, Copilot, Codex)? This is named in the JD.  A:

### 1.6 Security, RBAC, governance
- Least privilege: could the agent push to protected branches? Who merged?  A:
- Prompt injection from ticket or Slack text: what stopped it from steering the agent?  A:
- Audit trail of what the agent did?  A:

### 1.7 Scalability, reliability, cost
- How many cases ran in parallel; 8 GB EC2 per trunk PR: why that size, and how did you scale it?  A:
- Retries, timeouts, idempotency (re-running a case doesn't double-push)?  A:
- Cost per case; what you did to cut it (cache, smaller model for triage, LLM only on what's left)?  A:

### 1.8 C++/C# pain points (from §9 of BACKPORT_STORY_PREP)
Macros, `#ifdef`, templates (the worst), partial classes. For each: what broke, how it was detected, what you did, what share went to a human.  A:

---

## 2. internal AI platform internal gateway (first step towards bug-fixing)
Context so far: instead of giving people direct access to the agent harness, you put a gateway in front that does search and returns results.
- Business need: who asked, which teams, what problem (access control, cost, a single entry point)?  A:
- Architecture: UI/bot → gateway API → which back ends (search, agent harness, LLM)? Sync or streaming?  A:
- Which scenarios went through it (search only? triage? bug lookup?) and which didn't?  A:
- Retrieval: what was indexed, chunking, embeddings, hybrid?  A:
- Security: auth (SSO?), RBAC per team or repo, rate limits, PII/secret filtering, logging of prompts?  A:
- Evaluation: answer quality, citation checks, user feedback (thumbs)?  A:
- Deployment and CI/CD: where it ran, containers, how releases happened?  A:
- Monitoring and cost: usage per team, tokens, latency, caching?  A:
- Adoption numbers: users, queries/day, what improved?  A:

## 3. Localizer
Same lifecycle questions after the issue_intel story is solid (localizer cards L0–L4 are on the page).

---

## Gaps from the brief that the projects won't cover (prepare separately)
| Area | Plan |
|---|---|
| **Python coding** | Daily drills, written by hand: dedupe keeping order, char frequency, first non-repeating char, Two Sum, palindrome, anagram, string manipulation |
| **CI/CD, MLOps** | Eval gate in CI, prompt/model versioning, blue-green/canary, rollback, model registry, drift monitoring |
| **Classical ML** | Bias–variance, train/val/test split, leakage, precision/recall/F1/ROC-AUC, regularisation, tree ensembles vs linear, class imbalance |
| AWS Bedrock, ECS/EKS, ECR, API Gateway, AgentCore | Map them to the Azure equivalents you used; one deployment story |
| Docker & Kubernetes basics | Image layers, multi-stage builds, Deployment/Service/Ingress, HPA, probes, secrets |
| Enterprise platforms (Agent Bricks, AgentCore, Foundry, Cortex) | One line each: what it is, when you'd choose it |
