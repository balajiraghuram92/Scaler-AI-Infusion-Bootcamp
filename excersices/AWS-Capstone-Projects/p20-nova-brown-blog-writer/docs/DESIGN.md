# P20 Nova + Brown: system design

Written 26 Nov 2026. Fix pass 27 Nov 2026: scope table added, scope gaps closed, the audit bug fixed. Work assignment for a blog-writing team, built the learner's way: frame, requirements, trade-offs, thin slice, evals, milestones, measure, ship.

## Scope from the site page

Source: the site's three pages for Project 20 (problem statement, solution walkthrough, simulated run). Each row says where we cover the item, or why it is out of scope. Counts (28 Nov, after the build pass): **covered 49, partly covered 4, added 2 (not written), out of scope 11** (66 rows; S66 added in the second audit, which recounted these totals; S66 moved to covered on 29 Nov). Items closed in the 27 Nov open-items pass that the site does not list are in "Open-items pass" below the table.

| # | Site deliverable, lab, test, metric or milestone | Status | Where we cover it, or why not |
|---|---|---|---|
| S1 | Nova turns a guideline into research.md | covered | P2 links, P3 loop, P3.2 compile (`app/nodes.py` `nova_compile_node`), P6 scrape |
| S2 | Extract GitHub, YouTube, other web and local references from the guideline | covered | `app/tools/links.py` `extract_links`; Phase 2 stage 2.1 |
| S3 | Copy local .py, .ipynb and .md files | covered | `app/tools/local.py` `read_local_file`; Phase 2 stage 2.1 |
| S4 | Summarise GitHub repos (gitingest) | covered (fakes) | `summarise_repo` in `app/tools/media.py` with a fake reader; `HttpxRepoReader` in `app/tools/media_clients.py` (GitHub REST, not run). `tests/test_media.py`. gitingest itself is not used |
| S5 | Transcribe YouTube videos | partly covered | `transcribe_video` in `app/tools/media.py` with a fake reader (`tests/test_media.py`). 28 Nov: `YouTubeTranscriptReader` in `app/tools/transcripts.py` takes any `TranscriptClient` (link check, empty transcript refused); tested with `FakeTranscriptClient` (`tests/test_transcripts.py`). The live client is not chosen; `UnwiredTranscriptReader` stays the default and fails |
| S6 | Scrape and clean web pages, 4 at a time, with timeouts | covered | `app/tools/scrape.py` (concurrency 4, 10 s timeout); Phase 6 stage 6.3 |
| S7 | Firecrawl scraping | out of scope | Paid hosted crawler. Replaced by httpx (ADR-003, ADR-008) |
| S8 | Research loop, 3 rounds, each planning gap-filling queries | covered | `app/agents/nova.py` `plan_query`; Phase 3 stage 3.1 |
| S9 | Web search API: Perplexity by default | out of scope | Second paid provider. Tavily is the search adapter (ADR-002, ADR-008) |
| S10 | Tavily as an alternative search provider | covered | `app/search/tavily.py`; Phase 6 stage 6.1 |
| S11 | Score each result for trust, authority and relevance, keep the good ones | covered | Trust and authority: allowlist and freshness (P1). Relevance: `app/tools/relevance.py` (P1). LLM scoring out of scope (ADR-009) |
| S12 | Pick up to 5 sources to scrape in full | covered | `select_for_scrape` in `app/tools/relevance.py`; Phase 6 stage 6.3 |
| S13 | Combine into research.md with collapsible blocks and URLs | covered | `app/tools/research_file.py`; Phase 3 stage 3.2 |
| S14 | Stop and ask the user when a step succeeds on zero items | covered | `app/core/errors.py` `require_some` raises `ResearchStepFailed`; the client asks (client not written, S27) |
| S15 | Brown loads guideline, research, six profiles and example articles | covered | `load_profiles` and `load_examples` in `app/config.py`; Phase 0 stage 0.2 |
| S16 | Detect diagram requests and generate Mermaid in parallel before writing | covered | `app/tools/diagrams.py` (`asyncio.gather`); Phase 4b |
| S17 | Write a first draft that follows the outline and the research | covered | `app/tools/writing.py` `write_draft`; Phase 4 stage 4.1 |
| S18 | Review against guideline and profiles, with specific located comments, at most 5 | covered | `Review` and `ReviewItem` in `app/core/schemas.py`; cap in code (`REVIEW_CAP`); Phase 4 stage 4.1 |
| S19 | Edit to address the comments; repeat up to a configurable number of rounds (3 by default) | covered | `MAX_EDITS` (default 3, range 1 to 5) in `app/config.py`; edit node `app/nodes_brown.py`; Phase 4 stage 4.2 |
| S20 | Stop early when the reviewer has nothing to say | covered | `Review.passed` and `review_router` in `app/graph.py` |
| S21 | Save every version (article_000.md, article_001.md, ...) | covered | `version_name` and `write_text` in `app/tools/files.py`; Phase 5 stage 5.2 |
| S22 | Human editing: whole article, or a selected line range | covered | `edit_whole` and `edit_selection` in `app/tools/editing.py`; Phase 4 stage 4.3 |
| S23 | Nova and Brown as MCP servers with tools, prompts and resources, over stdio and HTTP | covered (not run) | `app/servers/`. Stdio in code. HTTP is a `mcp.run` transport flag, not run |
| S24 | Terminal client that lists tools, loads prompts and lets an LLM call them | partly covered | `app/client.py`: `tools`, `prompts`, `prompt` and `call` over a fake session (`tests/test_client.py`). 28 Nov: the LLM tool loop is built in `app/agents/tool_loop.py` (LangChain tool calling, step cap `MAX_TOOL_STEPS` = 6, tested with `ScriptedToolModel`, `tests/test_tool_loop.py`). The client does not yet drive that loop. `McpSession` and `connect_stdio` are read statically |
| S25 | One composed MCP server with an end-to-end prompt | covered (offline) | 28 Nov: `app/servers/composed_server.py` registers the Nova and Brown tools, prompts and resources on one FastMCP v1 server, plus `full_article_workflow`. Parity tests in `tests/test_composed_server.py`. Not run over stdio or HTTP (ADR-010). Phase 9b stage 9b.2 |
| S26 | Configurable models, thinking levels, rounds and paths in YAML or env | out of scope | Env variables and constants (`app/config.py`, `.env.example`), not YAML, follow the learner's convention (`AGENTS.md`). Thinking levels are a Gemini setting |
| S27 | Reliability: LLM retries, scrape concurrency and timeouts, clear failures | covered | `max_retries=2` in `get_llm`; scrape limits (S6); `ResearchStepFailed` (S14) |
| S28 | Testable offline with a fake model | covered | `tests/fakes.py`, `FakeListChatModel`; every phase |
| S29 | Observable: every run traced, including each LLM call | covered | `JsonlTracer`, `TraceCallback` (`app/core/callbacks.py`); Phase 7 |
| S30 | Opik tracing | out of scope | Hosted service with an account (ADR-008). Tracer protocol keeps the door open |
| S31 | LLM-as-judge metrics against an evaluation dataset | covered | `app/evals/judge.py`, `app/evals/dataset.py`; Phase 8. Live scores not run |
| S32 | Dataset split: 6 samples, 2 few-shot, 1 validation, 3 test | covered | `split_samples` in `app/evals/dataset.py`; `tests/fixtures/eval_samples.json` (fictional) |
| S33 | Metric follows_gt (compare with the ground-truth article) | covered | `METRICS["follows_gt"]`; per section since 27 Nov (`section_verdicts`, `app/evals/judge.py`) |
| S34 | Metric user_intent (guideline adherence and research anchoring) | covered | `METRICS["user_intent"]`; per section since 27 Nov (`section_verdicts`) |
| S35 | Compare two model configurations (flash vs pro) | covered (not run) | Planner and writer deployments are separate variables (Phase 0, cost-aware). The live comparison is not run. Stage 8.2 names the live report but has no comparison template (gap, second audit) |
| S36 | Cost-aware: fast model for most steps, stronger model for planning | covered | `AZURE_OPENAI_PLANNER_DEPLOYMENT` vs `AZURE_OPENAI_CHAT_DEPLOYMENT` (`get_llm`, `deployment_var`) |
| S37 | Python with uv, each component its own uv project | out of scope | Packaging choice. One `requirements.txt` for this folder (learner's setup) |
| S38 | LLMs: Gemini through LangChain google_genai | out of scope | Azure OpenAI through `get_llm` (ADR-001, ADR-008) |
| S39 | Agents talk only through files and MCP, no shared database | covered | ADR-007 (files), MCP servers (`app/servers/`); no database |
| S40 | Deliverable: source code for Nova server and client, Brown, integration layer | partly covered | Nova and Brown servers covered. Client and composed server: rows S24, S25 |
| S41 | Deliverable: a README that gets a new engineer from clone to article in 15 minutes | covered (not run) | `code/README.md`; the 15-minute claim is untested |
| S42 | Deliverable: a sample folder (guideline, research, article, drafts) | added, not written | Phase 9 stage 9.1. Needs a live run to produce real output |
| S43 | Deliverable: a passing offline test suite | covered | `code/tests/`; `pytest` (not run) |
| S44 | Deliverable: a short evaluation report with two configurations | added, not written | Stage 8.2 names the report but has no template yet (gap). Needs live numbers |
| S45 | Rubric: research quality 20% | covered | Sources (S11), loop (S8), scrape (S12). Measured in P8, not run |
| S46 | Rubric: writing quality 25% | covered | Profiles, review loop (S18 to S20), citations (Phase 5). Measured in P8, not run |
| S47 | Rubric: agent design 20% | covered | Two agents, fixed workflow for Brown, planner for Nova (`docs/DESIGN.md` section 4, D9 to D12) |
| S48 | Rubric: engineering 15% | covered | Config, retries, timeouts, offline tests (S27, S28, S43) |
| S49 | Rubric: observability and evals 10% | covered | S29, S31 to S34 |
| S50 | Rubric: documentation 10% | covered (not run) | `code/README.md`, ADRs 001 to 010 |
| S51 | Milestone M1: Brown on fixed research | covered | Phase 4 |
| S52 | Milestone M2: profiles and the review loop | covered | Phase 4 |
| S53 | Milestone M3: diagrams | covered | Phase 4b |
| S54 | Milestone M4: Nova tools, file layout | covered | Phases 2, 3, 6; `.nova/` written per round since 27 Nov (`record_round` and `nova_folder` in `app/tools/files.py`; `tests/test_nova_dir.py`) |
| S55 | Milestone M5: Nova as an agent, terminal client | partly covered | Prompt and resource covered (Phase 2). Terminal client partly covered (S24) |
| S56 | Milestone M6: Brown over MCP, composed endpoint | covered (offline) | Brown server (Phase 6). Composed endpoint written and tested offline (S25) |
| S57 | Milestone M7: fake-model tests, tracing, dataset, two judge metrics | covered | Phases 7 and 8 |
| S58 | Interview probes: why two agents, hallucination, review loop, injection, cost, scaling and provider swap | covered | `docs/DESIGN.md` section 13 (4 questions) and section 9 (failure modes). Cost and scaling in section 11 and Phase 9 stage 9.2 |
| S59 | Stretch: human approval between research and writing | out of scope | Needs an interrupt above the write, which the no-writes-above-interrupt rule restricts. Not in v1 |
| S60 | Stretch: publish to a CMS through another MCP server | out of scope | External account and paid service |
| S61 | Stretch: switch the writer to another provider by config | out of scope | Azure only (ADR-001). The deployment variables are the only switch |
| S62 | Stretch: deploy Nova as a container with Postgres | out of scope | Live infrastructure. Not part of v1 |
| S63 | Stretch: cache scraped pages and search results | covered | Not built as a separate cache. The scrape runs once per run (ADR-003). Persistent cache is an open item |
| S64 | Image URLs from research sent to the writer (up to 30) | out of scope | Fetching images adds an untrusted fetch surface. Text only in v1 |
| S65 | Per-section judge and outline parsing | covered | Heading-based outline parser `split_sections` and `section_verdicts` in `app/evals/judge.py` (27 Nov); `tests/test_judge_sections.py` |
| S66 | Deliverable: article.md ends with a numbered references list (site run: 17 references) | covered (29 Nov) | `app/tools/references.py` `number_citations` runs in `citation_check_node` (`app/nodes_check.py`). `[S#]` markers become `[n]` in order of first appearance (fenced blocks skipped), and a `## References` list follows the body with each cited source's title and URL. Uncited sources are not listed. Tests: `tests/test_references.py`, and `tests/test_article_files.py` checks the written file. The draft in state keeps `[S#]` for the citation check |

### Build pass (28 Nov)

- S25 and S56: composed server written (`app/servers/composed_server.py`, ADR-010), tested offline.
- S24: LLM tool loop with a step cap (`app/agents/tool_loop.py`), tested with a scripted model.
- S5: YouTube transcript reader behind a `TranscriptClient` interface (`app/tools/transcripts.py`), tested with a fake. The live transcript service is still not chosen (learner decision).
- Not built: a live run of any server over stdio or HTTP, a client that drives the tool loop, and the live transcript service.

### Open-items pass (27 Nov)

Closed in the same pass, and not site rows. Each one is listed in `code/README.md` under "Closed in the 27 Nov open-items pass".

- Per-section judging: `split_sections` and `section_verdicts` in `app/evals/judge.py` (S33, S34, S65).
- Relevance version 2: word forms, a small lexicon, and two-word phrases (D10, F4; ADR-009).
- The page fetcher and the GitHub reader are closed after every run (`close_fetcher`, `run_blog`; ADR-003).
- `style_guide.md` is read as an optional seventh profile (`load_profiles`). It was moved from `tests/fixtures/` into the profiles fixture folder.
- GitHub and YouTube readers are injected into the compile step, and their notes appear in research.md (S4, S5).
- The terminal client's commands are tested over a fake session (S24).

## 1. Problem framing

- **Ask:** an editor sends a one-page brief (topic, angle, audience, must-cover points). The team needs a cited article in house style, ready for a human edit.
- **Who asks:** a content lead (fictional persona for this exercise). They review every article before publishing.
- **Good result:** 800 to 1,200 words. Every body paragraph cites at least one trusted source by id (`[S1]`). Sources come only from an allowlist of domains and are recent. The voice follows the profiles. Brown has reviewed and edited its draft, and the run stops within the edit cap.

## 2. Requirements

**Functional**

- F1. Accept a brief (`topic`, `brief` text), the profiles folder (`PROFILES_DIR`) and an optional examples folder.
- F2. Nova runs exactly **three** research rounds. Each round plans one query with an LLM, searches, and filters the hits.
- F3. Trusted-source filter: the host must equal an allowlisted domain or be a subdomain of it (dot boundary). Published date must be within `MAX_SOURCE_AGE_DAYS` (default 365). Undated hits are dropped. Snippets that look like instructions are dropped.
- F4. Relevance: a hit must score at least 0.15 on the weighted word and phrase overlap with its title and snippet (`RELEVANCE_MIN`, ADR-009).
- F5. Nova returns numbered sources `S1..Sn`, deduplicated by URL across rounds. Each keeps the query that found it.
- F6. Compile: the best five sources (`MAX_SCRAPES`, one per domain first) are scraped with a concurrency of 4 and a 10 s timeout. If every scrape fails, the run stops with `ResearchStepFailed`. `research.md` is written to the article folder.
- F7. Brown detects diagram requests in the brief and generates Mermaid blocks in parallel before writing.
- F8. Brown writes a draft from the brief, profiles, sources, diagrams and examples, citing `[S#]` inline.
- F9. Brown reviews the draft and returns at most five located reviews. An empty list means the review passes.
- F10. On failure Brown **edits** the draft with the review comments (it does not rewrite it), at most `MAX_EDITS` times (default 3, range 1 to 5). Each version is saved as `article_NNN.md`.
- F11. Citation check: every body paragraph (not a heading or a diagram) must contain at least one `[S#]` that matches a source id. Otherwise the status is `citation_failed`.
- F12. `article.md` is the last version. Nothing is written when there are no sources.
- F13. MCP tools: Nova `extract_links`, `research_round`, `trusted_source_filter`; Brown `write_draft`, `review_draft`, `edit_draft`. Prompts and resources on each server (stdio in code).
- F14. Every node and every LLM call emits a trace event through the `Tracer` interface.

**Non-functional (targets, measured in Phase 8 unless stated as offline)**

- Latency: p95 under 60 s for one article. Sequential LLM calls (about 4 to 8 s each) plus three searches (about 1.5 s each) plus a scrape of five pages (at most about 20 s with concurrency 4 and a 10 s timeout). Measure in Phase 8.
- Cost: under ₹15 per article at the token budget in section 11.
- Quality, offline gates: 100% of body paragraphs cited in the golden drafts; 100% of cited ids exist in the source list; the edit cap is never exceeded.
- Quality, live target: style review passes on at least 8 of 10 fictional briefs before the first edit. Judge metrics (S31 to S34) are reported on the three test samples.
- Safety: search snippets and fetched pages are untrusted text. Only allowlisted, fresh, relevant hits are ever fetched. The LLM never chooses a URL.
- Retention: no database. Files stay in the article folder the caller chooses. Trace retention follows the sink (JSONL file or App Insights).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| `core/llminfo.py` (env read, `raise ValueError` on missing config, `enquire_llm`) | **changed** | Chat model is `AzureChatOpenAI` through `get_llm(max_tokens, deployment_var)`. Two deployments: writer and planner. |
| `bots/trip_buddy/graph.py` (`StateGraph`, conditional edges, approve/reject loop) | **reused pattern** | Same routing style, with explicit path maps. No `interrupt()` in v1. |
| `bots/trip_buddy/eval_rag.py` (Recall@3 offline evaluator) | **changed** | Replaced by citation coverage, trusted-source precision and the two judge metrics. |
| Pydantic v2 contracts, small modules, fake-model tests | **reused** | `FakeListChatModel` for offline tests. |
| FastAPI SSE router, `X-User-Id`, Postgres checkpointer, `BaseStore` | **not used** | No users, no per-user data, no server in v1. |
| Hybrid retrieval (pgvector + RRF) | **not used** | Retrieval is web search behind an interface. |
| Bookings with payload hash | **not used** | No side-effecting writes. |
| Money maths in plain Python | **not needed** | No money in the flow. Cost is measured per run. |
| MCP servers (FastMCP) | **new here** | Two servers, six tools (three each: `extract_links`, `research_round`, `trusted_source_filter`; `write_draft`, `review_draft`, `edit_draft`), two prompts, two resources. |
| Search, fetch and tracing interfaces | **new here** | Adapters for Tavily, httpx, JSONL and App Insights. |
| Trusted-source filter, citation check, edit cap | **new here** | Deterministic gates, not LLM judgement. |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why | ADR |
|---|---|---|---|---|---|
| D1 | Chat model | Gemini (site), ChatAnthropic, ChatOpenAI via DeepInfra | `AzureChatOpenAI` via `get_llm` | Learner's stack. Provider-agnostic helper name. | ADR-001, ADR-008 |
| D2 | Web search | Tavily SDK directly, Azure AI Search, Perplexity (site) | `langchain-tavily` behind `SearchClient` | Interface lets tests use a stub. | ADR-002, ADR-008 |
| D3 | Page fetch | Firecrawl (site), Playwright | `httpx.AsyncClient` behind `PageFetcher`, once at the end, five pages | Plain REST. Fetching every hit in every round was the old bug. | ADR-003 |
| D4 | Tracing | Opik (site), OpenTelemetry direct | `Tracer` protocol: JSONL sink, App Insights sink (logged until exporter), `TraceCallback` per LLM call | Offline trace file; Azure path later. | ADR-004 |
| D5 | Tool exposure | Agents call each other directly, one big server | FastMCP, two servers, plain functions in `app/tools/` | Tools testable without a transport. | ADR-005 |
| D6 | Structured output | `with_structured_output`, tool calling | JSON text parsed into Pydantic for planner and reviewer | Same offline and with any provider. | ADR-006 |
| D7 | Trust decision | LLM judges source trust | Allowlist, freshness and injection flag before any LLM sees the hit | Cheap, repeatable, testable. | ADR-009 |
| D8 | Edit loop | Loop until pass; rewrite with feedback | Review, then **edit** the draft, cap from `MAX_EDITS` (default 3) | Matches the newsroom model (site R2). Cap is a routing rule. | (this file, fix pass) |
| D9 | Hand-off | Memory only, database | Files in the article folder: `research.md`, `article_NNN.md`, `article.md` | A person can edit between agents. | ADR-007 |
| D10 | Relevance | LLM score per hit | Weighted word and phrase overlap with a small lexicon, threshold 0.15 (27 Nov) | Deterministic and testable. | ADR-009 |
| D11 | Review output | Free text issues | `ReviewItem` list, max five, cap enforced in code | Located, auditable comments. | (this file) |
| D12 | Cost split | One model everywhere | Planner deployment separate from writer deployment | Planning quality drives everything after it (site). | ADR-001 |

## 5. Architecture

```mermaid
flowchart LR
  IN[Brief + profiles] --> NR[nova_round x3]
  NR --> NC[nova_compile: scrape 5, research.md]
  NC -- sources --> BM[brown_media: diagrams]
  NC -- no sources --> CC
  BM --> BW[brown_write]
  BW --> BR[brown_review]
  BR -- reviews and edits < cap --> BE[brown_edit] --> BR
  BR -- passed or cap --> CC[citation_check: article.md]
  NS[[nova_server: extract_links, research_round, trusted_source_filter]] -. same functions .- NR
  BS[[brown_server: write_draft, review_draft, edit_draft]] -. same functions .- BW
  NR --> TR[(Tracer)]
  BW --> TR
  BR --> TR
  CC --> TR
```

Components:

- `app/graph.py`: builds the LangGraph `StateGraph`, the routers, `run_blog` and `build_live_deps`.
- `app/nodes.py`: Nova nodes (`nova_round_node`, `nova_compile_node`) and `merge_sources`.
- `app/nodes_brown.py`: Brown nodes (media, write, review, edit).
- `app/nodes_check.py`: `citation_check_node`; writes `article.md` with the numbered references (29 Nov).
- `app/state.py`: `BlogState` (TypedDict) and `Deps` (injected dependencies).
- `app/tools/`: plain functions. `research.py`, `trusted.py`, `injection.py`, `relevance.py`, `links.py`, `local.py`, `scrape.py`, `research_file.py`, `files.py`, `writing.py`, `diagrams.py`, `editing.py`, `citations.py`, `references.py` (29 Nov, numbered references).
- `app/agents/nova.py`: LLM query planner for Nova.
- `app/search/`: `SearchClient` protocol, Tavily adapter, factory.
- `app/fetch.py`: `PageFetcher` protocol and httpx adapter.
- `app/core/`: `llminfo.py`, `schemas.py`, `errors.py`, `tracing.py`, `callbacks.py`.
- `app/evals/`: dataset split and judge metrics.
- `app/servers/`: `nova_server.py` and `brown_server.py`, FastMCP registrations only.
- `app/config.py`: settings from environment, profile and example loaders, fixed limits.

Note: in v1 the graph calls the tool functions in-process. The MCP client hop is Phase 9b: the composed server is written and tested offline (28 Nov); it has not been run over a transport.

## 6. State and contracts

```python
class BlogState(TypedDict, total=False):
    topic: str
    brief: str
    rounds_done: int              # Nova loop counter, stops at 3
    queries: list[str]
    sources: list[TrustedSource]  # deduplicated, ids S1..Sn, excerpt after the scrape
    research: str                 # text of research.md
    media: list[str]              # Mermaid blocks
    feedback: str                 # Brown's review comments for the next edit
    draft: str
    review: Review
    edits: int                    # capped at settings.max_edits
    citations: CitationReport
    status: str                   # passed | needs_work | citation_failed | no_sources
```

Pydantic models (`app/core/schemas.py`):

- `SearchHit`: `url`, `title`, `snippet`, `published: date | None`, `excerpt`.
- `TrustedSource`: `SearchHit` plus `id` (`S1`) and `query` (the Nova query that found it).
- `ResearchRoundResult`: `round_no`, `query`, `kept: list[SearchHit]`, `dropped: int`.
- `FilterResult`: `kept`, `dropped: list[DroppedHit]` (`url`, `reason`).
- `LinkSet`: `github`, `youtube`, `web`, `local`.
- `QueryPlan`: `query: str` (planner JSON).
- `ReviewItem`: `profile`, `location`, `comment`. `Review`: `reviews: list[ReviewItem]`, with `passed` = no reviews.
- `CitationReport`: `ok: bool`, `uncited_paragraphs: list[int]`, `unknown_ids: list[str]`.
- `ArticleResult`: `status`, `draft`, `edits`, `review`, `citations`, `sources`, `rounds`, `queries`.

Tool wrappers return `model_dump(mode="json")` so MCP clients get plain JSON.

## 7. Data and memory

| Data | Where | Lifetime | Filter |
|---|---|---|---|
| Brief and profiles | Input files (`PROFILES_DIR`) | Read per run | n/a |
| Search hits | Memory, per round | One run | Trusted, relevance and injection filters |
| Sources | `BlogState.sources` | One run | Deduplicated by URL |
| research.md, article_NNN.md, article.md | Article folder | Kept by the human | Written only inside the folder (`safe_child`) |
| Trace events | JSONL file or App Insights | Per sink | No content, only ids, counts and status |

- No `user_id` in v1. The editorial run is single-tenant. If multi-tenant use appears, the invariant from `AGENTS.md` applies: `user_id` from the request and every per-user query filtered.

## 8. Security and isolation

- **Untrusted text:** search snippets and scraped pages are data. Prompts wrap them in labelled blocks and say they are not instructions. Snippets that match instruction patterns are dropped before any LLM sees them.
- **Allowlist before fetch:** only hits that pass the trusted filter can be scraped. The LLM never chooses a URL to fetch.
- **Writes:** only inside the article folder. Absolute paths and `..` are refused (`safe_child`, `test_files.py`).
- **Secrets:** names only in `.env.example`. Values come from the environment. Missing values raise `ValueError` at first use.
- **MCP transport:** stdio in code. The servers open no network listener.
- **Output contract:** the LLM cannot change the source list. Source ids come from the Nova state. The citation check rejects ids that are not in that list.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Search provider down or bad shape | Raise `ValueError` with a clear message. The run fails. | `test_tavily_shapes.py` (shape); live smoke in Phase 6 |
| Planner returns non-JSON | `parse_json_model` raises `ValueError`. The run fails. | `test_nova_rounds.py::test_bad_planner_reply_fails_the_run` |
| A round finds no trusted or relevant hits | Round counted, sources unchanged, loop continues to round 3. | `test_nova_rounds.py::test_nova_keeps_going_when_a_round_finds_no_trusted_hits` |
| Nova runaway loop | Route checks `rounds_done < 3`. | `test_nova_stops_after_three_rounds_and_dedupes_sources` |
| Every scrape fails or times out | `ResearchStepFailed`; the run stops and the client asks the user. | `test_scrape.py` |
| One scrape fails | Reported in `failed`, the run goes on with the rest. | `test_scrape.py::test_partial_failure_is_reported_not_raised` |
| Too many concurrent fetches | Semaphore of 4. | `test_scrape.py::test_concurrency_limit_is_respected` |
| Reviewer always fails | Edit cap in routing. Status `needs_work`. | `test_brown_review_loop.py` |
| Reviewer returns more than five items | Cut to five in code. | `test_writing.py::test_review_is_capped_at_five_items_in_code` |
| Uncited paragraph | Status `citation_failed`, paragraph index reported. | `test_citations.py` |
| Cited id not in sources | Reported in `unknown_ids`, status `citation_failed`. | `test_citations.py` |
| Diagram inside the article has blank lines | Fenced blocks are not body paragraphs. | `test_citations.py::test_fenced_diagram_with_blank_lines_is_not_a_body_paragraph` |
| Duplicate hits across rounds | Deduplicated by URL in `merge_sources`. | `test_nova_rounds.py` |
| Undated hit | Dropped with reason `no published date`. | `test_trusted_filter.py`, `test_tavily_shapes.py` |
| Instruction text in a snippet | Dropped with reason `instruction-like text`. A heuristic, one of three layers. | `test_trusted_filter.py`, `test_scoring.py` |
| LLM timeout | `get_llm` sets `timeout` and `max_retries=2`. | Live smoke (Phase 6) |
| Trace sink misconfigured | App Insights string logs, never raises (fix pass). | `test_tracing.py::test_app_insights_event_no_longer_raises` |
| Draft text in traces | Events carry counts only. | `test_tracing.py::test_no_event_carries_draft_text` |
| Path escapes the article folder | `ValueError`, nothing written. | `test_files.py` |
| Wrapper drifts from function | Wrapper must return the same result as the function. | `test_mcp_wrappers.py`, `test_mcp_brown.py` |

## 10. Evaluation plan

- **Offline pytest (no network):**
  - Trusted filter: allowlist (exact, subdomain, lookalike), freshness boundary, undated hits, instruction text.
  - Relevance and scrape selection: hand-computed scores, one hit per domain.
  - Nova stops after three rounds; deduplication across rounds; compile writes research.md.
  - Brown: one write, reviews capped at five, edits capped by `MAX_EDITS`, diagrams before writing, edits saved as versions.
  - Citation check: uncited paragraph, unknown id, headings and diagrams ignored.
  - Tool functions and MCP wrappers return identical results.
  - Judge metrics and dataset split with a scripted judge (`test_evals.py`).
- **Live evals (Phase 8, not run by pytest):**
  - Six samples from `tests/fixtures/eval_samples.json` are placeholders. The real dataset is the site's six samples. Split 2 few-shot, 1 validation, 3 test.
  - Metrics: citation coverage (target 100%), trusted-source precision (target 100%), style pass before first edit (target 8 of 10 on fictional briefs), follows_gt and user_intent pass rate on the test split, p95 latency and cost per article.
  - Two configurations: planner and writer on the flash deployment, then on the pro deployment. Compare the scores.

## 11. Cost and latency budget

Per article, with edits at the default cap of 3:

| Step | Calls | Input tokens per call (est.) | Output tokens per call (est.) |
|---|---|---|---|
| Nova query planner | 3 | 450 | 40 |
| Brown diagrams | 0 to 5 (only if requested) | 400 | 250 |
| Brown write | 1 | 2,600 | 900 |
| Brown review | 4 (1 + 3 edits) | 2,000 | 150 |
| Brown edit | 3 | 2,600 | 900 |
| Search and scrape | 3 searches, up to 5 pages (not LLM) | n/a | n/a |

- Total without diagrams: 11 LLM calls, about 3 × 450 + 4 × 2,000 + 1 × 2,600 + 3 × 2,600 = 19,150 input tokens, and 3 × 40 + 4 × 150 + 1 × 900 + 3 × 900 = 4,320 output tokens. Estimates, to replace with trace numbers in Phase 8.
- Previous total (9 calls, 15,150 / 3,270) assumed a rewrite per edit, with a cap of 2. Replaced by the edit model (D8).
- Price: fill in from the Azure price sheet for the deployed model, with the as-of date. Target: under ₹15 per article.
- Latency: sequential LLM calls at about 4 to 8 s each, three searches at about 1.5 s, the scrape at up to about 20 s. Estimated total 50 to 100 s, which may miss the 60 s p95 target. Measure in Phase 8 before accepting it.

## 12. Open questions

1. Confirm the return shape of `langchain-tavily` `TavilySearch` when called with a dict input. Verify in Phase 6.
2. Add a checkpointer for resume after a crash? v1 keeps state in memory only.
3. Is the 365-day freshness window right for a given topic? Make it per brief later.
4. Which Azure deployment names does the learner use? Names only in `.env.example`.
5. Tavily basic results may not include `published_date`. Undated hits are dropped. If every round drops everything, the run ends `no_sources`. Decide in Phase 6 whether to request dates or accept the drop.
6. Authority tiers per domain (needs learner data, S11).
7. Persistent cache for search and pages (S63).
8. Closed 27 Nov: per-section judging with a heading-based outline parser (S33, S34, S65).

## 13. Four senior interview questions

1. **Why does the trusted-source filter run before the LLM sees the hits, and what does it not protect against?**
   *Hint:* deterministic gate, cheap and testable. It does not stop injected text inside an allowed page. Labelled blocks, the instruction flag and the reviewer help, but are not a full fix.
2. **How do you prove the Nova loop and the Brown loop stop, and what is the worst-case cost of each?**
   *Hint:* counters in state, routing rules, the test with a counting tracer. Worst case is 3 searches, 1 write, 3 reviews and 3 edits.
3. **Why expose tools through MCP if the orchestrator calls them in-process in v1?**
   *Hint:* one set of tool functions, two front doors (MCP for other agents, direct for the graph). The cost is an extra layer to keep in sync, which the wrapper tests guard.
4. **If the editor reports that an article cites a real site that says the opposite, what fails and where do you fix it?**
   *Hint:* the citation check checks presence, not truth. Fix in the reviewer prompt and the allowlist, and add a faithfulness eval (live, Phase 8) that compares each claim with its source excerpt.
