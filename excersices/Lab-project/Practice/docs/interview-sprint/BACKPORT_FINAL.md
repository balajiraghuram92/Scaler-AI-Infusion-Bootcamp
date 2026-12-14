# Project 2, final interview brief: AI issue intelligence + backport automation

**Final version, 10 Dec 2026.** Built from everything confirmed in the sessions (which beat the archive). The working notes with full history are in `BACKPORT_INTERVIEW_STORY.md`; you don't need them for the interview.
**In the room:** the printed resume has no client name (NDA); name the client only if you choose to, and **never** name internal tools. Say "the legacy Mercurial server", "the internal AI platform team", "the CI team's batch bot", "the CI team's merge bot".

---

## 0. Before Saturday

**Clarified 10 Dec:**
- **Team of four:** a manager, a veteran engineer on the core C++/C# engine code, a customer relationship manager, and you. **You owned all the AI development.** Say: *"I owned the AI side end to end: retrieval, the LangGraph flow, the agents and the LLM steps. A veteran engine engineer advised on the C++ and C# internals, our manager owned priorities, and a customer relationship manager owned the enterprise customers."*
- **Judge calibration:** not formally measured; use the line in §8.

- **Bug fixing (10 Dec):** investigated during the **Jun–Nov 2026 support period**, not finished. Say: *"Bug-fix automation was the next stage. I was investigating it during the support period: syntax trees were enough for backporting, where the fix exists, but not for a new bug, which needs relations across the codebase, so I was prototyping a code knowledge graph. The engagement ended before it was finished, so I won't claim results."* If they ask for depth: what an AST can't give (cross-file calls, overrides, C#↔C++ bindings, which test covers what), and why a graph helps.
- **How it ended:** the client engagement ended on **15 Jun 2026**, and you supported it until **30 Nov 2026**. Say: *"The engagement ended in June; I supported it through November, and now I'm looking for my next role."* Use the same pattern for both projects: engagement ended, support period completed.

**Safe defaults already in this brief (change only if you remember better):** reranker = "a self-hosted open-source BGE cross-encoder"; golden-set size = not stated; separate stores = "separate databases, mainly for the access boundary".

---

## 1. 30-second opener
> "For the last few years I've been building AI systems for the client's enterprise support engineering org on Azure: Python, FastAPI, LangGraph, Azure OpenAI and PostgreSQL with pgvector. After their tracker, VCS and chat migrations, years of knowledge was stuck in search-only dumps. We turned it into an access-controlled RAG platform for the enterprise team, a chatbot on top, and then a backport automation system that reuses the client's CI/CD: deterministic tools first, the LLM only on conflicts, and a human dashboard when automation can't finish. It handles about one to five thousand ports a day and saves two to three weeks per case in a typical two-month fix cycle."

## 2. Two-minute version
1. **Problem:** tracker, VCS and chat migrations (2022–23) left old knowledge (past fixes, won't-fix decisions, regressions) in dumps behind a reporting tool: search only, no API. Backports to several supported release branches per fix were manual and slow.
2. **Start (Oct 2023):** R&D on whether the dumps were usable at all, on LangChain + pgvector + GPT-3.5 Turbo + ada-002. The first finding: the legacy PR server was offline, so ticket links were dead (war story P2). Working prototype by Oct 2024.
3. **Platform:** the internal AI platform team had an org-wide assistant. Enterprise data couldn't be shown to the whole office, so we **reused their code and plumbing with separate enterprise data stores**, gated by Entra ID.
4. **Stages:** (1) a chatbot for the customer-facing team, (2) **backport automation** (from Nov 2024; beta Aug 2025, pilot Nov 2025, production-ready Dec 2025), (3) a Slack/Jira status bot.
5. **Backport design:** opt-in by a Jira field → batches per release branch → cherry-pick, automated merge, syntax-aware tools, then the LLM only on what's left → build and tests on the client's own CI → human review on a dashboard → the CI team's merge flow.
6. **Rollout of the platform:** 18-engineer pilot → +40 → ~350 (support partner) → ~1,100 users across the org.
7. **Models:** the pipeline ran on **GPT-4.1 / 4.1 mini** (GPT-5 nano where it was as good). The coding harness used GPT-5-Codex, then **Claude through a LiteLLM gateway**.

---

## 3. Timeline (say it the same way every time)
| When | What |
|---|---|
| 2022–23 | Migrations strand legacy knowledge in dumps |
| Jul 2023 | GPT-3.5 Turbo access on Azure; deliberately not rushed into a chatbot |
| **Oct 2023** | Kick-off R&D: LangChain + pgvector + GPT-3.5 Turbo + ada-002 |
| Oct 2023 → Oct 2024 | Data-usability R&D + enterprise extension of the AI platform; prototype ~Oct 2024 |
| **Nov 2024** | Backport work starts; ~end 2024 moved LangChain → LangGraph |
| Aug / Nov / Dec 2025 | Backport beta / pilot / production-ready (pipeline on GPT-4.1 / 4.1 mini) |
| Late 2025 | Cost tuning (GPT-5 nano where as good); harness GPT-5-Codex → Claude via LiteLLM |
| 2026 | Platform at ~1,100 users; client starts evaluating a move to AWS (nothing moved) |
| 15 Jun 2026 | Client engagement ends; **support period to 30 Nov 2026** |

**Duration line:** *"About three years of GenAI work since Oct 2023, two of them on backport automation."*

---

## 4. Architecture

**One line:** *"AI control plane on Azure; the coding work runs on ephemeral build VMs exactly like CI jobs, so it isn't tied to a cloud. Orchestrate centrally, execute where the code and builds are."*

| Piece | Where | Notes |
|---|---|---|
| **LangGraph orchestrator** (FastAPI) | Azure Container Apps | Owns state, routing, retries, human interrupts |
| **Checkpointer + store** | Azure Database for PostgreSQL | `PostgresSaver` (paused runs survive restarts), `PostgresStore` (memory) |
| **Model gateway** | LiteLLM on Container Apps | One endpoint over Azure OpenAI / Foundry, Bedrock, Vertex AI; per-job virtual keys |
| **RAG stores** | Azure PostgreSQL + pgvector, separate per source | Enterprise data only |
| **MCP servers** | Container Apps | Retrieval, rename history, similar functions, ticket / Slack context |
| **A2A agents** (Microsoft Agent Framework) | Container Apps, long-lived | Research agent, Slack bot; agent cards |
| **Coding harness** | Ephemeral Linux / Windows / Mac VMs on both clouds | Claude Code + LiteLLM URL + short-lived key |
| **Dashboard + Slack bot** | Container Apps | Reused the CI dashboard's front end with our own back end |
| **Tracing** | Langfuse (self-hosted) + OpenTelemetry | Spans per node, LLM call and tool call, with tokens, cost and latency |

**Why Container Apps, not AKS:** no millions of users; the load is RAG and builds, which are slow anyway. One app per service gives independent deploys and scaling without running a cluster.

**How the pieces talk (a favourite question):**
| Style | When | Here |
|---|---|---|
| **MCP tool** | The **model** decides to call it | Retrieval, rename history, similar functions, live Jira / Slack / Zendesk reads |
| **Plain API call from a graph node** | **Code** decides | CI build trigger, remove-PR from a batch, git branch creation |
| **A2A** | Delegate a task to an autonomous agent with its own lifecycle | Research agent and Slack bot (agent cards, async, callback, timeout) |
| **CI job lifecycle** | The job is a build | Harness jobs: CI already gives queued → running → pass/fail, streamed logs |

> "MCP when the model chooses a tool, plain API calls when the graph decides, A2A when we hand a task to another agent, and CI's own lifecycle for build jobs. We didn't wrap the harness in A2A because CI already tracked those jobs; it would have been a second lifecycle to keep in sync."

**Why LangGraph (and why we left LangChain):** the first backport flow was a linear chain: any compiler error meant "not a clean graft, push to dashboard". The real failure case needed **branching on the build result, bounded retries, a pause for human approval and checkpointed state**. That's a graph.

---

## 5. Data and retrieval (RAG)

**Sources:** FogBugz history, the old Slack dump, Zendesk, legacy Mercurial PRs and diffs (already exported as consistent HTML / JSON), Jira.

**Isolation (strong answer):**
> "We isolated by separate stores and Entra ID, not by query filters. A filter bug can't leak data that isn't in the same database."

**History vs fresh data:**
> "RAG answers what happened before; the research agent answers what's true right now. We only embedded history; live Jira, Slack and Zendesk were read through MCP when needed."

**What was embedded:** ticket descriptions, comments, Slack threads, PR descriptions. **Not code.**
> "We found plain RAG works poorly for code. Embedding chunks loses what gives code meaning (calls, types and inheritance across files), and two functions with the same name look almost identical as text. So embeddings for natural language, structure for code: tree-sitter, the Clang AST and Roslyn, with code and diffs fetched from git by exact changeset."

**Same-name functions:** matched by **compiler symbol ID** (Clang USR for C++, Roslyn's qualified symbol for C#) plus an **override graph**, never by name. Lookup: diff hunk → enclosing function → symbol ID → same ID on the target branch → else rename history → else compare signature and class hierarchy.

**Renames:** most renames, moves and merges were mined from commit history into tables; the `check_rename_history` MCP tool looks them up exactly (no vector search needed; it's a relational lookup).

**Search:** exact keyword matching for ticket IDs and unique tokens + Postgres full text (`ts_rank`; don't call it BM25) + vector similarity, fused with **Reciprocal Rank Fusion**, then a **self-hosted BGE cross-encoder reranker**.
- **RRF in one line:** each document scores Σ 1/(60 + rank) across the lists, so agreement between keyword and vector search wins without tuning weights. It's a fusion step, not a reranker.
- **Reranker in one line:** a cross-encoder reads the query and each candidate together, so it ranks better than embeddings that encode them separately; it runs only on the top few dozen.

**Embeddings:** ada-002 (1536) → **text-embedding-3-small at 768 dims**: a smaller index and faster search. 768 was a choice; pgvector indexes go up to 2,000 dims. Switching models means **re-embedding everything** (vectors from two models can't be mixed). We did it with downtime during the pilot; in production I'd build the new index alongside and switch reads.

**How the data layout evolved (war story P3):** one uniform vector table → golden cases showed wrong context → **separate tables per source with foreign keys** → **separate databases per source** (Jira chunks huge, Slack small and changing daily; different backup needs; and the access boundary). Trade-off: no cross-database joins, so joins happen in the application by ticket ID.

**PII:** redacted **before embedding** with Azure AI services (Azure AI Language PII detection; Document Intelligence and Vision OCR for documents and images), replaced with typed placeholders.

---

## 6. The backport pipeline

**Intake:** a Jira field ("backport bot = yes") opts a ticket in; it's picked up in the next cycle. No automatic picking and no size threshold. *Design to describe:* Jira webhook → a FastAPI endpoint → a queue keyed by `(case_id, target_branch)` so duplicates collapse; a reconciliation poll catches lost webhooks; a scheduled batcher groups by release branch.

**Per port (the ladder: cheapest first):**
```
git cherry-pick -x onto the target release branch
  └ conflict → automated three-way merge (resolves most)
      └ still conflicted → tree-sitter / Clang / Roslyn locate the code
          └ moved or renamed? → check_rename_history (MCP) → rename tables
              └ LLM only on what's left: up to 3 attempts, 300 s, then a human
```

**Why AI was still needed when ~9 in 10 ports were clean** (the key answer):
> "A clean graft is judged one changeset onto one branch. A release takes a batch of PRs merged together into each supported branch, and that's where PRs interact: merge conflicts, unexpected behaviour and compiler errors no single port showed. So we moved the AI up a level: single-changeset porting became one node in the graph, and the main job became integrating the batch. That's what made it production-ready."
> Honest point: *"Clean grafts rose mostly because old versions reached end of life and branches drifted less, not because models got smarter."*

**Batch integration:**
- **Order:** by the order changesets landed on main (not PR merge order), then size, then module.
- **Limits (the CI team's policy, inherited):** at most **100 PRs** per batch, about **5 bad PRs per 100** tolerated, **5 build attempts**, one build at a time; concurrency set by the CI team from server load. We scaled the agents up on weekends and non-release days.
- **Culprit found:** the CI team's **bisection workflow** names the PR and changeset → the **graph** removes it through the batch bot's API → the rest is rebuilt → the excluded PR goes to the dashboard. **Code-enforced:** the model never chooses which PR is removed.
  > "Bisection picks the culprit, the graph removes it; the prompt only explains context. Decisions with a deterministic answer live in code."
- **Semantic conflicts:** a ticket can't enter the AI flow **without a test**. No test → an internal team writes one, a Jira label marks it, and the next batch picks it up.
- **Batch fails 5 times:** to the CI team; only if the batch itself was badly formed do its PRs go to the backport team. Each failure, with the human resolution, becomes a **golden case**.
- **C++/C# pain points** (templates the worst, macros / `#ifdef`, C# partial classes): handed to a human.

**Merge path:** green build → a temporary `trunk-AI` branch → the dashboard shows "AI merged all changes" → a **human accepts** after reviewing → the CI team's merge flow. **The agent can't merge to a release branch.** AI fixes go in a separate AI-authored PR; we never edit other people's PRs.

**When automation can't finish:** everything goes to the dashboard (PR, changesets, renamed/similar functions, Slack threads, build logs, bisection result), like a CI failure page. "Assign to me" is **atomic** and creates a ticket on an internal Jira board. The Slack bot reminds the assignee or the responsible contact when nothing moves for 30 days.

> **Principle:** *"Cheapest deterministic tool first, the LLM only on what's left, and when automation can't finish, the agent's job is to hand a human everything needed to finish in minutes, not days."*

---

## 7. Reliability (senior interviewers love this)

- **Checkpointer rule:** *"Persist anything that pauses for a human or has side effects that can't run twice; keep short, retry-from-scratch steps in memory."* The harness node used an in-memory checkpointer: it never pauses for a human, and redoing it is safe.
- **Duplicate branches and PRs:** branch name = **case ID**, created through the git API. Ref creation is **atomic** on the git server, so two agents racing → one wins, the other gets "already exists" (shown on the dashboard with the branch link). No extra lock needed. Regressions get versioned branches (`_v1`…`_vx`), allowed only with the Jira regression tag. Each agent runs under its own bot account.
  > "The git server's atomic branch create is the lock; checking for an existing PR is just a fast path."
- **Idempotency key:** case ID + hash of release version, module, target branch and the diff. **No timestamp** (war story P1).
- **Build triggers:** builds tagged with the idempotency key; check CI for a running build with that tag before triggering; the attempt counter is **persisted in PostgreSQL** and increased **before** each trigger, so a crash can't exceed the CI limit.
- **A2A timeouts:** research agent **600 s**, Slack bot **300 s**, 2 retries each, then a human. A timeout doesn't stop the remote agent, so cancel it explicitly, and apply results with a **compare-and-set** (`… WHERE status = 'pending'`) so late or duplicate callbacks are ignored. Callbacks are internal-only and authenticated with managed-identity tokens.
- **Checkpoint growth:** at thousands of runs a day, checkpoints pile up (one per graph step). A run's checkpoints are deleted once its PR moves into the AI merge PR; keep big data (diffs, logs) out of the state and store references.

---

## 8. Evaluation and monitoring

**Golden set:** built from real failures. After humans resolve a failed batch, they flag the culprit PR and the PR it broke; we store those IDs and the context the agent should have retrieved. A golden case = "backport and merge just these two PRs", which reproduces the failure without the 100-PR batch. It grew from backports to merge conflicts, build failures, runtime and platform issues, and is now **shared across teams**.
> "Most failures it exposed weren't the model. They were retrieval: the reranker ranked the wrong context, or the data wasn't in the store. So the fixes went into chunking and data layout."

**How a case is scored (layered; describe as the design):** (1) the needed context was retrieved (Recall@k); (2) the build and tests pass; (3) the change matches the human resolution, or the judge rates it high; (4) cost and latency recorded. Report **per category**, so a regression can't hide in an average.

**Switching models:** run every golden case; no previously passing case may fail in a critical category; then compare cost; then a gradual switch through LiteLLM routing.

**LLM-as-judge confidence:** the judge sees the original diff, the ported diff, build and test results, and scores against a rubric (same behaviour? unrelated changes? conflicts resolved correctly? risk?). Use a different model family from the one that wrote the port.
- **What to say (not formally measured):** *"The judge didn't decide anything: it ordered the review queue, the build and tests were the gate, and a human accepted every merge. Every accept or reject on the dashboard was recorded against the judge's score, so we had the labels to calibrate it; doing that formally is the first thing I'd add."*
- **How I'd calibrate it (if they push "how would you do it?"):**
  1. **Labels you already have:** each dashboard decision (accepted as is / edited / rejected) paired with the judge's score for that case.
  2. **Measure:** for each score band, what share did humans accept unchanged? The "high confidence" band is only trustworthy if humans accept nearly all of it.
  3. **Set thresholds from the data**, not by gut: e.g. the lowest score at which acceptance stays very high becomes the "fast review" cut-off.
  4. **Check bias:** a judge from a different model family than the one that wrote the port; check it doesn't favour longer or more confident explanations.
  5. **Re-check on every model or prompt change**, using the golden set plus the latest labelled decisions; alert if agreement drops.
  - **One line:** *"A judge is only as good as its agreement with humans, so we measure it per score band and set thresholds from that."*

**Monitoring:** Langfuse traces (tokens, cost, latency per node); run status, retries and cost on our dashboard; Slack notifications.

---

## 9. Security

- **Isolation:** separate enterprise stores + Entra ID groups.
- **Service-to-service:** managed identities and Entra ID app roles; PostgreSQL with Entra authentication (no stored passwords); third-party tokens in Key Vault; private endpoints.
- **Model keys:** LiteLLM virtual keys **per job**, with an **expiry, a spend limit and a model allowlist**. A leaked key expires and is useless.
- **Execution:** fresh VM per job, destroyed afterwards; nothing carries over.
- **Least privilege:** the research agent and Slack bot are read-only; no agent can merge; every Jira write and every merge needs a human.
- **Prompt injection:** ticket, Slack and Zendesk text is untrusted data. Policy lives in the graph, outputs must build and pass tests, and humans approve writes.
  > "Even a fully steered model could only propose a diff that has to build, pass tests and be accepted by a human."

---

## 10. War stories (problem → cause → fix → lesson)

- **P1. Duplicates from a time-based idempotency key.** A retried step ran twice. The hash included the time, so a redo looked like new work. Fix: hash only what stays the same on a redo (release, case, module, target branch, diff); keep time as an audit field. *"An idempotency key must be a function of the work, not of when it ran."*
- **P2. The legacy PR server was offline (late 2023).** Tickets linked to PRs that no longer resolved. We stood up a service that served the archived PR pages and rebuilt each changeset diff from local history. Lesson: *check the data is reachable before designing retrieval; the fix diff is the most valuable thing to retrieve.*
- **P3. One uniform vector table.** Wrong context in golden cases → per-source tables → per-source databases. Lesson: *data with different shapes, change rates and access rules needs different storage.*
- **P4. A chain couldn't handle build failures.** The LangChain flow could only give up on a compiler error. Moving to LangGraph gave branching, bounded retries, human pauses and checkpoints.
- **P5. Golden cases blamed retrieval, not the model.** Fixes went into chunking and data layout, not model swaps.

---

## 11. Likely questions → short answers

| Question | Answer in one breath |
|---|---|
| Production or POC? | Production since Dec 2025; the platform reached ~1,100 users; thousands of ports a day |
| Why not let the LLM do the whole backport? | Cost, predictability, audit. Deterministic tools solve most of it; the LLM gets the residue |
| How do you stop the agent doing damage? | Read-only tools, policy in the graph, build + tests as gates, a human on every merge |
| Multi-agent? | A fixed graph with specialised steps and two A2A agents, not free-roaming agents, because every step must be auditable |
| Stale RAG data? | History in RAG; current state read live by the research agent |
| Why MCP? | One tool interface for the chatbot, the graph and the harness |
| What's the hardest part? | C++ templates and macros, and PRs interacting in a batch |
| What would you do differently? | Structured evaluation from day one; the idempotency key right first time; formal judge calibration from the dashboard decisions |
| Your role? | Team of four; I owned all the AI development; an engine veteran advised on C++/C#, a manager set priorities, a customer relationship manager owned the customers |
| Bug fixing? | The next stage. During the support period (Jun–Nov 2026) I was investigating it: ASTs aren't enough for new bugs, so I was prototyping with a code knowledge graph. The engagement ended before it was finished, so I don't claim results |
| Why are you leaving? | The client engagement ended in June 2026; I completed the support period through November |
| AWS? | The client began evaluating a move; I've investigated how it would run there. The harness is VM-based, so it moves easily |

---

## 12. Numbers (only these)
- ~1,000–5,000 ports a day · max 100 PRs per batch · 5 build attempts · ~5 bad PRs per 100 tolerated
- LLM conflict step: 3 attempts, 300 s · research agent 600 s, Slack bot 300 s, 2 retries
- 2–3 weeks saved per case in a ~2-month cycle · ~9 in 10 ports clean
- Users: 18 → +40 → ~350 → ~1,100 · embeddings 768 dims

## 13. Don't say
- Any percentage for impact (weeks only), "43%", internal tool names (the CI bots, the legacy Mercurial server's name, the AI team's product names).
- "Fully autonomous", "the LLM decides which PR is removed", "the LLM picks the branches".
- Bug-fix automation as production; Neo4j as production ("being investigated" is fine); Neptune; Strands; Claude outside the harness.
- "Code has no semantic meaning" (say "plain RAG works poorly for code").
- "pgvector only supports 768"; "a timeout kills the agent"; "asyncio thread" (say "asyncio task").
- The personal super-app project.
