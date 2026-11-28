# P12: Agentic RAG for finance compliance (system design)

Status: code written, **not run**. Harbour Bank, every policy, every name and every figure in this project is fictional.

Course line: "Where plain retrieval breaks on long filings and policies. Route, split hard questions and search again when evidence is weak. Check answers with the RAG triad before you trust them. One compliance question answered eight ways, one per agentic RAG pattern."

---

## 0. Scope from the site page

Source: `balajiraghuram92.github.io/AWS-Capstone/finance-part-6-agentic-rag/index.html` (Section 10, Agentic RAG, with its LlamaIndex lab, data pack, simulations, quiz and 12 interview questions). Fix pass of 27 Nov 2026. Every item on the page has a row. **Covered** means existing code, **Added** means new code or docs in this pass, **Designed** means a design and stage row with the code not written (it needs live Azure or a labelled set), and **Out of scope** gives the reason.

| # | Site deliverable (page section) | Where we cover it | Status |
|---|---|---|---|
| 1 | Three agentic patterns: routing, decomposition, self-correcting agent (overview) | Pattern 2 (`app/patterns/routing.py`), pattern 4 (`multihop.py`), pattern 9 (`tool_agent.py`) | Covered (2, 4); Added (9) |
| 2 | Eight ways to answer one question, side by side (lab) | Naive = pattern 1; router = 2; subq = 4; agent = 9; hybrid = the retriever used by every pattern; rerank and hybrid_rerank = 10; evaluate = P7 triad. CLI prints all rows (`app/cli.py`) | Added (9, 10); Covered (rest) |
| 3 | Eight simulations to click through | Browser UI. This project is a CLI with no UI | Out of scope: UI |
| 4 | 12 interview questions with model answers | STAGES appendix maps each to a stage, with hints in `<details>` | Added (docs) |
| 5 | The quick-ratio worked example (498.0 - 119.8) / 307.4 = 1.23, and current ratio 1.62 | `app/tools/finance_math.py`, `tests/test_finance_math.py` | Added |
| 6 | Data pack: Acme 10-K excerpt, Q3 call transcript, bank risk policy v3.2 | `tests/fixtures/acme/` (three files with front matter), `tests/test_site_corpus.py` | Added |
| 7 | Failure mode: wrong source (one blended index) | Routing by domain (pattern 2) and per-domain search (pattern 9) | Covered |
| 8 | Failure mode: multi-part questions | Decomposition (pattern 4) | Covered |
| 9 | Failure mode: no sufficiency check | Grader and retry (pattern 5); the agent's evidence check (pattern 9) | Covered (5); Added (9) |
| 10 | Failure mode: no other tools (arithmetic) | `calculate` action in pattern 9, Decimal maths in `finance_math.py` | Added |
| 11 | Top-k lottery simulation ("just raise k" is not a fix) | Interactive. The claim is argued in DESIGN section 4 (D11) | Out of scope: UI |
| 12 | "Why not a bigger context window?" interview answer | STAGES appendix (interview) | Added (docs) |
| 13 | LLMSingleSelector: the LLM writes JSON, LlamaIndex parses it | Pattern 2 with `RouteDecision` (ADR-006 for JSON) | Covered |
| 14 | PydanticSingleSelector, PydanticMultiSelector (function calling) | Needs provider tool calling, which the offline path does not use (ADR-006) | Out of scope: replaced by JSON |
| 15 | Routing checked on 30 to 50 labelled questions | Labelled set in P10 stage 10.1 | Designed |
| 16 | SubQuestionQueryEngine: sub-questions run concurrently | Pattern 4 runs hops in order, so the offline tests are deterministic | Out of scope: performance, not behaviour |
| 17 | Dependent multi-hop questions cannot be planned up front | Pattern 9 interleaves retrieval and reasoning | Added (9) |
| 18 | Self-ask and IRCoT (named for interviews) | Research methods, optional on the site | Out of scope: research |
| 19 | Self-correcting agent: tools, step cap, system prompt, trajectory | `app/patterns/tool_agent.py`, `agent_tools.py`, `AGENT_MAX_STEPS = 8` in config | Added (9) |
| 20 | Guardrail: cite every figure | Citation gate (`find_unknown_citations`) and figure gate (`figures.py`) | Covered (citations); Added (figures) |
| 21 | Guardrail: cap steps; at the cap, write the best answer and say it is incomplete | Cap is enforced. At the cap (27 Nov) the agent writes one answer from its evidence, labelled `INCOMPLETE:`, only when every figure passes the figure gate; otherwise it abstains (ADR-004) | Aligned with site, with the figure gate as the condition |
| 22 | Guardrail: fail safe, "insufficient evidence" | `ABSTAIN_TOKEN` in every pattern | Covered |
| 23 | Guardrail: log the trajectory | `Result.steps` in every pattern | Covered |
| 24 | Research names: Self-RAG, CRAG, FLARE | CRAG = pattern 6 (grade, then web fallback). Self-RAG needs a model trained on reflection tokens; FLARE needs token probabilities the Azure chat path here does not expose | Covered (CRAG); Out of scope (Self-RAG, FLARE) |
| 25 | Pattern race table and the decision ladder (router, decomposition, agent) | DESIGN section 4 (D11) and section 11 cost table | Added (docs) |
| 26 | Recall and precision as the two goals of retrieval | Hybrid pool (recall) and reranker (precision), patterns 9 and 10 | Covered (P1); Added (10) |
| 27 | Dense (embedding) search versus sparse (BM25) | `app/retrieval/store.py` vector search and `bm25.py` | Covered |
| 28 | BM25 from scratch: k1, b, idf, length normalisation | `app/retrieval/bm25.py` | Covered |
| 29 | Decimal numbers kept whole in tokens ("1.18") | `bm25.py` regex, `test_retrieval.py::test_decimal_numbers_stay_one_token` | Added |
| 30 | RRF with k = 60, rank starts at 0, 1/60 for first place | `app/retrieval/hybrid.py`, `test_retrieval.py::test_rank_starts_at_zero...` | Added (fixed from rank 1) |
| 31 | Hybrid settings: num_queries = 1, reciprocal rerank | One query, RRF (the whole retriever) | Covered |
| 32 | RAG-Fusion (num_queries above 1, LLM paraphrases) | Extra model calls; the site says keep it at 1 unless recall needs it | Out of scope: cost |
| 33 | Graph RAG for relationship questions | Not needed for this corpus; the site says reach for it only when relationships are common | Out of scope: not needed |
| 34 | Three rerankers: bi-encoder, cross-encoder, LLM reranker | Bi-encoder = the embedding search (covered). LLM reranker = `app/retrieval/rerank.py`. Cross-encoder = `app/retrieval/reranker.py` (27 Nov): a `Reranker` interface with a `CrossEncoderReranker` that takes any scorer; tests use a fake scorer. The live local model is not run | Covered (bi); Added (LLM); Interface covered (cross, live model open) |
| 35 | LLMRerank: batch, score, parse, keep top_n | `rerank.py`: `RERANK_BATCH = 10`, JSON scores, sort, `top_n` | Added |
| 36 | Rerank demo: top 6 chunks, keep the best 2 | Pattern 10 with `RERANK_POOL = 6`, `RERANK_TOP_N = 2` | Added |
| 37 | Hybrid plus rerank as the production default | Pattern 10 = hybrid pool then rerank | Added |
| 38 | Interview: what to try in order when the right chunk is missing | STAGES appendix (interview) | Added (docs) |
| 39 | RAG triad: context relevancy, answer relevancy, faithfulness | P7 judges (`app/evaluation/triad.py`) | Covered |
| 40 | Faithfulness claim by claim (supported ÷ total) | `app/evaluation/claims.py` | Added |
| 41 | Faithfulness 1.0 for finance (every figure supported) | Figure gate (deterministic, gating). Claim score reported, not gating until P10 | Added (partial, ADR-007) |
| 42 | Judge scales: LlamaIndex 0 to 2 and 0 to 4, normalised | Our judges return 0 to 1 directly | Out of scope: library detail |
| 43 | LlamaIndex evaluator classes | Replaced by our judges (ADR-005) | Out of scope: swap, ADR-005 |
| 44 | The judge is a model too: pin it, calibrate on human grades | Open question 1 (section 12) and calibration in P10 stage 10.2 | Designed |
| 45 | Lab setup: LlamaIndex, Anthropic and OpenAI keys | Azure Haiku and Azure OpenAI through `llminfo.py` (ADR-005) | Out of scope: swap, ADR-005 |
| 46 | Lab steps 1 to 13 (setup, indexes, router, subq, agent, hybrid, rerank, evaluate, run) | Mapped in rows 2 and 19 to 41. Run a single pattern with `python -m app.cli --only NAME` | Covered (CLI) |
| 47 | Three documents as the lab's data | `tests/fixtures/acme/` | Added |
| 48 | Side-by-side table of answers, with the chunks each one used | CLI prints each pattern's answer, figures in no context, and cost. `Result.contexts` holds the chunks | Covered |
| 49 | Reading the results: naive half answer, router right verdict but wrong reason, and so on | Structure is tested offline (routing scope, two sources, the 1.25 covenant caught by the figure gate). The quality reading needs live runs | Added (structure); Designed (quality) |
| 50 | From lab to production: fresh documents, incremental indexing, versions | Production ingestion. Not in this learning slice | Out of scope: production |
| 51 | Metadata filters (ticker, period, document type) | Domain filter on every search (`store.py`). Period is text, not a filter | Covered (domain); Out of scope (period filter) |
| 52 | Entitlements and information barriers (MNPI) | No users in this project. Section 7 says what changes if it has users | Out of scope: no users |
| 53 | Conflicting sources: written hierarchy (10-K controls, quarterly figures are checked) | Policy 2.4 is in the corpus and in the agent prompt. A labelled conflict case is in P10 | Designed (P10) |
| 54 | Citations a reviewer can click (document, page, period) | Citation ids are chunk ids mapped to documents. Clickable links need a UI | Out of scope: UI |
| 55 | Cost and latency: route easy questions, cap steps, cheap reranker | Cost in Decimal (`cost.py`), cap check, step cap, and rerank is a cheap listwise call | Added |
| 56 | Evaluation on every change: labelled set, routing accuracy, triad, must-refuse cases | P10 labelled set (20 answerable, 5 unanswerable) | Designed |
| 57 | Quiz: ten questions with answers | STAGES appendix (quiz), each question mapped to a stage | Added (docs) |
| 58 | Disclaimer: fictional Acme, Future with Shivank Bank, policy | Fixture notes in `tests/fixtures/acme/` | Covered |

**Count:** 58 rows. Under each row's first status: Covered 19, Added 21, Aligned 1 (row 21), Designed 4, Out of scope 13 (58 rows in total). Rows 1, 2, 9, 19 (and others) mix statuses, as the table shows; the first status is the main one.

**Swaps and decisions:** Azure and LangChain instead of LlamaIndex, Claude direct and OpenAI keys (row 45, ADR-005). JSON actions instead of provider tool calling (row 14, ADR-006). The figure gate and Decimal cost (rows 41 and 55, ADR-007).

---

## 1. Problem framing

- **The ask:** a compliance analyst asks one question that spans several policies: "How fast must an alert be closed, who gets a confirmed case, and how long is the record kept?" Plain RAG fetches one policy, mixes two, or answers from memory when the text is spread out.
- **Who asks:** compliance analysts and operations staff at a fictional bank. Long filings and policy sets are the real target; this project uses eight short fictional policies so the logic can be tested offline.
- **A good result:** each part of the question is answered with a citation to a chunk id (`[trade-surveillance-policy#1]`). When the policies do not say, the answer is an explicit `INSUFFICIENT_EVIDENCE`, not a guess. Each answer carries a RAG triad score that says when to trust it.
- **Why eight patterns:** the same question, the same retriever and the same `Result` shape, so the cost of each pattern (model calls, searches, web calls) and its behaviour can be compared directly.

## 2. Requirements

**Functional**

- F1. Split each policy into chunks with stable ids `<doc_id>#<n>`. Front matter gives each policy a `domain`.
- F2. Hybrid retrieval: BM25 (keywords) plus cosine (vectors), fused with reciprocal rank fusion (RRF), behind a `ChunkStore` interface. In-memory now; pgvector is a later phase.
- F3. Ten patterns (1 to 8 as taught, 9 the tool agent, 10 hybrid then rerank). Each has `answer(question, retriever, model)` and returns the same `Result`. Pattern 6 also takes an optional web tool.
- F4. Every answer cites chunk ids in the form `[doc#n]` or `[web:n]`, or abstains with `INSUFFICIENT_EVIDENCE`. Every cited id must be a chunk id in the retrieved context. Code checks this, and a failed check fails the verdict.
- F5. Every loop has an explicit cap read from `app/config.py`: patterns 3 and 8 use at most 3 queries; pattern 4 at most 3 hops; pattern 5 at most 3 attempts; pattern 8 at most 1 revision.
- F6. Pattern 6 calls the web tool only when fewer than `MIN_RELEVANT` chunks are graded relevant.
- F7. RAG triad: three LLM judges (context relevance, groundedness, answer relevance) return JSON. Plain Python compares each score with its threshold.
- F8. A CLI runs all eight patterns on one question and prints model calls, searches, web calls, abstention, key-fact hits and the triad result.
- F9. Pattern 9 (tool-using agent): each step the model picks one action, `search` one corpus domain, `calculate` `quick_ratio` or `current_ratio`, or `answer`. Code rejects unknown domains. At most `AGENT_MAX_STEPS = 8` steps. At the cap the agent makes one draft call: it writes a labelled `INCOMPLETE:` answer only if every figure in the draft is in the evidence, otherwise it abstains (D15, ADR-004).
- F10. Pattern 10 (hybrid then rerank): a hybrid pool of `RERANK_POOL = 6` candidates. An LLM reranker scores them in batches of `RERANK_BATCH = 10` and keeps the best `RERANK_TOP_N = 2`.
- F11. Figure gate: every number in a non-abstaining answer must appear in the text of the context it was written from. A failure fails the verdict as `figures`. Claim-level faithfulness (supported ÷ total) is printed by the CLI.
- F12. Cost per question in INR, in Decimal, from estimated tokens and two prices read from the environment. The CLI says whether each pattern is within `COST_CAP_INR = 1`.

**Non-functional** (targets; none is measured yet, see phase P10)

- Quality, live: Recall@4 on expected policies at least 0.85 over 20 labelled questions; triad pass at least 0.80 for patterns 5 and 8; correct abstention on at least 4 of 5 unanswerable questions.
- Latency: p95 at most 15 s end to end for the slowest pattern on Azure Haiku. This is an assumption (about 1.5 s per model call) until measured.
- Cost: at most ₹1 per question for the most expensive pattern. Check the current Azure price sheet before quoting; no prices are hard-coded.
- Offline: `pytest` needs no network and no keys (target: under 10 s).
- Data: policies are fictional. No user data is stored. The web tool sends the question text to a third-party search API, so questions must not contain customer data (open question, §12).
- Failure: no pattern raises on bad model JSON. Bad JSON fails closed.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| `excersices/Lab-project/Practice/api/core/llminfo.py` (`get_embeddings`, `enquire_llm`, fail-fast `ValueError`) | **changed** | Renamed `get_llm(max_tokens)` and `get_embeddings(dim)`. Same Foundry environment names. Still fails fast. |
| `api/bots/trip_buddy/rag.py` (hybrid search over pgvector and tsvector) | **changed** | RRF is rewritten in plain Python over a `ChunkStore` interface. A pgvector store is a later phase (extra). |
| `api/bots/trip_buddy/eval_rag.py` (Vector-only, Keyword-only, Hybrid RRF; Recall@3, MRR@3) | **changed** | Same retrieval measurement idea. Adds generation checks (triad) and per-pattern call counts. |
| Pydantic v2 contracts | **reused** | `Result`, `Chunk`, `QuestionCase`, and JSON outputs validated before use. |
| FastAPI, SSE, LangGraph checkpointer, `BaseStore` | **not used** | This project is a CLI and pure functions. There is no state to resume. |
| `user_id` isolation, payload hash, `hmac.compare_digest` | **not applicable** | No per-user data. §7 says what changes if policies become tenant-specific. |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Fuse keyword and vector rankings | Weighted sum after normalising; vector only; cross-encoder re-ranker | **RRF, k = 60** | BM25 and cosine scores are on different scales and need tuning per corpus. RRF uses only ranks. See ADR-001. |
| D2 | Store behind an interface | Direct pgvector calls; Azure AI Search | **`ChunkStore` Protocol, in-memory now** | Tests run offline. pgvector fits the learner stack for a modest corpus. AI Search is the managed option when ingestion or scale needs it (`AZURE_REPLACEMENTS.md`). |
| D3 | Chunking | Fixed character windows with overlap; sentence splitter | **Paragraph packing, heading kept with its paragraph; hard split only for oversized paragraphs** | Policy paragraphs are self-contained. No overlap is needed, and citations stay tidy. Known gap: a hard split can cut a sentence (extra phase). |
| D4 | Routing | LLM names a corpus; metadata filter | **LLM picks `domain` values, validated against the corpus, then a store filter** | The model cannot invent a filter. An empty or invalid choice searches everything. |
| D5 | Judges and graders | Free text parsed with regex; tool calling | **JSON parsed into Pydantic; invalid output fails closed** | One code path for offline and live. Bad output is visible in the trace. See ADR-002. |
| D6 | Offline model double | `FakeListChatModel` | **Custom `ScriptedChatModel` routed by `[[TASK: name]]` tag** | Call counts vary with retries and hops. A sequential list cycles silently. A tag fails loudly. See ADR-002. |
| D7 | Web fallback | LangChain Tavily tool; Azure-hosted search | **`WebSearch` Protocol with a sync `httpx` call to the Tavily REST API, used only on weak retrieval** | It is a REST call, not an LLM call, so `httpx` is allowed. The Protocol keeps the tool swappable. See ADR-003. |
| D8 | Loop limits | Model decides when to stop; time budget | **Explicit caps in `config.py`; at the cap, `INCOMPLETE:` only if the figure gate passes, else abstain (D15)** | Bounded cost and latency. Compliance prefers abstention to a confident guess. See ADR-004. |
| D9 | HyDE query | Question plus passage; passage only | **Passage only (pure HyDE)** | Matches the pattern as taught. Risk: a wrong passage pulls wrong chunks. The answer is written from real chunks and the question. |
| D10 | Models | Course OpenAI and Chroma stack | **Claude Haiku via Azure AI Foundry for chat; Azure OpenAI embeddings** | The learner's stack (`AZURE_REPLACEMENTS.md`). Framework swap from LlamaIndex: ADR-005. |
| D11 | Which pattern to use | Always the agent (the site's "agent on top" lesson) | **The least autonomy that answers: router, then decomposition, then the tool agent.** A cheap router sends easy questions to plain RAG | Each step up costs more calls and is harder to test. The site's race table: naive 1 call, router about 2, decomposition about 4, agent 5 to 9. Pattern 10 adds one batch call to the hybrid pool. |
| D12 | Agent actions | Provider function calling; the site's `FunctionAgent` | **One JSON action per step, validated, checked by code** | Same prompt and parser offline and live. ADR-006. |
| D13 | Reranker | `LLMRerank` numbered text; cross-encoder | **Listwise JSON reranker in batches of 10; cross-encoder out of scope** | Chunk ids are exact keys, so the parser cannot mix up which score belongs to which chunk. |
| D14 | Faithfulness gate | Judge score only; claim-level judge as the gate | **Figure gate (deterministic, gating). Claim faithfulness reported; gate set in P10** | A number in no context is provably unsupported. A judge's claim split is not yet calibrated. ADR-007. |
| D15 | Abstention at the step cap | Best answer at the cap, labelled incomplete (the site) | **Labelled `INCOMPLETE:` only when the figure gate passes; otherwise abstain** (27 Nov) | The site's rule, with the compliance condition from ADR-004: a partial answer is shown only when every figure in it is in the evidence. Row 21 of section 0. |

## 5. Architecture

```mermaid
flowchart LR
  subgraph Ingest
    F[policy .md with front matter] --> CH[chunk_corpus]
    CH --> EMB[embed_documents]
    EMB --> ST[(InMemoryChunkStore)]
  end
  Q[question] --> PAT[patterns 1-8 via run_pattern]
  PAT --> HR[HybridRetriever]
  HR --> BM[BM25 keyword search]
  HR --> VS[cosine vector search]
  BM --> RRF[RRF fusion]
  VS --> RRF
  PAT --> LLM[chat model from get_llm]
  PAT --> WEB[TavilyWebSearch, pattern 6 only]
  PAT --> RES[Result]
  RES --> TRIAD[RAG triad: 3 judges]
  TRIAD --> AGG[aggregate with thresholds]
  AGG --> OUT[CLI table]
```

| Component | File | Responsibility |
|---|---|---|
| Config | `app/config.py` | Every cap and size in one place |
| Contracts | `app/schemas.py` | `Document`, `Chunk`, `RetrievedChunk`, `Result`, `QuestionCase` |
| Loader | `app/ingest/loader.py` | Front matter, titles, question fixture |
| Chunker | `app/ingest/chunking.py` | Paragraph packing, heading carry, hard split |
| Interfaces | `app/retrieval/base.py` | `ChunkStore`, `Retriever` Protocols |
| BM25 | `app/retrieval/bm25.py` | Okapi BM25 in pure Python |
| Store | `app/retrieval/store.py` | In-memory BM25 and cosine, domain filter |
| Hybrid | `app/retrieval/hybrid.py` | RRF fusion, `HybridRetriever` |
| Build | `app/retrieval/build.py` | Chunk, embed, store, return a retriever |
| JSON I/O | `app/llm/json_io.py` | `call_text`, `parse_json_output` (fail closed) |
| Output schemas | `app/llm/outputs.py` | `RouteDecision`, `QueryList`, `ChunkGrade`, `EvidenceGrade`, `Check`, `JudgeVerdict` |
| Prompts | `app/llm/prompts.py` | One builder per task; each starts with `[[TASK: name]]` |
| Run bookkeeping | `app/patterns/common.py` | `Run`: counts calls, traces steps, builds `Result` |
| Patterns 1-8 | `app/patterns/*.py` | One module per pattern, each exposes `answer(...)` |
| Pattern 9 | `app/patterns/tool_agent.py`, `agent_tools.py` | JSON action loop: search one domain, calculate, or answer; step cap; at the cap, `INCOMPLETE:` or abstain (D15) |
| Pattern 10 | `app/patterns/rerank_answer.py` | Hybrid pool of 6, LLM rerank to the best 2, answer |
| Reranker | `app/retrieval/rerank.py` | Batched listwise scores (JSON), sort, keep `top_n`, drop unknown ids |
| Finance tools | `app/tools/finance_math.py` | Quick and current ratio in Decimal; policy 2.1 to 2.3 and 3.2 checks |
| Figure gate | `app/evaluation/figures.py` | Numbers in the answer that no context contains |
| Claim faithfulness | `app/evaluation/claims.py` | Claims split by a judge; supported ÷ total |
| Cost | `app/evaluation/cost.py` | INR per question in Decimal; prices from the environment; cap check |
| Registry | `app/patterns/__init__.py` | `PATTERNS` (name to module path), `run_pattern`. Modules load on demand, so a phase can run alone |
| Web tool | `app/web/search.py` | `WebSearch` Protocol, `TavilyWebSearch`, `parse_tavily_results` |
| Judges | `app/evaluation/triad.py` | Three judges, `aggregate` with thresholds, `verdict` (judges plus citation gate) |
| Model helpers | `app/core/llminfo.py` | `get_llm`, `enquire_llm`, `get_embeddings` |
| CLI | `app/cli.py` | Run all eight and print the table |

## 6. State and contracts

- **No long-lived state.** A `Run` lives for one `answer` call and holds the trace and counters. The `Result` is the only output.
- **Pattern contract:** `answer(question: str, retriever: Retriever, model: BaseChatModel, ...) -> Result`. Pattern 5 adds `max_attempts`. Pattern 6 adds `web: WebSearch | None = None`. `run_pattern` calls each one with the right arguments.
- **`Result`:** `pattern`, `question`, `answer`, `citations`, `unknown_citations` (cited ids not in the retrieved context), `contexts` (texts the answer was written from), `steps` (trace), `llm_calls`, `retrieval_calls`, `web_calls`, `abstained`. `citations_valid` is true when `unknown_citations` is empty.
- **Judge contract:** each judge returns `{"score": 0.0..1.0, "reason": "..."}`. The triad aggregates with `>=` thresholds: context relevance 0.7, groundedness 0.8, answer relevance 0.7.
- **Web contract:** `search(query, k) -> list[Chunk]` with `chunk_id = "web:<n>"` and `domain = "web"`.
- **Retriever contract:** `retrieve(query, k, domains) -> list[RetrievedChunk]` and `domains() -> list[str]`.
- **Not in this project:** an HTTP API or SSE stream. The CLI is the only entry point.

## 7. Data and memory

| Data | Where | How it is read |
|---|---|---|
| Policy text | `tests/fixtures/policies/*.md` (8 files) | Loaded at start; chunked in memory |
| Site corpus | `tests/fixtures/acme/*.md` (10-K excerpt, Q3 call, risk policy 3.2) and `acme/question.json` | Same loader. Used by the site-corpus, agent and reranker tests, and by the CLI with `--policies tests/fixtures/acme` |
| Metadata | `domain:` in each file's front matter | Used for routing filters |
| Chunks | `InMemoryChunkStore` | Rebuilt on each start |
| BM25 index | Built inside the store on each `add` | Keyword search |
| Vectors | Stored alongside chunks | Cosine search |
| Question | `tests/fixtures/question.json` | `QuestionCase` |
| User memory | None | Not applicable |

- **Isolation:** every policy is company-wide, so there is no per-user filter. If policies become tenant-specific, add `tenant_id` to `Chunk` and filter in the store the same way `user_id` is filtered in Trip Buddy.
- **Restarts:** nothing is written. A rerun gives a new `Result`.

## 8. Security and isolation

- **The model never calls tools directly.** It returns text or JSON. In pattern 9 it names one action per step, and code decides whether that action runs: the domain must be in the corpus, the calculation must be one of two named ones, and the step cap applies. Web search runs only when the code's own check says retrieval is weak.
- **Figures are checked in code.** Every number in a non-abstaining answer must appear in the text of the context it was written from (`figures.py`). A made-up or borrowed figure, such as the 1.25 covenant in a quick-ratio answer, fails the verdict. Whether the figure is the right one for the question is still for the judges and the labelled set.
- **Money is Decimal.** Ratios, policy thresholds and cost use `Decimal`. Prices come from the environment, never from code (`cost.py`).
- **Domain names are checked.** Routed domains are filtered against the corpus list before reaching the store, so a made-up name cannot change the search scope.
- **Prompt injection:** policy text and web text are data. Web results are labelled `EXTERNAL, UNVERIFIED WEB` in the prompt. Answers must cite chunk ids, and the groundedness judge scores support. This reduces risk; it does not remove it.
- **Citations are checked against the retrieved context in code.** Every cited id must be a chunk id in the context the answer was written from. A made-up id such as `[made-up#9]`, or a real policy id that was not retrieved, goes into `unknown_citations`, and the CLI reports FAIL with `citations`. The check proves presence only. Whether the cited chunk supports the claim is still judged by the groundedness judge alone.
- **Outbound data:** `TavilyWebSearch` sends the question text to a third-party API. Questions must not contain customer data until a data-handling decision is made (§12).
- **Secrets:** only variable names appear in `.env.example`. Real values live in `.env`, which is never committed. Errors name the variable but never print its value.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Model returns prose instead of JSON (router, grader, judge, checker) | `parse_json_output` returns `None`. Router searches every domain. Grader counts as insufficient. Chunk counts as irrelevant. Judge scores 0.0. Checker counts as not approved. | `test_json_and_citations.py`, `test_triad.py::test_unreadable_judge_output_scores_zero_and_fails`, `test_patterns.py::test_bad_router_output_falls_back_to_every_domain` |
| Grader never says sufficient | Loop stops at `MAX_ATTEMPTS`; the answer abstains | `test_self_reflective.py::test_retries_stop_at_the_explicit_limit` |
| Model asks for too many hops or queries | Results are sliced to `MAX_HOPS` or `MAX_QUERIES` | `test_patterns.py::test_multihop_stops_at_the_hop_limit`, `test_patterns.py::test_query_lists_are_cut_to_the_query_cap` |
| Checker keeps rejecting the draft | One revision at most, then abstain | `test_patterns.py::test_checker_sends_the_draft_back_once_then_abstains` |
| Weak retrieval and no web tool | Abstain, with no web call | `test_corrective.py::test_weak_retrieval_without_a_web_tool_abstains` |
| Web search returns an HTTP error, cannot connect, or replies with no results list | `httpx.HTTPError` and `ValueError` are caught; the pattern abstains. Null or missing item fields are tolerated and unusable items skipped | `test_corrective.py::test_web_outage_abstains_instead_of_answering_from_nothing`, `test_corrective.py::test_unreadable_web_reply_abstains_like_an_outage`, `test_web.py::test_null_and_missing_fields_are_tolerated_and_unusable_items_skipped` |
| Web is called when retrieval is strong | Gate is `len(relevant) < MIN_RELEVANT` | `test_corrective.py::test_web_is_not_called_when_the_evidence_is_strong` |
| Empty domain filter (`set()`) | `ValueError`; the caller must pass `None` | `test_retrieval.py::test_empty_domain_filter_is_rejected` |
| Duplicate chunk ids | `ValueError` on `add` | `test_retrieval.py::test_duplicate_chunk_ids_are_rejected` |
| Policy file missing `domain` | `ValueError` naming the file | `test_ingest.py::test_missing_domain_fails_fast` |
| Missing Azure or Tavily settings | `ValueError` at start (fail fast) | Untested |
| Model provider down or 5xx | Exception propagates; no partial `Result`; CLI exits non-zero | Untested |
| Cited id not in the retrieved context (invented, or a real id that was not retrieved) | `unknown_citations` is filled, `citations_valid` is false, and the verdict is FAIL with `citations` | `test_citation_gate.py::test_id_outside_the_retrieved_context_fails`, `test_citation_gate.py::test_real_policy_id_that_was_not_retrieved_still_fails` |
| Cited id is in the context but does not support the claim | Only the groundedness judge scores it | Untested (gap, §8) |
| Agent keeps searching past the step cap | Loop ends at `AGENT_MAX_STEPS`. One draft call from the evidence: `INCOMPLETE:` if every figure passes the figure gate, otherwise abstain. No evidence means abstain with no draft call | `test_tool_agent.py::test_the_step_cap_writes_an_incomplete_answer_when_its_figures_are_in_the_evidence`, `test_the_step_cap_abstains_when_the_draft_has_a_figure_no_evidence_contains`, `test_the_step_cap_with_no_evidence_abstains_without_a_draft_call` |
| Agent names a domain outside the corpus | Rejected before any search. Counts as a step | `test_tool_agent.py::test_a_domain_outside_the_corpus_is_rejected_without_a_search` |
| Agent step is prose, not JSON | Loop stops; abstains if there is no evidence | `test_tool_agent.py::test_an_unreadable_action_stops_the_loop` |
| Calculation missing an input, or zero liabilities | Rejected with a note; no evidence chunk is added | `test_tool_agent.py::test_a_calculation_with_a_missing_input_is_rejected`, `test_finance_math.py::test_zero_liabilities_are_rejected` |
| Reranker invents a chunk id | Dropped before sorting | `test_rerank.py::test_ids_the_model_invents_are_dropped` |
| Reranker batch unreadable | That batch contributes nothing; the trace says so | `test_rerank.py::test_an_unreadable_batch_is_dropped_and_noted_while_other_batches_count` |
| Answer number in no context (for example the 1.25 covenant) | Figure gate fails the verdict as `figures` | `test_figures.py::test_a_number_no_context_contains_is_reported`, `test_citation_gate.py::test_a_number_in_no_retrieved_context_fails_the_figure_gate` |
| Claim judge output unreadable | Claim score is 0.0 | `test_claims.py::test_unreadable_claim_output_fails_closed` |
| Price missing from the environment | `ValueError` naming the variable, before any model call | `test_cost.py::test_missing_price_fails_fast_and_names_the_variable` |
| Cost over `COST_CAP_INR` | Printed as "over cap". Not blocked, because the price is only known on the day | `test_cost.py::test_nine_worst_case_calls_on_fictional_prices_exceed_the_cap` |
| Restart or double click | Stateless; a rerun is a new run | Not applicable |

## 10. Evaluation plan

**Offline (pytest, in the repo; runs without network or keys)**

- All eight patterns return a `Result` on the fixture with the scripted model (`test_patterns.py`).
- Pattern 5 respects its loop limit and stops early when satisfied (`test_self_reflective.py`).
- Pattern 6 calls the web tool only when retrieval is weak, and abstains on outage (`test_corrective.py`).
- Pattern 8 sends the draft back at most once (`test_patterns.py`).
- Pattern 4 stops at the hop limit (`test_patterns.py`).
- Routing uses only the chosen domains and falls back on bad output (`test_patterns.py`).
- Triad thresholds, boundaries, and fail-closed judges (`test_triad.py`).
- BM25 and hybrid ordering on the fixture; domain filter; duplicate and empty-filter errors (`test_retrieval.py`).
- JSON fence handling, citation extraction, abstention detection (`test_json_and_citations.py`).
- Citation gate: invented and unretrieved ids fail, retrieved ids pass, and a failed gate fails the verdict (`test_citation_gate.py`).
- Tavily reply parser and request shape, including null fields and unexpected shapes, offline with `httpx.MockTransport` (`test_web.py`).
- Patterns 3 and 8 cut query lists to `MAX_QUERIES` (`test_patterns.py`).
- Pattern 9 on the Acme corpus: two sources searched then answered; step cap gives `INCOMPLETE:` or abstains per the figure gate; rejected domain; prose step; calculator evidence is citable (`test_tool_agent.py`).
- Pattern 10 and the reranker: top-n, ties, invented ids, unreadable batch, batch size (`test_rerank.py`).
- Site corpus: the site's figures are in the fixtures, quick-ratio keyword search finds clause 2.1, routing to the call searches only that domain (`test_site_corpus.py`).
- Finance maths: 1.23 and 1.62 from the site's figures, policy 2.1 to 2.3 and 3.2 findings, zero liabilities (`test_finance_math.py`).
- Figure gate, claim faithfulness and Decimal cost, including the missing-price error (`test_figures.py`, `test_claims.py`, `test_cost.py`).
- Decimal tokens ("1.18" stays whole) and RRF from rank 0 (`test_retrieval.py`).

These tests check structure and control flow. They do not check answer quality, because the model is scripted.

**Live (not built yet; phase P10)**

- Labelled set of 20 fictional questions with `expected_doc_ids` and `key_facts`, plus 5 unanswerable questions.
- Metrics: Recall@4 on expected documents; triad pass rate per pattern; abstention accuracy on unanswerable questions; key-fact hit rate; model calls and wall-clock latency per pattern.
- Judge calibration: hand-score 20 answers and compare with the judges' verdicts. Record agreement. Judges from the same model family can be lenient, so calibrate before trusting the triad.
- Routing accuracy on 30 to 50 labelled questions (question to correct domain). Re-measure when a domain description or the document set changes (site, 10.2).
- Conflict cases from the site's source hierarchy: the 10-K says 1.23, the call says 1.18, and the answer must show both with periods and apply policy 2.4 (site, 10.5).
- Claim faithfulness on the same answers: how often the claim judge disagrees with a human, before the claim score becomes a gate (ADR-007).
- Site acceptance checks (offline in P1 to P9; live in P10): the four failure modes of 10.1, the router's wrong-reason case (the 1.25 covenant caught by the figure gate), and the agent's trajectory on the Acme question.

## 11. Cost and latency budget

Worst-case model calls per question (before the triad):

| Pattern | Model calls | Searches | Web calls |
|---|---|---|---|
| 1 naive | 1 | 1 | 0 |
| 2 routing | 2 (route, answer) | 1 | 0 |
| 3 rewrite | 2 (rewrite, answer) | 3 | 0 |
| 4 multi-hop | 5 (decompose, 3 hop answers, final) | 3 | 0 |
| 5 self-reflective | 6 (3 grades, 2 retry queries, answer) | 3 | 0 |
| 6 corrective | 5 (4 chunk grades, answer) | 1 | 0 or 1 |
| 7 HyDE | 2 (passage, answer) | 1 | 0 |
| 8 planner-checker | 5 (plan, draft, 2 checks, 1 revision) | 3 | 0 |
| 9 tool agent | up to 9 (8 steps, each a search or calculate or answer; 1 answer call at the end, or 1 draft call at the cap when there is evidence) | up to 8 | 0 |
| 10 rerank | 2 (one rerank batch for up to 10 candidates, one answer) | 1 | 0 |

Triad, claim faithfulness and the figure gate add judge calls only in the CLI: 3 for the triad and 1 for claims per pattern. The figure gate is free (no model call).

**Cost per question** = (estimated input tokens × INR per million input tokens + estimated output tokens × INR per million output tokens) ÷ 1,000,000, in `Decimal`, rounded to 4 places. Tokens are characters ÷ 4 until P10 records provider usage. Prices are read from `PRICE_INR_PER_MTOK_INPUT` and `PRICE_INR_PER_MTOK_OUTPUT`, never written in code. The cap check is `cost <= COST_CAP_INR`.

- Triad: 3 judge calls per answer.
- Token estimate: about 1,000 input tokens and 150 output tokens per call (instructions, question, up to 4 chunks of at most 500 characters). Cost per call = input tokens × input price + output tokens × output price. Look up prices on the day; do not hard-code them.
- Latency estimate: pattern 5 at 6 sequential calls × about 1.5 s ≈ 9 s, plus embedding and search. Chunk grades in pattern 6 could run in parallel later (extra).

## 12. Open questions

1. Judge bias: if the judge and the answerer are the same model family, do the triad scores flatter the answers? Should the judge use a different deployment?
   - Decided 28 Nov: reference default; learner may change. Keep one deployment for now, and calibrate the judges offline on the ten labelled items (`app/evaluation/calibration.py`). A different judge deployment is the learner's choice, recorded in an ADR if chosen.
2. Should abstention reach the analyst as a refusal, or as "needs human review" with a route to Compliance?
   - Decided 28 Nov: reference default; learner may change. Abstention reaches the analyst as a refusal with the reason. A route to Compliance is a live workflow, out of scope for the reference.
3. Web fallback: may compliance questions leave the bank's network? Which search provider is allowed?
   - Decided 28 Nov: reference default; learner may change. The web fallback stays gated and off by default (ADR-003). No provider is chosen for the reference.
4. Chunk size: a 500-character cap is a guess. Should it be measured in tokens?
   - Decided 28 Nov: reference default; learner may change. Keep 500 characters for the reference, and measure in tokens only once a tokenizer is chosen.
5. At what corpus size does in-memory give way to pgvector, and when does Azure AI Search become the better choice?
   - Decided 28 Nov: reference default; learner may change. In-memory for the reference; the move to pgvector is a live stage, with no size threshold set here.
6. Pattern 9 at the step cap (27 Nov): it writes an `INCOMPLETE:` answer only when the figure gate passes, otherwise it abstains. Does the compliance team accept an incomplete answer at all, or should it always be an abstention with the draft shown to a reviewer?
   - Decided 28 Nov: reference default; learner may change. Keep the 27 Nov behaviour: an `INCOMPLETE:` answer only when the figure gate passes; otherwise abstain.
7. (Closed 27 Nov, in part.) Decided 28 Nov: reference default; learner may change. The word "one" stays unchecked, because it is usually a pronoun, and "one and a quarter" stays unmapped. A learner who wants "one" checked should check it only before a unit word, as the Part 8 number check does. The figure gate now maps number words to values ("two" matches "2"; "twenty-one" matches "21"). The single word "one" is not checked, because it is usually a pronoun. "One and a quarter" as 1.25 is not mapped. Decide whether to check "one" when it follows a unit.
8. Claim faithfulness: is 1.0 the right bar for finance, given that the claim judge has not been calibrated? Measure it in P10 before choosing.
   - Decided 28 Nov: reference default; learner may change. The bar stays 1.0 as a report, not a gate, until the claim judge is calibrated on live labels (Stage 10.2).
9. The site's Acme figures are fictional but realistic. Should the P10 labelled set use them, the eight Harbour Bank policies, or both?
   - Decided 28 Nov: reference default; learner may change. Both. The offline calibration set (ten items) uses the Harbour Bank policy wording; the Acme 10-K excerpt stays in the fixtures for the live set.

## 13. Four senior interview questions

1. **Why RRF instead of a weighted sum of BM25 and cosine scores?**
   Hint: the scores are on different scales and change with each query. RRF uses ranks only, and `k = 60` damps the top rank. You give up score magnitude.
2. **How do you know the RAG triad judges are right?**
   Hint: hand-score a sample, measure agreement, and check for bias toward the answerer's model family. A judge that cannot be read scores zero here, which is a safe default but also hides judge failures.
3. **Why does pattern 5 cap retries at 3 and abstain instead of answering?**
   Hint: cost and latency are bounded. A confident wrong answer is worse than an abstention in compliance. The cost is false abstentions, which must be measured.
4. **Where can prompt injection enter, and what keeps web text from acting as instructions?**
   Hint: policy and web text are both data. Web text is labelled untrusted, the model has no tools, answers must cite, and the groundedness judge scores support. None of these is a complete defence. Citation ids are checked against the retrieved context in code, but whether a cited chunk supports the claim is still judged by the model alone.
