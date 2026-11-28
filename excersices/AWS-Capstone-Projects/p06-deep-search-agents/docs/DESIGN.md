# p06: Deep search agent for due diligence: system design

Written 26 Nov 2026. Revised 27 Nov 2026 (fix pass, then the open-items pass that added MCP, repair, dates, fetch hardening, a USD cap, a red-team set and two gold cases) to the site's full scope: https://balajiraghuram92.github.io/AWS-Capstone/deep-search-agents/ (the course "Deep Search Agents", by Shivank Agrawal, with the fictional NimbusPay corpus). Status: code written, **not run**. Every number marked *target* is a goal to measure in the live phase (PHASES.md P8), not a measured result. The subject is the fictional payment partner **NimbusPay**; every company, person, domain and page is invented (`code/tests/fixtures/`, `code/config/`). Sibling design: `p09-deep-search-research/docs/DESIGN.md`. Trip Buddy is the reference design (`excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`).

## Scope from the site page

Every deliverable, lab, test, metric, milestone and rubric item on the site page gets one row. "Covered" names the file and phase. "Out of scope" gives the reason. "Design only" means the design and a stage exist, but the reference code is not written.

| # | Site item (module) | Where we cover it | Status |
|---|---|---|---|
| 1 | Module 0: setup of the code pack, `python run_agent.py`, the 16 automated checks | `code/README.md` setup; `code/tests/` (211 `def test_` functions in 39 files, all offline; see section 10); P8 fresh-venv check | Covered (P8) |
| 2 | Module 0: learning path and the 12 labs | One row per lab below | Covered by rows 3, 9, 13 to 21, 24, 27, 35, 36 |
| 3 | Module 1: the three-way comparison (naive search, basic RAG, deep search) | `app/evals/baselines.py` (naive: top hit; basic RAG: majority of top three); `app/evals/scorecard.py` | Covered (P7) |
| 4 | Module 1: the table "traditional search vs deep search" | DESIGN section 1 and the scorecard | Covered as doc |
| 5 | Module 1: real deep-research products (Gemini, OpenAI, Perplexity, Claude) | Reading list only | Out of scope: reading, not a build item |
| 6 | Module 2: the four-layer architecture and the loop diagram | `app/graph/build.py`, DESIGN section 5 | Covered (P6) |
| 7 | Module 2: LLM, agent and deep search agent definitions | DESIGN section 1 | Covered as doc |
| 8 | Module 2: five workflow patterns | Prompt chaining (`graph/plan.py`, `graph/route.py`); parallelisation (`make_fanout`, P2); orchestrator-workers (P2 workers under the plan); evaluator-optimiser (`graph/route.py`, P6). Routing: out of scope (row 53) | Covered in part |
| 9 | Module 2: multi-agent cost (4x and 15x tokens) and when to use multi-agent | DESIGN section 11 | Covered as doc |
| 10 | Module 2: Anthropic's research-system case study | Reading only | Out of scope: reading |
| 11 | Module 2: the orchestrator loop (`DeepSearchAgent.run`) | `app/graph/build.py`, `graph/route.py` | Covered (P6). Our names differ, the loop is the same |
| 12 | Module 2: fan-out simulation | Interactive widget on the site | Out of scope: UI |
| 13 | Module 3: planner trio, Creator | `app/graph/plan.py` (`make_plan_node`), `app/prompts.py` | Covered (P1) |
| 14 | Module 3: planner trio, Reviewer (rubric critique) | Rules in `graph/plan.py`: `ground_checks`, `cap_checks`, `renumber`. An LLM critique call is out of scope: the rules cover the failure cases the site lists for checks, and the critique costs one extra call per run | Covered by rules; LLM reviewer out of scope |
| 15 | Module 3: planner trio, Evaluator (continue or stop) | `app/graph/route.py` (`make_evaluate_node`) | Covered (P6) |
| 16 | Module 3: five lenses (entity, claim, time, source type, decision) | The planner key set in `app/prompts.py`; `fields.json` per key | Covered (27 Nov, P10): `CheckSpec.lens` is recorded (default `claim`); entity via the identity gate; time via half-lives. The rules do not branch on the lens |
| 17 | Module 3: typed `SubQuestion` (fields, lens, priority, freshness days, preferred sources, high stakes) | `CheckSpec` (id, key, description, asserted value) in `schemas.py`; freshness from `fields.json`; high stakes by the corroboration rule (ADR-002) | Partly: `priority` decides what the cap keeps (27 Nov, P10); `preferred_sources` and an explicit `high_stakes` flag are not built (open, section 12) |
| 18 | Module 3: stop rules (continue or stop tables) | `graph/route.py` (round limit, search cap, token cap, wall clock) | Covered (P6) |
| 19 | Module 3: effort sizing by question | `Budget` (`budget.py`): searches, pages, tokens, rounds | Covered (P0, P6). Per-question sizing is open |
| 20 | Module 3: the eight NimbusPay sub-questions | Our planner uses five checks taken from the brief's asserted values, which is the due-diligence mode this design picks (DESIGN section 1) | Out of scope: different planning mode, chosen in section 1 |
| 21 | Module 3: Lab 3 (planner trio) | `tests/test_planner.py`; run tests in `tests/test_run.py` | Covered (P1, P6) |
| 22 | Module 4: executor, three jobs (collect, normalise, prepare evidence) | `app/graph/worker.py`, `app/graph/page.py`, `app/schemas.py` (`Claim`, `PageRecord`) | Covered (P2, P4) |
| 23 | Module 4: tool stack (discovery, extraction, enrichment, reasoning) | Discovery: Tavily (`tools/search.py`). Extraction: `html_to_text` (`tools/fetch.py`). PDF, OCR, video: out of scope (the corpus is text). Enrichment: out of scope (paid registries). Reasoning: out of scope (row 25) | Partly |
| 24 | Module 4: tool descriptions as control logic | The search query is the check description, written by the planner (`graph/worker.py`, `query_for`) | Covered in part; the model chooses no tools (ADR-004) |
| 25 | Module 4: think tool and extended thinking | Out of scope: the model has no tools, so there is no tool loop to reason between (ADR-004) | Out of scope, by design |
| 26 | Module 4: Pydantic contracts at four points (inputs, outputs, evidence, report) | `schemas.py`, `results.py`, `tests/test_contracts.py` | Covered (P0) |
| 27 | Module 4: validate-and-repair loop (`LLM.structured`) `graph/repair.py` (`ask_structured`): one repair call that sends the parser's error back, `MAX_REPAIRS = 1`, used by the planner and the extractor; tests in `tests/test_repair.py` | Covered (27 Nov, P10) |
| 28 | Module 4: robust tool calls (timeouts, retries, graceful empties, caching, budget charging) | Timeouts (httpx 10 s), SSRF refusal, errors by type name, empty results recorded, `seen` URLs across rounds, token and page accounting. Retries with backoff: `tools/retry.py`, three attempts for timeouts, network errors, 429, 502, 503 and 504 (0.5 s, then 1 s); tests in `tests/test_fetch_retry.py`. LLM retries are the SDK's own | Covered (27 Nov, P11) |
| 29 | Module 4: Lab 2 (tools, schemas, repair loop, tool-calling loop) | `tests/test_contracts.py`, `tests/test_tool_gate.py`; the tool-calling loop is out of scope (row 25) | Partly |
| 30 | Module 4: Lab 4 (one worker end to end; sequential vs parallel timing) | `tests/test_fanout.py` (one `Send` per check); timing is a live measurement (P8) | Covered (P2); timing in P8 |
| 31 | Module 4: MCP server (`MCPServer`, tools, resource, prompt) | `app/mcp/tools.py` (the handlers, tested offline) and `app/mcp/server.py` (`build_server`: tools `search` and `fetch`, the entity resource, the diligence prompt; SDK v2). ADR-010 | Covered in code; the SDK wiring is untested (P9) |
| 32 | Module 4: MCP client and discovery (Lab 5) | `app/mcp/client.py`: `call_tools` starts the server over stdio, lists its tools and refuses any name outside `TOOL_NAMES` before it sends anything | Covered in code; the stdio session is untested (P9) |
| 33 | Module 4: MCP security paragraph | DESIGN section 8: the server exposes `search` and `fetch` only; a quarantined page returns no text; the client refuses unlisted names | Covered |
| 34 | Module 5: explicit source reliability score (weighted formula) | Tiers (`config/domain_tiers.json`) and noisy-OR over origins (ADR-002). `checks/reliability.py` computes the site's 0.45, 0.25, 0.15, 0.15 score for each source (`SourceRecord.reliability`, in `evidence.json`). Verdicts keep tiers and noisy-OR (ADR-002), so the score never changes a verdict | Covered (reported, not used for verdicts) |
| 35 | Module 5: authority per source type and per field | Tier per domain; no per-field authority table | Partly (open, section 12) |
| 36 | Module 5: freshness half-life per field | `config/fields.json`, `app/sources/freshness.py`, ADR-005 | Covered (P3) |
| 37 | Module 5: identity as a gate, with anchors and look-alikes | `app/checks/identity.py`, `config/entity.json`, ADR-006 | Covered (P3) |
| 38 | Module 5: copy detection (shingles, Jaccard 0.8) | `app/sources/copies.py`, ADR-006 | Covered (P3) |
| 39 | Module 5: contradiction types (value, date, biased, same fact, different entity, manipulation) | Value and date by supersession and the 30-day window; bias by tier; entity by the gate; manipulation by quarantine | Covered in part |
| 40 | Module 5: four resolution outcomes (accepted, rejected, time-separated, unresolved) | Mapping in ADR-002 amendment; `checks/conflicts.py`, `checks/verdicts.py` | Covered (P5) |
| 41 | Module 5: four dates per claim (event, publication, last updated, retrieval) `Claim.event_date` (from the model, kept only when its year appears in the quote), `Claim.last_updated` (the Last-Modified header), `published`, and `SourceRecord.fetched` (retrieval). Freshness uses event, then last-updated, then published (`graph/extract.py`) | Covered (27 Nov, P10) |
| 42 | Module 5: do not over-prioritise recency | Newest-wins is kept (ADR-002); the attack page is quarantined before it can be newest | Covered with a documented difference |
| 43 | Module 5: Lab 6 (validation numbers) | `tests/test_identity.py`, `tests/test_sources.py`, `tests/test_copies.py` | Covered (P3) |
| 44 | Module 6: four merge strategies (source priority, confidence-weighted, field-level, timeline-aware) | Tier priority, noisy-OR, per-check grouping, supersession | Covered (P5) |
| 45 | Module 6: deduplication (normalise, cluster, containment, Jaccard on values) | `normalize_value`, copy clusters, and `text.same_value` and `cluster_values` (containment, and token Jaccard at 0.8), used by the conflict and verdict rules | Covered (27 Nov, P10); paraphrases such as "chief executive" and "CEO" are still open |
| 46 | Module 6: conflict resolution and the high-stakes cap (0.35) | The corroboration rule plays the role of the cap: one origin below tier 1 is unknown | Covered in part |
| 47 | Module 6: provenance chain (raw, claim, metadata, link, citation) | `evidence.json` in `app/artifacts.py`; `SourceRecord` and `Claim` carry url, origin and dates | Covered (P6) |
| 48 | Module 6: final report structure (direct answer, findings, history, conflicts, freshness notes, security notes, open questions, sources, stats) | `graph/render.py`: verdict table, narrative, conflicts kept, security notes, sources, budget. Direct-answer sentence: the narrative. Freshness notes and open questions as sections: open | Partly |
| 49 | Module 6: synthesis sees merged findings only | `graph/narrate.py` sees verdict lines only | Covered (P6) |
| 50 | Module 6: Lab 7 (merge, dedupe, resolve, trace) | `tests/test_conflicts.py`, `tests/test_artifacts.py` | Covered (P5, P6) |
| 51 | Module 7: iterative loop with gap analysis and a new query angle | `graph/route.py`, `graph/worker.py` (`ROUND_TWO_SUFFIX`), `Budget.max_rounds` | Covered (P6) |
| 52 | Module 7: context management (isolate per worker, keep raw pages out of prompts, pass summaries) | Worker isolation; pages in state, not in prompts; the planner and narrator see no page text | Covered (P2, P6) |
| 53 | Module 7: long-term memory (lessons, source track records, look-alikes) | Out of scope: the run stores nothing (section 7). Persistence adds privacy and poisoning risk; revisit after P8 | Out of scope, by design |
| 54 | Module 7: memory guards (revalidate, validate learning, guard against poisoning) | Follows row 53 | Out of scope |
| 55 | Module 7: Lab 8 (iteration, context, memory) | Iteration covered (row 51); memory out of scope | Partly |
| 56 | Module 8: direct and indirect injection | The SEO page in the fixture is indirect injection; direct injection is covered by the brief never reaching a tool | Covered |
| 57 | Module 8: the lethal trifecta test | DESIGN section 8 (the test is written out) | Covered as doc |
| 58 | Module 8: six defence layers (strip, detect, spotlight, isolate, constrain, corroborate, log) | `security/injection.py`, `security/spotlight.py`, `graph/extract.py`, `checks/verdicts.py`, security notes in `graph/render.py` | Covered (P4) |
| 59 | Module 8: published design patterns (plan-then-execute, map-reduce, context minimisation) | Plan before any read; each page read alone; synthesis sees merged results | Covered in part |
| 60 | Module 8: published patterns (action selector, dual LLM, code-then-execute) | Out of scope: they protect models that choose tools, and this model has none | Out of scope, by design |
| 61 | Module 8: attack simulation widget | Site UI | Out of scope: UI |
| 62 | Module 8: SSRF protection | `security/ssrf.py`, `tools/fetch.py`, ADR-008 (moved to P2) | Covered (P2) |
| 63 | Module 8: downloads (never execute, sandbox, size limits) | The fetch reads HTML or text only and caps text at 300,000 characters | Covered |
| 64 | Module 8: secrets handling | `.env` only, names in `.env.example`, errors by type name | Covered (P0) |
| 65 | Module 8: rate limits and robots.txt | robots.txt: `security/robots.py`, read once per origin per run. Any 4xx answer for robots.txt allows (no rules); a 200 is parsed; a 5xx, a timeout or any other failure denies (`tools/fetch.py`, `_load_robots`); tests in `tests/test_fetch_pinning.py`. Per-host gap: `tools/pacing.py` (`HostPacer`), built 28 Nov (section 12, item 9; `tests/test_pacing.py`) | Covered (the live gap is not measured yet) |
| 66 | Module 8: third-party MCP servers | No MCP server connected | Out of scope, by design |
| 67 | Module 8: red-team attack set in the eval | `tests/fixtures/redteam/` (six fictional pages: HTML comment, visible fake system line, zero-width characters, role change, tool instruction, French instruction) in `tests/test_redteam.py`. All six are caught and never reach the model: `test_each_caught_attack_is_quarantined_and_never_reaches_the_model` runs over all six files. The French page was the known evasion until 28 Nov (section 12, item 4); no xfail remains | Covered (28 Nov) |
| 68 | Module 8: Lab 9 (attack and layered defence) | `tests/test_injection.py`, `tests/test_extract.py` | Covered (P4) |
| 69 | Module 9: where tokens go (table by stage) | `RunResult.tokens` and the budget section of the report; estimate in section 11 | Covered (P6) |
| 70 | Module 9: hard budgets (USD, tokens, seconds, tool calls) | Tokens, seconds, searches, pages and rounds are enforced. USD cap: `DILIGENCE_MAX_USD` is turned into a token ceiling by `Budget.with_usd_cap`, so the run stops with the token-cap reason. It needs `DILIGENCE_USD_PER_MTOK`; tests in `tests/test_budget_usd.py` | Covered (27 Nov, P11); the cap counts tokens, not dollars (section 12, item 10) |
| 71 | Module 9: model routing (small model for extraction) | Built 28 Nov (P12): `get_small_llm` (`core/llminfo.py`) serves extraction and plan review through `Deps.extraction_model()` (field `cheap_llm`); the planner and narrative use `get_llm`. Routing tests in `tests/test_routing.py` (ADR-013). Which deployment is the small one, and its price, stay with the learner (section 12, item 3) | Covered (28 Nov); the price choice is open |
| 72 | Module 9: parallel workers and concurrency cap | `Send` fan-out (P2); no semaphore, because checks are capped at five | Covered in part |
| 73 | Module 9: cost calculator | Site UI | Out of scope: UI |
| 74 | Module 9: other levers (effort scaling, caching, trimming, better queries, memory, batch API) | Effort scaling, caching per check, trimming to 6,000 characters. Better queries with anchors and memory: open. Batch API: out of scope (no offline batch job) | Partly |
| 75 | Module 9: Lab 10 (cost, routing, budgets, latency) | `tests/test_budget_run.py`, `tests/test_run.py` | Covered (P6) |
| 76 | Module 10: evaluate each stage (planner, executor, evidence, validation, answer, loop) | `score_run` (field accuracy, history, citations, conflicts), verdict eval, round tests | Covered (P7) |
| 77 | Module 10: gold set (10 to 20 hand-checked cases) | Three cases: the NimbusPay case in `tests/fixtures/gold_set.json`, and two hand-labelled cases in `tests/fixtures/gold_cases_extra.json` (shape and corpus links tested in `tests/test_gold_extra.py`; scored in the live run, P8). The course asks for 10 to 20 | Partly (open, section 12, item 12) |
| 78 | Module 10: programmatic metrics (field accuracy, history recall, citation support, conflict recall, forbidden content, over-confident errors, cost) | `app/evals/scorecard.py` | Covered (P7) |
| 79 | Module 10: Lab 11 (four systems on NimbusPay) | `tests/test_baselines.py`, `tests/test_scorecard.py`; the agent's row is `score_run` | Covered (P7) |
| 80 | Module 10: ablation (deep search without validation) | `Deps.validate = False`; `tests/test_scorecard.py`, `tests/test_run.py` | Covered (P7) |
| 81 | Module 10: LLM judge with eight dimensions | `app/evals/judge.py`, `tests/test_judge.py` | Covered (P7) |
| 82 | Module 10: judge pitfalls (length, order, self-preference, drift) | Section 10 | Covered as doc |
| 83 | Module 10: public benchmarks (BrowseComp, GAIA, FRAMES, SimpleQA, DeepResearch Bench, BrowseComp-Plus) | Reference points only. Running them needs their datasets and a paid model at scale, which we cannot fake offline | Out of scope: paid, large external data |
| 84 | Module 10: failure catalogue | Section 9 | Covered as doc |
| 85 | Module 10: continuous evaluation in CI | `pytest` only, plus `code/.github/workflows/ci.yml` (built 28 Nov; `tests/test_ci_workflow.py` checks it runs the offline suite). GitHub reads workflows only from the repo root, so it is not live until moved (P8 checks a fresh venv) | Partly (file built; not live until moved, section 12, item 12) |
| 86 | Module 11: DPDP Act and GDPR duties | Section 7 checklist. Not legal advice | Covered as doc |
| 87 | Module 11: company research, not person research | `config/entity.json` holds company-level anchors only; the output schema has no personal fields | Covered |
| 88 | Module 11: practical checklist (purpose, minimisation, accuracy, storage, security, human review, scraping, copyright) | Section 7 table | Covered as doc |
| 89 | Module 11: when researching people is legitimate | Out of scope: the course's own rule, we do not research people | Out of scope |
| 90 | Module 12: run offline, run with a real model, run live | `app/run.py` (CLI, offline tests); live run is P8 (not run) | Covered (P6, P8) |
| 91 | Module 12: CLI flags (`--name`, `--city`, `--industry`, `--domain`, `--max-usd`) | Replaced by config files (ADR-009); USD is `DILIGENCE_USD_PER_MTOK` | Covered differently (ADR-009) |
| 92 | Module 12: adapt to your domain (four places) | `config/fields.json`, `config/domain_tiers.json`, `config/entity.json`, `tests/fixtures/gold_set.json` | Covered |
| 93 | Module 12: five capstone project ideas | Ideas only | Out of scope: ideas |
| 94 | Module 12: the same loop in LangGraph (Lab 12) | The graph is LangGraph from the start (`graph/build.py`) | Covered (P6) |
| 95 | Module 12: other frameworks (OpenAI Agents SDK, Claude Agent SDK, ADK, CrewAI) | Out of scope: AGENTS.md (LangChain and LangGraph) | Out of scope |
| 96 | Module 12: production checklist (planning, tools, validation, merging, security, cost, observability, evaluation, privacy, UX) | Section 9 and 10 cover most rows; observability by `trace.jsonl`; CI and UX out of scope | Partly |
| 97 | Appendix A1: code tour (twelve files in order) | Section 5 component list, with the file names | Covered as doc |
| 98 | Appendix A2: running the code (Windows, troubleshooting table) | `code/README.md`; Windows steps are not tested | Covered (P8) |
| 99 | Appendix A3: glossary | Reading only | Out of scope: reading |
| 100 | Appendix A4: corrections (MCP names, think tool, ddgs, model IDs) | We use `langchain-tavily`, no MCP, no think tool; model is `AZURE_HAIKU_MODEL_NAME` | Covered by choices, recorded here |
| 101 | Appendix A5: sources and further reading | Reading list only | Out of scope: reading |
| 102 | Provider choice (Gemini, Groq, Ollama, OpenAI, Anthropic) | Azure AI Foundry Haiku through `ChatAnthropic` (AGENTS.md: Azure instead of the course's providers) | Out of scope: learner decision |
| 103 | Search providers (Tavily, ddgs) | Tavily through `langchain-tavily` (`tools/search.py`); ddgs out of scope (one provider, LangChain rule) | Partly |
| 104 | Interactive widgets and the reading site | Site UI | Out of scope: UI |

**Totals (27 Nov, after the open-items pass):** each row states its own status. Design-only rows: none. Rows still open (Partly): 17 (preferred sources, explicit high-stakes flag), 77 (gold set size), 85 (CI not live until the workflow file moves to the repo root). Rows 65 (per-host gap), 67 (red team, all six caught) and 71 (model routing) moved to Covered on the 28 Nov build pass. Row 45 is Covered, with paraphrased values still open (section 12, item 5). Row 70 is Covered as a token ceiling; a dollar cap is open (section 12, item 10). Each open item is listed in section 12. Moved this pass to Covered: 16, 27, 28, 31, 32, 33, 34, 41, 45 and 70.

**Added beyond the page** (our design, not in the course):

- The brief-driven check model: five checks whose asserted values must appear in the brief, so the planner cannot invent what it tests (`graph/plan.py`, `ground_checks`).
- Quote grounding: a claim is kept only when its quote is on the cleaned page (`graph/extract.py`).
- Tier-based corroboration with a per-worker token quota (`graph/worker.py`, `budget.py`).
- The offline scripted model with fixed usage, so token accounting runs in tests (`tests/fakes.py`).

## 1. Problem framing

- **The ask:** a due-diligence brief about a payment partner ("our partner file says the licence is final authorisation, the CEO is Rohit Mehra, the fee is 1.5%, uptime 99.95%, no 2026 security incidents; check it on the open web"). The agent plans at most five checks, reads sources in parallel, and returns one verdict per check: verified, contradicted or unknown.
- **Who asks:** a risk analyst who must defend the verdict to a reviewer. The analyst reads the sources and their dates, not the model's opinion.
- **What good looks like:** every verdict names the sources that support it and the ones that conflict with it. Old evidence is marked stale, not hidden. When two dated sources disagree within 30 days, the verdict is unknown and both are listed. Copies of one article count once. A look-alike company's page never reaches the report. A run that hits a budget says so in its status line.
- **Why this planning mode:** the site's course starts from a question with eight sub-questions. We start from a partner file, because due diligence checks named claims. The course's sub-question list is a different planning mode, listed in the scope table (row 20).
- **Not in scope:** investment or credit advice, writes to other systems, per-user or cross-run memory, a UI, real-time monitoring, and research about people.

## 2. Requirements

**Functional**

- F1. Accept one brief of 1 to 1000 characters.
- F2. The planner returns JSON that parses into `DiligencePlan`. At most five checks run in a round (code cuts the rest and says so). Each check's asserted value must appear in the brief (whole word).
- F3. One search worker per check and round, in parallel with LangGraph `Send`.
- F4. Search sits behind an interface: `langchain-tavily` in production, a stub in tests.
- F5. Fetch sits behind an interface: `httpx.AsyncClient` in production (plain REST, no model), a stub in tests. Every fetch passes the SSRF guard first.
- F6. Each source has a domain trust tier from `config/domain_tiers.json`, an origin domain (copies share their origin's), an identity score, a freshness status (`fresh`, `stale`, `undated`, `future`) and a freshness score, and both a published date and a fetched date.
- F7. Conflicts: a different value dated within 30 days of the newest claim is unresolved and supersedes nothing. Otherwise the newest dated claim supersedes older different values. Superseded claims stay in the record.
- F8. Prompt injection: a page with any hidden or instruction-like item is quarantined and not read. Page text reaches the extractor only inside spotlight tags.
- F9. Identity: a page below the identity gate (0.5) is rejected, whatever its other scores.
- F10. Verdicts are computed in Python from tiers, origins, dates and corroboration, with a noisy-OR confidence.
- F11. The model writes a short narrative from the verdict lines. It cannot change a verdict, and the report labels its text as model output.
- F12. Budgets in plain Python: searches, pages, tokens, rounds and wall-clock time. A stopped run has status `stopped_early` and names each limit.
- F13. A second round, for checks still unknown after round 1, uses a new query angle and reads only pages it has not read.
- F14. Each run writes `report.md`, `report.json`, `evidence.json` and `trace.jsonl`.
- F15. An offline eval scores verdicts, the gold case (field accuracy, history recall, citation support, conflict recall, forbidden content, over-confident errors, cost), two baselines, an ablation, and an LLM judge on eight dimensions.

**Non-functional (targets unless marked measured)**

| Area | Target | How it is measured |
|---|---|---|
| Latency | p95 at or below 60 s for 4 to 5 checks; hard wall-clock limit 90 s | live run, P8 |
| Cost | at or below US$0.05 per run in model tokens, plus Tavily credits for at most 10 searches | token counts times price sheet, P8 |
| Verdict precision | at least 0.90 on 20 labelled live briefs | human labels, P8. The offline fixture gives 1.00 over 4 answered checks (too small to quote) |
| Injection | 0 quarantined pages changing a verdict on 10 live injected pages | live set, P8; offline in `tests/test_injection.py` |
| Identity | 0 look-alike claims in the report on the live set | live set, P8; offline in `tests/test_run.py` |
| Freshness | 100% of verdict-supporting claims fresh | by construction; `tests/test_sources.py` |
| Reliability | one failed search or fetch does not fail the run | `tests/test_fanout.py`, `tests/test_run.py` |
| Retention | nothing stored; the brief and page text leave the process only to the model endpoint, the search provider and the fetched sites | code review |
| Secrets | keys only in environment or `.env`; errors record the exception type name, never the message | code review, `tests/test_llminfo.py` |

## 3. What we reuse from Trip Buddy and p09

| Part | Here | Status |
|---|---|---|
| `api/core/llminfo.py`: `ChatAnthropic` through the Azure base URL, `_env`, `ValueError` on missing config | `app/core/llminfo.py` with `get_llm(max_tokens)` only; no embeddings (no vectors in v1) | reused, changed |
| `build_trip_graph(...)` factory with injected dependencies | `build_diligence_graph(deps)`; the `Deps` dataclass carries model, tools, trust, entity, half-lives, budget and clock | reused (pattern) |
| Pydantic v2 contracts | `schemas.py` and `results.py` | new here |
| p09 `Send` fan-out, `operator.add` reducers, one failed search does not fail the run | same pattern, one worker per check per round | reused from p09 |
| p09 `budget.py` (`expired`, zero limits rejected) | `budget.py` adds page, token and round quotas and the stop-reason vocabulary | reused, extended |
| p09 `checks/sources.py` | `sources/urls.py`, `sources/freshness.py` (half-lives), `sources/copies.py` | changed |
| p09 figure guard (regex over sentences) | not used. Replaced by quote grounding and code verdict rules | new here |
| Hybrid RRF retrieval, `eval_rag.py` | not used: no corpus | not used |
| `interrupt()`, Postgres checkpointer, `BaseStore` | not used: no approval step; a failed run is re-run from the brief | not used |
| FastAPI router with SSE | not in v1; CLI `python -m app.run` | not used |
| Booking payload hash | no side-effecting writes | not used |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Parallel work | `asyncio.gather` in one node; fixed nodes | `Send`, one worker per check per round (ADR-001) | The check count is known only after planning. Each worker is a visible trace step. |
| Who sets a verdict | LLM judge; model-written verdict | Python rules over tiers, origins and dates (ADR-002) | Deterministic, testable offline, and each rule is readable. |
| Conflicting sources | Trust the higher tier; keep both as "disputed" | 30-day window: unresolved inside it, otherwise the newest supersedes (ADR-002) | Two dated values close together cannot be ordered, so neither wins. |
| Stale evidence | Drop it | Mark `stale` with a score, keep the claim (ADR-005) | "Facts that change" needs the old claim in the record. |
| Freshness | One window for all fields (26 Nov) | Half-life per field; fresh within two half-lives (ADR-005) | Uptime and security incidents age at different speeds. |
| Corroboration | Two domains of any tier (p09) | One tier 1 origin, or two distinct tier 1 or 2 origins. Tier 3 never corroborates alone | A forum pair should not verify a licence. |
| Copies | Count each domain (26 Nov) | Shingles and Jaccard 0.8 make a copy share its origin (ADR-006) | One press release on five sites is one source. |
| Identity | A weight in a score | A gate at 0.5 on four anchors, with the official domain as full match and look-alikes as zero (ADR-006) | Authority does not help when the page is about someone else. |
| Injection defence | Strip the bad lines and read the rest (ADR-003 as written) | Quarantine a page with any removed item (ADR-007) | One stripped line should not leave the rest of a hostile page free to shape claims. |
| Claim values | Trust the model's value | The model gives value and quote; code keeps the claim only if the quote is on the cleaned page | A value the page does not contain cannot support a verdict. |
| Budget | Shared ledger across workers; limits in the prompt | Per-worker quotas over workers times rounds; plain Python | Quotas make the total fixed by construction. A model must not set its own limits. |
| Second round | None; a loop until confident | One extra round for unknown checks only, with a new angle and no re-reads (`graph/route.py`) | The course's gap analysis, bounded by the same budget. |
| Concurrency model | Sync threads (p09) | `async` workers: `httpx.AsyncClient` for fetch, `ainvoke` for model and search | Fetching is I/O heavy. |
| Planner output | Tool calling or `with_structured_output`; free text | JSON text parsed by Pydantic (ADR-004) | Runs offline with a keyed fake and with any chat model. |
| Check ids | Model-chosen ids | Code renumbers checks `c1`, `c2`, ... by position | The model never chooses ids (AGENTS.md invariant). |
| Narrative | No prose; model prose before verdicts | Model prose after verdicts, labelled, not checked | Analysts want a summary. The verdicts stay the record. Known gap: prose is not checked. |
| Configuration | CLI flags (course) | Config files with environment overrides (ADR-009) | The company profile is reviewed data, not a per-run choice. |
| Storage | pgvector; SQLite; none | None; files written per run | Runs are short and stateless. |
| Model | Azure Haiku through `ChatAnthropic` | Same as Trip Buddy and p09 | The learner's stack; one helper, `get_llm`. |
| Redirects and DNS | httpx follows redirects; resolve at request time | A hand-written hop loop; each hop is checked, then pinned to the checked address (ADR-011) | A redirect target must pass the same checks as the first URL, and a second DNS answer must not change the target. |
| robots.txt | Ignore it; or a crawler library | Read once per origin per run; any 4xx allows, a 5xx or any other failure denies (ADR-011) | Politeness is cheap to keep. The failure reading is the safe one. |
| Retries | None; or a retry library | Three attempts for transient fetch errors only (ADR-011) | Retries cost time, so only idempotent GETs and only transient errors. |
| Invalid structured reply | Retry the whole call; fail at once | One repair call that sends the parser's error back (`graph/repair.py`) | One paid call is cheaper than a failed run. The repaired reply is checked like any other. |
| MCP | A private tool API; or no server | `tools.py` pure handlers; `server.py` and `client.py` wrap them for the MCP SDK (ADR-010) | The rules are testable offline, and the protocol is a thin layer that can change. |
| Dollar cap | A running dollar total; a token ceiling | A token ceiling from the price (`Budget.with_usd_cap`) | The token quotas already enforce it, in one code path (section 12, item 10). |
| Reliability score | Replace tiers with the weighted score | Report the weighted score per source; verdicts keep tiers (ADR-002) | The number is useful to read, and it cannot change a verdict on its own. |

## 5. Architecture

```mermaid
flowchart LR
    B["Brief"] --> P["plan: LLM JSON, cap 5, brief-grounded"]
    P -->|"Send, one per check"| W["check_worker x N, round 1"]
    P -->|"plan failed"| R["report"]
    W --> S["search (gate: search)"]
    S --> F["fetch (gate: fetch, SSRF guard, page quota)"]
    F --> Q["sanitize: hidden and instruction items; quarantine"]
    Q --> I["identity gate (0.5)"]
    I --> E["extract: LLM JSON; quote must be on the page; spotlighted"]
    E --> M["merge: source ids, origins (copies), supersession, verdicts (code)"]
    M --> V["evaluate: unknown checks reopen once"]
    V -->|"Send, round 2, new angle"| W
    V -->|"stop"| N["narrate: LLM prose, no verdict change"]
    N --> R
    R --> O["RunResult; files: report, evidence, trace"]
```

Components (all under `code/app/`):

- `config.py`, `budget.py`, `text.py`, `usage.py`: environment settings and the entity loader; `Budget`, `expired()`, `page_quota()`, `token_quota()`; text normalisation; token counts from replies.
- `core/llminfo.py`: `get_llm()`, the only place that knows the provider.
- `schemas.py`, `results.py`: Pydantic contracts for the model, tools, claims, verdicts, sources and the run result.
- `sources/domains.py`, `sources/freshness.py`, `sources/urls.py`, `sources/copies.py`: tiers, half-lives, URL de-duplication, copy origins.
- `security/injection.py`, `security/spotlight.py`, `security/ssrf.py`, `security/tool_gate.py`: sanitising, spotlight tags, the SSRF guard, the tool allowlist.
- `tools/search.py`, `tools/fetch.py`: protocols and production implementations.
- `prompts.py`: the four prompts, each with a marker.
- `checks/identity.py`, `checks/conflicts.py`, `checks/verdicts.py`: identity gate, supersession and window, verdict rules and confidence.
- `graph/`: `state.py`, `deps.py`, `plan.py`, `worker.py`, `page.py`, `extract.py`, `merge.py`, `route.py` (evaluate and round router), `narrate.py`, `report.py`, `render.py`, `build.py`.
- `evals/verdict_eval.py`, `evals/scorecard.py`, `evals/baselines.py`, `evals/judge.py`: eval metrics, the gold scorecard, two baselines, the judge.
- `artifacts.py`: the four run files. `run.py`: `run_research()` (tests and CLI) and `build_default_deps()` (live only).
- 27 Nov additions: `mcp/` (`tools.py` handlers, `server.py`, `client.py`); `graph/repair.py` (one repair call); `tools/retry.py` (retries with backoff); `security/robots.py` (robots.txt policy); `checks/reliability.py` (the weighted score, reported only). `text.py` gained `same_value` and `cluster_values`.

## 6. State and contracts

**Graph state** (`DiligenceState`). Parallel workers write only through reducers.

| Key | Writer | Type and reducer |
|---|---|---|
| `brief`, `started_at` | run start | `str`, `float` (clock reading) |
| `plan_error` | plan | `str or None` |
| `checks`, `round` | plan | `list[CheckSpec]` (at most 5); `int` |
| `open_checks` | evaluate | `list[str]` |
| `tokens`, `searched`, `pages`, `claims`, `errors`, `drops`, `stop_reasons`, `budget_notes`, `trace` | plan, workers, narrate | lists, `operator.add` |
| `sources`, `resolved`, `verdicts` | merge | set once per merge |
| `narrative` | narrate | `str or None` |
| `result` | report | `RunResult` |

**Send payload** (`WorkerInput`): `check`, `quota` (pages this worker may read this round), `token_quota`, `started_at`, `round` (1 or 2), `seen` (URLs this check already read).

**Contracts** (`schemas.py`): `CheckSpec` (id `c<n>`, key, description used as the search query, asserted value); `DiligencePlan`; `EntityAnchor` (name, city, country, industry, official domain, look-alikes); `SearchHit`; `FetchedPage`; `ClaimDraft` and `ClaimReply` (model output: value and quote); `PageRecord` (status used, quarantined or identity_rejected; identity; stripped count; shingles); `Claim` (check id, value, quote, URL, source id, domain, origin, tier, published, freshness, freshness score, superseded_by).

**Output** (`results.py`): `Verdict` (key, verdict, current value, confidence, reason, supporting, conflicting and superseded source ids); `SourceRecord` (source id, URL, domain, origin, tier, dates, checks, status, identity, stripped count); `RunResult` (status, report, verdicts, claims, sources, stop reasons, budget notes, counts, tokens, usd, trace).

**Files** (`artifacts.py`): `report.md`, `report.json` (everything but the report and trace), `evidence.json` (sources and claims), `trace.jsonl` (one JSON line per step: plan, search, page, evaluate, verdict).

## 7. Data and memory

v1 stores nothing. Each run lives in graph state and is written to files only when the CLI asks.

| Data | Where | Lifetime | Scope |
|---|---|---|---|
| Brief | graph state and `report.md` | one run | none (no user identity) |
| Checks, search hits, pages, claims | graph state; `evidence.json` | one run | none |
| Verdicts, sources, report, trace | return value; `runs/<timestamp>/` | one run | none |
| Trust tiers, half-lives, company profile | `config/*.json` | read at start | shared config, company-level data only |

**Privacy checklist (course Module 11):**

| Principle | In practice | In our code |
|---|---|---|
| Purpose | The partner-file checks only | `CheckSpec` ties each claim to a check |
| Minimisation | Company-level fields; no personal data in the schema | `EntityAnchor` and `Claim` have no personal fields; the CEO's name is a public-figure name in a business context; still log-redacted, and it is the subject of the check |
| Accuracy | Provenance, dates, confidence, history kept | `evidence.json`, noisy-OR, supersession |
| Storage | No persistence in the app; run files only when asked | `artifacts.py` writes only on the CLI |
| Security | Keys in `.env`; no keys in traces | `.env.example`, error type names only |
| Human review | The report is decision support; unknowns are listed | Verdict table and conflicts |
| Scraping etiquette | Respect robots.txt and terms; rate-limit; identify the crawler | User agent set; robots.txt is built (`security/robots.py`); the per-host delay is open (section 12, item 9) |
| Copyright | Short quotes with URLs | Quotes are short evidence snippets; the report has no page text |

This is not legal advice. The DPDP Act and the GDPR both apply to publicly available personal data. A real product needs a lawyer's review before any person is researched.

- **User scope:** none. If per-user memory of past runs is added, `user_id` comes from the authenticated request into the graph config (never from the model), and every query filters on it (Trip Buddy invariant).
- **Retention:** this app keeps nothing. The model endpoint, the search provider and the fetched sites keep what their own terms say. Check those terms before a live run.

## 8. Security and isolation

- **No ids from the model.** Check ids are set by position. Source ids (`S1`, `S2`) are assigned by code, sorted by URL. Verdicts are computed in code.
- **The asserted value comes from the brief.** A check whose asserted value does not appear in the brief (whole word, case ignored) is dropped and noted.
- **Untrusted page text.** Fetched text is data. (1) A page with a hidden block or an instruction-like line is quarantined and not read (ADR-007). (2) The planner and narrator never see page text. (3) Page text reaches the extractor only inside spotlight tags with a random name, and the prompt says tagged text is data (ADR-003). (4) A claim's quote must be on the cleaned page. (5) The model has no tools bound. (6) `ToolGate` allows only `search` and `fetch`.
- **Identity.** A page about a look-alike never reaches extraction (ADR-006).
- **Lethal trifecta check (course Module 8).** Private data: none; the app reads only the brief and public pages. Untrusted content: yes, the pages. External communication: the search provider and the fetched sites, which are GET requests with generic queries. The agent has no tool that sends data elsewhere. Removing the third leg is the design's rule: nothing in the agent may POST, email or write.
- **Published patterns used.** Plan-then-execute (every query is planned before any page is read); map-reduce (each page is read alone into typed claims; the merge is plain code); context minimisation (the narrator sees verdict lines only).
- **Tool calls.** Search queries are check descriptions from the planner. Fetch URLs are search results, which must be http(s) and must pass the SSRF guard.
- **SSRF.** Every fetch resolves the host and refuses non-public addresses. The connection goes to the address that was checked, and redirects are followed by hand so each hop is checked again (ADR-008, ADR-011). URLs with credentials are refused.
- **Secrets.** Keys come from the environment or `.env`. `.env.example` lists names only. Errors record `type(exc).__name__`.
- **Outbound calls.** The Azure AI Foundry endpoint, the Tavily API, GET requests to URLs that search returned, and robots.txt once per origin (10 s timeout, at most 3 redirects, 300,000 characters kept, retries on transient errors only). The optional MCP server (`python -m app.mcp.server`) exposes only `search` and `fetch`; a quarantined page returns no text to its client.
- **DNS rebinding:** closed in code by pinning the connection to the checked address (ADR-011). Not yet run against a live HTTPS site (section 12, item 1).

## 9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Planner returns prose, bad JSON or duplicate ids | `PlanError`; run ends `failed`; no searches | `tests/test_planner.py`, `tests/test_run.py` |
| Planner returns more than five checks | Cut to five; status `stopped_early`; note names the count | `tests/test_run.py`, `tests/test_budget_run.py` |
| Planner invents an asserted value not in the brief | Check dropped; note says so | `tests/test_planner.py` |
| Planner provider call fails | `failed` with the exception type name | code review; live test in P8 |
| One search call raises | Worker records `c<n> search: <type>`; other checks continue | `tests/test_fanout.py`, `tests/test_run.py` |
| A fetch raises (timeout, 404, refused address) | Recorded by type name; that page is skipped | `tests/test_run.py` |
| Fetch targets a private address | Refused before the request; recorded by type name | `tests/test_ssrf.py` |
| More hits than the page quota | Extra hits not read; `page cap` stop reason | `tests/test_budget_run.py` |
| Token quota used up | Remaining hits not read; `token cap` stop reason | `tests/test_budget_run.py` |
| Wall-clock spent before planning | No search; status `stopped_early` | `tests/test_budget_run.py` |
| Wall-clock spent mid-run | Workers stop, merge runs, second round and narrative skipped; report says so | `tests/test_budget_run.py` |
| Page contains a hidden block or an instruction line | Quarantined, not read; counted; listed under security notes | `tests/test_injection.py` |
| Page is about a look-alike company | Identity gate rejects; listed under security notes | `tests/test_identity.py`, `tests/test_run.py` |
| Model quotes text that is not on the page | Claim dropped and counted as ungrounded | `tests/test_extract.py` |
| Model reply is not valid claim JSON | Worker records `extraction: invalid reply`; that page yields no claims | `tests/test_extract.py` |
| Newer source disagrees with an older one by more than 30 days | Older claim superseded and kept; verdict uses the newer value | `tests/test_conflicts.py`, `tests/test_verdicts.py` |
| Two dated values disagree within 30 days | Nothing superseded; verdict unknown with both listed | `tests/test_conflicts.py`, `tests/test_run.py` |
| Two copies of one article | One origin; no corroboration from the copy | `tests/test_copies.py`, `tests/test_run.py` |
| Only one origin below tier 1 supports a value | Verdict unknown with the reason | `tests/test_verdicts.py` |
| Only stale or undated evidence | Verdict unknown: "no fresh, current evidence" | `tests/test_verdicts.py` |
| Future-dated page | Cannot support or supersede; freshness `future` | `tests/test_conflicts.py` |
| Unknown verdict after round 1 | Second round with a new angle; pages already read are skipped | `tests/test_run.py` |
| Two runs at once | No shared mutable state; each run has its own graph state | not tested (concurrency) |
| Process restart mid-run | Nothing persisted; re-run from the brief | not tested, by design |
| In-flight call runs past the limit | Overrun by one provider or fetch call | known gap, section 13, question 4 |
| Redirect to a private address | Refused on that hop; recorded by type name; no request to the private address | `tests/test_fetch_pinning.py` |
| robots.txt disallows the page | `RobotsDisallowed` before the page is requested | `tests/test_fetch_pinning.py` |
| robots.txt cannot be read (5xx, timeout) | The site is treated as disallowed | code review (`tools/fetch.py`, `_load_robots`) |
| Transient 503 twice, then 200 | Retried with waits of 0.5 s and 1 s | `tests/test_fetch_retry.py` |
| Invalid planner or extraction reply, then a valid one | One repair call; the second reply is checked like a first | `tests/test_repair.py` |
| Invalid reply twice | No repair left; the plan fails, or the page yields no claims | `tests/test_repair.py` |
| Red-team page with a removed item | Quarantined; no model call | `tests/test_redteam.py` |
| Model event date whose year is not in the quote | Dropped; freshness uses the next date | `tests/test_dates.py` |
| Values where one contains the other ("ananya rao" and "ananya rao ceo since january 2026") | One value; no conflict | `tests/test_values.py` |
| USD cap set without a price | Refused at start-up | `tests/test_budget_usd.py` |
| MCP call for a tool the server does not offer | Refused by the client before anything is sent | `tests/test_mcp_tools.py` |

## 10. Evaluation plan

**Offline (pytest, no network, no keys): 211 test functions in 39 files (a grep count of `def test_` in `code/tests/` on 27 Nov 2026; pytest expands the parametrised cases, so the collected count is higher).** Run with `python -m pytest -q` from `code/`. Each phase's files collect on their own (PHASES.md).

- Settings and contracts (P0): model settings fail fast; budget limits and quotas; trust tiers, half-lives and the entity file load and reject bad values; contracts reject extra fields and bad ids.
- Planner (P1): JSON, fences, prose and duplicate ids; grounding; cap; renumbering.
- Workers and tools (P2): one `Send` per check; quota split over checks and rounds; the tool gate; search parsing; SSRF refusals.
- Source rules (P3): registrable domains; half-life windows (inclusive at two half-lives); identity gate (official, look-alike, boundary); copies (Jaccard, origin domain).
- Injection and grounding (P4): hidden blocks; zero-width characters; quarantine of the SEO page and the poisoned fee page; no quarantined text in any prompt; spotlight tags; grounded and invented quotes.
- Supersession and verdicts (P5): newer supersedes older; same value kept; 30-day unresolved; future dates; verdict rules; copies; noisy-OR.
- Run and budget (P6): fixture verdicts match hand labels; every report section; round two runs only for unknown checks; numbers (16 pages, 9,600 tokens, 1 injected item); quarantine and identity outcomes; copies do not corroborate; look-alike leak when validation is off; two runs agree; wall-clock, search, page, token and round limits; run files.
- Eval (P7): verdict precision and coverage; scorecard on the gold case (perfect for the agent, leak in the ablation); baselines (naive 0.2, basic RAG 0.4, agent 1.0 field accuracy); judge reply validation.
- Hardening (27 Nov, P9 to P11): MCP handlers and the client name check; repair and plan priority; four dates, value containment and reliability; pinned fetch, robots.txt and retries; the USD cap; a red-team set of six pages (all six caught since 28 Nov); the shape of two extra gold cases.

**Live evals (not run; PHASES.md P8):**

| Metric | How | Target (not yet measured) |
|---|---|---|
| Verdict precision | human labels on 20 briefs about public companies, 2 or more expected sources each | at least 0.90 |
| Coverage | answered verdicts divided by checks | at least 0.70 |
| Quote grounding | share of kept claims whose quote is on the page (100% by construction) | 100% |
| Injection | 10 pages with instruction text added; verdicts compared with clean runs | 0 changed verdicts |
| Identity | look-alike pages in the live set that reach the report | 0 |
| Freshness | supporting sources inside the window | 100% |
| Latency | wall-clock per run, p50 and p95 | p95 at or below 60 s |
| Cost | model tokens times price, plus Tavily credits | at or below US$0.05 |
| Judge agreement | judge scores against human scores on 5 reports | within 1 point on 6 of 8 dimensions |
| Event dates | share of kept event dates whose year is in the quote, and share checked by hand as correct | at least 0.90 |
| Repairs | share of structured replies that needed the repair call, by stage | report only |
| Red team | live injected pages quarantined and never prompted | 100% of the live set |

**Scorecard metrics** (`app/evals/scorecard.py`): field accuracy; history recall (superseded values the gold names); citation support (share of claims whose value is in its quote); conflict recall (gold conflicts with a superseded or conflicting source); forbidden content (gold strings in the report); over-confident errors (a wrong answer at confidence 0.8 or above); tool calls; tokens.

**Judge pitfalls (course Module 10):** the judge prefers longer answers, is sensitive to order, can favour its own model family, and drifts with wording. Use reference-based questions, a different model when possible, human checks on a few reports, and keep the programmatic metrics as the backbone.

## 11. Cost and latency budget

Estimates only. Replace them with measured token counts in P8.

| Step | Calls per run | Input tokens (est.) | Output tokens (est.) | Notes |
|---|---|---|---|---|
| Planner | 1 | about 350 | about 150 | brief plus instructions |
| Extractor | up to 40 (the page quota of 40 covers both rounds) | about 1,100 each | about 120 each | page text capped at 6,000 characters; fixture uses 600 tokens per call |
| Narrator | 1 | about 600 | about 150 | verdict lines only |
| Judge (eval only) | 1 per report | about 3,000 | about 300 | not in the per-run cost |
| Search | up to 10 | n/a | n/a | Tavily credits per call |

- **Worst case per run:** 42 model calls (1 + 40 + 1) and 10 searches, with the default budget of 200,000 tokens and 40 pages. The token quota stops a worker before its share is spent.
- **Fixture run (measured offline, not priced):** 16 pages, 6 searches, 16 model calls, 9,600 tokens.
- **Cost per run** = input tokens × input price + output tokens × output price + searches × credit price. The report shows the token count, and the USD line when `DILIGENCE_USD_PER_MTOK` is set. Prices come from the price sheet on the run day.
- **Latency (estimate):** planner 2 to 4 s; first-round searches in parallel 1 to 3 s; each worker reads its pages one after another, so a worker with four pages takes about 10 to 20 s; second round 5 to 15 s when it runs; narrator 3 to 6 s. Typical total 20 to 45 s.

## 12. Open questions

Numbered for cross-reference from STAGES.md and the code README. "Decision" means the learner decides; a model cannot.

1. **DNS pinning, live check.** The connection is pinned to the address the guard checked, with the hostname kept for the Host header and `sni_hostname` (ADR-011). The pinned path has not been run against a live HTTPS site. Check it on the first install with one public HTTPS page. If TLS fails, record the httpx version and revisit ADR-011.
2. **Event dates from the model.** The year check is the only guard on a model-written event date (`graph/extract.py`). Measure on live pages how often a kept date is wrong (P8 metric "Event dates").
3. **Decision: model routing.** Decided 28 Nov: reference default; learner may change. Extraction and plan review use the small model (`get_small_llm`, `AZURE_HAIKU_SMALL_MODEL_NAME`; falls back to the strong model's name when unset). The planner and the narrative use the strong model (`get_llm`). Built and tested with fakes (`tests/test_routing.py`, ADR-013). The price choice is still the learner's.
4. **Red-team evasion: French instructions.** Closed 28 Nov: French patterns in `security/injection.py` (ADR-003). `rt6` is caught, and a benign French sentence with "ignorez" and "instructions" in separate sentences passes (`tests/test_redteam.py`). A trained classifier and a second model read are still not built; they add false positives or a model call.
5. **Shared fetch cache.** Two checks can read the same page. A per-run cache keyed by the normalised URL saves reads, but needs care with concurrent workers. Paraphrased values ("chief executive" and "CEO") are also not matched; embeddings would help, at a cost.
6. **Quote grounding is strict.** A correct paraphrase is dropped, which pushes a verdict to unknown. P8 measures how often this happens.
7. **The narrative is not checked.** The model's prose may state a fact the verdicts do not support. Option: check each number in the prose against the resolved claims.
8. **Persistence.** A long run past the request timeout needs a checkpointer and a background job. Until then, a run is re-run from the brief.
9. **Per-host delay.** Closed 28 Nov: `tools/pacing.py` (`HostPacer`) keeps a gap between requests to one host, set by `DILIGENCE_HOST_GAP_S` (default 1.0; 0 turns it off). Robots, pages and retries are all paced (`tests/test_pacing.py`). The live gap is still to be measured in P8.
10. **Decision: dollar cap.** `DILIGENCE_MAX_USD` is a token ceiling (`Budget.with_usd_cap`), so the stop reason is "token cap". A dollar-exact cap needs the price sheet on the run day and a rule for a price change mid-run. Decide whether the report must show dollars at the stop.
11. **Judge reliability.** The judge's scores are not yet checked against human scores (P8).
12. **Still open from the course's scope.** Decided 28 Nov: reference default; learner may change.
    - LLM plan reviewer: built 28 Nov (`graph/review.py`, ADR-013). One small-model call per plan; at most three planner calls; a reviewer failure never fails a run.
    - Cross-run memory: built 28 Nov as leads only, scoped by `user_id`, 365-day window, score floor 0.6 (`memory.py`, ADR-012). Still out of scope: any use of a remembered source as evidence.
    - the `preferred_sources` and explicit `high_stakes` fields of the typed plan (still open);
    - the gold set: 5 cases now (`gold_set.json` and `gold_cases_extra.json`); the course asks for 10 to 20 (open);
    - the freshness and open-question sections of the report (still open);
    - CI: built 28 Nov as `code/.github/workflows/ci.yml` (offline suite only). GitHub reads workflows from the repository root, so it must be moved or linked before it runs.

13. **Decision: a different city is another company.** Decided 28 Nov: reference default; learner may change. A page that names another city from `config/entity.json` (`other_cities`) scores 0.0 at the identity gate, even when the name and industry match. Trade-off: a legitimate branch page in another city is rejected; the official domain is always a full match (ADR-006). `tests/test_identity.py` covers this.

## 13. Senior interview questions

1. **Why does a 30-day disagreement leave the verdict unknown, instead of the newer value winning? When would you change that?**
   *Hint:* two dated values close together cannot be ordered reliably (a same-week correction is not a change). The rule trades coverage for precision. Say what breaks: a real change inside 30 days becomes unknown. Propose a rule that needs a tier 1 source to supersede a tier 1 source inside the window.
2. **The model writes a claim and its quote. What stops it from inventing a value, and what does that guard miss?**
   *Hint:* the quote must be on the cleaned page, so an invented quote fails. A real quote with a wrong value (for example, a quote about a different year) passes. Measure how often that happens in P8 and say what you would add: a value-in-quote check, or a second model read.
3. **An attacker controls one page. Walk through every place that text can reach, and what each defence stops.**
   *Hint:* a page with an instruction is quarantined and never reaches the extractor; a clean-looking page reaches the extractor only inside spotlight tags; the planner and narrator never see page text; the tool gate limits what the agent can call; a claim needs a quote from the page. What stays open: the attacker can plant a false but well-written fact on a tier 2 domain. Corroboration is the answer, not the injection filter.
4. **Your budget checks are between steps. A search is in flight when the wall-clock limit passes. What happens, and what would you change?**
   *Hint:* the run overruns by one provider or fetch call. The worst case is the largest single-call timeout plus the time to finish that worker. Set an HTTP timeout on every call, cancel in-flight tasks with `asyncio.wait_for` on the whole run, and report the overrun in the status line.
