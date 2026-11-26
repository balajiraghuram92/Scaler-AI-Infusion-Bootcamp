# P12: Agentic RAG for finance compliance (system design)

Status: code written, **not run**. Harbour Bank, every policy, every name and every figure in this project is fictional.

Course line: "Where plain retrieval breaks on long filings and policies. Route, split hard questions and search again when evidence is weak. Check answers with the RAG triad before you trust them. One compliance question answered eight ways, one per agentic RAG pattern."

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
- F3. Eight patterns. Each has `answer(question, retriever, model)` and returns the same `Result`. Pattern 6 also takes an optional web tool.
- F4. Every answer cites chunk ids in the form `[doc#n]` or `[web:n]`, or abstains with `INSUFFICIENT_EVIDENCE`. Every cited id must be a chunk id in the retrieved context. Code checks this, and a failed check fails the verdict.
- F5. Every loop has an explicit cap read from `app/config.py`: patterns 3 and 8 use at most 3 queries; pattern 4 at most 3 hops; pattern 5 at most 3 attempts; pattern 8 at most 1 revision.
- F6. Pattern 6 calls the web tool only when fewer than `MIN_RELEVANT` chunks are graded relevant.
- F7. RAG triad: three LLM judges (context relevance, groundedness, answer relevance) return JSON. Plain Python compares each score with its threshold.
- F8. A CLI runs all eight patterns on one question and prints model calls, searches, web calls, abstention, key-fact hits and the triad result.

**Non-functional** (targets; none is measured yet, see phase P8)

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
| D8 | Loop limits | Model decides when to stop; time budget | **Explicit caps in `config.py`; abstain at the cap** | Bounded cost and latency. Compliance prefers abstention to a confident guess. See ADR-004. |
| D9 | HyDE query | Question plus passage; passage only | **Passage only (pure HyDE)** | Matches the pattern as taught. Risk: a wrong passage pulls wrong chunks. The answer is written from real chunks and the question. |
| D10 | Models | Course OpenAI and Chroma stack | **Claude Haiku via Azure AI Foundry for chat; Azure OpenAI embeddings** | The learner's stack (`AZURE_REPLACEMENTS.md`). |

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
| Registry | `app/patterns/__init__.py` | `PATTERNS`, `run_pattern` |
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
| Metadata | `domain:` in each file's front matter | Used for routing filters |
| Chunks | `InMemoryChunkStore` | Rebuilt on each start |
| BM25 index | Built inside the store on each `add` | Keyword search |
| Vectors | Stored alongside chunks | Cosine search |
| Question | `tests/fixtures/question.json` | `QuestionCase` |
| User memory | None | Not applicable |

- **Isolation:** every policy is company-wide, so there is no per-user filter. If policies become tenant-specific, add `tenant_id` to `Chunk` and filter in the store the same way `user_id` is filtered in Trip Buddy.
- **Restarts:** nothing is written. A rerun gives a new `Result`.

## 8. Security and isolation

- **The model never calls tools.** It returns text or JSON, and code decides what runs. Web search runs only when the code's own check says retrieval is weak.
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

These tests check structure and control flow. They do not check answer quality, because the model is scripted.

**Live (not built yet; phase P8)**

- Labelled set of 20 fictional questions with `expected_doc_ids` and `key_facts`, plus 5 unanswerable questions.
- Metrics: Recall@4 on expected documents; triad pass rate per pattern; abstention accuracy on unanswerable questions; key-fact hit rate; model calls and wall-clock latency per pattern.
- Judge calibration: hand-score 20 answers and compare with the judges' verdicts. Record agreement. Judges from the same model family can be lenient, so calibrate before trusting the triad.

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

- Triad: 3 judge calls per answer.
- Token estimate: about 1,000 input tokens and 150 output tokens per call (instructions, question, up to 4 chunks of at most 500 characters). Cost per call = input tokens × input price + output tokens × output price. Look up prices on the day; do not hard-code them.
- Latency estimate: pattern 5 at 6 sequential calls × about 1.5 s ≈ 9 s, plus embedding and search. Chunk grades in pattern 6 could run in parallel later (extra).

## 12. Open questions

1. Judge bias: if the judge and the answerer are the same model family, do the triad scores flatter the answers? Should the judge use a different deployment?
2. Should abstention reach the analyst as a refusal, or as "needs human review" with a route to Compliance?
3. Web fallback: may compliance questions leave the bank's network? Which search provider is allowed?
4. Chunk size: a 500-character cap is a guess. Should it be measured in tokens?
5. At what corpus size does in-memory give way to pgvector, and when does Azure AI Search become the better choice?

## 13. Four senior interview questions

1. **Why RRF instead of a weighted sum of BM25 and cosine scores?**
   Hint: the scores are on different scales and change with each query. RRF uses ranks only, and `k = 60` damps the top rank. You give up score magnitude.
2. **How do you know the RAG triad judges are right?**
   Hint: hand-score a sample, measure agreement, and check for bias toward the answerer's model family. A judge that cannot be read scores zero here, which is a safe default but also hides judge failures.
3. **Why does pattern 5 cap retries at 3 and abstain instead of answering?**
   Hint: cost and latency are bounded. A confident wrong answer is worse than an abstention in compliance. The cost is false abstentions, which must be measured.
4. **Where can prompt injection enter, and what keeps web text from acting as instructions?**
   Hint: policy and web text are both data. Web text is labelled untrusted, the model has no tools, answers must cite, and the groundedness judge scores support. None of these is a complete defence. Citation ids are checked against the retrieved context in code, but whether a cited chunk supports the claim is still judged by the model alone.
