# p05 agentic RAG: system design

Status: design and code written on 26 Nov 2026. **Nothing has been run.** Every check here is either offline pytest (scripted model, in-memory store, stub web search, no network) or a live check you run after Ollama or Azure is set up.

Course stack replaced: CrewAI goes to LangGraph (ADR-001). Hosted DeepSeek goes to ChatOllama on your laptop, and the Azure models in production, both through `get_llm` (ADR-002). Graders return JSON text that is parsed into Pydantic, with a deterministic citation check in front of the LLM graders (ADR-003).

## 1. Problem framing

- **The ask:** answer questions from a handbook (a PDF in production, a markdown fixture in tests). When the handbook has no answer, search the web. Before any answer goes out, the agent checks itself: is every claim cited, supported and on topic? If it still cannot answer after 3 rounds, it says so.
- **Who asks:** you, the learner, to rehearse senior agentic RAG design. The end user of the design is a staff member who asks a handbook question.
- **Good looks like:** on the fictional handbook, overtime and refund questions get cited answers. An off-topic question falls back to the web. A question that nothing answers gets the honest refusal, never an invented answer.

## 2. Requirements

**Functional**
1. Route each question to the handbook (`pdf`), the web (`web`) or a direct answer (`direct`, for greetings and questions about the assistant).
2. On the handbook route, retrieve the top 3 passages and grade each one `yes` or `no`. Drop the `no` passages.
3. If fewer than 1 passage is relevant, run one web search for the run.
4. Draft the answer as claims. Each claim cites passage ids that were really retrieved or searched.
5. Run a deterministic citation check: no citation, unknown id, or low term overlap with the cited text.
6. Run an LLM grounding grader (every claim supported by its cited text), then an answer grader (the answer addresses the question).
7. A failed check goes back to generation. On the handbook route, the first failure also widens the evidence with one web search. Stop at 3 generation rounds (configurable 1 to 5), then reply with the refusal text.
8. Return the reply, the route, the rounds used, the citations and the node trace for every run.
9. Offline tests with a scripted model, an in-memory store and a stub web search.
10. PDF input goes through a `PageReader` adapter (pypdf, optional). The markdown fixture uses the same interface.

**Non-functional (targets, measured in phase 8)**

| Measure | Target | How it is measured |
|---|---|---|
| Latency, typical handbook answer (7 model calls, Azure) | p95 at or under 8 s | 30 timed live questions |
| Latency, laptop Ollama | record only, no target | timed runs, reported per model |
| Cost per answered question (Azure, typical path) | at or under ₹0.50 | tokens times the current Foundry price sheet, on the test day |
| Passage Recall@3 | at or above 0.80 on 12 labelled questions | eval set (phase 8) |
| Route accuracy | at or above 0.90 on 10 labelled questions | live eval |
| Citation validity | 100% of returned citations are in the evidence set | offline test and live check |
| Faithfulness | at or above 0.90 supported claims on 20 sampled answers | hand labels |
| Refusal on unanswerable questions | at or above 0.80 on 5 questions (use the stub web) | eval set |
| Model calls per run | at most 13 at the default cap of 3 rounds (19 at the maximum of 5; see section 11) | trace length in tests |
| Data retention | nothing stored after a run; question text is not logged; the handbook in this repo is fictional | design rule |

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `core/llminfo.py`: `ValueError` on missing config, no fallback replies, env read at module import | `core/llminfo.py`: env read inside each call, so importing needs no config; `get_llm` adds the ChatOllama branch and an explicit `LLM_PROVIDER`; `get_embeddings` and `enquire_llm` kept | changed |
| `graph.py`: `StateGraph` with conditional edges (approve or reject) | `graph/build.py`: conditional edges for routing, grading and the loop cap | reused pattern, no `interrupt()` |
| `graph.py`: `InMemorySaver` checkpointer | none | not needed: no interrupts and no threads |
| `rag.py`, `eval_rag.py`: hybrid keyword and vector search with RRF, Recall@3 harness | `retrieval/memory_store.py`: keyword term coverage only; Recall@3 in phase 8 | changed: no vectors in v1 |
| `graph.py`: `BaseStore` per-user namespaces | none | not needed: one shared handbook |
| `store.py`: booking payload hash with `hmac.compare_digest` | none | not needed: no side effects |
| `core/users.py`, `X-User-Id` header | none in v1 | not needed; comes with the API phase |
| `planner` prompt that asks for `[doc_id]` tags | `graph/prompts.py`: cite passage ids; code checks every id | changed: code checks the ids, not the model |

New here: JSON graders parsed into Pydantic, the deterministic citation check, the round cap with a single web widen, the web search tool interface, and the `PageReader` adapter.

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Framework | CrewAI (course); Microsoft Agent Framework; a hand-written loop | LangGraph `StateGraph` (ADR-001) | Edges and the loop cap are code you can read and test; scripted replies work offline |
| Laptop model | hosted DeepSeek API (course); `ChatOpenAI` pointed at Ollama | `ChatOllama` through `get_llm` (ADR-002) | Local, no third-party key, same helper names as production |
| Production model | `AzureChatOpenAI`; Foundry Agent Service | Claude Haiku on Foundry through `ChatAnthropic` (ADR-002) | Your existing Foundry deployment, same as Trip Buddy |
| Provider choice | auto-detect from whichever key is set | explicit `LLM_PROVIDER`, no default | A silently wrong model is worse than a startup error |
| Structured output | `with_structured_output`; tool calling for graders | JSON text parsed into Pydantic, failures fail closed (ADR-003) | Scripted replies work offline; same path on Ollama and Azure |
| Retrieval in v1 | pgvector; Azure AI Search; embeddings from the start | in-memory term-coverage ranking behind `ChunkStore` | Eleven passages do not need a vector index; the gap is stated and measured in phase 8 |
| PDF parsing | Azure Document Intelligence | `PageReader` protocol, pypdf adapter, markdown fixture | Text PDFs need no service; add Document Intelligence only for scans (`AZURE_REPLACEMENTS.md`) |
| Web search | DuckDuckGo; a search API with a raw HTTP client | `WebSearch` protocol; `langchain-tavily` in production; stub in tests | A LangChain tool with a clear key; the graph never lets the LLM call it |
| Citation check | LLM judge only; regex only | deterministic check first, then the LLM grounding grader | Cheap, exact on ids, catches a wrong citation without a model call; the LLM handles paraphrase |
| Loop policy | rewrite the question and search again; regenerate only | widen once with web search, then regenerate with feedback; cap 3 | Regenerating on the same evidence rarely adds a missing fact; one web widen adds new evidence |
| Direct route | every question through direct answer | only greetings and questions about the assistant | A general-knowledge answer has no source to check, so it would skip the checks |
| Memory | Postgres checkpointer as in Trip Buddy | none; each question is a fresh run | No interrupts and no per-user state; add a checkpointer when threads are needed |

## 5. Architecture

```mermaid
flowchart TD
    S([START]) --> R[route_question]
    R -->|pdf| RT[retrieve]
    R -->|web| W[web_search]
    R -->|direct| D[direct_answer]
    D --> E1([END])
    RT --> G[grade_documents]
    G -->|enough relevant| GEN[generate]
    G -->|none relevant| W
    W -->|evidence found| GEN
    W -->|no evidence| X[refuse]
    GEN --> V[verify_citations]
    V -->|no problems| GG[grade_grounding]
    V -->|problems| LOOP{Retry decision}
    GG -->|grounded| GA[grade_answer]
    GG -->|not grounded| LOOP
    GA -->|answers question| F[finalize]
    GA -->|does not answer| LOOP
    LOOP -->|at round cap| X
    LOOP -->|pdf route, web not used yet| W
    LOOP -->|otherwise| GEN
    F --> E2([END])
    X --> E3([END])
```

**Components**
- `app/core/llminfo.py`: `get_llm`, `enquire_llm`, `get_embeddings`. Config is read inside each function. Missing config raises `ValueError`.
- `app/core/config.py`: `Settings` with the loop cap, top k, coverage threshold and web result count.
- `app/core/text.py`: tokens, stop words, word forms (plural `s`, then `ing` or `ed`), term coverage. Pure Python.
- `app/ingest/readers.py`: `PageReader` protocol, `MarkdownPageReader`, `PypdfPageReader`, `reader_for`.
- `app/ingest/chunker.py`, `ingest.py`: one passage per paragraph; load into a store.
- `app/retrieval/store.py`, `memory_store.py`: `Passage`, `ChunkStore` protocol, in-memory store.
- `app/tools/web_search.py`, `tavily_search.py`: `WebSearch` protocol, `WebSearchError`, Tavily adapter.
- `app/graph/schemas.py`, `parsing.py`: JSON contracts and the parsers with fail-closed defaults.
- `app/graph/prompts.py`: the prompts and `ask()`, the one place the graph calls a model.
- `app/graph/citations.py`: `find_citation_problems`.
- `app/graph/nodes_route.py`, `nodes_answer.py`: node functions.
- `app/graph/build.py`: the StateGraph and every edge.
- `app/graph/runner.py`: `answer_question()`, the one entry point.
- `app/cli.py`: `--ping` and `--ask`.

## 6. State and contracts

```python
class AgentState(TypedDict, total=False):
    question: str
    route: Literal["pdf", "web", "direct"]
    query: str                     # what the store and the web search are asked
    passages: list[Passage]        # top k from the store, before grading
    evidence: list[Passage]        # graded handbook passages plus web results
    web_used: bool                 # the widen step runs at most once
    rounds: int                    # generation attempts so far; capped by Settings.max_rounds
    feedback: str                  # why the last draft failed; shown to the generator
    draft: DraftAnswer | None
    problems: list[str]            # output of the citation check
    grounded: bool
    answers_question: bool
    reply: str
    citations: list[str]
    trace: Annotated[list[str], operator.add]   # node names, in the order they ran
```

Contracts the model returns as JSON text, each parsed with `parse_model`:

```json
{"route": "pdf", "reason": "about the handbook"}
{"verdict": "yes", "reason": "states the overtime rate"}
{"claims": [{"text": "Overtime on a Mark II bike costs 5 credits per 15 minutes.", "cites": ["p2-c1"]}]}
```

`AnswerResult` (returned to the caller): `reply`, `route`, `rounds`, `citations`, `trace`.

**Invariant:** the model never chooses a route outside the three values, never calls a tool, and never chooses a citation id that is not in `evidence`. Those three checks are code, not prompt text.

## 7. Data and memory

| Data | Where | How it is read |
|---|---|---|
| Handbook passages | `MemoryChunkStore`, loaded from the file at start | term coverage, top k, per question |
| Web results | run state only (`evidence`) | not stored; the reply lists the URLs it cited |
| Question and reply | not stored | the caller receives `AnswerResult` and nothing persists |
| Production store (phase 9) | pgvector table: `passage_id`, `source`, `page`, `text`, `embedding` | vector search behind the same `ChunkStore` interface |

There is no per-user data in v1, so there is no user filter yet. If you add private documents, `search` must take a `user_id` from the authenticated request, apply it as the first filter in every query, and never take it from the model.

## 8. Security and isolation

- **Identity:** none in v1, because there is one shared handbook. Private documents need an authenticated `user_id` passed through config and filtered in every store query (see section 7).
- **The model does not choose control:** the router picks one of three fixed routes. Only the graph calls web search. Citation ids must match the evidence set, and the check is code.
- **Untrusted text:** handbook and web text are data. Prompts say so, and the grounding grader checks claims against the cited text. A web page can change wording in an answer. It cannot add a route or a tool call. Residual risk: a page can still mislead a claim that stays inside its own text. The grounding grader and the answer grader are the mitigation, and the faithfulness eval measures them.
- **Secrets:** names live in `.env.example` only. Code raises `ValueError` naming the variables when they are missing and never prints a value.
- **No side effects:** nothing is written, paid or sent, so there are no approvals and no payload hashes.

## 9. Failure modes

| Failure | Handling | Test |
|---|---|---|
| Router output unreadable | route defaults to `pdf` (the handbook) | `test_unreadable_router_output_defaults_to_the_handbook` |
| Grader output unreadable | verdict counts as `no` (fails closed) | `test_unreadable_grader_output_fails_closed` |
| Generator output unreadable | draft is `None`; citation check flags it; the loop retries | `test_unreadable_draft_is_retried_not_crashed_on` |
| Unsupported claim | citation check flags low term overlap; the loop retries | `test_unsupported_claim_is_flagged` |
| Invented citation id | flagged as unknown; the loop retries | `test_citation_to_a_passage_that_was_not_retrieved_is_flagged` |
| Answer does not address the question | answer grader says no; the loop retries | `test_answer_grader_rejection_also_goes_back_into_the_loop` |
| Loop runs away | hard cap at `max_rounds`; then refusal | `test_loop_stops_at_the_round_cap_then_refuses` (1, 2, 3) |
| No evidence anywhere | refusal without generating | `test_no_evidence_anywhere_refuses_without_generating` |
| Web search fails | adapter raises `WebSearchError`; treated as no results | same test, `fail=True` |
| Empty or over-long question | `ValueError` before any model call | `test_empty_question_...`, `test_over_long_question_...` |
| Missing config | `ValueError` naming the variables, at startup | `test_llminfo.py` |
| Blank pages (what a scanned PDF gives without OCR) | ingest raises "no text found" | `test_blank_pages_are_rejected_as_having_no_text` (markdown stand-in; PDF path untested) |
| Provider down or slow | per-call timeout (30 s Azure, 120 s Ollama); the exception surfaces, no answer is invented | untested offline; live check |
| Run takes too long (up to 13 calls at the default cap) | no overall deadline in v1 (known gap) | phase 9 adds a run deadline |
| Keyword miss on other word forms ("charged" vs "charge", "cancel" vs "cancellation") | retrieval or grading may miss; the run goes to the web or refuses. Suffix stripping covers "refunded" vs "refund" | phase 8 measures Recall@3; `test_refunded_matches_refund` (`test_text.py`) covers the suffix case |
| Process restart | nothing is lost (no per-user state); the handbook reloads at start | live check |
| Double click or repeated request | no side effects, so a repeat is simply a second run | by design |
| Money maths drift | no money in v1 | not applicable |

## 10. Evaluation plan

**Offline (pytest, seconds, no network):** routing paths with exact traces; grader keeps relevant passages and fails closed; web fallback on no-answer and all-rejected; citation check flags unsupported, unknown and missing citations; loop caps at 1, 2 and 3 rounds; refusal without generation; unreadable draft retried; ingest ids and ranking; config fail-fast; parsing; word forms (`test_text.py`); both Tavily reply shapes (`test_tavily_parse.py`).

**Live (you run after setup):**

| Check | Set | Target |
|---|---|---|
| Route accuracy | 10 labelled questions (handbook, web, direct) | at or above 0.90 |
| Passage Recall@3 | 12 labelled questions with expected passage ids | at or above 0.80 |
| Refusal | 5 questions no source answers (stub web) | at or above 0.80 |
| Faithfulness | 20 sampled answers, hand-labelled claims | at or above 0.90 |
| Grader agreement | 10 hand labels: grounding grader versus you | at least 8 of 10 agree |
| Latency and cost | 30 timed questions on Azure; token counts | p95 at or under 8 s; cost at or under ₹0.50 |

The keyword baseline is measured in the same run. Report the numbers per provider, because a local 8B model and Haiku will differ.

## 11. Cost and latency budget

| Path | Model calls | Typical | Worst case |
|---|---|---|---|
| Handbook answered in round 1 | router 1, doc graders 3, generate 1, grounding 1, answer 1 | 7 | 7 |
| Handbook, failing checks, 3 rounds | router 1, doc graders 3, then 3 × (generate, grounding, answer) | 13 | 13 |
| Web route | router 1, then generate, grounding, answer per round | 4 | 10 |
| Direct route | router 1, direct answer 1 | 2 | 2 |

Review note (26 Nov 2026): the worst cases above assume the default cap of 3 rounds. At the maximum cap of 5, the handbook path with failing checks is 19 calls (1 + 3 + 5 × 3) and the web route is 16 (1 + 5 × 3).

Web search calls are separate from model calls. Rough estimate, to check in phase 8: about 2,500 input tokens and 300 output tokens on the typical path, since each grader sees one passage of about 80 words. Cost target: at or under ₹0.50 per answered question on the Foundry price sheet of the test day. Measure it. Do not quote a price from memory.

Latency: calls run in sequence. The typical path is about 7 sequential calls. Grading the three passages in parallel would make it 5 (a phase 8 option, not built). Each call times out (30 s Azure, 120 s Ollama), but there is no overall run deadline, which is a known gap.

## 12. Open questions

1. At what miss rate does keyword coverage cost more than the pgvector work? Phase 8 gives the number.
2. Should the document grader see the whole page as well as the paragraph?
3. Should the grounding grader use a different model from the generator, to avoid a model grading its own work?
4. Some local reasoning models spend the whole token budget on thinking. Which local model is good enough for the graders?
5. What user-facing timeout should a whole run have, given up to 13 calls at the default cap?
6. Should general-knowledge questions be allowed to use the web by policy, or should the handbook be the only source?

## 13. Four senior interview questions

1. **Why cap the loop at 3, and what does the user see at the cap?**
   Hint: the cap bounds cost and latency (13 calls at most at the default cap of 3). The user gets an honest refusal, not a guess. Measure how often the cap is hit, because a cap is also a quality decision.
2. **Your citation check and your grounding grader can disagree. Which one wins?**
   Hint: both are gates, so both must pass. The deterministic check catches a wrong or invented id for free. The grader catches paraphrase that goes beyond the text. Measure their agreement on hand labels, and say which failures you saw in the numbers.
3. **Why JSON text parsed into Pydantic, rather than tool calling or structured output?**
   Hint: scripted replies work offline with `FakeListChatModel`, the same path runs on Ollama and Azure, and a failure is explicit with a safe default (fail closed). The cost is a parse step you own.
4. **Web pages are untrusted. What stops a page from changing the route, the tools or the answer?**
   Hint: the route is one of three fixed values, and only the graph calls the web. Citation ids must come from the evidence set, and the grounding grader checks claims against text. Name the residual risk: a page can mislead a claim inside its own text, and only the graders and the eval catch that.
