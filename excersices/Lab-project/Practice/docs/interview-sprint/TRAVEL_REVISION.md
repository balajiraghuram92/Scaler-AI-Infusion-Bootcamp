# EPAM Senior / Lead AI Engineer: travel revision sheet

**Sat 12 Dec 2026 · face to face, Hyderabad.** Read this on the way and between rounds. Everything here matches what you settled in the mock sessions. Where something is still unconfirmed, it says **(unconfirmed)**: don't say it in the room unless it really happened.

---

## 0. Rules for the room (your top weak spots from the mocks)

1. **Answer the question asked, first sentence.** Don't start with the prepared story. If they ask "how did you chunk?", the first sentence is a chunk size.
2. **Lead with the claim and a number**, then the reason, then an example. *"One chunk per record, long ones split at about 850 tokens. Why: …"*
3. **No hedging.** Drop "I guess", "we try to", "basically", "like". Say "we did", "I built".
4. **No backstory first.** Don't open with 2023 history or the OCR POC unless asked.
5. **Architecture = components + data flow + why**, not a story. Name the services.
6. **45–90 seconds per answer.** Stop, and let them ask the follow-up.
7. **Never say "there were no evals".** Say "evaluation was mostly deterministic".
8. **No client names. No internal tool names.** Say "the legacy Mercurial server", "the CI team's portal", "the internal AI platform team".
9. If you don't know: *"I haven't used that in production. Here's how I'd approach it…"* Honest beats bluffing.

### Words to get right (slips caught in the mocks)
| Don't say | Say |
|---|---|
| React pipeline | **ReAct** (and it's a fixed graph, ReAct only inside the research agent / chatbot) |
| GPT 4.0 | **GPT-4o** |
| MMF | **MRR** |
| NDGCG | **nDCG** |
| Ragas metric "context relevance" | **context recall** |
| Atom counter | **attempt counter** |
| Clank / creative plugin | **Clang** / **tree-sitter** |
| HTTPX1 | **httpx** |
| Pandara | **ParadeDB** (`pg_search`) |
| "Median of two models" (localizer) | The judge was **GPT-4o only** |
| QPS (localizer score) | **quality score 1–5** |
| GPT-6 Terra | (doesn't exist: GPT-6 Sol, Luna, Astra) |
| "Single agent = LangChain serial" | "one model with all the tools" |
| "Production ready" | "**in production**" (with numbers) |

---

## 1. The four screening questions (from the recruiter's email)

### Q1. "Only POCs, or production-grade AI?"
> "Production. Two systems: a backport automation platform on Azure that handles about one to five thousand ports a day for an enterprise support engineering org, on a RAG platform that grew from an 18-engineer pilot to about 1,100 users; and a three-pass LLM quality pipeline for a localization platform, in production with linguists as the final authority. Production-grade to me means evaluated against a golden set, traced, access-controlled, with retries, human approval where it matters, and a cost per task we track."

### Q2. "Agentic and multi-agent experience? Use cases, your role?"
> "In a team of four I owned the AI side end to end: retrieval, the LangGraph flow, the agents and LLM steps. The backport flow is a LangGraph graph with a human-approval interrupt and Postgres checkpoints. Around it are three A2A agents: a research agent for live context, a Slack bot for status, and a shared Git PR agent that other flows also use. AI only where deterministic tools fail: cherry-pick and syntax-aware merge first, the LLM only on what's left, then CI decides pass or fail."

### Q3. "Enterprise frameworks and libraries?"
Group them:
- **Orchestration:** LangGraph (state, checkpoints, interrupts), LangChain (integrations), Microsoft Agent Framework (A2A agents), MCP Python SDK.
- **Serving:** FastAPI + Pydantic, httpx.
- **Data / retrieval:** PostgreSQL + pgvector (HNSW), `ts_rank` full text, BGE cross-encoder reranker.
- **Code understanding:** tree-sitter, Clang AST, Roslyn.
- **Models:** Azure OpenAI via Foundry; LiteLLM only for the CI coding harness.
- **Eval / observability:** RAGAS + own retrieval metrics, Langfuse + OpenTelemetry.
> "Why LangGraph over CrewAI or AutoGen: explicit state, branching on build results, bounded retries, a pause for human approval and checkpointed state."

### Q4. "Which clouds? Key orchestration services?"
> "Mainly Azure: Container Apps for the services and agents, Azure OpenAI through Foundry, Azure Database for PostgreSQL with pgvector, Key Vault, managed identity and Entra ID, GitHub Actions with Bicep, Langfuse and App Insights. On AWS, the CI team's EC2 build pool ran the git and build steps next to the cached repo, with IAM roles and SSM Parameter Store, and the harness used Claude on Bedrock through LiteLLM."

---

## 2. Project 1: backport automation + RAG platform (main story)

### 30-second opener
> "I built AI systems for an enterprise support engineering org on Azure: Python, FastAPI, LangGraph, Azure OpenAI and PostgreSQL with pgvector. After tracker, VCS and chat migrations, years of knowledge was stuck in search-only dumps. We turned it into an access-controlled RAG platform, a chatbot on top, and then a backport automation system that reuses the client's CI: deterministic tools first, the LLM only on conflicts, a human dashboard when automation can't finish. It handles about one to five thousand ports a day and saves two to three weeks per case in a typical two-month fix cycle."

### Numbers to quote
- 1,000–5,000 ports per day · 2–3 weeks saved per case (typical two-month fix cycle)
- Rollout: 18-engineer pilot → +40 → ~350 → **~1,100 users**
- Batches of up to **100 ports** merged into one trunk build
- Team of four; **you owned all the AI development**
- Timeline: R&D Oct 2023 → backport work Nov 2024 → beta Aug 2025 → pilot Nov 2025 → production Dec 2025 → engagement ended 15 Jun 2026, **support until 30 Nov 2026**

### Architecture (say it as components)
> "AI control plane on Azure; the coding work runs where the code and builds are. Orchestrate centrally, execute where the data is."

| Piece | Where |
|---|---|
| LangGraph orchestrator (FastAPI) | Azure Container Apps |
| Checkpointer + memory | Azure PostgreSQL: `PostgresSaver`, `PostgresStore` |
| Models | Azure OpenAI via Foundry, managed identity (GPT-4.1 / 4.1 mini; GPT-5 nano where as good) |
| LiteLLM | **Only** the CI coding harness (Azure, Bedrock Claude, Vertex) |
| RAG stores | PostgreSQL + pgvector, **separate store per source**, Entra ID gated |
| MCP servers | Retrieval, rename history, similar functions, live Jira / Slack |
| A2A agents | Research agent, Slack bot, shared Git PR agent |
| Execution | CI team's **AWS EC2 build pool** (repo cached there → no egress, fast) |
| Dashboard | Our own: React (CI team's framework) + FastAPI; links to the CI build page |
| Tracing | Langfuse (self-hosted) + OpenTelemetry |

**Why Container Apps, not AKS:** low concurrency, scale to zero, independent deploys per service, no cluster to run.

**How pieces talk:**
- **MCP** when the model chooses a tool.
- **Plain API call** when the graph decides (CI trigger, branch creation).
- **A2A** to delegate to an agent with its own lifecycle.
- **CI job lifecycle** for builds.

**Git PR agent:** gets **IDs, not content** (case ID, build ID, branch); reads build and test results from the shared read-only Postgres. The "CI passed" check is in code; the LLM only writes the PR description *(code-gated check unconfirmed)*.

**Dashboard + CI:** CI team's documented REST API wrapped as MCP tools (`get_build_status`, `get_build_logs`). Builds created by the bot account with an **idempotency key**. Failure → extract first compiler/test errors deterministically → LLM summarises only that excerpt.

### Retrieval (RAG)
- **Routing:** known bug ID → exact PostgreSQL lookup. Vague description → hybrid.
- **Hybrid:** `ts_rank` full text + pgvector cosine (HNSW) → **RRF** (Σ 1/(60 + rank)) → top 30 → **BGE cross-encoder** (`bge-reranker-base`) → top 5.
- **BM25:** tested via ParadeDB `pg_search`; after RRF + rerank, same results → kept `ts_rank`.
- **Metadata filters:** platform, version, module.
- **Chunking:** **one chunk per record** (ticket description, comment, Slack thread, PR description). Long records split at **~850 tokens (FogBugz) / ~1,250 (Jira)**, **120–150 overlap**, tuned on **Recall@5**. **Code is not embedded**: AST tools + exact git lookups.
- **Same-name functions:** compiler symbol ID (Clang USR, Roslyn symbol) + override graph, never by name.
- **Isolation:** separate stores + Entra ID, not query filters. *"A filter bug can't leak data that isn't in the same database."*
- **BGE hosting:** repurposed CI GPU machine (older Quadro, 8 GB) in Azure, FastAPI `/rerank`, model loaded once at startup, called by code (never the LLM), 1–2 s timeout, **fallback to RRF order**.
- **Freshness:** history embedded; live Jira via REST (JQL + key lookup) through own MCP tools. Slack: event-driven embedding **tried and reverted** (lagged, mostly chatter) → bi-weekly exports, incremental re-embed (key = channel + thread_ts, content hash, upsert) + live keyword search for fresh items.
- **Foundry IQ / Azure AI Search:** explored from Apr 2026, **not adopted** (Postgres + BGE already worked; one store, no extra cost).

### Evaluation (backport)
> "Retrieval and generation were scored separately because they fail for different reasons. The golden set came from real failures: after humans resolved a failed batch, we stored the culprit PR, the PR it broke and the context the agent should have retrieved. Retrieval: our own Recall@k, Precision@k, MRR and nDCG scripts, plus RAGAS. Generation: code is easy to judge: it must build and pass CI's before-and-after tests, including pixel tests for graphics fixes. We reported per category so a regression couldn't hide in an average."
- RAGAS metrics: **faithfulness, answer relevancy, context precision, context recall**. Judge: **GPT-4.1**.
- Self-preference pushback: *"The golden-set labels anchored it, and deterministic metrics ran alongside."*
- GPT-6 Luna / Sol upgrade during support **(unconfirmed: only if it happened)**.

### Bug-fix stage (honest)
> "Bug-fix automation was the next stage. Syntax trees were enough for backporting, where the fix exists, but not for a new bug, which needs relations across the codebase, so I was prototyping a code knowledge graph. The engagement ended before it was finished, so I won't claim results."

---

## 3. Project 2: localization platform + LLM quality pipeline

### 30-second opener
> "Industrial customers can't use runtime cloud sync, so translations must be built into a certified build. I built the editor integration in C# and, alone, the Python/FastAPI backend for push → translate → review → pull. In 2023 I added Azure Translator drafts for vendor post-editing, and in 2024 a three-pass LLM pipeline: Translator drafts, GPT-4o mini scores and corrects each string, GPT-4o re-scores everything in bulk through Azure OpenAI Batch. Linguists stayed the final authority. Velocity went up: each vendor team could take more clients."

### Pipeline
1. **Azure Translator** draft (placeholders masked, verified after).
2. **GPT-4o mini scan**: score 1–5 + issues + correction (the only pass that edits text).
3. **GPT-4o Batch judge**: score only, about half price, phases of 10k–50k words, every 30–60 min.
4. **Deterministic gate** first and always: placeholders match, tags balanced, source unchanged.
5. Dashboard groups by score; nothing marked done before the GPT-4o pass.

### "How did you know the judge was right?"
> "Linguists were the final authority. The dashboard had two columns: the judge's score and the linguist's final score with a comment. Where they disagreed, that's a false positive or negative, and those cases fed the golden set and the prompt. We didn't compute a formal agreement number; the way to formalise it is exact or ±1 agreement and Cohen's kappa per language pair."
- **Support-period upgrade:** GPT-4o → GPT-4.1 (judge), GPT-4o mini → GPT-4.1 mini (scan), **evaluated offline on the golden set first (shadow)**, then pushed to production.
- Timeline: main work to Jan 2025 → six-month support to ~Jul 2025.

---

## 4. Agentic AI & LangGraph

### LangGraph skeleton (say the 8 steps in order)
```python
from typing import TypedDict, Literal, Annotated
from langgraph.graph import StateGraph, START, END

class State(TypedDict):                        # 2. state
    message: str
    category: str
    reply: str

def classify(state: State) -> dict:            # 3. nodes return ONLY changed keys
    return {"category": "payment" if "refund" in state["message"] else "general"}
def payment(state): return {"reply": "payments"}
def general(state): return {"reply": "general help"}

def route(state) -> Literal["payment", "general"]:   # 4. router returns next node name
    return state["category"]

b = StateGraph(State)                          # 5. build
b.add_node("classify", classify); b.add_node("payment", payment); b.add_node("general", general)
b.add_edge(START, "classify")                  # 6. edges
b.add_conditional_edges("classify", route, {"payment": "payment", "general": "general"})
b.add_edge("payment", END); b.add_edge("general", END)
graph = b.compile(checkpointer=saver)          # 7. compile
graph.invoke({"message": "refund please"}, {"configurable": {"thread_id": "t1"}})   # 8. invoke
```
**One conditional edge with a mapping**; the edges to END are plain edges.

### Reducers
- Default: a node's return **overwrites** the key. A reducer **merges**.
- `messages: Annotated[list, add_messages]` · `findings: Annotated[list, operator.add]`.
- **Required for parallel nodes** writing the same key (otherwise `InvalidUpdateError`).

### Human-in-the-loop
- `interrupt(payload)` pauses; **needs a checkpointer**; state saved under `thread_id` (survives restarts, can wait days).
- Resume: `graph.invoke(Command(resume={"approved": True}), config)`; `interrupt()` **returns that value**.
- **On resume the node re-runs from the top**: no side effects (DB writes, API calls, LLM calls) above `interrupt()`. Put them after it or in the next node, idempotent.
- Example: before merging to a release branch, the dashboard's Accept button resumes the graph.

### Memory
| | Short-term | Long-term |
|---|---|---|
| What | This conversation / run | Across threads: preferences, facts |
| LangGraph | **Checkpointer** (`MemorySaver` → `PostgresSaver`), keyed by `thread_id` | **Store** (`InMemoryStore` → `PostgresStore`), namespace like `("prefs", user_id)` |
| Watch out | Context window: **trim or summarise** old messages | Semantic search via `index={"embed": …, "dims": …}`; `user_id` from auth, never from the LLM |

### MCP vs function calling
- **Function calling** = a model capability: the model outputs "call tool X with args"; your code runs it.
- **MCP** = an open **client–server protocol** (JSON-RPC over stdio or streamable HTTP) exposing **tools, resources, prompts**; discovered at runtime (`tools/list`). It **still uses function calling** underneath.
- **Build an MCP server when several clients reuse the same tools** (chatbot + graph + harness used the same retrieval / rename-history / Jira tools): one interface, deployed, secured and audited once, any model. One app with two tools → define in code.

### A2A (agent-to-agent)
- Delegate a **task** to another agent with its own lifecycle. **Agent card** (capabilities, endpoint, auth), JSON-RPC over **HTTPS**, **SSE** streaming for progress, async with callback / timeout. Not WebSockets; encryption comes from TLS.
- MCP = agent ↔ tools. A2A = agent ↔ agent.

### Loop guards (you scored 5/5 here)
1. Recursion limit (25) / step cap
2. Attempt counter → human at 3 (persisted in state / Postgres)
3. Wall-clock timeout (`asyncio.wait_for`, 300 s)
4. Duplicate-call detection: set of (tool name + args hash) → return cached result or tell the model "already tried"
5. Deterministic exit: CI status decides, not the model's opinion
6. Token / cost budget

### Single vs multi-agent
- Split when: **too many tools / too much context** degrades tool choice; **separate permissions** (read-only research vs PR writer); **different models per task**; a component **other flows reuse and scale independently** (Git PR agent); parallel independent work.
- Costs: more LLM calls, harder debugging, coordination timeouts, more failure points.
- **Rule:** *"Start single, split on evidence."*

### ReAct vs fixed graph
- **ReAct:** the model loops Thought → Action (tool) → Observation until done. Flexible, less predictable. Used inside the research agent and chatbot.
- **Fixed graph:** code decides the route (backport flow: cherry-pick → merge → LLM on conflicts → build → human). Predictable, testable, auditable.
- *"Graph for the process, ReAct inside a node where the path isn't known in advance."*

### Orchestration patterns
- **Supervisor:** one router agent delegates to specialists. **Hierarchical:** supervisors of supervisors. **Sequential pipeline.** **Parallel fan-out / fan-in** (`Send` API or parallel edges + reducer). **Handoffs** (agent passes control).

---

## 5. Advanced RAG

### Chunking
- **Structure-aware first:** by record, heading or section; then size limits with overlap (10–15%).
- **Parent–child:** retrieve small chunks, return the parent section for context.
- Add **metadata** (source, date, version, IDs) for filters.
- **Tables / figures / code:** layout parsing; keep tables whole; don't embed code as plain text.
- **Tune size on Recall@k**, per source.
- **600-page book question:** split by table of contents / headings, small chunks + parent section, chapter metadata, chapter summaries for broad questions, hybrid + rerank.

### Embeddings
- Dense vectors; cosine similarity. Pick by: language, domain, dimensions (cost / speed vs quality), max input length.
- Examples: `text-embedding-3-small/large` (Azure OpenAI), BGE / E5 (open source).
- **Changing the embedding model = re-embed everything** (different vector spaces). Version the index.
- **Index:** HNSW (fast, more memory, good recall) vs IVFFlat (less memory, needs training, lower recall). pgvector supports both.

### Hybrid search + RRF
- Keyword (BM25 / `ts_rank`) catches **exact tokens**: IDs, error codes, names. Vectors catch **meaning / paraphrase**.
- **RRF:** score = Σ 1/(60 + rank) across lists. No weight tuning; rewards agreement. A fusion step, not a reranker.
- `ts_rank` = term frequency; **BM25** adds IDF (rare tokens score high), length normalisation, term-frequency saturation.

### Reranking
- **Bi-encoder** (embeddings) encodes query and document separately → fast, approximate.
- **Cross-encoder** reads query + document together → much better ranking, slower → only on the top 20–50.
- Options: self-hosted BGE (cheap at volume, you run it) · Cohere Rerank (managed API, per-search price) · Azure AI Search semantic ranker (built into AI Search). Prices change: verify live.

### Advanced patterns
- **Query rewriting / multi-query / HyDE** (generate a hypothetical answer, embed that).
- **Agentic RAG:** the agent decides whether to retrieve, grades relevance, retries with a rewritten query, falls back to web / live tools.
- **GraphRAG / knowledge graph** for relationships (your bug-fix prototype idea).
- **Prompt injection via retrieved data:** put retrieved text in a delimited context block, never in the system prompt; instruct the model to treat it as data.

---

## 6. AI evaluation & observability

### Retrieval metrics: worked example
Correct chunks = **{A, C}**. Retrieved = **[B, A, D, C, E]**.
- **Recall@3** = relevant found in top 3 / all relevant = **1/2** (only A)
- **Precision@3** = relevant in top 3 / 3 = **1/3**
- **MRR** = 1 / rank of first relevant = **1/2** (A at rank 2)
- **Recall@5** = 2/2 = 1.0
- **nDCG:** rewards relevant items ranked higher, with a log discount by position; normalised by the ideal ordering (0–1).
- **Hit rate@k:** did at least one relevant item appear in the top k.

### Generation metrics
- **Faithfulness / groundedness:** every claim supported by the retrieved context (hallucination check).
- **Answer relevancy:** answers the question asked.
- **Correctness vs reference** (golden answer) · **citation validity**.
- **Task-specific deterministic checks** beat judges: builds, tests, schema validation, placeholder checks.

### RAGAS
| Metric | Measures |
|---|---|
| Context precision | Relevant chunks ranked near the top |
| Context recall | Retrieval found everything needed (needs a reference) |
| Faithfulness | Answer claims supported by context |
| Answer relevancy | Answer addresses the question |
Uses an LLM judge + embeddings you plug in. Scores are LLM-judged, so noisy → keep deterministic metrics alongside.

### Golden set
- From **real cases**: production failures, human-resolved tickets, linguist corrections. 50–200 to start, grow it from every failure.
- Label expected chunks / answers; **stratify by category**; report per category.
- Version it; never tune prompts on the test split only (keep a holdout).

### LLM-as-judge: making it trustworthy
- Clear **rubric** with anchored scores, ask for reasoning then score, output JSON.
- **Calibrate against humans:** agreement (exact / ±1), Cohen's kappa, per segment.
- Biases: position, verbosity, **self-preference** (use a different model family or anchor with labels).
- Use the judge only where no deterministic check exists.

### Offline vs online
- **Offline:** golden set in CI on every prompt / model change → **release gate** (fail the build below threshold).
- **Online:** sample production traffic, user feedback (thumbs, edits, linguist corrections), drift, cost, latency.
- **Shadow evaluation:** new model runs on real traffic, output not shown (how GPT-4.1 was tested).

### Observability
- **Tracing:** a span per graph node, LLM call and tool call: inputs, outputs, tokens, cost, latency, errors. Langfuse (self-hosted) / LangSmith / OpenTelemetry → App Insights.
- **Dashboards:** p50 / p95 latency, time to first token, error and retry rate, cost per task, tokens per request, eval scores over time.
- **Alerts:** error spikes, cost spikes, quality drop.
- Redact PII before logging prompts.

---

## 7. Python (AI-engineering flavour)

### Concepts (one line each)
- **Mutable default** (`def f(x=[])`): created once at definition and shared across calls → use `None` and create inside.
- **`is` vs `==`:** identity vs equality. Use `is` only for `None`. Small ints / interned strings make `is` look like it works.
- **Decorator:** function that wraps a function to add behaviour; with an argument it's 3 layers (`retry(n)` → `decorator(func)` → `wrapper(*args, **kwargs)`); use `functools.wraps`.
- **Generator:** `yield`, lazy, constant memory, single pass; `(x for x in …)`; streaming LLM tokens over SSE.
- **GIL:** in CPython one thread runs Python bytecode at a time. Threads → I/O (GIL released while waiting). Processes → CPU work. asyncio → many concurrent I/O waits on one thread. Never CPU work inside async.
- **Blocking call in `async def` FastAPI:** blocks the event loop for everyone. Fix: async library (httpx, asyncpg), or plain `def` endpoint (thread pool), or `await asyncio.to_thread(...)`.
- **dataclass vs Pydantic:** Pydantic validates + coerces + serialises (JSON schema) → boundaries (API, LLM output, config). dataclass → internal data.
- **Context manager:** guarantees cleanup even on exceptions (`__enter__/__exit__`, `@contextmanager`). FastAPI lifespan runs **once per app** (before `yield` = startup, after = shutdown); per-request cleanup = dependency with `yield`.
- **`*args, **kwargs`**, **list vs tuple** (mutable vs immutable, hashable), **dict / set O(1) lookup**, **shallow vs deep copy**, **`__slots__`**, **type hints + `Protocol`**, **`lru_cache`**.

### Async fan-out with timeouts
```python
async def fan_out(q):
    results = await asyncio.gather(
        asyncio.wait_for(llm_a(q), 10),
        asyncio.wait_for(llm_b(q), 10),
        asyncio.wait_for(tool_c(q), 10),
        return_exceptions=True,          # one failure doesn't lose the others
    )
    return [r for r in results if not isinstance(r, BaseException)]
```
Limit concurrency with `asyncio.Semaphore(n)`. `TaskGroup` cancels siblings on the first failure (the opposite of what you want here).

### FastAPI endpoint: 45-second version
> "Pydantic model with constraints, so bad input is a 422 before my code runs. One shared httpx client from the lifespan, with an explicit timeout. Retry only transient failures (timeouts, 5xx, 429) with exponential backoff, and only if the call is idempotent or carries an idempotency key. Errors: 400 business-rule violation, 404 not found, 502 downstream returned garbage, 504 downstream timed out, 503 overloaded or downstream rate-limited us (with Retry-After), 429 only when our own limiter limits the caller, 500 our bug, logged with a request ID, never leaked."

### Retry decorator
```python
def retry(attempts=3, delay=0.5):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for i in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except (TimeoutError, ConnectionError):
                    if i == attempts: raise
                    time.sleep(delay * 2 ** (i - 1))
        return wrapper
    return decorator
```

### Coding problems (round done, but cheap insurance)
```python
def dedupe(xs):  return list(dict.fromkeys(xs))                 # keeps order, O(n)
def freq(s):     return Counter(s)                              # from collections
def first_unique(s):
    c = Counter(s); return next((ch for ch in s if c[ch] == 1), None)
def two_sum(nums, t):
    seen = {}
    for i, n in enumerate(nums):
        if t - n in seen: return [seen[t - n], i]
        seen[n] = i
def is_pal(s):   s = [c.lower() for c in s if c.isalnum()]; return s == s[::-1]
def anagram(a, b): return Counter(a) == Counter(b)
```
Always say: approach → complexity (time / space) → edge cases (empty, one item, duplicates, case, Unicode).

---

## 8. LLM & GenAI fundamentals

- **Tokens:** pieces of words (~4 characters of English per token). Billing, limits and latency are all in tokens.
- **Self-attention:** every token looks at every other token and weighs how relevant each is, so meaning depends on context ("bank" of a river vs money). Query · Key → weights → weighted sum of Values. Cost grows with the square of the sequence length.
- **KV cache:** during generation, keys and values of earlier tokens are stored, so each new token only computes its own → much faster decoding; costs GPU memory. (**Prompt caching** at the API level reuses a repeated prefix → cheaper and faster: put stable system prompt / tools first.)
- **Decoder-only transformer** predicts the next token. Prefill (reads the prompt, parallel) vs decode (one token at a time) → time to first token vs tokens per second.
- **Temperature:** randomness of sampling. 0 for extraction / classification / judges; higher for creative text. **Top-p:** sample from the smallest set covering p probability.
- **Context window:** max tokens in + out. Long context ≠ good retrieval: "lost in the middle". RAG for large or changing knowledge.
- **Hallucination:** fluent but unsupported output. Mitigate: grounding (RAG), citations, structured output, faithfulness checks, "say you don't know", lower temperature.
- **Prompting:** clear role + task + constraints + examples (few-shot) + output format; chain-of-thought for reasoning; structured output (JSON schema / Pydantic).
- **RAG vs fine-tuning:** RAG for **knowledge** (fresh, citable, access-controlled). Fine-tuning for **behaviour / format / style** or a small cheap model on a narrow task. Often both.
- **Fine-tuning types:** full, **LoRA / QLoRA** (small adapters, cheap), instruction tuning, RLHF / DPO for preferences.
- **Model choice:** small model for routing / scanning, strong model for reasoning / judging; route by task; measure cost per task.
- **Cost levers:** smaller models where the golden set says they're as good, Batch API (~50% off), prompt caching, shorter prompts, fewer retrieved chunks, caching answers.
- **Structured output / function calling:** schema-constrained JSON; validate with Pydantic; retry on failure.

---

## 9. Security, RBAC & AI governance

- **Identity:** Entra ID sign-in (users), **managed identity** for services (no keys in code), secrets in **Key Vault**, referenced from Container Apps. AWS equivalent: IAM roles + SSM Parameter Store / Secrets Manager.
- **Azure RBAC** = who (identity) + role (permissions) + scope (subscription / resource group / resource). Least privilege. AWS IAM policies are the equivalent.
- **Data isolation:** separate stores per access boundary; `user_id` / tenant from the authenticated request, never from the LLM; filter every query.
- **Prompt injection:** direct (user) and **indirect** (retrieved docs, tool output). Defences: treat retrieved text as data in a delimited block, least-privilege tools, allow-lists, human approval for side effects, output validation, Azure AI Content Safety / Prompt Shields.
- **Tool safety:** read-only by default; writes behind code checks and HITL; idempotency keys; scoped tokens.
- **PII:** detect and redact before logging or sending (Presidio / Azure AI Language PII); data residency (EU regions); no training on customer data.
- **Network:** private endpoints / VNet, no public IPs for internal services, NSGs.
- **Governance:** audit logs of who asked what and which tools ran, model and prompt versioning, eval gates before release, model cards / documentation, Responsible AI principles (fairness, reliability, privacy, transparency, accountability), human oversight for high-impact decisions. EU AI Act: risk-based obligations.

---

## 10. CI/CD, MLOps & AI SDLC (skipped in the mock: read this)

- **CI (GitHub Actions):** on each PR: lint, unit tests with a fake LLM, build Docker image, push to registry (ACR / ECR), deploy with Bicep / Terraform. **OIDC** login, no stored cloud secrets.
- **Eval gate:** run the golden set in CI on every prompt / model change; **fail the build** below threshold. Small fast set per PR, full set nightly / before release.
- **Version everything:** prompts, model deployment names, configs, the golden set. Pin model versions.
- **Deployment strategies:** **blue-green** (two environments, switch traffic), **canary** (5–10% of traffic first, watch metrics, then roll out), **shadow** (run, don't show), **rollback** instantly. Container Apps revisions support traffic splitting.
- **MLOps / LLMOps:** experiment tracking (MLflow: params, metrics, artifacts), model registry, monitoring drift / quality / cost / latency, feedback loop into the golden set, retraining or re-prompting triggers.
- **AI SDLC:** coding assistants (Copilot / Claude Code / Codex) for code and tests, a human reviews every diff, shared agent rules file, evals stay human-owned, never paste secrets.
- **Docker:** image = app + dependencies (layers, multi-stage builds to keep it small); container = running image. **Kubernetes:** pod (containers), deployment (replicas, rolling updates), service (stable address), ingress (HTTP entry), ConfigMap / Secret, HPA (autoscaling). **AKS / EKS** = managed Kubernetes; **Container Apps / ECS Fargate** = serverless containers.

---

## 11. Classical ML fundamentals (skipped in the mock: read this)

- **Supervised** (labelled: regression, classification) vs **unsupervised** (clustering, dimensionality reduction) vs **reinforcement** (reward).
- **Algorithms:** linear regression · logistic regression (classification, probabilities) · decision trees · **random forest** (bagging many trees, reduces variance) · **gradient boosting** (XGBoost / LightGBM: trees fixing previous errors, strong on tabular data) · k-NN · SVM · **k-means** (clustering) · **PCA** (reduce dimensions).
- **Bias–variance:** underfitting (high bias, too simple) vs overfitting (high variance, memorises training data). Fix overfitting: more data, regularisation (L1 = sparse, L2 = small weights), simpler model, dropout, early stopping, cross-validation.
- **Train / validation / test split**; **k-fold cross-validation**; never tune on the test set; avoid **data leakage** (future info or target in features).
- **Classification metrics:** accuracy (misleading when imbalanced) · **precision** = TP / (TP + FP) (of what I flagged, how many right) · **recall** = TP / (TP + FN) (of all real positives, how many found) · **F1** (harmonic mean) · **ROC-AUC** · confusion matrix. Fraud / medical → recall matters; spam → precision.
- **Regression metrics:** MAE, MSE / RMSE, R².
- **Imbalanced data:** class weights, resampling (SMOTE), threshold tuning, use precision / recall / PR-AUC not accuracy.
- **Feature engineering:** scaling (standardise for distance-based / linear models), one-hot encoding, handling missing values.
- **Gradient descent:** iteratively adjust weights against the gradient of the loss; learning rate.
- **Neural nets → transformers:** layers of weighted sums + non-linearities, trained by backpropagation; transformers use attention.

---

## 12. AWS mapping & enterprise platforms (one line each)

| Azure (what you used) | AWS |
|---|---|
| Azure OpenAI / Foundry | **Bedrock** (managed foundation models incl. Claude) |
| Foundry Agent Service | **Bedrock AgentCore** (runtime, memory, identity, gateway, observability for agents) |
| Container Apps | **ECS on Fargate** (serverless containers) / App Runner |
| AKS | **EKS** (managed Kubernetes) |
| ACR | **ECR** (container registry) |
| API Management | **API Gateway** (auth, throttling, routing in front of APIs) |
| Azure PostgreSQL + pgvector | **RDS / Aurora PostgreSQL** + pgvector |
| Azure AI Search | **OpenSearch** / Bedrock Knowledge Bases |
| Key Vault | **Secrets Manager** / SSM Parameter Store |
| Managed identity + RBAC | **IAM roles + policies** |
| App Insights / Monitor | **CloudWatch** / X-Ray |
| Functions | **Lambda** |
| Entra ID | IAM Identity Center / Cognito (app users) |

- **Agent Bricks** (Databricks): build and auto-optimise agents on your lakehouse data, with built-in evals.
- **AgentCore** (AWS): production runtime + memory + identity + tool gateway for agents built with any framework.
- **Foundry** (Azure AI Foundry / Microsoft Foundry): model catalog, Agent Service, evaluations, content safety, Foundry IQ (managed knowledge / retrieval).
- **Snowflake Cortex:** LLM functions and search (Cortex Search, Cortex Analyst) inside Snowflake, next to the data.
> Honest line: *"I've built on Azure Foundry in production; the AWS equivalents map closely: Bedrock for models, AgentCore for agent runtime, ECS / EKS for containers. Our harness already used Claude on Bedrock."*

---

## 13. Architecture lifecycle (the recruiter's frame)

**Business requirement → Architecture → Model / RAG → Security → Evaluation → CI/CD → Deployment → Monitoring → Continuous improvement**

Walk any design question in this order (≈ 1 minute per step for a 10-minute design):
1. **Requirement:** users, volume, latency / cost targets, success metric, what "done" means. Ask clarifying questions.
2. **Architecture:** components + data flow; orchestrator (LangGraph), APIs (FastAPI), stores (Postgres + pgvector), where it runs (Container Apps / ECS).
3. **Model / RAG:** model per task, chunking, hybrid + rerank, tools via MCP, agents only where needed.
4. **Security:** Entra ID / IAM, managed identity, Key Vault, per-tenant isolation, prompt-injection defences, PII.
5. **Evaluation:** golden set from real cases, retrieval + generation metrics, judge calibrated to humans.
6. **CI/CD:** tests with fake LLM, eval gate, Docker → registry → IaC.
7. **Deployment:** canary / shadow, rollback, scale to zero / autoscaling.
8. **Monitoring:** traces (Langfuse / OTel), p95 latency, cost per task, quality sampling, alerts.
9. **Continuous improvement:** failures → golden set → prompt / model / retrieval changes → re-evaluate.

Use the **backport system** as your worked example for every step.

---

## 14. Scalability, reliability & cost (quick answers)

- **Scale:** stateless services + autoscaling (KEDA rules on Container Apps), queue for bursts, Batch API for non-urgent work, connection pooling, cache embeddings / answers.
- **Reliability:** timeouts everywhere, retries with backoff on transient errors only, idempotency keys, checkpoints (resume after crash), circuit breaker, fallback (reranker → RRF order; strong model → smaller model), graceful degradation.
- **Rate limits:** token-per-minute quotas → spread across deployments / regions, queue + backoff, provisioned throughput for steady load.
- **Cost:** cost per task as a tracked metric; model routing; Batch; prompt caching; trim context; scale to zero.

---

## 15. Questions to ask them (end of each round)

- "What does the first 90 days look like for this role, and what would success be?"
- "Are your GenAI systems mostly in production or still in pilots? What's the biggest blocker to production?"
- "How do teams evaluate LLM quality today: golden sets, judges, human review?"
- "Which cloud and agent stack do client projects use most: Azure Foundry, Bedrock, Databricks?"
- "How is the team structured: how many engineers, and who owns evaluation and MLOps?"

---

**Last reminder:** claim → number → why → example. Stop at 90 seconds. You know this material.
