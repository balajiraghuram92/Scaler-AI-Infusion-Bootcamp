# p05 agentic RAG: system design

Status: design and code written on 26 Nov 2026, fix pass on 27 Nov 2026 (scope table and the changes it names). **Nothing has been run.** Every check here is either offline pytest (scripted model, in-memory store, stub web search, no network) or a live check you run after Ollama or Azure is set up.

Course stack replaced: CrewAI goes to LangGraph (ADR-001). Hosted DeepSeek goes to ChatOllama on your laptop, and the Azure models in production, both through `get_llm` (ADR-002). Graders return JSON text that is parsed into Pydantic, with a deterministic citation check in front of the LLM graders (ADR-003).

## Scope from the site page

Source: the site's full project page, `AWS-Capstone/agentic-rag/index.html` (Project 5 of 23, "Agentic RAG, one station at a time"). Every deliverable, lab, check and number on that page has a row. Status: **covered** (built here or in a named phase), **changed** (built with a stated swap, see the ADR), **out of scope** (with the reason), or **added** (new in the 27 Nov fix pass).

| # | Site item | Where we cover it | Status |
|---|---|---|---|
| 1 | Five agents: Router, Retriever, Answer Grader, Hallucination Grader, Answer Generator | Five node groups in `graph/nodes_route.py`, `nodes_web.py` and `nodes_answer.py`, wired in `graph/build.py` (phases 3 to 7) | changed: LangGraph, not CrewAI (ADR-001) |
| 2 | Tool: `rag_tool` (search the PDF, then a fast LLM writes an answer) | `retrieve` and `grade_documents` nodes. The fast model grades each passage. The graph calls the store; the model never calls a tool | changed: graph nodes, not model-callable tools (ADR-001, ADR-004) |
| 3 | Tool: `web_search_tool` (top 3 results) | `web_search` node, `WEB_MAX_RESULTS=3` (phase 5) | covered |
| 4 | Two LLMs: a main brain and a fast RAG LLM | `get_llm` (main) and `get_fast_llm` (fast) through one provider switch (phase 1). `Deps.fast_llm` | added (fix pass), ADR-004 |
| 5 | Fast LLM is Groq | Not used. The fast model is a second deployment on the learner's stack | changed (ADR-004) |
| 6 | Main brain is DeepSeek V4 Flash on OpenRouter | Azure AI Foundry Claude Haiku (`LLM_PROVIDER=azure`) in production, Ollama on the laptop | changed (ADR-002) |
| 7 | DeepSeek-R1 8B on the laptop (LLM_MODE=ollama) | `LLM_PROVIDER=ollama`, `ChatOllama`, `num_predict` set from `max_tokens` | covered (ADR-002) |
| 8 | Embedding model `BAAI/bge-small-en-v1.5`, 384 numbers | Not used in v1. Keyword term coverage ranks passages. Phase 9 adds pgvector behind the same interface | out of scope for v1 (ADR-005) |
| 9 | Vector database: ChromaDB, one collection per PDF and model | Not used in v1. `ChunkStore` is the seam; pgvector is phase 9 | out of scope for v1 (ADR-005) |
| 10 | Chunks of 1,000 to 2,000 characters, with overlap | `ingest/chunker.py`: 1,500 characters, 150 overlap, cut at word boundaries (phase 2, stage 2.3) | added (fix pass) |
| 11 | Top-k = 4 chunks | `AGENT_TOP_K`; default 3 so the offline tests keep their fixed queues. Set 4 to match the site | covered, default differs |
| 12 | Chunk-size and overlap sliders; semantic-search map; route map; chat widget | Interactive site widgets | out of scope: UI |
| 13 | Real PDF: "Attention Is All You Need", downloaded to `data/` | `DOC_PATH` and `DOC_URL`, `ingest/download.py` (phase 2, stage 2.3). Live only: the PDF is not in the repo and not fetched by tests | added (fix pass), live check |
| 14 | Your own PDF with `PDF_PATH` and `PDF_TOPIC` | `DOC_PATH`, `PDF_TOPIC` (`Settings.pdf_topic`) read by the router rules (phase 1, phase 4). Practice exercise 5 | added (fix pass) |
| 15 | Router decides "semantic meaning, not keyword matching" (site fix 1) | `ROUTER_RULES` says so; route is JSON, not one word (phase 4) | covered |
| 16 | Graders reply "exactly one word, no explanation" (site fix 2) | JSON verdict `{"verdict": ..., "reason": ...}` parsed fail-closed (ADR-003) | changed (ADR-003) |
| 17 | Final answer has only the answer, not how it was found (site fix 3) | Reply is the claims with their citations and a sources footer (design requirement 8). No narration of the route or the checks | changed (design requirement 8) |
| 18 | Answer of 3 to 6 sentences | `GENERATOR_RULES`: 3 to 6 claims when the passages support that many (phase 6) | added (fix pass) |
| 19 | Context flow between tasks (router, then retriever, then graders, then answer) | `AgentState` fields `route`, `evidence`, `grounded`, `answers_question` (phase 3, stage 3.2) | covered |
| 20 | `max_iter=5` per agent | `max_rounds` (3 by default, 5 at most) bounds the drafting loop. The graph has no agent-level tool loop | changed |
| 21 | `Process.sequential` | The graph order is fixed by its edges (`build.py`) | covered |
| 22 | `max_rpm=10` (MAX_RPM) | `RateGate` at `MAX_RPM`, default 60 (see section 4). Set 10 for a free tier | added (fix pass), default differs |
| 23 | Automatic retries when an agent fails | `ask()` retries an HTTP 429 twice at 2 s and 4 s. Other errors are raised (phase 3, stage 3.3) | added (fix pass) |
| 24 | Error table: 404 model not found, 402 insufficient credit, 429, WEB_SEARCH_FAILED, dimension error, missing argument | 402 (no credit) raises `ProviderCreditError` at once, with no retry (`app/core/provider_errors.py`, `app/graph/prompts.py` `ask`). 404 (model not found) is not retried: `ask()` logs a note and returns an empty reply, and the grader or generator fails closed on it. 429 is retried. `WEB_SEARCH_FAILED` is `WebSearchError` (covered). "Does not support tools" and "missing required argument" do not apply: the model never calls a tool. Dimension error applies in phase 9 only | covered; two rows do not apply |
| 25 | Journey line: route, relevant, grounded, time | `runner.journey_line()` (phase 10) | added (fix pass) |
| 26 | `answers_log.md` diary of every question | `core/answers_log.py`, `ANSWERS_LOG` (phase 10). Changes the retention rule (ADR-006) | added (fix pass), ADR-006 |
| 27 | `--chat` mode: the document loads once | `cli.py --chat` (phase 10) | added (fix pass) |
| 28 | `download_pdf()` only if missing | `ingest/download.py` (phase 2, stage 2.3). Tested with a fake opener | added (fix pass) |
| 29 | Step 0: no-key simulator | `app/simulate.py` runs the real graph with rule replies (phase 10, stage 10.1) | added (fix pass) |
| 30 | Step 1: plain RAG, one call, no agents | `app/baseline.py` and `cli --plain` (phase 8, stage 8.2) | added (fix pass) |
| 31 | Compare plain and agentic on the same questions | Phase 8, stage 8.2 (the baseline) and stage 8.3 (timing). `app/baseline.py` exists; the comparison run is not | planned in phase 8 (learner run) |
| 32 | Cost per question: 1 call plain, 7 to 8 agentic, under one rupee, 15 s to a few minutes | Measured, not quoted. Target and price rule in section 2 and section 11 | planned: measured in phase 8 |
| 33 | Set-up: venv, `requirements.txt`, `.env.example`, `.env` | `code/requirements.txt`, `code/.env.example` (names only), `code/.gitignore` | covered |
| 34 | Dependencies: crewai, sentence-transformers, tavily-python, python-dotenv | langgraph, langchain-core and the langchain provider packages, pydantic, python-dotenv, pypdf (optional) | changed (ADR-001, ADR-005) |
| 35 | Project files: config, llms, tools, agents, tasks, main | `core/config.py`, `core/llminfo.py`, `retrieval/` and `tools/`, `graph/` nodes, `graph/build.py`, `cli.py` | covered (same jobs, other layout) |
| 36 | Run it and read the output: four example questions | Offline: the handbook, web and direct traces in `test_routing.py`. Live: `cli --ask` (phase 8) | covered |
| 37 | Run DeepSeek on your laptop, RAG_LLM_MODE=same | `LLM_PROVIDER=ollama` with `OLLAMA_FAST_MODEL` set to the same model | covered (ADR-002, ADR-004) |
| 38 | Site's example questions: self-attention, Bengaluru weather, a made-up fact | Handbook stand-ins: the overtime question (handbook), the chess question (web), and an unsupported claim (`test_citations.py`). The Transformer paper is not in the repo | covered with fictional fixtures |
| 39 | Practice exercise 1: compare plain and agentic | Phase 8, stages 8.2 and 8.3 | planned in phase 8 |
| 40 | Practice exercise 2: watch routing on 3 paper and 3 news questions | Journey line and the routing traces (phase 4, phase 10). The learner runs the questions | covered: learner run |
| 41 | Practice exercise 3: delete the "semantic meaning" sentence and compare | Phase 4 exercise; `test_router_rules_name_the_configured_topic_and_ask_for_meaning` fails when the sentence is removed | covered: learner run |
| 42 | Practice exercise 4: change top-k to 2 and 8 | `AGENT_TOP_K`, phase 2 exercise | covered: learner run |
| 43 | Practice exercise 5: own PDF | `DOC_PATH`, `PDF_TOPIC`, phase 2 stage 2.3 | covered: learner run |
| 44 | Practice exercise 6: add a third tool (today's date) | Not built. It needs a tool node, which this design does not have (the model never calls tools). The learner can add a node in phase 10 | out of scope: design choice (section 8) |
| 45 | Practice exercise 7: time the same question on each brain | Phase 8, stage 8.3 | planned in phase 8 |
| 46 | Practice exercise 8: a mini use case with 5 questions, 3 for the PDF and 2 for the web | Phase 8, stage 8.1: the learner writes the eval set | planned in phase 8 |
| 47 | Quick quiz, glossary, questions learners ask | Reading material. The recall questions in `docs/STAGES.md` cover the concepts | out of scope: reading |
| 48 | Real-world use cases (bank, hospital, HR, delivery, college, legal) | Reading material. The eval uses the handbook fixture only | out of scope: reading |
| 49 | Plain RAG versus agentic: when to choose each | Reading material. Phase 8 gives the numbers for this project | out of scope: reading |
| 50 | Deployment: EC2, FastAPI, load balancer, queue | Azure Container Apps notes are optional in phase 9. The FastAPI layer is not part of this project | out of scope: phase 9 optional, Azure not AWS (AGENTS.md) |
| 51 | "When things break" table | Covered as failure modes in section 9, with tests for the code-level rows | covered |
| 52 | Dark mode, study-guide navigation | Site UI | out of scope: UI |

Count: 52 rows. Covered 17 (built here, or a learner run on built code). Planned in phase 8 (not built yet) 5: rows 31, 32, 39, 45, 46. Added in the fix pass 13. Changed 8. Out of scope 9 (UI, reading material, deployment, the v1 vector store, and the third-tool exercise). Rows covered in phase 8 have a spec and no code yet; `code/README.md` says so.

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
11. Document grading uses the fast model, one call per retrieved passage. Every other model call uses the main model (ADR-004).
12. Every model call for one run passes a rate gate at `MAX_RPM` calls per minute. A provider 429 is retried twice at 2 s and 4 s; other errors are raised at once.
13. Chunks: a paragraph over 1,500 characters is cut at word boundaries with 150 characters of overlap. Ids stay `p<page>-c<n>`.
14. The document is `DOC_PATH`. A `.pdf` path that is missing is downloaded once from `DOC_URL`; an existing file is never replaced.
15. The router reads `PDF_TOPIC`, a one-line description of the document. The router never opens the document.
16. Every question and reply is appended to `ANSWERS_LOG` (default `answers_log.md`); an empty value turns it off (ADR-006). Each answer ends with a journey line: route, relevant, grounded, rounds, time.
17. A no-key simulator (`cli --simulate`) runs the real graph with rule-based replies. A plain RAG baseline (`cli --plain`) makes one model call with the same store.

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
| Data retention | no store between runs. Question and reply are appended to a local `answers_log.md` by default (ADR-006), gitignored; set `ANSWERS_LOG` empty to turn it off. The handbook in this repo is fictional | design rule, amended for this learning project |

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
| Fast model for grading | the same model for everything (site: `RAG_LLM_MODE=same`); Groq (site) | a second deployment on the learner's stack (ADR-004) | The per-passage grader is the most frequent call; the split keeps it cheap. Setting both names to one model gives the site's `same` mode |
| Rate limit default | the site's `MAX_RPM=10` | `MAX_RPM=60` | Seven calls per question at 10 per minute is about 36 seconds of pacing alone (six gaps of 6 s), which breaks the 8 s p95 target in section 2. The site's 10 is the free-tier setting, set it in `.env` |
| Answers log | no log (the earlier rule) | a local diary, on by default, off with an empty `ANSWERS_LOG` (ADR-006) | The site's compare-runs step needs the record; the file stays local and gitignored |
| Untrusted text in prompts | paste the passage (earlier) | `<passage>` tags, escaped closing tags, a rule that text is data (ADR-007) | Lowers the injection risk at no extra model cost; code still checks routes and ids |
| Chunking | one passage per paragraph (earlier) | one passage per paragraph, long paragraphs cut to about 1,500 characters with 150 overlap | The site's chunk size and overlap; the pypdf single-line-break gap in the known gaps |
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
- `app/graph/nodes_route.py`, `nodes_web.py`, `nodes_answer.py`: node functions. The web node has its own file, so phase 3 code does not import the web layer.
- `app/core/ratelimit.py`: `RateGate`, the calls-per-minute pacing for one run.
- `app/core/answers_log.py`: appends one entry per question to `ANSWERS_LOG`.
- `app/ingest/download.py`: `download_if_missing`, for a PDF at `DOC_URL`.
- `app/baseline.py`: `plain_rag()`, the one-call baseline.
- `app/simulate.py`: the no-key simulator and `RulesChatModel`.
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
    deadline: RunDeadline | None   # the run's time budget, set by the runner per question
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
| Question and reply | appended to `answers_log.md` after each run (ADR-006); empty `ANSWERS_LOG` turns it off | the learner reads the file; nothing else reads it |
| Production store (phase 9) | pgvector table: `passage_id`, `source`, `page`, `text`, `embedding` | vector search behind the same `ChunkStore` interface |

There is no per-user data in v1, so there is no user filter yet. If you add private documents, `search` must take a `user_id` from the authenticated request, apply it as the first filter in every query, and never take it from the model.

## 8. Security and isolation

- **Identity:** none in v1, because there is one shared handbook. Private documents need an authenticated `user_id` passed through config and filtered in every store query (see section 7).
- **The model does not choose control:** the router picks one of three fixed routes. Only the graph calls web search. Citation ids must match the evidence set, and the check is code.
- **Untrusted text:** handbook and web text are data. Every passage is wrapped in `<passage>` tags, a closing tag inside a passage is escaped, and every model that reads passages is told to treat them as data (ADR-007, `app/graph/prompts.py` `fence` and `UNTRUSTED`). The grounding grader checks claims against the cited text. A web page can change wording in an answer. It cannot add a route or a tool call, and it cannot cite an id outside the evidence. Residual risk: a page can still mislead a claim that stays inside its own text. The grounding grader and the answer grader are the mitigation, and the faithfulness eval measures them.
- **Pacing and retries:** every call waits at `RateGate` (section 2, requirement 12). A 429 is retried twice. Other errors stop the run, so a broken key is not hidden behind retries.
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
| Run takes too long (up to 13 calls at the default cap) | `RUN_DEADLINE_S` (120 s). The run stops at its next model call with `timed_out=True`; a call in flight is not cancelled | `test_run_deadline.py::test_a_run_past_its_deadline_ends_with_a_timeout_reply_before_the_generator` |
| Keyword miss on other word forms ("charged" vs "charge", "cancel" vs "cancellation") | retrieval or grading may miss; the run goes to the web or refuses. Suffix stripping covers "refunded" vs "refund" | phase 8 measures Recall@3; `test_refunded_matches_refund` (`test_text.py`) covers the suffix case |
| Process restart | nothing is lost (no per-user state); the handbook reloads at start | live check |
| Provider rate limit (HTTP 429) | `ask()` waits 2 s, then 4 s, then raises after the third try | `test_a_429_is_retried_and_the_second_try_wins`, `test_three_429s_give_up_and_raise` |
| Burst of calls over `MAX_RPM` | `RateGate` spaces calls evenly; no call is dropped | `test_calls_are_spaced_by_sixty_over_max_rpm` |
| Passage tries to close its block or give an order | escaped closing tag; passages are data by rule; route and ids stay code-checked | `test_a_closing_tag_inside_a_passage_cannot_end_the_block_early` |
| Paragraph longer than about 1,500 characters (pypdf pages) | cut at word boundaries with 150 characters of overlap | `test_neighbouring_pieces_overlap_so_no_word_is_lost` |
| Document file missing and no `DOC_URL` | `ValueError` naming `DOC_URL` before any work | `test_a_missing_file_without_a_url_says_what_to_set` |
| `ANSWERS_LOG` path cannot be written | the write raises after the reply is printed; not handled in v1 (known gap) | not tested |
| `MAX_RPM=0` or empty `PDF_TOPIC` | `ValueError` at construction | `test_bad_limits_fail_when_constructed` |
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

**Plain RAG baseline (phase 8, stage 8.2).** Run `cli --plain` on the same 10 routing questions and 12 passage questions. Report the plain answer's correctness by hand on the 12 passage questions, next to the agent's. The baseline makes one model call, so its cost and latency are the floor the agent is measured against.

**The simulator is not a quality check.** `cli --simulate` uses rules for every reply, so its numbers prove nothing about a model. It is for the flow and the trace only.

## 11. Cost and latency budget

| Path | Model calls | Typical | Worst case |
|---|---|---|---|
| Handbook answered in round 1 | router 1, doc graders 3, generate 1, grounding 1, answer 1 | 7 | 7 |
| Handbook, failing checks, 3 rounds | router 1, doc graders 3, then 3 × (generate, grounding, answer) | 13 | 13 |
| Web route | router 1, then generate, grounding, answer per round | 4 | 10 |
| Direct route | router 1, direct answer 1 | 2 | 2 |

Review note (26 Nov 2026): the worst cases above assume the default cap of 3 rounds. At the maximum cap of 5, the handbook path with failing checks is 19 calls (1 + 3 + 5 × 3) and the web route is 16 (1 + 5 × 3).

Web search calls are separate from model calls. Rough estimate, to check in phase 8: about 2,500 input tokens and 300 output tokens on the typical path, since each grader sees one passage of about 80 words. Cost target: at or under ₹0.50 per answered question on the Foundry price sheet of the test day. Measure it. Do not quote a price from memory.

Pacing: `MAX_RPM` (default 60) spaces calls. At 10 calls per minute, the typical 7-call path waits about 36 seconds in six gaps of 6 s before the last call is made, so the p95 target assumes a paid tier or a higher `MAX_RPM`.

Latency: calls run in sequence. The typical path is about 7 sequential calls. Grading the three passages in parallel would make it 5 (a phase 8 option, not built). Each call times out (30 s Azure, 120 s Ollama). The whole run has a budget of 120 s (`RUN_DEADLINE_S`), checked before each call (section 12).

## 12. Open questions

**Decided 27 Nov: reference default; learner may change.**
- Word forms: light stemming is in, so "passes" matches "pass" (`app/core/text.py`, "es" after s, x, ch or sh).
- Run deadline: 120 s per question (`RUN_DEADLINE_S`). It is checked before each model call. A call already in flight is not cancelled, so the run can exceed the budget by one call's timeout.

1. At what miss rate does keyword coverage cost more than the pgvector work? Phase 8 gives the number.
2. Should the document grader see the whole page as well as the paragraph?
3. Should the grounding grader use a different model from the generator, to avoid a model grading its own work?
4. Some local reasoning models spend the whole token budget on thinking. Which local model is good enough for the graders?
5. **Closed 27 Nov:** the whole run has a 120 s budget (`RUN_DEADLINE_S`, `app/core/deadline.py`). A run that runs out returns `timed_out=True` with no answer text. Confirm 120 s against measured latency in Phase 8.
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
