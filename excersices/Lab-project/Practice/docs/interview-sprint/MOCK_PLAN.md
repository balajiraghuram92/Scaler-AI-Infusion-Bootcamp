# EPAM mock interview plan (fixed script, 11 Dec 2026)

**Any model running the mock: read this file, then [MOCK_TRACKER.md](MOCK_TRACKER.md) to see where we stopped, then continue from the first question that isn't ✅.** Don't invent a new plan. Don't add topics outside this file (learner rule: "stay inside our circle").

**Inputs (read before asking anything):**
- Answers come from [BACKPORT_FINAL.md](BACKPORT_FINAL.md) (Project 2) and [LOCALIZER_FINAL.md](LOCALIZER_FINAL.md) (Project 1). §-numbers below point into them.
- Interviewer rules and EPAM calibration: [INTERVIEW_SIMULATION.md](INTERVIEW_SIMULATION.md).
- Learner profile and settled facts: `EPAM_INTERVIEW_PREP.md` §3 (repo root).
- The printed resume (Mac only, not in git: `~/Downloads/Raghuram_B_Resume_EPAM.pdf`) matches the two finals. Its headings: "AI Issue Intelligence & Backport Automation (RAG + multi-agent)" and "LLM Localization Quality Pipeline". No personal projects and no client name. Coforge shows Jun 2019 – Present.

---

## 1. How to run each question (same loop every time)

1. Ask **one** question, in the interviewer's voice, with the time box.
2. Wait for the learner's answer. Don't hint.
3. Reply in this shape:
   - **EPAM rating:** Novice / Intermediate / Advanced / Expert, plus **level signal** Senior or Lead, plus a 1–5 score.
   - **Strong:** one line.
   - **Weak or wrong:** bullets. Flag any **don't-say** slip first (finals §13 and §8).
   - **What the interviewer pushes on next:** one line.
   - **Model answer** (only if below Advanced): the learner's real system, exact names, within the time box.
   - **Follow-up:** ask the one follow-up listed for that question, or move on if the answer was Advanced+.
4. **Update [MOCK_TRACKER.md](MOCK_TRACKER.md) after every answer** (status, score, weak spot). That way a machine switch loses nothing.
5. Every 4–5 questions, insert the next item from the §6 drill queue (coding, Python OOP, LLM fundamentals or ML).

**Advanced means:** a structured answer (claim → how → trade-off → number), exact names (text-embedding-3-small at 768 dims, BGE cross-encoder, PostgresSaver, Langfuse, LiteLLM), and an honest limit. **Lead signal:** owns trade-offs, failure modes, cost, the people involved and what they'd change.

**Time boxes:** intro 90 s · project overview 2 min · concept 30–60 s · follow-up 30 s · design 10–15 min.

---

## 2. Round 1: technical deep dive (projects + RAG + agents)  *(mirrors the LeetCode Senior AI report)*

| ID | Question (as asked) | One follow-up | Advanced answer must include | Source |
|---|---|---|---|---|
| R1-01 | "Quick intro: your background and the AI work you've done most recently." (90 s) | "Was that production or a POC?" | 12+ yrs; Python/.NET; CV/NLP before GenAI; GenAI = pilot mid-2023 → full implementation late 2023 → production since late 2024 (say exactly this, every round); two production systems with one number each (~1,100 users / 1–5k ports a day; localizer in production since late 2024 + 4.1 upgrade); role = owned AI development | Backport §1, Localizer §1, Prep §3 |
| R1-02 | "Production or mostly POCs? Give me one system, its scale, and what made it production-grade." (60 s) | "What broke in production?" | "Yes, production"; scale; *production = eval gate, tracing, checkpointed runs that survive restarts, human approval on risky writes*; a war story (P1 idempotency key) | Backport §7, §10, §12 |
| R1-03 | "Walk me through the architecture of your most recent system." (2 min, may be asked to draw) | "Why Container Apps and not AKS?" | Control plane on Azure, ephemeral build VMs; components table; MCP vs API vs A2A vs CI lifecycle | Backport §4 |
| R1-04 | "How does chunking work in your RAG? Why that strategy?" | "What would you do with a 600-page book?" | Chunk by record (ticket, comment, Slack thread, PR description), not fixed tokens; code not embedded (AST instead); book = structure-aware sections + parent/child (small chunks for search, parent section for context) + metadata | Backport §5 |
| R1-05 | "What is hybrid RAG? How did you fuse and rerank?" | "Why RRF and not weighted scores?" | exact keyword match for ticket IDs / unique tokens + Postgres full-text (`ts_rank`, which is *not* BM25: no IDF weighting and no term-frequency saturation) + vector → RRF Σ1/(60+rank) → self-hosted BGE cross-encoder on top few dozen; RRF needs no tuning across score scales | Backport §5 |
| R1-06 | "Define Graph RAG vs multi-hop vs cross-document querying, precisely." | "Which did you need?" | Graph RAG = retrieve over entities and relations in a graph; multi-hop = answer needs a chain of retrievals where step 2 depends on step 1; cross-document = combine facts from several documents for one answer (may be one hop). Ours: multi-hop by ticket → changeset → rename history (relational, not a graph DB); knowledge graph only investigated | Backport §0, §5 |
| R1-07 | "How did you handle tables or structured data?" | "Joins across your separate databases?" | Relational facts stay in tables (rename history, PR/changeset IDs) and are looked up exactly via MCP tools, not embedded; joins in the app by ticket ID (trade-off of separate DBs) | Backport §5 (war story P3) |
| R1-08 | "How would you make retrieval adapt to query complexity?" | "How do you decide which path?" | Route: exact ID / known token → keyword lookup; simple question → single hybrid pass; multi-part → decompose and do multi-hop with a step limit; fresh state → research agent via MCP. Decide with rules first (regex IDs), a cheap classifier second | Backport §5 (history vs fresh data) |
| R1-09 | "How did you evaluate retrieval separately from generation? Which metrics?" | "How did you build the golden set?" | Retrieval: Recall@k, precision, MRR on the context the agent *should* have retrieved; generation: faithfulness / grounding + for code: build + tests + match to the human fix; per category; golden set from real batch failures | Backport §8 |
| R1-10 | "Right documents retrieved but the answer is wrong. How do you debug?" | "And if it worked in the demo two days ago?" | Check in order: was the right chunk in the top-k *passed to the model* (rerank / truncation)? prompt and context order? model or prompt version change (pinning)? data change (re-index, new source)? Langfuse trace per node; golden-set regression | Backport §8, §5 |
| R1-11 | "Scenario: design the agent flow for backporting, where do humans come in?" | "How do you stop it looping forever?" | Ladder: cherry-pick → 3-way merge → AST/rename → LLM (3 attempts, 300 s) → human; bisection picks the culprit, graph removes it; `interrupt()` before merge; loops bounded by attempt counters persisted in Postgres + timeouts + recursion limit | Backport §6, §7 |
| R1-12 | "Is this really multi-agent? What problems did coordination cause?" | "Single agent vs multiple: when?" | Fixed graph with specialised steps + two A2A agents (research, Slack), not free-roaming; coordination issues: timeouts, late or duplicate callbacks (compare-and-set), duplicate branches (atomic ref create); infinite loops prevented by caps | Backport §4, §7, §11 |
| R1-13 | "What similarity measure and index does your vector search use?" | "What breaks with filters?" | Cosine distance on normalised embeddings; pgvector HNSW (approximate nearest neighbour: speed vs recall via `ef_search`); filtered search can starve results, so use iterative scan or filter-first per store; our isolation is separate DBs, not filters | Backport §5, Simulation bank |
| R1-14 | **Coding (paper or live), async:** "Call 3 services concurrently, each with a timeout; return whatever succeeded." | "Add a retry with backoff." | `asyncio.gather(..., return_exceptions=True)` + `asyncio.wait_for`; bounded retries with exponential backoff; say complexity and edge cases | §6 drill D-A1 |

## 3. Round 2: hands-on + system design

| ID | Question | One follow-up | Advanced answer must include | Source |
|---|---|---|---|---|
| R2-01 | **Build:** "A FastAPI endpoint: validate the input with Pydantic, call a downstream service with retry and timeout, and handle errors properly." (paper, 15 min) | "What status codes and why?" | Pydantic model with constraints; `httpx.AsyncClient(timeout=…)`; retry only on timeouts / 5xx, not 4xx; 422 for validation, 502/504 for downstream; no bare `except` | §6 drill D-F1 |
| R2-02 | "LangChain vs LangGraph, with an example from your work." | "Can they be used together?" | Chain = linear pipeline; LangGraph = state, branching, loops, `interrupt()`, checkpoints. Our move end-2024: the chain couldn't branch on a build failure (war story P4). Yes: LangChain models/retrievers inside LangGraph nodes | Backport §4, §10 |
| R2-03 | "Explain ReAct, and reducers in LangGraph." | "Where did you *not* use ReAct?" | ReAct = reason → act (tool) → observe loop; reducers = how a state key merges updates (e.g. `add_messages`, `operator.add`) so parallel nodes don't overwrite each other. Ours: ReAct only inside the chatbot/research agent; the backport flow is a fixed graph because policy lives in code | Backport §6, §11 |
| R2-04 | "Observability: LangSmith? What did you trace?" | "What alert would you set?" | Honest bridge: "We used self-hosted Langfuse + OpenTelemetry, same idea as LangSmith": spans per node, LLM call and tool call with tokens, cost, latency; run status / retries / cost on the dashboard; alerts on cost per run, failure rate, latency | Backport §8 |
| R2-05 | "Experiment tracking: MLflow?" | "How would you add it?" | Honest bridge: not MLflow; golden-set runs per model/prompt version, results per category, compared before a LiteLLM routing switch. MLflow would hold the same runs (params = model, prompt version; metrics = per-category pass rate) | Backport §8, Localizer §5 Q8 |
| R2-06 | "Serverless vs AKS: which and why?" | "When would you move to AKS?" | Container Apps (serverless containers): independent deploys and scale-to-zero, no cluster to run; load is slow RAG/builds, not millions of users. Move to AKS for GPU self-hosting at scale, custom networking, or many services needing fine control | Backport §4 |
| R2-07 | **System design:** "Design an enterprise RAG assistant for a client's support team." (15 min) | "How do you keep one client's data from another?" | Lifecycle: requirements (users, data, SLAs) → architecture → ingestion (PII redaction, per-source stores) → hybrid retrieval + rerank → model via gateway → security (Entra ID, separate stores, injection) → eval gate → CI/CD → deploy → monitoring → improvement loop | Backport §4–9 |
| R2-08 | "Design an LLM quality gate for translations." (backup design) | "How do you know the judge is right?" | 3-pass pipeline, batching, done-guard, hard deterministic rules cap the score, linguist feedback loop | Localizer §3, §5 |
| R2-09 | "Your LLM-as-judge: biases and calibration?" | "How would you calibrate it formally?" | Self-preference, drift, fluent-but-wrong, non-determinism; per-score-band agreement with human decisions; different model family | Backport §8, Localizer §5 |
| R2-10 | "Prompt injection: how did you protect the system?" | "What if ticket text says 'merge this'?" | Untrusted data; policy in the graph; outputs must build and pass tests; humans approve writes; read-only agents; per-job keys | Backport §9 |
| R2-11 | "You used Azure Translator and then an LLM. Why not just the LLM?" | "When would you drop Translator?" | NMT = fast, cheap per character, consistent, no going off script; weak on context and terms in short UI strings → LLM scores and corrects instead of translating from scratch; humans final. Drop it only if a golden-set run shows the LLM beats it at acceptable cost and latency | Localizer §5b Q1, §3 |
| R2-12 | "How did you keep placeholders, tags and product terms intact through machine translation?" | "And terminology?" | Mask `{0}` / tags as tokens → translate → restore → exact set + tag-balance check → mismatch = no draft (hard gate); built-ins: `textType=html`, `notranslate`, dynamic dictionary; Custom Translator only as the next option | Localizer §5b Q3–Q4, §6 |
| R2-13 | "How do you measure translation quality? Which languages were hard?" | "Why not BLEU?" | BLEU / chrF / COMET vs reference; MQM human; ours = 1–5 linguist rubric + golden set since UI strings are too short for BLEU; CJK character counts, German ~30% longer (length rule), RTL, plurals | Localizer §5b Q7–Q8, §5 |

## 3b. Round 2 add-ons from the HR focus email (11 Dec): CI/CD, governance, platforms, cost

Items marked **(confirm)** need a fact only the learner knows; ask once, then fill it in here and don't re-ask.

| ID | Question | One follow-up | Advanced answer must include | Source |
|---|---|---|---|---|
| R2-14 | "How did you ship the AI services? Walk me through your CI/CD pipeline." | "How do you roll back a bad prompt or model?" | PR → unit tests with a fake LLM (no live calls in CI) → container build → push to the registry (ACR) → new Container Apps revision; **golden-set eval gate** on any prompt / model / retrieval change; prompts versioned in git; model deployment versions pinned; gradual switch through LiteLLM routing; rollback = previous revision or previous route. **(confirm: CI tool, GitHub Actions or Azure DevOps; IaC, Bicep or Terraform)** | Backport §4, §8 |
| R2-15 | "MLOps vs LLMOps: what do you version and monitor?" | "What happens when you change the embedding model?" | Version: prompts, model + deployment version, embedding model + dims, index, golden set, rubric. Monitor: cost per run, latency, failure rate, eval pass rate per category, judge agreement. Embedding change = re-embed everything into a new index, run the golden set, then switch (old and new vectors aren't comparable). MLflow honest bridge (R2-05) | Backport §5, §8 |
| R2-16 | "Responsible AI and governance: what controls did you have?" ("AgentOps") | "How do you audit what an agent did?" | PII redacted **before embedding** (Azure AI Language PII; Document Intelligence / Vision OCR for files); no training on client data; data residency (GDPR regions); humans approve every write and merge; least-privilege, read-only agents; per-job keys with expiry, spend limit and model allowlist; audit = Langfuse trace per run + every dashboard decision recorded; bounded loops | Backport §5, §7, §9; Localizer §3 |
| R2-17 | "Access control in RAG: how does a user only see what they're allowed to?" | "Why separate stores and not metadata filters?" | Entra ID groups → separate per-source stores; enforce at retrieval time, never after generation; managed identity + Entra auth to PostgreSQL, secrets in Key Vault, private endpoints. Separate stores = strongest isolation and no filter bugs, at the cost of joins in the app (war story P3); filters / row-level security are the lighter option | Backport §5, §9, §10 |
| R2-18 | "Docker and Kubernetes basics." | "What does Container Apps run on?" | Image vs container; multi-stage Dockerfile, slim base, non-root user, no secrets baked into the image; K8s: pod, deployment, service, ingress, HPA, config map / secret. Container Apps is managed Kubernetes underneath (with KEDA autoscaling), so you get revisions and scale-to-zero without running a cluster | Backport §4 |
| R2-19 | "Have you used AWS? Bedrock, ECS / EKS, ECR, API Gateway?" | "How would you move your system to AWS?" | Honest: control plane on Azure. Real AWS touchpoints: **Bedrock behind the LiteLLM gateway**, harness VMs on both clouds, the client was evaluating a move. Mapping: Container Apps ≈ ECS Fargate (AKS ≈ EKS), ACR ≈ ECR, APIM ≈ API Gateway, Azure OpenAI ≈ Bedrock, Foundry Agent Service ≈ Bedrock AgentCore, Key Vault ≈ Secrets Manager, Entra managed identity ≈ IAM roles | Backport §4, §11 |
| R2-20 | "Scalability and cost optimisation: how did you keep it fast and cheap?" | "What happens at 10x load?" | Deterministic first, the LLM only on the leftover work (~9 in 10 ports clean without it); model tiering (GPT-5 nano where as good, late 2025); Batch API at ~half price (localizer); per-job spend limits; cost per run in Langfuse. Scale: stateless workers + Postgres checkpointer, queue with concurrency set by the CI team, HNSW index, keep big blobs out of graph state, checkpoint cleanup. At 10x the bottleneck is CI builds, not the LLM | Backport §3, §6, §7, §12; Localizer §3 |
| R2-21 | "Which enterprise AI platforms do you know? AgentBricks, AgentCore, Foundry, Cortex?" | "Which would you pick for a client on AWS?" | One line each. **Microsoft Foundry:** Azure's platform for models, agents (Foundry Agent Service), evals and content safety (hands-on + Azure AI Apps and Agents cert). **AWS Bedrock AgentCore:** managed runtime, memory, identity, gateway and observability for agents built with any framework. **Databricks Agent Bricks (Mosaic AI):** build and auto-evaluate domain agents on your Databricks data. **Snowflake Cortex Agents:** agents over Snowflake data (Cortex Analyst for SQL, Cortex Search for documents). Pick the platform where the client's data already lives; keep the agent code framework-based (LangGraph) so it can move | Prep §3 certs |

## 4. Round 3: managerial / director

| ID | Question | Advanced answer must include | Source |
|---|---|---|---|
| R3-01 | "What exactly was *your* contribution versus the team's?" | Team of four; owned all AI development; who did what | Backport §0 |
| R3-02 | "How did you take it to production on the cloud?" | Pilot → beta → production dates; Container Apps; managed identity; rollout 18 → +40 → ~350 → ~1,100 | Backport §2–4 |
| R3-03 | "How did you approach evaluation and observability in production?" | Golden set from failures; layered scoring; model-switch gate; Langfuse | Backport §8 |
| R3-04 | "Business impact?" | 2–3 weeks saved per case in a ~2-month cycle; 1–5k ports a day; vendor capacity up (localizer). **No percentages** | Both §12 / §7 |
| R3-05 | "A disagreement with a stakeholder?" | STAR. Candidate: arguing that the LLM must not choose which PR to remove (policy in code), or that tickets without a test can't enter the AI flow | Backport §6 |
| R3-06 | "A scope or priority trade-off?" | STAR. Candidate: backporting before bug fixing (ASTs work where a fix exists) | Backport §0 |
| R3-07 | "How do you use AI tools (Claude Code, Codex, Copilot) day to day?" ("AI nativeness") | Shared `AGENTS.md` rules across agents; agent writes tests, human owns evals; review every diff; never paste secrets; harness = Claude Code through LiteLLM per-job keys at work | Prep §5 Fri add-ons, Backport §4 |
| R3-08 | "What would you do differently?" | Structured eval from day one; the idempotency key right first time; formal judge calibration | Backport §11 |
| R3-09 | "Why are you leaving?" | Engagement ended Jun 2026; support completed to Nov 2026 | Backport §0 |
| R3-10 | "Strengths and a weakness?" | Strength with proof; a real weakness + what you do about it (e.g. formal calibration came late, so now eval first) | — |

## 5. HR (short)
Notice period / availability, expected compensation (learner decides the number before the interview), relocation, why EPAM (consulting breadth, enterprise AI platforms in the JD).

## 6. Drill queue (insert every 4–5 questions, in this order)

**Coding: paper, say the complexity aloud, check edge cases (empty, one element, duplicates).** Easy problems from the reported tests first:
- D-C1 reverse a char array in place (two pointers) · D-C2 merge two sorted arrays without `sort` · D-C3 keep the first of each run · D-C4 keep at most 2 of each run · D-C5 count strict increases
- D-C6 remove duplicates keeping order · D-C7 char frequency · D-C8 first non-repeating char · D-C9 Two Sum · D-C10 palindrome (alnum only) · D-C11 anagram / group anagrams · D-C12 top-N frequent words · D-C13 missing number · D-C14 reverse words · D-C15 LRU cache (`OrderedDict`, then by hand)
- D-L1 LangGraph router graph from memory (food delivery: classify → conditional edge → payment/general → END) · D-L2 LangGraph retry loop (tweet: generate → check length → loop or END). Order: imports → TypedDict state → node fns → router fn → `StateGraph(State)` → `add_node` → `add_edge(START, …)` → `add_conditional_edges(node, router, {label: node})` → `add_edge(…, END)` → `compile()` → `invoke({...})`
- D-A1 async gather + timeout + retry (R1-14) · D-F1 FastAPI + Pydantic + retry + timeout (R2-01)

**Python OOP (confirmed EPAM Senior AI asks):** D-P1 abstract base class with `@abstractmethod` (write one, show the `TypeError` on instantiating it) · D-P2 instance vs `@classmethod` vs `@staticmethod` · D-P3 one design pattern you used (strategy / factory / adapter, e.g. a provider-agnostic LLM client) · D-P4 try / except / else / finally · D-P5 generators, decorators, GIL in one line each.

**LLM fundamentals (one-liners, 30 s each):** D-M1 transformer at a high level · D-M2 self-attention (Q, K, V) · D-M3 KV cache (why decoding gets faster, costs memory) · D-M4 LSTM vs transformer · D-M5 temperature and token limits · D-M6 context window vs memory, and what happens at the limit · D-M7 embeddings and cosine similarity.

**Classical ML (light, ~20% of the AI Engineer mix):** D-ML1 precision / recall / F1 / confusion matrix and when to favour recall · D-ML2 overfitting and fixes · D-ML3 bagging vs boosting, random forest vs XGBoost · D-ML4 logistic regression · D-ML5 L1 vs L2 · D-ML6 data leakage · D-ML7 (one line, then bridge to NLP / Translator: the CV work was 2018 POCs) "why YOLO?" (it's on the resume: one-stage detector, real-time on the AR call, SSD as the comparison).

## 7. Mock order (default)
1. R1-01 → R1-02 (intro, production) → D-C1, D-C2
2. R1-03 → R1-06 → D-P1, D-P2
3. R1-07 → R1-10 → D-M1–M3
4. R1-11 → R1-14 → D-L1
5. R2-01 → R2-06 → D-ML1, D-ML7
6. R2-07 (design) → R2-09, R2-10 → R2-11 – R2-13 (Translator) → R2-14 – R2-21 (CI/CD, governance, AWS, platforms, cost)
7. R3-01 → R3-10 → HR
8. End: the **top 3 weak spots** from the tracker; re-ask the worst two.

**Saturday morning (12 Dec): no new material.** Re-read the tracker's weak spots, finals §12–13 (numbers, don't-say), the intro, and one LangGraph skeleton.
