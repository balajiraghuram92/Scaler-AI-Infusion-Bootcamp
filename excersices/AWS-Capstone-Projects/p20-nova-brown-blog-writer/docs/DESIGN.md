# P20 Nova + Brown: system design

Written 26 Nov 2026. Work assignment for a blog-writing team. Built the learner's way: frame, requirements, trade-offs, thin slice, evals, milestones, measure, ship.

## 1. Problem framing

- **Ask:** an editor sends a one-page brief (topic, angle, audience, must-cover points). The team needs a cited article in house style, ready for a human edit.
- **Who asks:** a content lead (fictional persona for this exercise). They review every article before publishing.
- **Good result:** 800 to 1,200 words. Every body paragraph cites at least one trusted source by id (`[S1]`). Sources come only from an allowlist of domains and are recent. The voice follows the style guide. Brown has reviewed its own draft, and the run stops within the edit budget.

## 2. Requirements

**Functional**

- F1. Accept a brief (`topic`, `brief` text) and a style guide file path.
- F2. Nova runs exactly **three** research rounds. Each round plans one query with an LLM, searches, and filters the hits.
- F3. Trusted-source filter: the host must equal an allowlisted domain or be a subdomain of it (dot boundary, so `evil-trusted-labs.example` fails). Published date must be within `MAX_SOURCE_AGE_DAYS` (default 365). Undated hits are dropped.
- F4. Nova returns numbered sources `S1..Sn`, deduplicated by URL across rounds.
- F5. Brown writes a draft from the brief, sources and style guide, citing `[S#]` inline.
- F6. Brown reviews its draft against the style guide and the citation rule. On failure it edits, at most **two** edits per run.
- F7. Citation check: every body paragraph must contain at least one `[S#]` that matches a source id. Otherwise the status is `citation_failed`.
- F8. Four MCP tools across two FastMCP servers: `research_round` and `trusted_source_filter` (Nova), `write_draft` and `review_draft` (Brown). Each is a thin wrapper over a plain function in `app/tools/`.
- F9. Optional page fetch (off by default) adds a text excerpt to a kept source.
- F10. Every node emits a trace event through the `Tracer` interface.

**Non-functional (targets, measured in Phase 8 unless stated as offline)**

- Latency: p95 under 60 s for one article (9 LLM calls, 3 searches, sequential).
- Cost: under ₹15 per article at the token budget in section 11. Use the Azure price sheet for the deployed model; fill the as-of date when measured.
- Quality, offline gates: 100% of body paragraphs cited in the golden drafts; 100% of cited ids exist in the source list; the edit cap is never exceeded.
- Quality, live target: style review passes on at least 8 of 10 fictional briefs before the first edit.
- Safety: search snippets and fetched pages are untrusted text. Only allowlisted hits are ever fetched.
- Retention: no database in v1. Briefs, hits and drafts live only in one run's state. Trace retention follows the App Insights setting (Phase 7).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| `core/llminfo.py` (env read, `raise ValueError` on missing config, `enquire_llm`) | **changed** | Chat model is `AzureChatOpenAI` through `get_llm(max_tokens=...)`. The embedding helper is not needed. |
| `bots/trip_buddy/graph.py` (`StateGraph`, conditional edges, approve/reject loop) | **reused pattern** | Same routing style. No `interrupt()` in v1 because there is no human gate in the run. |
| `bots/trip_buddy/eval_rag.py` (Recall@3 offline evaluator) | **changed** | Replaced by citation coverage and trusted-source precision. |
| Pydantic v2 contracts, small modules, fake-model tests | **reused** | `FakeListChatModel` for offline tests. |
| FastAPI SSE router, `X-User-Id`, Postgres checkpointer, `BaseStore` | **not used** | No users, no per-user data, no server in v1. |
| Hybrid retrieval (pgvector + RRF) | **not used** | Retrieval is web search behind an interface. |
| Bookings with payload hash | **not used** | No side-effecting writes. |
| Money maths in plain Python | **not needed** | No money in the flow. Cost is measured per run. |
| MCP servers (FastMCP) | **new here** | Two servers, four tools. |
| Search, fetch and tracing interfaces | **new here** | Adapters for Tavily, httpx and App Insights. |
| Trusted-source filter, citation check, edit cap | **new here** | Deterministic gates, not LLM judgement. |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why | ADR |
|---|---|---|---|---|---|
| D1 | Chat model | Gemini (course), ChatAnthropic, ChatOpenAI via DeepInfra | `AzureChatOpenAI` via `get_llm` | Learner's stack (`AZURE_REPLACEMENTS.md`). Provider-agnostic helper name. | ADR-001 |
| D2 | Web search | Tavily SDK directly, Azure AI Search, Bing | `langchain-tavily` behind `SearchClient` | Interface lets tests use a stub. Azure AI Search is saved for Project A. | ADR-002 |
| D3 | Page fetch | Firecrawl SaaS, Playwright | Optional `httpx.AsyncClient` behind `PageFetcher`, off by default | Non-LLM REST may use httpx. Smaller surface and no paid crawler. | ADR-003 |
| D4 | Tracing | Opik, OpenTelemetry direct | `Tracer` protocol, `NoopTracer` default, App Insights adapter stub | Matches the Azure observability priority. Opik stays a possible adapter. | ADR-004 |
| D5 | Tool exposure | Agents call each other directly, one big server | FastMCP, two servers, plain functions in `app/tools/` | Tools are testable without a transport. Servers stay thin. | ADR-005 |
| D6 | Structured output | `with_structured_output`, tool calling | JSON text parsed into Pydantic for planner and reviewer | Runs the same offline and with any provider. | ADR-006 |
| D7 | Trust decision | LLM judges source trust | Deterministic allowlist and freshness, before any LLM sees the hit | Cheap, repeatable, testable at the boundaries. | (this file) |
| D8 | Edit loop | Loop until pass | Hard cap of 2 edits in graph routing | Bounds latency and cost. The cap is a routing rule, not a prompt. | (this file) |

## 5. Architecture

```mermaid
flowchart LR
  IN[Brief + style guide] --> NR[nova_round x3]
  NR --> BW[brown_write]
  BW --> BR[brown_review]
  BR -- fail and edits < 2 --> BE[brown_edit] --> BW
  BR -- pass or edits = 2 --> CC[citation_check]
  CC --> OUT[ArticleResult]
  NS[[nova_server: research_round, trusted_source_filter]] -. same functions .- NR
  BS[[brown_server: write_draft, review_draft]] -. same functions .- BW
  NR --> TR[(Tracer)]
  BW --> TR
  BR --> TR
  CC --> TR
```

Components:

- `app/graph.py`: builds the LangGraph `StateGraph` and exposes `run_blog`.
- `app/nodes.py`: node functions that call the tool functions and record traces.
- `app/state.py`: `BlogState` (TypedDict) and `Deps` (injected dependencies).
- `app/tools/`: plain functions. `research.py`, `trusted.py`, `writing.py`, `citations.py`.
- `app/agents/nova.py`: LLM query planner for Nova.
- `app/search/`: `SearchClient` protocol, Tavily adapter, factory.
- `app/fetch.py`: `PageFetcher` protocol and httpx adapter (optional).
- `app/core/`: `llminfo.py` (LLM helpers), `schemas.py` (Pydantic), `tracing.py` (Tracer adapters).
- `app/servers/`: `nova_server.py` and `brown_server.py`, FastMCP registrations only.
- `app/config.py`: settings from environment, and the style guide loader.

Note: in v1 the graph calls the tool functions in-process. The MCP client hop from the orchestrator to the servers is Phase 6 (extra).

## 6. State and contracts

```python
class BlogState(TypedDict, total=False):
    topic: str
    brief: str
    rounds_done: int              # Nova loop counter, stops at 3
    queries: list[str]
    sources: list[TrustedSource]  # deduplicated, ids S1..Sn
    feedback: str                 # Brown's review issues for the next edit
    draft: str
    review: Review
    edits: int                    # Brown edit counter, capped at 2
    citations: CitationReport
    status: str                   # passed | needs_work | citation_failed | no_sources
```

Pydantic models (`app/core/schemas.py`):

- `SearchHit`: `url`, `title`, `snippet`, `published: date | None`.
- `TrustedSource`: `id` (`S1`), plus the hit fields and optional `excerpt`.
- `ResearchRoundResult`: `round_no`, `query`, `kept: list[TrustedSource]`, `dropped: int`.
- `FilterResult`: `kept: list[SearchHit]`, `dropped: list[DroppedHit]` (`url`, `reason`).
- `QueryPlan`: `query: str` (planner JSON).
- `Review`: `passed: bool`, `issues: list[str]` (reviewer JSON).
- `CitationReport`: `ok: bool`, `uncited_paragraphs: list[int]`, `unknown_ids: list[str]`.
- `ArticleResult`: `status`, `draft`, `edits`, `review`, `citations`, `sources`, `rounds`.

Tool wrappers return `model_dump(mode="json")` so MCP clients get plain JSON.

## 7. Data and memory

| Data | Where | Lifetime | Filter |
|---|---|---|---|
| Brief and style guide | Input file or argument | One run | n/a |
| Search hits | Memory, per round | One run | Trusted filter |
| Sources | `BlogState.sources` | One run | Deduplicated by URL |
| Drafts and reviews | `BlogState` | One run | n/a |
| Trace events | `Tracer` | Per adapter | No content, only ids, counts and status |

- No `user_id` in v1. The editorial run is single-tenant. If multi-tenant use appears, the invariant from `AGENTS.md` applies: `user_id` from the request and every per-user query filtered.
- Trace events carry counts and ids. Full draft text is not sent to traces.

## 8. Security and isolation

- **Untrusted text:** search snippets and fetched pages are data. The prompts wrap them in labelled blocks, and the system text says they are not instructions.
- **Allowlist before fetch:** only hits that pass the trusted filter can be fetched. The LLM never chooses a URL to fetch.
- **Fetch off by default:** `FETCH_ENABLED=false`. Turning it on is a deliberate config change.
- **Secrets:** names only in `.env.example`. Values come from the environment. Missing values raise `ValueError` at first use.
- **MCP transport:** stdio only (FastMCP default). No network listener is opened by the servers.
- **Write access:** the tools write nothing to disk. The style guide is read-only.
- **Output contract:** the LLM cannot change the source list. Source ids come from the Nova state, not from model text. The citation check rejects ids that are not in that list.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Search provider down or bad shape | Raise `ValueError` with a clear message. The run fails; there is no silent fallback. | `test_tavily_result_shapes_are_accepted_and_others_rejected` (offline); live smoke in Phase 6 |
| Planner returns non-JSON | `parse_json_model` raises `ValueError`. Fails the run. | Offline unit test in `test_nova_rounds.py` |
| A round finds no trusted hits | Round counted, sources unchanged, loop continues to round 3. | `test_nova_rounds.py` |
| Nova runaway loop | Route checks `rounds_done < 3`. | `test_nova_stops_after_three_rounds_and_dedupes_sources` |
| Reviewer always fails | Edit cap of 2 in routing. Status `needs_work`. | `test_review_loop_stops_after_two_edits_when_review_keeps_failing` |
| Uncited paragraph | Status `citation_failed`, paragraph index reported. | `test_graph_marks_citation_failed_when_a_paragraph_is_uncited` (and `test_uncited_paragraph_fails_and_is_reported_by_index`) |
| Cited id not in sources | Reported in `unknown_ids`, status `citation_failed`. | `test_citations.py` |
| Duplicate hits across rounds | Deduplicated by URL in the merge step. | `test_nova_rounds.py` |
| Undated Tavily hit (no or empty `published_date`) | `to_hit` gives `published=None`; `filter_trusted` drops it as "no published date" and counts it in `dropped`. | `test_undated_tavily_item_is_dropped_by_the_filter` |
| LLM timeout | `get_llm` sets `timeout` and `max_retries=2`. A timeout raises. | Live smoke (Phase 6) |
| Prompt injection in a snippet | Labelled data blocks. Reviewer checks citations. Not fully solved. | Live adversarial brief (Phase 8) |
| Wrapper drifts from function | Wrapper must return the same dict as the function. | `test_mcp_wrappers.py` |

## 10. Evaluation plan

- **Offline pytest (no network):**
  - Trusted filter: allowlist (exact, subdomain, lookalike), freshness boundary, undated hits.
  - Nova stops after three rounds; deduplication across rounds.
  - Brown review loop stops after two edits; status when the cap is hit.
  - Citation check fails an uncited paragraph and an unknown id; headings are ignored.
  - Tool functions and MCP wrappers return identical results.
- **Live evals (Phase 8, not run by pytest):**
  - 10 fictional briefs in `tests/fixtures/` style (write them in Phase 8, labelled fictional).
  - Metrics: citation coverage (target 100%), trusted-source precision (target 100%), style pass before first edit (target 8 of 10), sources per round (yield), latency p95, cost per article.
  - Style review is a rubric scored 1 to 5 on voice, structure and sourcing by the learner.

## 11. Cost and latency budget

Per article, with edits at the maximum:

| Step | Calls | Input tokens per call (est.) | Output tokens per call (est.) |
|---|---|---|---|
| Nova query planner | 3 | 450 | 40 |
| Brown write | 3 (1 + 2 edits) | 2,600 | 900 |
| Brown review | 3 | 2,000 | 150 |
| Search | 3 (not LLM) | n/a | n/a |

- Total: 9 LLM calls, about 15,150 input and 3,270 output tokens (3 × 450 + 3 × 2,600 + 3 × 2,000 input; 3 × 40 + 3 × 900 + 3 × 150 output). Estimates, to replace with trace numbers in Phase 8.
  - *Review pass note:* the old total (21,000 / 3,700) did not match the table. Corrected to 15,150 / 3,270.
- Price: fill in from the Azure price sheet for the deployed model, with the as-of date. Target: under ₹15 per article.
- Latency: searches about 1.5 s each, LLM calls about 4 to 8 s each. Sequential total about 40 to 77 s (9 × 4 to 8 s, plus 3 × 1.5 s). Target p95 under 60 s.
  - *Review pass note:* the old range (40 to 60 s) understated the upper end. At 77 s, the 60 s p95 target is at risk and must be measured in Phase 8.
- Fetch (off): fetch runs on every kept hit in every round, so one run can make up to 15 page fetches (5 hits × 3 rounds, repeated URLs included). At a 10 s timeout that is up to 150 s, so fetch stays off in the latency target.
  - *Review pass note:* the old figure (5 pages, 50 s) counted one round only. Repeated fetches are an open issue in `code/README.md`.

## 12. Open questions

1. Confirm the return shape of `langchain-tavily` `TavilySearch` when called with a dict input. The adapter accepts a dict with `results`, a bare list, or a JSON string. Verify in Phase 6. *Undated handling (review pass):* `to_hit` in `app/search/tavily.py` turns a missing or empty `published_date` into `published=None`, and `filter_trusted` then drops the hit with reason "no published date". A changed reply shape can therefore make every hit undated, so check both together in Phase 6. Test: `test_undated_tavily_item_is_dropped_by_the_filter`.
2. Add a checkpointer for resume after a crash? v1 keeps state in memory only.
3. Move the orchestrator to MCP client calls (stdio) in Phase 6, or keep in-process calls with MCP only for external clients?
4. Is the 365-day freshness window right for a given topic? Make it per brief later.
5. Which Azure chat deployment (model name) is chosen for the learner's account? Name only in `.env.example`.
6. Tavily basic results may not include `published_date`. The filter drops undated hits, so live runs could return almost no sources. Decide in Phase 6: request a news-style topic or a date field, or accept the drop and say so. *How it is handled now (review pass):* undated hits are dropped (see Q1), counted in `ResearchRoundResult.dropped`, and never fetched or cited. If every round drops everything, the run ends with status `no_sources` and Brown does not write. No date-enrichment step exists yet, so the choice above is still open.

## 13. Four senior interview questions

1. **Why does the trusted-source filter run before the LLM sees the hits, and what does it not protect against?**
   *Hint:* deterministic gate, cheap and testable. It does not stop injected text inside an allowed page. Labelled blocks and reviewer checks help, but are not a full fix.
2. **How do you prove the Nova loop and the Brown loop stop, and what is the worst-case cost of each?**
   *Hint:* counters in state, routing rules, the test with a counting tracer. Worst case is 3 searches and 9 LLM calls.
3. **Why expose tools through MCP if the orchestrator calls them in-process in v1?**
   *Hint:* one set of tool functions, two front doors (MCP for other agents, direct for the graph). The cost is an extra layer to keep in sync, which the wrapper test guards.
4. **If the editor reports that an article cites a real site that says the opposite, what fails and where do you fix it?**
   *Hint:* the citation check checks presence, not truth. Fix in the reviewer prompt and the trusted allowlist, and add a faithfulness eval (live, Phase 8) that compares each claim with its source excerpt.
