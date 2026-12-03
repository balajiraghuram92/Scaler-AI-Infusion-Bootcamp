# Senior / Staff GenAI Interview Prep & War Stories Log

> **Candidate Profile:** 12+ years total industry experience | 7+ years Python, ML & FastAPI backend engineering | 2+ years production GenAI (started on GPT-4o & GPT-4.1, expanded to Claude on Azure AI Foundry, LangGraph, Hybrid RAG, MCP/A2A, Azure Container Apps, and AWS architecture).
> **Target Bar (India Market):** Senior / Lead / Staff Python + FastAPI + GenAI Engineer (7+ YoE GenAI-equivalent bar).
> **Security Rule:** Never store API keys, passwords, tokens, or `.env` values in this file.

---

## How to Frame Your Background (12+ YoE / 7+ Python-ML-FastAPI / 2+ GenAI)

In India, interviewers hiring for **7+ YoE Python/FastAPI GenAI** roles expect **systems engineering maturity**, not prompt tutorials. Your arc (**classical ML → GPT-4o / GPT-4.1 → stateful Agentic AI on Azure & AWS**) is an **unfair advantage** when you frame it cleanly:

1. **Classical ML Foundation (Pre-LLM):** You already understand precision/recall tradeoffs, offline golden evaluation datasets, train/prod skew (drift), latency budgets, and deterministic verification. You do not confuse "it looked good on 3 prompts" with evaluation.
2. **Production FastAPI & Python (7+ YoE):** You know async event-loop hazards, connection pooling, idempotency keys, HMAC tampering checks, SSE streaming lifecycle, RBAC / ownership enforcement, and container parity.
3. **Production GenAI (GPT-4o / GPT-4.1 → Agentic Systems):** You have shipped systems across OpenAI-family models (`GPT-4o`, `GPT-4.1`, `text-embedding-3-small`) and Anthropic (`Claude` with extended thinking), and you know what actually breaks in cloud production (signed thinking blocks, prompt caching prefix invalidation, SSE error masking, provider SDK URL quirks, Postgres SKU/firewall constraints).

### What Separates a 12+ YoE Answer from a 2–3 YoE Answer

| Topic | 2–3 YoE Answer | 12+ YoE Senior / Staff Answer |
| :--- | :--- | :--- |
| **LLM Failures** | "I add try/except and retry." | Explains provider-specific invariants (e.g., Anthropic thinking signatures + prompt prefix immutability), distinguishes transient 429/5xx from deterministic 400s, and enforces circuit breakers (`MAX_REPLANS`, timeouts). |
| **Correctness & Math** | "I tell the LLM in the prompt to calculate carefully." | Separates **probabilistic reasoning** (planning/ranking) from **deterministic execution** (Python integer/Decimal math, HMAC `payload_hash`, SQL `UNIQUE` constraints, DB transactions). |
| **Multi-Tenancy & Security** | "I pass `user_id` as a tool parameter." | Never trusts LLM-chosen `user_id`; injects identity strictly from auth middleware -> `Depends(get_current_user)` -> `RunnableConfig`, enforces thread ownership (`403`/`404`), allow-lists MCP tools, and isolates prompt data as untrusted. |
| **Streaming & Observability** | "HTTP status codes tell us if `/chat` failed." | Knows SSE locks HTTP status to `200` once headers flush, so mid-stream crashes appear under App Insights **Exceptions / traces**, not failed HTTP requests; correlates `request_id` + `thread_id` across spans. |
| **Evaluation** | "We manually tested 5 prompts." | Runs a two-tier pipeline: deterministic fake-LLM/fake-embeddings CI unit tests on every PR + quantitative RAGAS / Azure AI Evaluation / DeepEval scorecards gated by release exit codes (`0/1/2/3`). |
| **Cloud & FinOps** | "I click deploy and check logs if it breaks." | Designs least-privilege OIDC RBAC, blast-radius-isolated Resource Groups, parameterized IaC (`Bicep`), prompt caching, log volume control, and environment teardown discipline. |

---

## Section 1 — Production & Cloud War Stories (`WS-01` to `WS-11`)

Each entry below comes directly from real issues encountered while building and deploying **Trip Buddy** on Azure.

---

### WS-01: Anthropic HTTP 400 `Invalid signature in thinking block` & Invisible SSE Failures
- **Project & Phase:** Trip Buddy (P1) — Live Azure Verification (Step 6)
- **Symptom:** Initial `/chat` turn succeeded and rendered an approval card in the React UI, but clicking **Request changes / feedback** (`/resume`) failed mid-stream with an error in the UI, while **Application Insights → Failures → Operations** showed **0 failed HTTP requests** (`181` requests, `0` failed).
- **How We Diagnosed It:**
  1. Recognized that Server-Sent Events (`SSE`) lock the HTTP response code to `200 OK` as soon as response headers flush; mid-stream LangGraph errors are emitted as SSE `error` events rather than HTTP `500`.
  2. Checked **Application Insights → Failures → Top 3 exception types** in the Azure Portal and drilled into `AnthropicInvalidRequestError`, revealing the stack trace at `api/bots/trip_buddy/graph.py:388`, correlation `request_id`, and upstream Anthropic `400` payload.
- **Root Cause:**
  - Extended-thinking Claude models attach a cryptographic `signature` to every `thinking` block (`messages.1.content.0`) bound to the exact conversation prefix **including the `system` prompt**.
  - On Turn 1 (`cheaper=False`), `planner()` interpolated mutable state (`cheaper_replan=False`, preferences, memories) directly into `SystemMessage`.
  - When `/resume` looped back to `planner()` on rejection with `cheaper=True`, `sys_msg` changed to `cheaper_replan=True` while `existing_msgs` still held Turn 1's signed `AIMessage`, causing Anthropic's signature verification to fail with HTTP 400. (It also silently busted Anthropic prompt caching on every re-plan.)
- **Fix & Tradeoffs:**
  - **Fix chosen (Commit `4274cc4`):** Extracted `PLANNER_SYSTEM_PROMPT` as a strictly **immutable** module-level constant in `api/bots/trip_buddy/graph.py`, moved dynamic trip parameters (`cheaper_replan`, `max_budget`, preferences, memories, prior stay price) into each turn's `HumanMessage`, and added a regression assertion in `test_graph_e2e.py` verifying `{msgs[0].content for msgs in llm.seen_messages} == {PLANNER_SYSTEM_PROMPT}`.
  - **Tradeoffs evaluated:**
    - *Option 1 (Immutable SystemMessage):* Cleanest cross-provider design, preserves thinking continuity and maximizes prompt cache hits, but requires strict discipline against mutating `SystemMessage`.
    - *Option 2 (Strip historical `thinking` blocks):* Defensive guard against intentional system-prompt switches, at the cost of losing prior CoT context.
    - *Option 3 (Anthropic `drop_block` beta header):* Quick server-side bypass, but vendor-specific and still breaks prompt caching.
- **60-Second Interview Soundbite:**
  > "On a live Azure LangGraph deployment using Claude with extended thinking, multi-turn `/resume` feedback failed with HTTP 400 `Invalid signature in thinking block`—and App Insights Operations showed zero failed HTTP requests because SSE locks status at `200 OK` on header flush. We found the exact trace in App Insights Exceptions, realized our node was interpolating `cheaper_replan` into `SystemMessage` across turns, and fixed it by making `SystemMessage` immutable and moving per-turn state into `HumanMessage`—which both eliminated the 400 and preserved prompt caching."

---

### WS-02: Azure AI Foundry Embedding `404` Double-Path Prefix (`/openai/v1/openai/deployments/...`)
- **Project & Phase:** Trip Buddy (P1) — Live Azure Verification (Step 6)
- **Symptom:** App Insights **Dependencies** logged HTTP `404` (`55 ms`) calling `POST /openai/v1/openai/deployments/text-embedding-3-small/embeddings` against `agentic-ai-llm.services.ai.azure.com`.
- **How We Diagnosed It:** Checked **Application Insights → Failures → Dependencies** (HTTP dependency telemetry) and inspected the exact outbound URI assembled by `AzureOpenAIEmbeddings` vs. the Azure AI Foundry resource URL.
- **Root Cause:** `AZURE_OPENAI_ENDPOINT` was configured with a Foundry API path suffix (`/openai/v1` / `/openai/v1/responses`), while LangChain's `AzureOpenAIEmbeddings` expects only the **base host** (`https://<resource>.services.ai.azure.com`) and appends `/openai/deployments/<deployment>/embeddings` itself—producing a doubled `/openai/v1/openai/deployments/...` path.
- **Fix & Tradeoffs:**
  - Updated `AZURE_OPENAI_ENDPOINT` on both `api` and `mcp-tools` Container Apps (and GitHub Secrets) to the bare host URL without path suffixes; enforced centralized config validation (`fail-fast ValueError` when endpoint/key/deployment are missing) in `core/llminfo.py`.
  - **Tradeoff / Hardening lesson:** In `core/llminfo.py`, `haiku_endpoint` already stripped `.removesuffix("/v1/messages")`, whereas `embed_endpoint` only did `.rstrip("/")`. Normalizing base URLs defensively at ingestion prevents subtle SDK vs. REST-doc copy-paste mistakes.
- **60-Second Interview Soundbite:**
  > "Azure AI Foundry docs expose OpenAI-compatible `/openai/v1/...` URLs alongside Azure-native `deployment` SDK paths. Passing a full `/openai/v1` URL into `AzureOpenAIEmbeddings` produced a silent `404` on `/openai/v1/openai/deployments/...`. Catching it in App Insights Dependencies led us to standardize all model/embedding factories in `core/llminfo.py` with fail-fast host normalization."

---

### WS-03: Azure PostgreSQL Flexible Server `SkuNotAvailable` & `ParameterOutOfRange` Despite `list-skus`
- **Project & Phase:** Trip Buddy (P1) — Infrastructure Deployment (`deploy-all`, Step 4)
- **Symptom:** GitHub Actions Bicep deployment failed twice: first in `eastus` with `ParameterOutOfRange: The value of the 'Version' should be in: []`, then in `eastus2` with `SkuNotAvailable: Specified SKU is not supported in this region` for `Standard_B1ms`, even though `az postgres flexible-server list-skus` listed no restriction.
- **How We Diagnosed It:** Probed real provisioning capability (`az postgres flexible-server create`) across candidate regions and availability zones instead of trusting catalog metadata alone.
- **Root Cause:** Subscription-level regional capacity quotas/restrictions on `Standard_B1ms` (Azure 12-month free-tier Burstable Postgres SKU) differ from static SKU listings and vary per region and availability zone.
- **Fix & Tradeoffs:**
  - Parameterized `infra/main.bicep` with `pgLocation = 'centralus'` and `pgZone = '1'` while keeping compute (`acaEnv`, `api`, `web`, `mcp-tools`, `booking-agent`, ACR, Key Vault) in `eastus2`.
  - **Tradeoff:** Splitting compute (`eastus2`) and Postgres (`centralus`) adds ~20–30 ms cross-region RTT per DB round trip, which is negligible relative to 1–3 s LLM inference calls while preserving the free-tier `Standard_B1ms` cost profile (`0` DB compute cost under 12-month free tier vs. paying for a higher SKU in `eastus2`). In production with low-latency SLA requirements, co-locating on a higher non-burstable tier in one region is preferred.
- **60-Second Interview Soundbite:**
  > "Azure `list-skus` doesn't guarantee subscription-level provisioning capacity for burstable Postgres SKUs. When `eastus` and `eastus2` rejected `Standard_B1ms` at deploy time, we probed availability zones, parameterized `pgLocation` and `pgZone` in Bicep to place Postgres in `centralus` zone 1 while keeping Container Apps in `eastus2`—trading ~25 ms DB RTT for zero-cost free-tier viability without re-architecting the network."

---

### WS-04: Resource Group Blast-Radius Isolation & Least-Privilege OIDC RBAC
- **Project & Phase:** Trip Buddy (P1) — Azure OIDC & RG Setup (Step 2)
- **Symptom / Risk:** An existing Resource Group (`Agentic-AI`) already held shared Azure AI Foundry (`Agentic-AI-LLM`), AI Foundry Project, and AI Search resources, and the initial service principal had `Contributor` at the subscription root. Deploying and later running `workflow_dispatch -> teardown` (`az group delete`) against `Agentic-AI` would have destroyed shared AI assets.
- **Fix & Tradeoffs:**
  - Created a dedicated ephemeral resource group `rg-trip-buddy` for all Trip Buddy infrastructure so `teardown` cleanly deletes 100% of app resources with zero risk to shared AI Foundry / AI Search services.
  - Scoped GitHub Actions federated OIDC RBAC (`Contributor` + `User Access Administrator` needed for Bicep role assignments) strictly to `rg-trip-buddy` and removed the subscription-root `Contributor` assignment.
  - Bound the Entra ID federated credential to the immutable GitHub repository/branch subject rather than secrets/client passwords.
- **60-Second Interview Soundbite:**
  > "We never share a Resource Group between long-lived foundational AI services (Foundry/AI Search) and ephemeral app stacks with automated `teardown` workflows. Isolating `rg-trip-buddy` and scoping OIDC `Contributor + User Access Administrator` strictly to that RG guarantees zero blast radius on shared models and eliminates stored cloud credentials."

---

### WS-05: Corporate Firewall Blocking TCP `5432` & Proxy TLS Interception During DB Migration
- **Project & Phase:** Trip Buddy (P1) — PostgreSQL Restore & DDL (Step 5)
- **Symptom:** Local `psql` from the workstation timed out (`0x0000274C/10060`) against `*.postgres.database.azure.com:5432`, and local HTTPS CLI tools hit corporate TLS proxy inspection errors.
- **How We Diagnosed It:** Isolated local workstation outbound port `5432` blockage vs. Azure Postgres availability by checking firewall rules and testing connectivity from inside Azure.
- **Fix & Tradeoffs:**
  - Instead of opening insecure `0.0.0.0/0` firewall rules or adding custom tunnels, uploaded the sanitized dump temporarily to **Azure Cloud Shell**, restored directly over Azure's internal backbone (`AllowAzureServices`), verified idempotent DDL + seeded users in the live UI, and deleted the temporary dump immediately afterward.
  - Kept all seed data (`users`, `places`, `stays`, `costs`, `travel_tips`) out of committed `.sql`/Python files per repo policy.
- **60-Second Interview Soundbite:**
  > "When enterprise egress blocked TCP 5432 during database bootstrap, rather than punching wide firewall exceptions or committing dumps to Git, we ran the migration inside Azure Cloud Shell over the Azure backbone and wiped the temporary artifact immediately."

---

### WS-06: Out-of-Band Password Reset Crash-Loop vs. Passwordless Managed Identity
- **Project & Phase:** Trip Buddy (P1) — Postgres Auth Verification (Step 5)
- **Symptom:** Container App `api` failed startup with `FATAL: password authentication failed for user "pgadmin"`.
- **Root Cause:** `PG_ADMIN_PASSWORD` was rotated out-of-band in the Azure Portal on the Postgres server without updating the corresponding GitHub Secret (`PG_ADMIN_PASSWORD`) consumed by Container App secrets / Key Vault.
- **Fix & Tradeoffs:**
  - Immediate fix: synced GitHub Secret `PG_ADMIN_PASSWORD` and re-ran `deploy-backend`.
  - Architectural target (Phase 6c): eliminate static database passwords completely using **User-Assigned Managed Identity (UAMI) + Entra ID authentication** for Azure PostgreSQL and Azure AI Foundry, removing secret drift permanently.
- **60-Second Interview Soundbite:**
  > "Static DB passwords create drift between Portal rotations and CI/CD secrets. Our immediate fix resynced Key Vault via GitHub Actions, and our production target removes passwords altogether via Managed Identity + Entra ID token auth."

---

### WS-07: Deterministic Business Math, HMAC `payload_hash`, Idempotency & LangGraph `interrupt()` Replay
- **Project & Phase:** Trip Buddy (P1) — Core Design & Phases 0–5
- **Key Failure Modes Addressed:**
  1. **Math hallucination / group-vs-person bug (`store.py`):** Early code multiplied `rooms * room_price * nights` without `// people`, mixing group stay total into `total_per_person`. All cost math was locked into deterministic Python (`trip_cost`), never LLM output.
  2. **Booking tampering (`store.py`):** Computed canonical SHA-256/HMAC `payload_hash` (`computer_payload_hash()`) and verified with constant-time `hmac.compare_digest` before committing a booking, plus A2A `Idempotency-Key` headers and unique hash checks against double-clicks.
  3. **LangGraph `interrupt()` replay hazard:** Because LangGraph nodes re-run from the top when resumed from `interrupt()`, **no side-effecting write** is permitted above an `interrupt()` call in `onboarding` or `approval`.
  4. **Identity boundary (`router.py` -> `graph.py`):** `user_id` flows strictly from auth header / `Depends(get_current_user)` / `RunnableConfig`, never from LLM tool arguments (`test_user_id_never_from_llm`).
- **60-Second Interview Soundbite:**
  > "In agentic workflows, LLMs decide *what* to propose, never *how much* to charge or *who* the user is. Cost math stays in deterministic Python, booking payloads carry a canonical `payload_hash` checked with `hmac.compare_digest`, `user_id` comes only from `RunnableConfig`, and no side effect sits above a LangGraph `interrupt()` because resumed nodes replay from line one."

---

### WS-08: Windows `asyncio` Event Loop Policy vs. `psycopg` & Blocking I/O in Async Nodes
- **Project & Phase:** Trip Buddy (P1) — Phase 2 Async Persistence (`main.py`, `graph.py`) & Test Execution
- **Symptom & Hazard:**
  1. On Windows, Python's default `ProactorEventLoop` is incompatible with `psycopg`'s async pool (`AsyncPostgresSaver` / `AsyncPostgresStore`), failing unless `WindowsSelectorEventLoopPolicy()` is set before event loop creation.
  2. Calling synchronous SQLAlchemy/DB/blocking SDK functions directly inside `async def` LangGraph nodes stalls the FastAPI/Uvicorn event loop across all concurrent users.
  3. Sandboxed Windows subprocess execution also blocks `ProactorEventLoop`'s `_make_self_pipe()` loopback `socketpair()`.
- **Fix & Tradeoffs:** Configured `WindowsSelectorEventLoopPolicy()` in `main.py` on Windows hosts and wrapped synchronous DB/tool calls inside `async def` graph nodes with `await asyncio.to_thread(...)`, maintaining full async non-blocking concurrency in Linux Container Apps while preserving Windows dev parity.

---

### WS-09: Azure Monitor / OpenTelemetry Telemetry HTTP Logging Flooding Container Logs
- **Project & Phase:** Trip Buddy (P1) — Live Container App Logs
- **Symptom:** Container `api` stderr logs were dominated by verbose `azure.core.pipeline.policies.http_logging_policy` `INFO` logs printing headers/sizes of every POST to `eastus2-3.in.applicationinsights.azure.com//v2.1/track`.
- **Root Cause:** Default SDK HTTP logging policy at `INFO` level logs the telemetry exporter's own outbound HTTP traffic—creating recursive telemetry noise and inflating Azure Log Analytics ingestion costs (billed per GB).
- **Planned Hardening:** Raise `azure.core.pipeline.policies.http_logging_policy` (and noisy exporter loggers) to `WARNING` in `core/observability.py` while keeping structured application events (`trip_stream_done`, `request_id`, `thread_id`, latency, token cost) at `INFO`.

---

### WS-10: Trivial Greeting (`"Hi"` / `"Hello"`) Waste & Two-Tier Intent Routing at Scale
- **Project & Phase:** Trip Buddy (P1) — Live Azure Verification (Commit `d82df99`)
- **Symptom:** Sending `"Hi"` (the single highest-frequency opening message from end users) returned `"I couldn't match a supported destination in your request..."` instead of introducing the bot—while burning an Azure OpenAI embedding call (`store.asearch`), a Claude structured extraction call (`_extract_trip_request`), and a Postgres catalog scan.
- **How We Diagnosed It:** Live UX testing on the Azure Container Apps web UI + tracing `load_memory()` execution flow in `api/bots/trip_buddy/graph.py`.
- **Root Cause:** Every inbound message entered semantic memory retrieval and LLM extraction unconditionally with no intent classification separating greetings/capability queries from genuine trip-planning prompts.
- **Fix & Tradeoffs:**
  - Implemented **two-tier intent routing** in `graph.py` and `tools.py` (`d82df99`):
    1. **Tier 1 (Deterministic fast-path):** Compiled regex `_GREETING_RE.fullmatch(msg.strip())` runs **before** `store.asearch()` and `_extract_trip_request()`, returning a friendly capability intro + live DB `supported_places` with **0 LLM calls, 0 embedding calls, and <5 ms routing latency**—while preventing noisy `"Hi"` vector similarity matches against past episodic memory.
    2. **Tier 2 (Piggybacked LLM intent):** Added `intent: Literal["plan_trip", "greeting_or_help", "off_topic"]` onto `TripRequest` so natural phrasing (*"what type of bot are you?"*) is classified inside the existing extractor call (no extra LLM round trip), guarded by `and not req.destination` so compound prompts like *"Hello, plan a Goa trip for 2 nights"* still plan normally.
  - **Tradeoff:** Rejected calling an LLM even to pick a canned greeting on the fast-path; at consumer scale, deterministic template selection saves 100% of greeting token cost and eliminates unnecessary p50 TTFT latency.
- **60-Second Interview Soundbite:**
  > "In high-traffic consumer GenAI apps, a huge fraction of sessions start with `"Hi"` or `"Hello"`. Sending those straight into `pgvector` RAG/memory search and LLM extraction wastes embedding & LLM budget at scale and pulls noisy similarity hits from history. We added a two-tier gate: a `fullmatch` regex fast-path *before* vector search (zero tokens, <5 ms) plus a piggybacked `intent` field on our existing Pydantic extractor guarded by `not destination`, so compound greetings like `'Hello, plan Goa for 2 nights'` still work seamlessly."

---

### WS-11: Scale-to-Zero Cascading Cold-Start (`httpx.ReadTimeout`) & Hybrid Visibility-Gated Pre-Warming
- **Project & Phase:** Trip Buddy (P1) — Live Azure Verification (Step 6)
- **Symptom:** Clicking **Approve** in the live Azure UI failed after ~30s with 3 consecutive `httpx.ReadTimeout` errors at `graph.py:508` (`_book_via_a2a` -> `httpcore._receive_response_headers`), while `mcp-tools` also emitted benign `anyio.ClosedResourceError` traces when Streamable-HTTP SSE channels closed.
- **How We Diagnosed It:** Checked stack trace (`_receive_response_headers` proved TCP + TLS to Envoy succeeded and Envoy was waiting on upstream readiness) alongside `infra/main.bicep` (`minReplicas: 0`, `0.25 vCPU`, `initialDelaySeconds: 5, periodSeconds: 10`) and `_book_via_a2a`'s `timeout=10.0`. Auditing all 4 containers showed `mcp-tools` (`/healthz`) could also cold-start mid-session if idle >5 min while `api` stayed warm.
- **Root Cause:** `web` and `api` warmed up on page load, while `booking-agent` stayed at `0` replicas until **Approve** was clicked (and `mcp-tools` could scale down between chat turns). Booting a Python/FastAPI/SQLAlchemy/OTel container on `0.25 vCPU` plus waiting up to 15s for the readiness probe exceeded `_book_via_a2a`'s 10s read timeout on all 3 retries.
- **Fix & Tradeoffs:**
  - Combined four complementary layers while preserving **`minReplicas: 0`** (`$0` idle cost when no active user is viewing the page):
    1. **Generalized downstream warm-up (`graph.py`):** Replaced single-service warm-up with 60s-debounced `trigger_downstream_warmup()` pinging **both** `booking-agent/health` and `mcp-tools/healthz` concurrently via `asyncio.gather` on page load (`GET /api/users`) and when `router.py` emits an `approval` interrupt card.
    2. **Pure `/api/health` vs. active `/api/warmup` separation (`main.py`):** Kept `GET /api/health` strictly pure for Azure Container Apps readiness probes (so platform probes never create a self-sustaining keep-alive loop) and exposed `GET /api/warmup` for active browser sessions.
    3. **Visibility + 10-min inactivity-gated heartbeat (`app/src/hooks/useHealth.ts`):** Frontend polls `GET /api/warmup` every 30s *only while* `document.visibilityState === "visible"` and pointer/keyboard/scroll/focus activity occurred within 10 minutes (plus immediate ping on `visibilitychange` → `"visible"`), preventing forgotten overnight tabs from keeping containers alive while keeping active sessions warm across all 4 containers.
    4. **Cold-start safety net (`graph.py`, `infra/main.bicep`):** Raised `_book_via_a2a` read timeout from `10.0s` to `30.0s` and tightened `mcp-tools` / `booking-agent` readiness probes to `initialDelaySeconds: 2, periodSeconds: 3`.
  - **Tradeoff:** Chose hybrid visibility+idle-gated `/api/warmup` + `minReplicas: 0` over always-on `minReplicas: 1` (zero idle burn when no user is present) and over naive un-gated browser timers (which leak compute on forgotten background tabs).
- **60-Second Interview Soundbite:**
  > "In a scale-to-zero microservices setup on Azure Container Apps, `web` and `api` warm on page load, while downstream agents (`booking-agent`, `mcp-tools`) sit at `0` replicas or scale down mid-session—causing cascading `httpx.ReadTimeout`s against a 10s client timeout when Python/OTel cold-starts on `0.25 vCPU`. Instead of paying for `minReplicas: 1` or letting forgotten browser tabs keep containers up all night, we kept `GET /api/health` pure for platform probes, added a separate 60s-debounced `GET /api/warmup` fan-out to `booking-agent/health` + `mcp-tools/healthz`, gated the React heartbeat on `document.visibilityState === 'visible'` with a 10-minute idle cutoff, tightened ACA probes to `2s/3s`, and raised the A2A read timeout to 30s."

---

## Section 2 — Technical Mastery Checklist (12+ YoE / 7+ Python-FastAPI-GenAI Bar)

Use this checklist before every interview loop. You should be able to draw and defend every bullet without notes.

### 1. Python & FastAPI Internals
- **Event loop discipline:** Sync vs. `async def` routes in FastAPI (threadpool dispatch vs. single event loop); why one blocking DB/HTTP call inside `async def` degrades p99 across all tenants; using `asyncio.to_thread` vs. true async drivers (`psycopg[pool]`, `httpx.AsyncClient`).
- **SSE & Streaming Lifecycle:** `StreamingResponse` headers lock status at `200`; handling client disconnects (`request.is_disconnected()`), streaming token buffering without breaking citation regex `[doc_id]`, and flushing mid-stream errors cleanly as SSE events.
- **Connection Pooling:** Why LangGraph `AsyncConnectionPool` with `AsyncPostgresSaver` / `AsyncPostgresStore` needs bounded pool size, `autocommit=True`, `prepare_threshold=0` (especially behind PgBouncer / managed Postgres), and FastAPI `lifespan` cleanup.
- **Pydantic v2 Validation:** Discriminated unions for strict API contracts (`ResumePayload` rejecting typos/kind mismatches with HTTP `422` vs. state conflict `409`).

### 2. LLM Engineering Beyond GPT-4o / GPT-4.1 Prompting
- **Prompt Caching & Immutable Prefixes:** Static `SystemMessage` + static tool definitions first; dynamic context (`user_prefs`, timestamps, session state, feedback) at the tail in `HumanMessage`. Cuts TTFT and input token spend significantly.
- **Reasoning / Thinking Models:** Signed thinking block invariants (Anthropic `thinking` signatures, OpenAI reasoning tokens), when to disable thinking for low-latency structured extraction vs. enabling for multi-step planning.
- **Structured Outputs:** Constrained decoding / JSON Schema (`with_structured_output`), graceful fallback on parse errors, and separating extraction calls (`max_tokens=200`) from user-facing generation.
- **Deterministic vs. Probabilistic Split:** Never delegate arithmetic, authorization, RBAC, or idempotency to an LLM.

### 3. Hybrid RAG & Retrieval Engineering
- **Hybrid Retrieval:** Sparse BM25/FTS + Dense vector (`pgvector` HNSW/IVFFlat, Azure AI Search) fused via **Reciprocal Rank Fusion (RRF)** (`1 / (k + rank)`), followed by optional **cross-encoder reranking**.
- **Filter-Before-Rank (Critical Security/Accuracy Rule):** Always apply tenant/ACL/metadata filters (`tenant_id`, `doc_type`, `place_id`, `effective_date`) **before** or inside vector/BM25 scoring—never post-filter top-k results in Python (which starves recall or leaks ACL bounds).
- **Chunking & Ingestion:** Semantic/structure-aware chunking, overlap tradeoffs, SHA-256 content-hash idempotency (`ingest` skips unchanged docs), batching embeddings with retry/backoff, and metadata provenance (`doc_id`, `source_uri`, `page`).
- **Groundedness & Citation Enforcement:** Strict server-side sanitization (`_sanitize_citations`) stripping any `[doc_id]` not actually present in retrieved `ToolMessage` payloads.

### 4. Stateful Agentic Systems & Protocols
- **LangGraph Architecture:** Persistent checkpointers (`AsyncPostgresSaver`) for short-term thread state + `BaseStore` (`AsyncPostgresStore` with pgvector index) for cross-thread long-term memories (`("prefs", uid)`, `("memories", uid)`).
- **Human-in-the-Loop (HITL):** `interrupt()` + `Command(resume=...)`, idempotent node design (no writes before `interrupt()`), interrupt ID correlation (`409` on stale resume), and bounded re-plan loops (`MAX_REPLANS`).
- **Tool Security & Prompt Injection:** Unapproved tool filtering (`ALLOWED_TOOL_NAMES`), explicit untrusted-data framing in prompts, never accepting `user_id` or `role` from LLM args.
- **MCP vs. A2A:**
  - **MCP (Model Context Protocol):** Vertical integration — model-to-tool / context standardization with schema discovery and bearer auth.
  - **A2A (Agent-to-Agent):** Horizontal delegation — service-to-service agent handoff (`booking-agent`) with agent cards, `X-Agent-Secret`, and `Idempotency-Key`.
- **Hierarchical Multi-Bot Orchestration (Supervisor Router → Specialist Subgraphs):** Why composing independently tested subgraphs behind a confidence-gated parent router beats a monolithic tool-soup graph (tool/prompt isolation, prompt caching, sticky `active_bot` + cross-subgraph `interrupt()` resumption, domain RBAC).

### 5. GenAI Evaluation & CI Release Gates
- **Your Classical ML Advantage:** Frame RAG retrieval eval (`Recall@k`, `MRR`, `nDCG@k`, BM25 vs. hybrid ablation) like information retrieval & ranking, and LLM generation eval (`Faithfulness`, `Groundedness`, `Context Precision`, `ToolCallAccuracy`, `TaskAdherence`) with calibrated LLM-as-judge rubrics.
- **Tooling Fluency:**
  - **RAGAS:** Retrieval + generation metrics for RAG pipelines (e.g., AI Tutor, Production RAG).
  - **Azure AI Evaluation SDK:** `GroundednessEvaluator`, `ToolCallAccuracyEvaluator`, `TaskAdherenceEvaluator`, `IndirectAttackEvaluator` + Foundry Eval Portal.
  - **DeepEval:** Pytest-native agentic/tool metrics (`ToolCorrectnessMetric`, `TaskCompletionMetric`, `GEval`, `HallucinationMetric`).
  - **Security / PII:** Promptfoo / PyRIT for prompt-injection red-teaming; Microsoft Presidio for PII masking.
- **Two-Tier CI Gate:** Fast deterministic pytest (fake LLM + fake embeddings) on every commit + scheduled/manual golden-set LLM-judge evals returning structured exit codes (`0` pass, `1` quality regression, `2` safety/PII breach, `3` infra/budget breach).

### 6. Cloud (Azure + AWS), Security & FinOps
- **Cross-Cloud Parity:** Know both Azure and AWS equivalents cold:
  - Container Apps ↔ ECS Fargate / EKS
  - Azure AI Foundry ↔ AWS Bedrock
  - Azure AI Search ↔ OpenSearch Serverless / Bedrock KB + pgvector RDS
  - Entra ID + UAMI ↔ IAM Roles + IRSA / Cognito
  - Key Vault ↔ Secrets Manager / KMS
  - App Insights / Log Analytics ↔ CloudWatch + X-Ray / OpenTelemetry
- **4 Production KPIs Every Senior Engineer Tracks:**
  1. **Quality:** Recall@k, Groundedness / Faithfulness, Task Completion rate.
  2. **Latency:** TTFT (Time to First Token), TPOT, End-to-End p50/p95.
  3. **Cost (FinOps):** Cost per resolved conversation (`$`/`₹`), prompt cache hit rate, model routing savings (`Haiku/4o-mini` vs. `Sonnet/4.1`).
  4. **Safety & Reliability:** Prompt-injection block rate, PII leak rate, 4xx/5xx & exception rate, DB pool saturation.

### 7. 45-Minute GenAI System Design Whiteboard Blueprint
When given an open-ended problem ("Design an enterprise Copilot / Multi-Agent Claims / FinOps Analyst"):
1. **Minutes 0–5 — Clarify & Frame:** Users, latency/TTFT SLA, accuracy vs. cost bar, compliance/PII/multi-tenancy constraints.
2. **Minutes 5–12 — Architecture & Contracts:** Ingestion pipeline (async/idempotent) + Online serving path (FastAPI SSE, LangGraph state/checkpointer, hybrid retrieval, tool/A2A boundaries).
3. **Minutes 12–22 — Deep Dive 1 (Retrieval & Grounding):** Chunking, filter-before-rank, hybrid BM25 + dense + RRF, citation verification.
4. **Minutes 22–32 — Deep Dive 2 (Agents, State & Correctness):** Deterministic vs. LLM boundary, HITL `interrupt()`, idempotency keys, bounded loops, prompt injection defense.
5. **Minutes 32–40 — Eval & Observability:** Offline golden set, RAGAS/Foundry/DeepEval metrics, CI exit gates, OTel traces (`request_id`, token cost, SSE error handling).
6. **Minutes 40–45 — Failure Modes & FinOps:** Provider 429/400 fallback, DB/cache stampede, prompt caching, model tiering, RBAC/Key Vault/Managed Identity.

---

## Section 3 — Project Seniority Bar Rubric (Trip Buddy + Capstones P2–P23)

Before marking any project "Interview-Ready", verify it satisfies all 6 gates:
1. **Non-trivial Real Architecture:** Stateful workflow, concurrency/idempotency, auth/tenant isolation, or hybrid retrieval (not a single-file wrapper).
2. **Written Design + Tradeoff ADR:** Clear `DESIGN.md` and ADR explaining *why* (e.g., why pgvector vs. managed search, why RRF, why HITL).
3. **Deterministic Unit & Contract Tests:** 100% offline-runnable `pytest` with fake LLM/embeddings proving invariants (`user_id` isolation, math determinism, tamper checks, retry/idempotency).
4. **Measured Numbers:** Latency (TTFT/p95), cost per run, and domain eval metrics (Recall@k, faithfulness, tool accuracy, or exact Decimal reconciliation).
5. **Failure-Mode Hardening:** Documented handling for restarts mid-flight, double-clicks, malformed LLM output, provider 400/429s, and prompt injection.
6. **At Least 1–2 Logged War Stories:** Every real debugging/deployment issue captured in Section 1/4 below as an interview story.

---

## Section 4 — Template for Future War Stories (`WS-NN`)

Append new issues here whenever we solve a tricky bug, cloud quirk, or architecture tradeoff:

```markdown
### WS-NN: <Short Problem Title>
- **Project & Phase:** <e.g., P03 NPS Analyst — Phase 2 / Live Eval>
- **Symptom:** <Exact error message, HTTP code, or unexpected behavior>
- **How We Diagnosed It:** <Portal blade / KQL query / unit test / log trace used>
- **Root Cause:** <Precise technical cause with file/line or infra setting>
- **Fix & Tradeoffs:** <What changed + why other options were rejected>
- **60-Second Interview Soundbite:**
  > "<Crisp STAR summary emphasizing senior engineering judgment>"
```
