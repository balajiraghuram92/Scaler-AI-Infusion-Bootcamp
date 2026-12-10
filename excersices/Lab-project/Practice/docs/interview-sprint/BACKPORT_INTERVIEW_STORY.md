# Interview story: AI issue intelligence + backport automation (v2 scope: backporting only, 10 Dec 2026)

**What this is:** how you tell Project 2 to an interviewer, built from your archive (handoff [C] facts, resume) plus everything you told me in this sprint (backport pipeline, `check_rename_history`, dashboard, C++/C# pain points).
**Sources:** `_private_reference/` (git-ignored; the raw archive docs: handoff, stage docs, build guide, resumes, mental-map PDFs) and `BACKPORT_STORY_PREP.md` §1–§10.
**Names:** the client is named on your resume, so say it in the interview. It isn't written here because this repo is public. **Never name the client's internal tools** (CI system, test framework); say "the client's internal CI system".
**Tags:** [C] confirmed by you · **[CONFIRM]** = I inferred it or two sources disagree; fix it before Saturday.

**Discuss later queue: closed 10 Dec.** All 44 questions answered; see **§9** (answers + design takes). Still open: the three items in §9.0.

---

## 0. Fix these first (conflicts or gaps I found)

| # | Issue | Why it matters | Your answer |
|---|---|---|---|
| 1 | **Hosting:** archive says "hosted data and extraction are **Azure-only**" [C], but you said the coding agents ran on **8 GB EC2 instances** per trunk PR | An interviewer will ask "Azure or AWS?" Two clouds needs one clear sentence (e.g. "platform and data on Azure; the client's build farm for agent runs was on AWS") | ✅ **Resolved 10 Dec:** the AI platform (RAG, chatbot, orchestration, models) on **Azure**; the backport harness runs on **ephemeral build VMs on both clouds**, provisioned like CI build agents (§2a). |
| 2 | **Framework:** what orchestrated the pipeline: plain Python + the OpenAI SDK, LangGraph, Semantic Kernel, Foundry Agent Service? Archive: Python/FastAPI [C]; the old TDD's "Semantic Kernel" is marked wrong; nothing confirms LangGraph | The brief asks "which enterprise frameworks". Never claim LangGraph in production if it wasn't; say "LangGraph in my own projects" | ✅ **Resolved 10 Dec:** core orchestration in **LangGraph**. Agents it invokes: Azure-side RAG and other agents on **Semantic Kernel → Microsoft Agent Framework**, and the **Claude Code harness** on ephemeral build VMs. **Strands dropped** (planned for the AWS move, never used in real workflows). |
| 3 | **Timeline:** you said backports were "near-automatic by end of 2025"; archive says automated fixing/backporting became practical with **GPT-4.1** (pilot Jul–Sep 2025) and complex end-to-end fixes with **Claude Opus/Sonnet 4.6 from mid-2026** | Dates must not shift between answers. Suggested: "backport automation near-automatic by end-2025 on GPT-4.1; complex bug fixes end-to-end from mid-2026 with Claude 4.6 on Foundry" | ✅ **Resolved 10 Dec (scope cut):** **backporting only.** Pipeline on GPT-4.1 / 4.1 mini; Claude only inside the backport harness. Bug-fix automation is **not claimed** (see §2d). Timeline in §2c. |
| 4 | **Impact number:** resume says **2–3 weeks saved per case in a ~2-month cycle** [C]. An older context doc says "~43%" | Use only 2–3 weeks. If asked for a %, "roughly 30–40% of the cycle", and only if you're comfortable | ✅ **Resolved 10 Dec:** weeks only (2–3 weeks per case). The % was harder to define than to achieve, so weeks are the result-oriented number. |
| 5 | **Retrieval details:** archive confirms "dumps → vector DB (pgvector)" [C] but not: embedding model, chunking, hybrid search, reranker | RAG questions are high priority in the brief (§4 gives a version to confirm) | ✅ **Resolved 10 Dec:** see §5 and §9 E. |
| 6 | **Your role on the backport agents:** resume says "sole developer" of the platform; you also mentioned a team reviewing in the dashboard and multiple agents | Separate "what I designed and built" from "what the team ran / reviewed" | ✅ **Resolved 10 Dec:** team of 3–4; **you owned the whole AI development** (§9 H). |
| 10 | **Data crossing clouds:** the archive says hosted data and extraction were Azure-only. What did the EC2 backport agents receive: only code and build access plus evidence **summaries** from the Azure side? | A sharp interviewer will connect "Azure-only data" with "agents on AWS" | ✅ **Resolved 10 Dec:** harness VMs on both clouds; isolation by separate stores + Entra ID (§2a, §2d). |
| 7 | **LLM-judge confidence:** was it ever checked against human verdicts? | The most likely follow-up on evaluation | ✅ Design take recorded (§9 F34); say only what you're sure of. |
| 8 | **internal AI platform gateway (new, 10 Dec):** what exactly did you build with the internal AI platform team? (a gateway API? an MCP server? an A2A agent card?), when, which clients called it (chatbot UI, your agent harness, others), and how auth and RBAC worked | The archive only says "KT from the internal AI platform team" and "pipeline calls the internal AI platform API on Jira assign". Your new account (a generic AI pipeline, callable by chat clients **and** the agent harness over MCP / A2A) is a much bigger, platform-level claim, so it needs exact facts | ✅ **Resolved 10 Dec:** your team built the enterprise internal AI platform end to end; you owned RAG (§9 B). |
| 9 | **A2A / cross-framework calls:** how did LangGraph call the Agent Framework agents and the harness: HTTP API, MCP, or A2A? Was A2A used, or designed "if required"? (A2A announced Apr 2025; Linux Foundation from Jun 2025) | If it wasn't used in production, say "the gateway was designed so agents could reach it over MCP, with A2A as an option" | ✅ **Resolved 10 Dec:** MCP for tools; **A2A for the Slack bot and research agent** (agent cards); **no A2A for harness jobs**, because the CI system already provides job status, pass/fail and streamed logs. |

---

## 1. 30-second version (opening)

> "For the last two years I've been the developer of an AI issue-intelligence platform for the client's support engineering org, on Python, FastAPI, LangGraph, Azure OpenAI and PostgreSQL with pgvector. After their tracker, VCS and chat migrations, years of knowledge (won't-fix decisions, known regressions, what departed developers knew) was stuck in search-only dumps. We moved it into a permission-aware vector store, built an engineer-facing chatbot on it, and then a backport automation pipeline on the same retrieval layer. It went from an 18-engineer pilot to about 1,100 users across three organisations, and saves 2–3 weeks of investigation per case in a typical two-month fix cycle."

## 2. Two-minute version (when they say "tell me more")

1. **Problem** [C]: tracker, VCS and chat migrations around 2022–23. New cases were fine; **old knowledge didn't carry over**. Legacy data was in dumps viewed through a reporting tool: search only, no API.
2. **Start** (final, 10 Dec): **Oct 2023** kick-off (LangChain + pgvector + GPT-3.5 Turbo + ada-002) to test whether the legacy data dumps were usable at all. Reused the internal AI team's platform code and extended it for the enterprise org (separate data, §2d). Working prototype ~Oct 2024; **backport work from Nov 2024**.
3. **Platform** [C]: Python/FastAPI; local Postgres → **Azure Database for PostgreSQL + pgvector** (Apr–May 2025); Azure-only hosting; restricted sources stored and shown **as summaries and PR info only**.
4. **GPT-4.1 was the turning point:** better extraction made automated backporting practical; on GPT-4o engineers still resolved conflicts by hand. Backport harness **beta Aug 2025 → pilot Nov 2025 → production-ready Dec 2025** (§2c). Azure OpenAI Batch served many developer requests at once.
5. **Backport automation** (§3), the pilot starting point: reuses the client's CI/CD and test infrastructure. A mostly deterministic pipeline: the LLM handles only what breaks, and humans get a full evidence packet when it fails. LangGraph orchestrates; Azure-side agents (Semantic Kernel → Agent Framework) and a **Claude Code harness on ephemeral build VMs** (Linux, Windows or Mac, on Azure or AWS) are invoked from it.
6. **Rollout** [C]: India pilot (18) → UK (+40) → customer-facing support partner (~350, Apr 2026) → whole org (~1,100, Jun–Jul 2026).
7. **Models over time** (learner, 10 Dec): **pipeline** on GPT-4.1 / 4.1 mini (GPT-5 nano where as good) from beta to production; **agent harness** on GPT-5-Codex, then Claude via LiteLLM (Bedrock / Vertex AI / Azure AI Foundry back ends) from end of 2025.

---

## 2a. Frameworks and clouds (confirmed 10 Dec)

| Piece | Where | Framework |
|---|---|---|
| Core orchestration (state, routing, HITL interrupts) | **Azure Container Apps** (confirmed 10 Dec); state in **Azure Database for PostgreSQL** (managed) | **LangGraph** (`PostgresSaver` + `PostgresStore`) |
| RAG, chatbot and issue-intelligence agents | **Azure** (Azure OpenAI, Azure PostgreSQL + pgvector) | **Semantic Kernel → Microsoft Agent Framework** |
| Backport agent harness | **Ephemeral build VMs on both clouds** (Windows / console builds mostly on Azure; Linux; Mac for Mac-specific branches), provisioned through an API like CI build agents | **Claude Code harness** via the LiteLLM URL, with a **short-lived, per-job key** |

> "The core orchestration is LangGraph: state, routing and human-in-the-loop interrupts live there. Specialised agents are invoked from it: RAG and issue-intelligence agents on Azure, built on Semantic Kernel, now Microsoft Agent Framework, and a Claude Code harness that runs like a CI job: an API creates a Linux, Windows or Mac VM as needed, pulls the code, points the harness at our LiteLLM endpoint with a short-lived key, and tears it down afterwards."

**Runtime and state (Q4, confirmed 10 Dec):**
- **The AI platform ran on Azure.** The harness ran on ephemeral build VMs on **both** clouds, like CI build agents (see the execution-plane bullet).
- **Azure Container Apps** for the LangGraph service, the MCP servers and the A2A endpoints: one Docker image per service. The only managed non-container piece: **Azure Database for PostgreSQL**.
- **Why Container Apps, not AKS:** no millions of users. The real load was RAG and builds, which are slow anyway, so even in parallel they couldn't overload the containers. One app per service = independent deploys and scaling with little cluster operations work.
- **Checkpointer:** `PostgresSaver` (run state, so `interrupt()` survives restarts and resumes cleanly) + `PostgresStore` (long-term memory). Tracing: **likely Langfuse** (learner recalls Langfuse; self-hostable, open source, takes OpenTelemetry traces natively) **[CONFIRM with the memory checks in chat: self-hosted? own container + DB?]**.
- **In-memory checkpointer in places**, e.g. the agent-harness AI node, because instance logs already covered debugging and that work wasn't paused for humans. See the rule below.
- **`thread_id` per backport**, to keep runs separate and prevent overlapping backports. Volume: **~1,000–5,000 ports a day** (the 100-PR cap applies to one merge batch, not to ports).
- **Duplicate PRs / idempotency (confirmed 10 Dec):**
  1. **Branch name = case ID, created through the git API.** The CI rule forbids two branches with the same name, even after one is closed. Creating a git ref is **atomic**: if two agents try at once, one succeeds and the other gets a "reference already exists" conflict. **No extra application lock was needed** (confirmed 10 Dec; don't claim a lock).
  2. Before opening a PR, the agent **checks for an open or closed PR for that case ID** (a fast path, not the safety guard).
  3. **Regressions:** a new branch is allowed only as a **versioned name (`…_v1` … `_vx`)**, and the agent may create one **only when the Jira ticket has the regression tag**. The same atomic create applies: if two agents both try `_v2`, only one wins.
  4. **Idempotency key = case ID + hash of release version + case ID + module + target branch + diff hash** (no timestamp). The first version included time/date and caused duplicates; see **Problems faced, P1** (§7a).
  - Step 2 alone is check-then-create (two workers both see "no PR"). Step 1 makes it safe. Say: *"the git server's atomic branch create is the lock; the PR check is a fast path. The losing agent gets a conflict and treats it as already done."* **[CONFIRM: did the agent treat "already exists" as done, or as an error to the dashboard?]**
- **Rule for which checkpointer (say this):** *persist anything that pauses for a human or has side effects that aren't idempotent; keep short, retry-from-scratch steps in memory.* Logs help you debug, but they can't resume a run.
- **Follow-ups to expect:** *What makes two workers not run the same backport? (thread_id alone doesn't lock)* *At 5,000 runs a day, how do you clean up checkpoint tables?* *If the in-memory node's container restarts mid-run, what gets repeated?*

**Simplest true framing (recommended 10 Dec): two planes.**
- **AI control plane on Azure:** LangGraph orchestrator, model gateway (LiteLLM), RAG stores (PostgreSQL + pgvector), knowledge MCP servers, dashboard + Slack bot, Langfuse, golden-set eval jobs, Key Vault. All on Container Apps + managed PostgreSQL.
- **Execution plane = ephemeral build VMs, not tied to one cloud (learner, 10 Dec):** the harness runs like a CI job. Create a VM, pull the code, run the **Claude Code harness** pointed at the **LiteLLM URL**, give it the task and the evidence packet, collect the result, delete the VM. This is the same process the CI pipeline uses for builds and tests. The client's CI build agents exist on **both clouds**, more on **Azure** (Windows Server dependencies for client builds), so the harness can run on an Azure VM or an EC2 instance the same way.
- **How a harness job starts (confirmed 10 Dec):** an **API endpoint** provisions a **Linux, Windows or Mac VM** depending on the target branch's platform (Windows / console builds mostly on Azure), pulls the code, installs the **Claude Code** harness, and gives it the **LiteLLM URL** plus a **dynamic API key with a timeout**, so a leaked key expires and is useless. Then it gets the task and evidence packet. (LiteLLM supports this natively: per-job "virtual keys" with expiry and spend limits.)
- **AWS angle (true, say it this way):** *"Near the end of the project the client started looking at migrating to AWS. Nothing has moved yet; I've been investigating how our system would run there."* **Strands Agents was planned for that move (boto3-based auth, S3 and so on) but never used in real workflows: don't present it as production experience.**
- **The contract:** the orchestrator starts a job (case ID, target branch, evidence-packet reference) → gets a job ID → the graph pauses → the VM job reports status → the graph resumes.
- **One line:** *"The AI platform runs on Azure; the harness runs as an ephemeral build VM, exactly like a CI job, so it isn't tied to a cloud."* Keep it consistent with the resume.

**Q5–Q6, how the pieces talk (confirmed 10 Dec):**
- **MCP** in front of the API tools (retrieval, rename history, similar functions, ticket / Slack context), so the harness, the chatbot and other agents share one interface.
- **Harness jobs are extensions of the CI pipeline**, not free-standing agents. The CI system already gives a **job lifecycle** (queued → running → pass / fail), **streamed logs** and **status checks**, and tests confirm the backport or fix. The LangGraph flow starts the job, pauses, and resumes on the CI status.
- **Why no A2A for harness jobs:** A2A adds a task lifecycle between autonomous agents. CI already had one, so A2A would be a second lifecycle to keep in sync. (A2A **was** used for the Slack bot and research agent, §2d.) The workflow is deterministic; the LLM is used only on conflicts.
- **When A2A would make sense:** another team's autonomous agent needs to delegate a whole task to ours across a team or company boundary, discovering it through an agent card, with no shared CI system.

**Expect the follow-up "why LangGraph and Agent Framework and a Claude Code harness?":** each does a different job. LangGraph is the single orchestrator that owns state, routing and approvals; Agent Framework agents sit next to the Azure AI services; the Claude Code harness is the coding worker that runs inside a build VM. Don't call it framework sprawl: it's "orchestrate centrally, execute where the code and builds are".

---

## 2c. Model and platform timeline (learner, 10 Dec; draft until the checks are answered)

| When | What |
|---|---|
| 2022–23 | Root cause: tracker, VCS and chat migrations leave legacy knowledge in data dumps behind a reporting tool (search only, no API); the team starts looking for alternatives [archive] |
| Jul 2023 | Access to **GPT-3.5 Turbo** on Azure OpenAI. Deliberately **not** used for a chatbot first |
| **Oct 2023** | **Kick-off version:** LangChain + PostgreSQL/pgvector + GPT-3.5 Turbo + `text-embedding-ada-002`, to investigate how the data dumps could be used (stage 0, R&D) |
| 2023–24 | Azure stays because OpenAI models were available there first: GPT-3.5 Turbo → GPT-4o → GPT-4.1 |
| Oct 2023 → Oct 2024 | **Stage 1: internal AI platform bot + data-usability R&D.** Was the old data usable at all? Did it still carry the old legacy Mercurial links, Teams text, FogBugz details, PR info and repo zips? How to move data out of the store behind the reporting tool into RAG / PostgreSQL (nothing was out of the box). **Working prototype ~Oct 2024**, then hardened to production |
| **Nov 2024** | **Backport work starts** (matches the resume's Nov 2024 project start) |
| ~End of 2024 | **LangChain → LangGraph.** The first backport flow was a linear chain: any compiler error went straight to the dashboard as "not a clean graft". LangGraph gave branching on the build result, bounded retries, a human-approval pause and checkpointed state |
| 2024–mid 2025 | Experiments and pilots; AI infrastructure built around GPT-4o, then GPT-4.1 / 4.1 mini |
| Aug 2025 | Backport agent harness beta (after ~9 months of building since Nov 2024) |
| Nov 2025 | Backport pilot |
| Dec 2025 | Backport **production-ready** |
| Aug–Dec 2025 | **The pipeline itself (beta → pilot → production) ran only on GPT-4.1 and GPT-4.1 mini.** GPT-5-Codex was used only in the **agent harness** (the coding agent), not in the pipeline |
| Late 2025 | Cost tuning: GPT-5 nano replaced 4.1 mini **where results were as good**; 4.1 mini kept where it was better (GPT-5 mini cost more per token). Savings went into GPT-5-Codex for the harness |
| End of 2025 | Harness moves **GPT-5-Codex → Claude**, made possible by **LiteLLM** (one gateway with AWS Bedrock, Google Vertex AI and Azure AI Foundry back ends) and Bedrock support. Agent harness only; the pipeline stays on GPT-4.1 |
| 2026 | Most data still on Azure; the client began evaluating a move to AWS (nothing moved yet) |
| Throughout | The investigation pipeline (the investigation pipeline) stays on GPT-4.1 until mid-2026 [archive] |

**Order to say:** experiment → pilot → AI system → agent harness. **Backporting is the production system.**

**Why clean grafts rose (learner, 10 Dec):** Clang (C++) and Roslyn (C#) plus rename lineage were enough to move fixes. Clean grafts rose to about 9 in 10 per quarter. **The main reason was not smarter models:** older versions reached end of life and the supported branches drifted less. The follow-up "then why AI?" is answered by batch integration (below).

- **The honest angle:** "the clean-graft rate went up mostly because the branch spread got smaller, not because of AI" builds trust. The follow-up will be **"then why did you need AI?"** Answer below.

**Why AI was still needed: it moved up a level (learner, 10 Dec; a key answer):**
- A clean graft is judged **one changeset onto one branch**. A release takes **a set of PRs merged together into each supported release branch**, and that is where the trouble is: PRs interact, and you get merge conflicts, unintended behaviour and many compiler errors that no single port showed.
- So the AI moved up a level. **Single-changeset backporting became one node inside the LangGraph flow**, and the priority became **integrating the whole batch into each release branch**: merge, build, fix compiler errors in a bounded loop, run tests, judge, then the dashboard for review.
- That batch-integration layer is what made it **production-ready**: stable, automated, very little human intervention, with a dashboard to review results.
- **Batch follow-ups (answered, learner 10 Dec):**
  1. **Merge order:** by the order the **changesets** landed on main, not PR merge order (a PR can merge later than changesets it contains). Then by size of change, then by module. Batches go through the CI team's normal pipeline; errors were expected. AI-created fixes went into a **separate AI-authored PR**, collected into one main PR merged later; we didn't edit others' PRs.
  2. **Finding the culprit:** the CI team's existing **bisection workflow** names the PR and changeset that broke the build. The agent **excludes that PR from the batch, pushes the rest, and puts the excluded PR on the dashboard's build-error list** as a human case. Reason: the graft was clean or conflicts were already fixed, so without new context the AI can't do more.
  3. **Semantic conflicts:** a **test is required before a ticket enters the AI flow**. No test → ticket goes to an internal team who write the test and push it to main; a Jira label marks "test added"; the next batch picks it up.
  4. **Retry limit:** the agent can trigger **one build at a time, at most 5 retries**, then hand off to a human. **Why 5:** it is the CI team's own policy, so their pipeline isn't overloaded. A batch is **at most 100 PRs (hard limit)**, they tolerate about **5 bad PRs per 100**, and 5 tries is their rule for deciding a batch can't merge. The AI workflow inherited the same limits. Dropping a PR uses the CI team's batch bot API (remove PR by number, optional rebuild).
  5. **Batch fails 5 times:** it goes to the **CI team** (they're the experts). Only if they judge the batch itself was badly formed do all its PRs go to the **internal backport team** for manual work. The tokens spent aren't wasted: each failed batch, with the humans' final resolution, becomes a **golden regression case** to replay when testing a newer model or a pipeline change.
  6. **Golden cases are per case, not batch replays (learner, 10 Dec):** the agent backports and merges; it is not a CI agent, so we never re-run 100-PR batches. After humans resolve a failed batch they flag the **culprit PR and the PR whose side effect it hit**. We store those Jira IDs plus the context the agent should have retrieved. A golden case = **"backport and merge just these 2 PRs"**, which reliably reproduces the failure without the batch. Then we watch what the agent does.
     - **What these cases usually exposed:** not the model, but **retrieval**: the reranker ranked the wrong context, or the needed data wasn't in the store. Fixes went into chunking and data layout (see §5).
     - **Growth and use:** started with a few backport cases, then grew to **merge conflicts, build failures, runtime issues, platform issues** and more. It is now a **shared resource across teams**: whenever a new model is proposed, it runs on **all cases** to compare quality and cost against the current model. Exact size unknown; **[CONFIRM a rough number you're comfortable with]** (e.g. "a few hundred cases").
     - **Deferred to the eval block (learner, 10 Dec; vital for the interview):** how a golden case is scored. **Still to confirm:** how a golden case is scored (build/test result, retrieval Recall@k, fix vs human fix, LLM judge?), how many cases, and whether it gates a model or pipeline change.
- **Exclude rule is code-enforced (confirmed 10 Dec):** a failed PR is an edge in the LangGraph. If the bisection bot returns a PR and changeset, the **next node calls the CI team's remove-PR API with that PR**; the LLM has no control over which PR is removed. Say: *"bisection picks the culprit, the graph removes it; the prompt only explains context."*
  - **Why prompt-only is weak:** the LLM may not follow it every time; PR titles and commit messages are untrusted text that can steer it; a model upgrade can change behaviour; you can't unit-test a prompt; and the audit log shows only "the model chose to".
  - **What code-enforced means here:** bisection result → typed state field `culprit_pr` → **conditional edge** (`culprit found` → exclude-and-escalate node; `no culprit` → fix loop; `retries ≥ 5` → human). The remove-PR tool **takes no PR number from the model**: it reads `culprit_pr` from state. The LLM's job is only to write the explanation for the dashboard.
  - **Rule of thumb to say:** "decisions with a deterministic answer live in code; the LLM handles judgment and explanation; the prompt describes context, it doesn't enforce policy."

**First R&D finding (late 2023; have it ready for "what did you find?"):** the historical tickets linked to legacy legacy Mercurial PRs, but the **legacy Mercurial PR server was offline**, so the links were dead. We had to stand up a service that **served the archived PR pages (HTML) and rebuilt each changeset diff from local legacy Mercurial history**, so the links became fetchable again. Only then could tickets, PR discussion and diffs be joined and embedded.
- Why it matters: without the diff, a historical ticket is only symptom text; the **fix itself** (the diff) is the most useful thing to retrieve for a new bug or backport.
- **Follow-ups answered (10 Dec):** no legacy Mercurial → git ID mapping was needed: legacy Mercurial history was used only to detect **renames and moves**, so the git-based backport could follow them. The dump was already **consistent HTML / JSON** (titles, tags) prepared by the cloud team, so it was embedded as is, and the original dump is still kept. Unrecoverable history: design take in §9 C17.

**Checks:** (a) ✅ pipeline was GPT-4.1 / 4.1 mini throughout beta → prod; GPT-5-Codex only in the harness, later replaced by Claude; (b) ✅ Vertex AI; (c) ✅ no knowledge graph claimed (bug-fix scope dropped); (d) ✅ resume's Nov 2024 = backport start; Oct 2023 → Oct 2024 = internal AI platform bot / data R&D; (e) ✅ say "about three years of GenAI work since Oct 2023, two years on backport automation since Nov 2024"; (f) ✅ LangChain only from Oct 2023; moved to LangGraph ~end of 2024, as the backport flow needed branching and retries on build failures.

---

## 2b. The two-layer split (say this early; it frames everything)

| Layer | What it was | Why |
|---|---|---|
| **Reused infrastructure (deterministic)** | The client's existing CI/CD and test infrastructure: clean builds, the 10-day artifact cache, the GUI test framework triggered by the ticket's GUI tag, bisection on CI builds, the CI build page for status | These already solved the slow, expensive parts (builds, visual verification). Rebuilding them would add risk and no value |
| **New AI layer (had to be built)** | A **generic AI pipeline built with the company's internal AI (internal AI platform) team**, not specific to backports. It's reachable by a **chatbot client** (engineers asking questions) and by **the agent harness over MCP** (A2A if required: **[CONFIRM]**). Retrieval over the migrated legacy data, the rename/lineage tools, evidence synthesis, the judge | One governed entry point: agents never got direct, unscoped access to data or models; auth, scoping, logging and cost control live in one place |

> "We didn't rebuild what the client already had: builds, caches and GUI tests came from their existing CI and test infrastructure. What didn't exist was the AI layer. I built it with the internal AI platform team as a generic pipeline, so the same capability served engineers through a chatbot and our agent harness through MCP, with access and logging enforced in one place."

**Earlier stage [C, archive]:** before the gateway, the first automated stage called the internal AI platform API when a Jira ticket was assigned. It used new Jira intake fields (module, C#/C++, lead, customer, legacy case IDs, PRs, Slack channels), and posted matched history to the ticket **only after review on your internal dashboard**. Tickets with missing fields were flagged on the dashboard to enforce ticket hygiene.

---

## 2d. Stages, data isolation and scope (confirmed 10 Dec; Q7 + Q10)

**Where it came from:** the company's internal AI team built a general assistant over org-wide data (documentation, past tickets, public blogs) so any developer could query it. Our enterprise team couldn't expose enterprise customer data to the whole office, so we **extended that platform for the enterprise org**: reused the code and plumbing, not the data.

**Data isolation (say this; it's a strong answer):**
- The enterprise data dumps were kept in **separate stores**, not mixed into the shared corpus with row-level filters.
- **Entra ID** groups decided who could reach them: only the enterprise org was authorised.
- So isolation came from **physical separation plus identity**, not from MCP servers, agents or SQL queries checking permissions. Nothing to leak through a bad filter or a confused agent.
- Line: *"We isolated by separate stores and Entra ID, not by query filters. A filter bug can't leak data that isn't in the same database."*

**Stages (multi-task, multi-level system):**
1. **Chatbot** for the customer-facing team (enterprise cases).
2. **Backport automation** (§3): the production system this story is about.
3. **Slack / Jira bot:** query and update status.

**Two kinds of context, plus long-lived agents (learner, 10 Dec):**
- **History from RAG:** the old data dumps, embedded in the separate stores.
- **Fresh data from a research-style agent:** it queries **live** systems through MCP tools (**Jira MCP, Slack MCP, Zendesk**) for the latest state of a case. Line: *"RAG answers what happened before; the research agent answers what's true right now."* This is the answer to "how do you handle stale RAG data?"
- **Status workflow (stage 3):** a Slack bot pings the assigned developer about the case status, and an internal bot updates Jira. **Never name the internal bot.**
- **Long-lived agents for frequent tasks:** for work done repeatedly at scale, the agents stay running (on **Microsoft Agent Framework**, Azure) instead of being created and destroyed. The caller sends instructions **asynchronously** (an asyncio task), sets a **timeout**, and gets the result on a **callback endpoint** when the agent finishes. **Contrast with the harness:** ephemeral VMs for code and builds (isolation), long-lived agents for light, frequent tasks (no start-up cost).
- **A2A: yes, for these agents (confirmed 10 Dec).** The **Slack bot and the research agent had A2A agent cards**, so they were real A2A agents: discoverable through the card, sent tasks asynchronously, results returned via callback, with a timeout. **Harness jobs did not use A2A**, because the CI pipeline already gave them a job lifecycle. Line: *"A2A where an autonomous agent owns a task; CI's own lifecycle where the job is a build; MCP for tools."* Open follow-ups: timeout handling, callback auth, late or duplicate callbacks.

**Bug-fix automation: the next planned stage, not claimed as production (10 Dec).** The resume stays as it is.
- **What to say if asked (or if they point at the resume):** *"Bug-fix automation was the next stage we were planning. For backporting, the fix already exists, so syntax trees were enough: tree-sitter, the Clang AST for C++ and Roslyn for C#. For fixing a new bug they weren't: the model needs to know how modules, scripts and the C++/C# bindings relate across the codebase, so I was investigating a Neo4j-style code knowledge graph during the Jun–Nov 2026 support period. The engagement ended before it was finished."* Then stop.
- **Why ASTs aren't enough for bug fixing (one line if pushed):** an AST describes one file's structure. A bug fix needs **cross-file relations**: who calls what, what overrides what, which C# binding wraps which C++ class, which test covers which module. That's a graph question.
- **Don't** claim results, cost numbers or production use for bug fixing or Neo4j.

## 3. The backport pipeline (the part interviewers will dig into)

```
Jira ticket (bug description, repro zip, affected versions/branches, trunk PR)
   │
   ▼  1. Port            git cherry-pick -x per target LTS branch
   │                     not clean → KDiff3 automated merge (resolves most conflicts)
   │                     still conflicted → tree-sitter / Clang to locate the code (syntax-aware)
   ▼  2. Rename lookup   check_rename_history(function) MCP tool → rename + feature-upgrade tables
   │                     not found → Clang metadata for old/new name relations
   ▼  3. LLM (only on what's left)  gets: what was tried, the errors, tool tips (MCP resource guide)
   ▼  4. Build           CMake + Perl clean build (C++ → C# bindings); 10-day CI artifact cache (~80% hits)
   │                     regression? → bisection agent
   ▼  5. Verify          unit tests; GUI tag on the ticket → the client's GUI test framework → compare snapshots
   ▼  6. Judge           LLM-as-judge confidence score
   ▼  7. Report          status + PR + confidence on the CI build page; Slack bot notifies
   │
   └─ any step fails → interrupt with an EVIDENCE PACKET (trunk PR, changesets, renamed/similar
      functions, Slack threads) → backport dashboard → engineer claims the case → verifies / fixes
```

**Key facts to say:**
- **Rename lineage** [C]: about **80%** of renames, moves and merges were mined from commit history (from the Mercurial→Git conversion onwards) into tables, verified offline by a chain of coding models; tree-sitter plus Clang metadata for code structure.
- **No size threshold (corrected 10 Dec):** tickets aren't picked automatically. A Jira field ("backport bot = yes") opts a case in, and it's picked up in the next cycle. Event → dashboard → batch design: §9 D19.
- **The other ~20%** go to a human; roughly 90% of those are deliberately **not** backported (risk higher than value).
- **Pain points** [C]: macros, `#ifdef` platform branches, **templates (the worst)**, C# partial classes. Detected by the build and CI; handled by **[CONFIRM what you did for each]**.
- **Claim/lock** [C]: whoever picks a case sets its status, so no two engineers verify the same one. **[CONFIRM: atomic DB update? lease timeout?]**

**One-line architecture principle (say this):**
> "Cheapest deterministic tool first, the LLM only on what's left, and when automation can't finish, the agent's job is to hand a human everything needed to finish in minutes, not days."

---

## 4. The lifecycle walk-through (the brief asks for exactly this order)

| Step | What you say |
|---|---|
| **Business requirement** | Lost legacy knowledge + slow 2-month fix cycles, of which 2–3 weeks were investigation; backports to several LTS branches per fix were manual and repetitive |
| **Architecture** | Ingestion workers per source → one Postgres store (pgvector + full text + links + ACL + run traces) → FastAPI query/pipeline service → dashboard + Slack bot + MCP tools for IDEs; backport pipeline as fixed stages with HITL on failure |
| **Model / RAG** | GPT-4o → GPT-4.1 (synthesis, extraction); Batch for bulk; Claude only inside the harness (coding); **retrieval [CONFIRM]**: identifiers matched exactly first (ticket IDs, error codes, stack frames, file paths), then keyword + vector, fused, with lineage links (case → commit → old name → thread) |
| **Security** | Azure-only data; restricted sources as **summaries + PR info only**; access checked **before** retrieval; ticket and Slack text treated as untrusted; no training on client data; humans approve writes |
| **Evaluation** | **[CONFIRM]** golden set of past tickets with known duplicates and regressions; backport success rate; share sent to humans; judge confidence vs human verdicts; impact measured on low-priority cases in parallel with the old process |
| **CI/CD** | Agent outputs go through the same CI as humans (clean build, unit tests, GUI tests); **[CONFIRM]** how prompt/model changes were released (replay on past tickets before switching) |
| **Deployment** | AI systems on Azure (FastAPI service, Azure PostgreSQL + pgvector, Azure OpenAI / Foundry); backport agents on AWS EC2 beside the client's CI and test infrastructure; LangGraph as the core orchestrator; model upgrades on a yearly cycle unless accuracy or price/quality clearly wins |
| **Monitoring** | Run status on the CI page, Slack notifications, per-run cost and latency **[CONFIRM tool]**, adoption numbers per team |
| **Continuous improvement** | Failed runs feed new rename/lineage entries and eval cases |

---

## 5. Retrieval: what to say (confirm or correct each line)

- **Vector DB is not for everything.** Rename/changeset lookup is an **exact relational lookup** keyed by qualified symbol. Vectors are for fuzzy needs: similar past tickets, similar functions in other classes, related Slack threads.
- **Same-name functions (inheritance, overrides):** text ranking (BM25 / `ts_rank`) can't disambiguate `Update()`. Use **qualified symbol IDs** (Clang USR / Roslyn) plus the **override graph**. Confirmed: mostly via the Clang AST and Roslyn; design detail in §9 E31.
- **What was embedded (confirmed 10 Dec):** ticket descriptions, comments, Slack threads, PR descriptions. **Code and diffs were not embedded:** they were fetched by exact ID from the git API when needed. Chunking and the table split: §9 E29.
- **Embeddings (confirmed 10 Dec):** ada-002 (1536) at kick-off → **`text-embedding-3-small` with `dimensions=768`**. Changing models meant **re-embedding everything from scratch**; the ingestion pipeline already existed, so it was a re-run, not a rebuild. **Facts to get right:** 768 was a choice, **not a pgvector limit**. pgvector stores up to 16,000 dims; its HNSW / IVFFlat indexes cover up to 2,000 dims for `vector` (4,000 for `halfvec`). OpenAI: ada-002 = 1536 fixed; 3-small = 1536 default; 3-large = 3072 default; the v3 models accept `dimensions` to shorten. There is no "mini" embedding model. Why shorten: smaller index, faster search, lower storage, small recall cost (check on the golden set).
- **Hybrid + fusion (confirmed 10 Dec):** BM25-style keyword match for ticket IDs and other unique tokens, `ts_rank` full-text for the rest, plus vector similarity, **fused with RRF**, then a **self-hosted open-source BGE cross-encoder reranker** (exact model: §9.0).
- **Access before retrieval:** the filter is inside the query; restricted sources exist only as summaries.
- **How the data layout evolved (learner, 10 Dec; a strong story):**
  1. **v1:** everything in **one vector table** with uniform chunks (ada-002 at 1536, later **`text-embedding-3-small` at 768 dims**).
  2. **v2:** golden cases showed that was wrong → **separate tables per source, linked by foreign keys** (ticket ↔ PR ↔ changeset ↔ Slack thread).
  3. **v3:** **separate databases per source**, because Jira chunks got huge (cases, images, long histories) while Slack stayed small but changed constantly. **Backup needs differed:** Slack needs daily backups (a lot changes per day), Jira weekly (large but slower-changing). Postgres point-in-time recovery is per cluster, so separate DBs = separate backup policies. Both source systems keep their own data integrity, so the store isn't the system of record.
  - **Follow-ups to expect:** *After splitting DBs, how do you join a ticket to its Slack thread?* (application-level join on ticket ID?) *How do you re-embed when you change chunking or the embedding model?* *Which reranker?*

---

## 6. How an interviewer will drill (chains to rehearse)

1. "Was this production or a POC?" → pilot sizes, 1,100 users, three orgs, dates → "what broke in production?" → (pick one: the Jira write-back loop, template-heavy backports, access leaks through summaries) → "how did you fix it?"
2. "Why not let the LLM do the whole backport?" → cost, predictability, auditability; deterministic first → "then where is the AI?" → conflict residue, rename discovery, evidence synthesis, judge → "how do you know the judge is right?" → **[CONFIRM: calibration against humans]**
3. "How did you handle access control in RAG?" → summaries-only sources, filter before retrieval, per-scope synthesis → "what about filtered vector search?" → the HNSW filter problem; partitions / iterative scan / exact scan for small scopes
4. "How do you evaluate it?" → golden set, success rate, human-handoff rate, judge vs human, cost per case → "what did you do when a model changed?" → replay on past tickets, yearly upgrade policy
5. "How does MCP fit?" → read tools (`check_rename_history`), resources (method guide), writes only with human approval → "why resources vs tools?" → host-controlled context vs model-controlled actions
6. "What would you do differently?" → (honest) structured eval from day one, an atomic claim with a lease, measured judge calibration, one routing gateway earlier
7. "Multi-agent?" → porter, rename-lineage, bisection, build/verify, judge; orchestrated as a **fixed pipeline with human interrupts**, not free-roaming agents, because each step must be auditable

---

## 7a. Problems faced (war stories; tell them as problem → cause → fix → lesson)

**P1. Duplicate actions from a time-based idempotency key (confirmed 10 Dec).**
- **Problem:** after a crash or retry, the same backport step could be done twice (a duplicate action against the CI/PR side), even though we had an idempotency key.
- **Cause:** the payload hash included **time/date** with release version, case ID and module. A redo a moment later produced a **different hash**, so it looked like new work.
- **Fix:** hash only what stays the same on a redo: **release version + case ID + module + target branch + a hash of the diff**. Keep the timestamp as a separate audit field, never in the key. The branch name (= case ID) stayed the atomic guard against duplicate branches/PRs.
- **Lesson (say this):** *"An idempotency key must be a function of the work, not of when it ran."*

**P2. Offline legacy Mercurial PR server (late 2023)** — see §2c "First R&D finding".

**P3. One uniform vector table didn't work** — split into per-source tables with foreign keys, then per-source databases (§5).

## 7. Numbers sheet (only these)
| Number | Source |
|---|---|
| 18 → +40 → ~350 → ~1,100 users | [C] |
| 2–3 weeks saved per case, ~2-month cycle | [C] |
| ~1,000–5,000 ports a day; max 100 PRs per merge batch; 5 build retries | learner, 10 Dec |
| ~80% renames from commit-history mining | [C] |
| ~20% to a human; ~90% of those not backported | [C] |
| ~80% CI artifact-cache hits, 10-day cache | [C] |

## 8. Don't say
- Any percentage for impact (use weeks), "43%" (old number), internal tool names, "fully autonomous" (humans approve), "the LLM decides the branches" (affected versions come from the ticket).
- **Out of scope (10 Dec):** bug-fix automation **as a production system** (OK as "the next planned stage"), Claude anywhere except the backport harness, Neo4j as production tech (OK as "being investigated"), Neptune, Strands, late-2026 cost routing.

---

## 9. The 44-question batch (answered 10 Dec): facts + design takes

**How to read this:** **Fact** = what you confirmed. **Take** = my design for the parts you asked "how would you do it"; use it as your answer only where it matches what happened, otherwise say "how I'd do it". **Say** = the interview line.

### 9.0 Still open (3 quick checks)
1. **Reranker model name.** "bge small" is BGE's **embedding** model family (`bge-small-en-v1.5`), not a reranker. BGE's rerankers are cross-encoders named **`bge-reranker-base`**, `bge-reranker-large`, `bge-reranker-v2-m3`. The smallest is **`bge-reranker-base`**. Which was it? If unsure, say *"an open-source BGE cross-encoder reranker, self-hosted"*.
2. **Separate databases or separate servers?** On Azure Database for PostgreSQL (Flexible Server), automated backups and point-in-time restore are **per server**. Two databases on one server share one backup policy. So "separate DBs for daily vs weekly backups" only holds if they were separate **servers**, or if you ran your own `pg_dump` per database on different schedules. Which was it? (Then answer 29 in detail and 32.)
3. **Dimensions:** you wrote 764 once; the confirmed value is **768**.

### A. A2A agents (research agent, Slack bot)
1. **Fact, timeouts:** per agent. Research agent **600 s**, 2 retries, then a human. Slack bot **300 s** (small, precise tasks), 2 retries.
2. **Take, callback security:** (a) callbacks only on **internal ingress** inside the Container Apps environment (no public endpoint); (b) the caller authenticates with an **Entra ID token** from its managed identity, and the endpoint checks audience, issuer and app role; (c) each task gets a **one-time callback token** (or an HMAC signature over the body plus a timestamp, rejected after ~5 minutes) so a result can't be forged or replayed. **Say:** *"Callbacks were internal-only, authenticated with managed-identity tokens, and bound to the task with a one-time token."*
3. **Fact/Take, does a timeout kill the agent?** **No, not by itself.** A caller-side timeout only stops *waiting*; the remote agent keeps running unless you cancel it. Do three things: (a) mark the task `timed_out` in Postgres; (b) send a **cancel** (A2A defines a task-cancel call); (c) apply results with a **compare-and-set update**: `UPDATE tasks SET status='done', result=… WHERE task_id=… AND status='pending'`. A late or duplicate callback then changes zero rows and is ignored. **Say:** *"A timeout doesn't stop the agent, so we cancelled it explicitly, and results were applied only if the task was still pending, which made late and duplicate callbacks harmless."*
4. **Fact:** everything ran **inside the LangGraph flow**; agents weren't reachable from outside. Agent cards were for **internal discovery** and a typed contract.
5. **Take, the research agent's card** (check it against your memory):
   - **Identity:** name, description, URL (internal), version, auth scheme (Entra ID bearer), capabilities (push notifications: yes; streaming: optional).
   - **Skills and inputs:**
     - `get_case_context(case_id, sources=[jira, slack, zendesk], since=None, max_items=20)`: latest state of a case.
     - `find_related_discussions(case_id, query, top_k=10)`: recent threads that mention the case, module or error.
     - `summarise_case_status(case_id)`: short status for the dashboard.
   - **Output (structured JSON):** a list of facts, each with **source, link, timestamp**, a summary, sources that failed or were missing, and a confidence.
   - **Rules:** read-only, enterprise org only, rate-limited per source, never writes to Jira.
   - **Slack bot's card:** `collect_update(case_id, developer)`, `notify(case_id, developer, template)`, `remind(case_id)`.
6. **Fact, Slack bot flow:** read-only. It collects details from the developer and from every source it can reach, shows them on a **dashboard** with **AI-suggested notes**; an authorised human writes the final text and presses **push update to Jira**. The dashboard is .NET + React, built by another team. **Say:** *"The bot drafts, a human publishes: our customers are enterprises, so nothing reaches Jira without a person."*
7. **Fact, Slack bot cadence:** event timeline. No update for a week → reminder, then every **3 days**. The developer may change it (up to a week; 4 or 5 days), **at most twice a month**; after that it reverts to 3 days.

### B. The enterprise internal AI platform platform (Q8–10)
8. **Fact:** your team built the **whole enterprise internal AI platform**: RAG over **FogBugz, the old Slack dump, Zendesk and legacy Mercurial PR data**, as a **separate instance for enterprise data**; it later became part of the internal AI org. **You owned RAG** (retrieval, BGE reranker, embeddings, tree-sitter for legacy Mercurial code with the Clang AST and Roslyn). **Never mention** the personal super-app project.
9. **Take, clients and shape:** one FastAPI service on Container Apps exposing (a) a chat endpoint for the **customer-facing team's chatbot**, (b) **MCP tools/resources** for the LangGraph backport flow, (c) the **A2A agents** (research, Slack bot) used inside the flow, (d) the **dashboard** backend. Each client had its own Entra ID app registration, so usage and permissions were tracked per client.
10. **Take, service-to-service auth on Azure:**
   - **Managed identity** per Container App; services get tokens with `DefaultAzureCredential` and call each other with **Entra ID app roles** checked on the receiving side.
   - **PostgreSQL with Entra ID authentication** (log in with the managed identity, no stored DB passwords).
   - **Key Vault** for third-party secrets (Jira, Slack, Zendesk tokens), referenced as Container Apps secrets; **LiteLLM virtual keys** for models.
   - **Network:** Container Apps environment in a VNet, **internal ingress** for service-to-service traffic, **private endpoints** for PostgreSQL, Key Vault and Azure OpenAI.
   - **Say:** *"No passwords in config: managed identities and Entra ID roles between services, Key Vault for third-party tokens, private endpoints for data."*

### C. Ingestion
11. **Fact:** RAG was built **from the dumps**. Live data was **not** pushed into RAG: the research agent reads it through MCP when needed. **Say:** *"We only embedded history; fresh data stays at the source and is read live."*
12. **Fact:** dumps exposed as **MCP tools and resources on Azure**; live systems via APIs used by the research agent.
13. **Take, how often:** the dumps are mostly static, so **one bulk load**, then **re-runs** only when chunking or the embedding model changed (as with the 3-small re-embed). Writes are **upserts keyed by source ID + content hash**, so a re-run skips unchanged records and is safe to repeat.
14. **Fact: Container Apps. Take, the job design:** **Container Apps Jobs** (manual or scheduled triggers). Stages: read → clean → PII redaction → chunk → embed in batches → upsert. A **progress table** records the last processed ID per source, so a crashed job resumes instead of restarting. Failed records go to a **dead-letter table** with the error, for a re-run. Run sources in parallel, one job per source.
15. **Fact: PII handled with Azure AI services.** The names to remember:
   - **Azure AI Language: PII detection** (finds and redacts names, emails, phone numbers and so on in text). The most likely one for ticket and Slack text.
   - **Azure AI Document Intelligence** (formerly Form Recognizer): extracts text, tables and layout from PDFs, images and documents.
   - **Azure AI Vision: OCR (Read)**: text from images and screenshots.
   - **Azure AI Content Safety**: harmful-content filters and **Prompt Shields** (detects prompt-injection attempts in prompts and documents).
   - **Microsoft Purview**: data classification and governance across stores.
   - **Microsoft Presidio**: open-source PII detection and anonymisation (an alternative to the Language service).
   - **Take:** redact **before embedding**, so PII never enters vectors or the LLM; replace with typed placeholders (`<PERSON_1>`), not blanks, so the text still reads well.
16. **Fact:** no legacy Mercurial → git mapping. legacy Mercurial data was used only to know whether a file was **renamed or moved**, so the git-based backport could follow it.
17. **Take, unrecoverable history:** keep the ticket as **text-only** with a flag (`has_diff = false`), so it can still answer "has this happened before?" but is never used as a code-change example. Report a **coverage number** (share of tickets with full history) so retrieval gaps are known, not hidden.
18. **Fact:** nothing to parse. The cloud team had already turned the dump into **consistent HTML / JSON** (stable titles and tags) before it went to the reporting tool. That consistency made embedding easy. The dump is still kept as is.

### D. Backport pipeline
19. **Fact:** no size threshold. A **Jira field ("backport bot = yes")** opts a ticket in, assigned to the internal CI bot (never name it); it's picked up in the **next cycle**. **Take, event → dashboard → batches:**
   - **Event in:** a Jira **webhook** (or Jira automation rule) fires when the field changes → a FastAPI endpoint validates it and writes a row to a **queue table** (or Azure Service Bus), keyed by `(case_id, target_branch)` so duplicates collapse.
   - **Safety net:** a **reconciliation poll** (JQL every N minutes) picks up anything a lost webhook missed.
   - **Batcher (scheduled per cycle):** groups queued cases **by target release branch**, orders them by **changeset landing order on main**, caps each batch at **100 PRs**, writes a `batches` row.
   - **Run:** one LangGraph run per batch (`thread_id` = batch ID); each case is a port inside it; status flows to the dashboard.
   - **Say:** *"Opt-in by a Jira field, webhook into a queue with a polling safety net, then a scheduled batcher per release branch."*
20. **Fact:** template, macro / `#ifdef` and partial-class failures went to a **human** (HITL) through 2026.
21. **Fact:** dashboard claim is **atomic**. "Assign to me" creates a ticket on an internal Jira board for that person. The Slack bot tracks every case: **no update or no assignee for 30 days** → it notifies the developer or the responsible point of contact.
22. **Fact:** the evidence follows the CI pattern: **everything goes to the dashboard**. The LLM is only a helper for **conflict resolution**: up to **3 attempts, 300 s**, then a human. (Different from the **5 build attempts per batch**, which is the CI team's policy.)
23. **Fact:** "already exists" = **an error on the dashboard** with the branch link for a human. Each agent runs under its **own bot account** (bot 1, 2, 3), so you can see which bot created what.
24. **Fact:** the retry counter is **persisted in PostgreSQL** (the dashboard shows it).
25. **Take, build-trigger duplicate guard:** tag each build with the deterministic key (case ID + target branch + diff hash); **before triggering, ask CI for a queued or running build with that tag**; store the build ID next to the counter; increase the counter **before** triggering. **Say:** *"Builds were tagged with an idempotency key and we checked for a running one first, so a restart never doubled a build."*
26. Skipped (P1 symptom not needed).
27. **Fact, merge path:** green build → a temporary **`trunk-AI`** branch → once merged, the dashboard shows "AI merged all changes" → a **human accepts** after reviewing the bug reports → handed to the CI team's merge bot (never name it), the same CI workflow. **The agent can't merge to the release branch.**

### E. Retrieval
28. **Fact:** embedded **descriptions, comments, Slack threads, PR descriptions**. Diffs and code came from the **git API by changeset** when needed. Your investigation found **plain RAG works poorly for code**; the AST / symbol index worked better (and a knowledge graph was being investigated for bug fixing). Don't say "code has no semantic meaning". **Say:** *"We found that plain RAG works poorly for code. Embedding chunks of code loses what makes it mean something: the calls, types and inheritance that span files, and two functions with the same name look almost identical as text. So we used embeddings for natural-language data (tickets, comments, Slack threads, PR descriptions) and structure for code. For backporting, an AST and symbol index from tree-sitter, Clang and Roslyn was enough. For bug fixing, which needs relations across the whole codebase, we were investigating a knowledge graph."*
29. **Take, one table vs many tables vs many databases:**
   - **Why one uniform table broke:** sources have different shapes (Jira tickets huge, with images and long histories; Slack small and frequent), different metadata to filter on, and need different chunking. In one table every query pays for every source and nothing can be tuned per source.
   - **Default I'd pick: one database, separate tables (or schemas) per source, linked by foreign keys** (ticket ↔ PR ↔ thread). You keep **joins, transactions and one backup**, and can tune chunking and indexes per table.
   - **Separate databases only for a real boundary:** different **access** (enterprise vs org data: your strongest reason), different **backup or retention** needs (only real if they're separate servers on Azure, §9.0), or **load isolation** (heavy Jira re-embeds not slowing Slack queries).
   - **Cost of splitting:** no cross-database joins or foreign keys, so you join in the application by ticket ID (Q32).
30. **Fact:** RRF over **BM25 for ticket IDs and unique tokens**, **`ts_rank`** full-text for the rest, and **vector similarity**.
31. **Take, same-name functions with Clang and Roslyn:**
   - Build a **symbol table** per branch: `(symbol_id, qualified_name, signature, kind, parent_class, file, byte_range)`. **C++:** Clang's **USR** (Unified Symbol Resolution) is a stable ID per declaration. **C#:** Roslyn's `ISymbol` gives a fully qualified name with parameter types (`GetDocumentationCommentId()`).
   - Store an **override graph**: Clang `CXXMethodDecl::overridden_methods()`, Roslyn `IMethodSymbol.OverriddenMethod`.
   - **Lookup:** diff hunk → enclosing function by byte range → its symbol ID → find the **same symbol ID** on the target branch → if missing, check the **rename history** → if several candidates, compare signature and class hierarchy.
   - **Say:** *"We never matched functions by name; we matched them by compiler symbol ID, with the override graph for inheritance."*
33. **Fact:** re-embedding to 3-small was done with **downtime**, a sound choice during the pilot (no active users or agents). **Say:** *"In production I'd build the new index alongside, backfill, switch reads, then drop the old one."*

### F. Evaluation and monitoring
34. **Take, LLM judge:**
   - **Inputs:** the original trunk diff, the ported diff, target-branch context, build and test results.
   - **Rubric** (structured output): same behaviour as the original? any unrelated changes? conflicts resolved correctly? risk level? Score per criterion plus evidence.
   - **Use a different model** from the one that wrote the port, to avoid self-preference.
   - **Calibrate against humans:** label a sample, measure agreement, and set the "high confidence" threshold so that bucket matches human verdicts almost always. Re-check after every model change.
   - **Say:** *"The judge's score meant nothing until we checked it against human verdicts; we set its thresholds from that."* (Only claim calibration if it happened.)
35. **Take, golden set and the switch rule:** per-category pass rates (merge conflicts, build failures, runtime, platform). **Gate:** no case that passes today may fail on the new model in a critical category; overall pass rate at least equal; then cost decides. Then a **shadow run** on live cases, then a gradual switch through **LiteLLM routing** (a small share of traffic first).
36. **Fact: Langfuse** for traces. Run status, cost and latency on **your own dashboard**, reusing the CI dashboard's front end with your own back end.
37. **Fact:** no more numbers (keep the blast radius small). Use only the numbers sheet.

### G. Security and operations
38. **Take, prompt injection** (ticket, Slack and Zendesk text is untrusted):
   - **Least privilege:** the research agent and Slack bot are **read-only**; no agent can merge.
   - **Policy in code:** culprit removal, batch limits and retries are graph rules, not prompt rules.
   - **Humans on every write:** Jira updates need a person; merges need a person.
   - **Output checks:** the ported diff may only touch files related to the original changeset, must build and pass tests.
   - **Mark untrusted text** clearly in the prompt as data, and screen it with **Azure AI Content Safety Prompt Shields**.
   - **Say:** *"Even a fully steered model could only propose a diff that has to build, pass tests and be accepted by a human."*
39. **Fact:** LiteLLM keys had an **expiry, a spend limit and a model allowlist**.
40. **Fact:** the CI team sets the concurrency limit from server load; you **scaled the agents up on weekends, off days and non-release days**.
41. **Fact:** once a port's PR moves into the AI main-PR merge graph, its checkpoints are **deleted**. **Take:** archive a short summary (decision, PR link, evidence links) first, and never delete a run waiting for review.

### H. Role and team
44. **Fact:** team of **3–4**; **you owned the whole AI development**. **Say:** *"I owned the AI side end to end: the RAG layer, the LangGraph flow, the agents and the LLM steps in the backport pipeline. The team handled [fill in: dashboard, CI integration, reviews]."* **[Fill in what the others owned before Saturday.]**

### Deferred items, now answered
- **42, Reranker:** a self-hosted open-source BGE cross-encoder (exact name: §9.0).
- **43, Take, golden-case scoring** (layered; a case passes only if all hold):
  1. **Retrieval:** the context the human needed was retrieved (Recall@k on required items).
  2. **Outcome:** the build passes and the tests pass.
  3. **Fix match:** the agent's change matches the human's resolution (normalised diff or symbol-level compare), or the calibrated judge scores it high.
  4. **Cost and latency** per case recorded for the model comparison.
  - Report per category, so a new model can't hide a regression in one category behind an average.
