# p06: Deep search agent for due diligence: system design

Written 26 Nov 2026. Status: code written, **not run**. Every number marked *target* is a goal to measure in the live phase (PHASES.md P7), not a measured result. The subject is the fictional payment partner **Cobalt Remit Ltd**; all companies, people, domains and pages are invented (`code/tests/fixtures/`). Sibling design: `p09-deep-search-research/docs/DESIGN.md`. Trip Buddy is the reference design (`excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`).

## 1. Problem framing

- **The ask:** a due-diligence brief about a payment partner ("our file says the licence is active, no 2026 incidents, a 1.5% fee, CEO X; check it on the open web"). The agent plans at most five checks, searches and reads sources in parallel, and returns one verdict per check: verified, contradicted or unknown.
- **Who asks:** a risk analyst who must defend the verdict to a reviewer. The analyst reads the sources and their dates, not the model's opinion.
- **What good looks like:** every verdict names the sources that support it and the ones that conflict with it. Old evidence is marked stale, not hidden. When two sources disagree, the newer dated one wins, and the older one stays in the record as superseded. A run that hits a budget says so in its status line.
- **Not in scope:** giving investment or credit advice, any writes to other systems, per-user memory, a UI, and real-time monitoring.

## 2. Requirements

**Functional**

- F1. Accept one brief of 1 to 1000 characters.
- F2. The planner returns JSON that parses into `DiligencePlan`. At most five checks run (code cuts the rest and says so). Each check's asserted value must appear in the brief (see section 8).
- F3. One search worker per check, run in parallel with LangGraph `Send`.
- F4. Search sits behind an interface: `langchain-tavily` in production, a stub in tests.
- F5. Fetch sits behind an interface: `httpx.AsyncClient` in production (plain REST, no model), a stub in tests.
- F6. Each source has a domain trust tier from `code/config/domain_tiers.json`, a freshness status (`fresh`, `stale`, `undated`, `future`), and both a published date and a fetched date.
- F7. Conflicts: the newest dated claim with a different value supersedes older ones. Superseded claims stay in the record. A same-day disagreement supersedes nothing and gives an *unknown* verdict.
- F8. Prompt injection: instruction-like lines in fetched text are removed, logged and counted. They never reach a prompt, change the plan, or call a tool outside the allowlist.
- F9. Verdicts are computed in Python from tiers and dates. Each check ends with one verdict, plus the supporting, conflicting and superseded source ids.
- F10. The model writes a short narrative from the verdict lines. It cannot change a verdict, and the report labels its text as model output.
- F11. Budgets in plain Python: max searches, max pages fetched, wall-clock limit. A stopped run has status `stopped_early` and names each limit.
- F12. An offline eval over the fixture scores verdict precision against hand labels.

**Non-functional (targets unless marked measured)**

| Area | Target | How it is measured |
|---|---|---|
| Latency | p95 at or below 60 s for 4 to 5 checks; hard wall-clock limit 90 s | live run, P7 |
| Cost | at or below US$0.05 per run in model tokens, plus Tavily credits for at most 5 searches | token counts times price sheet, P7 |
| Verdict precision | at least 0.90 on 20 labelled live briefs | human labels, P7. Offline fixture gives 1.00 on 3 answered checks (too small to quote) |
| Injection | 0 injected lines in any prompt (offline, measured); 0 changed verdicts on 10 live injected pages | pytest; live set, P7 |
| Freshness | 100% of verdict-supporting claims fresh | by construction; checked in tests |
| Reliability | one failed search or fetch does not fail the run | `test_fanout.py`, `test_injection.py` |
| Retention | nothing stored; the brief and page text leave the process only to the model endpoint, the search provider and the fetched sites | code review |
| Secrets | keys only in environment or `.env`; errors record the exception type name, never the message | code review, `test_llminfo.py` |

## 3. What we reuse from Trip Buddy and p09

| Part | Here | Status |
|---|---|---|
| `api/core/llminfo.py`: `ChatAnthropic` through the Azure base URL, `_env`, `ValueError` on missing config | `app/core/llminfo.py` with `get_llm(max_tokens)` only; no embeddings (no vectors in v1) | reused, changed |
| `build_trip_graph(...)` factory with injected dependencies | `build_diligence_graph(deps)`; the `Deps` dataclass carries model, tools, trust config, budget and clock | reused (pattern) |
| Pydantic v2 contracts | `schemas.py` and `results.py`: `CheckSpec`, `DiligencePlan`, `Claim`, `Verdict`, `RunResult` | new here |
| p09 `Send` fan-out, `operator.add` reducers, one failed search does not fail the run | same pattern, one worker per check, plus page quotas | reused from p09 |
| p09 `budget.py` (`expired`, zero limits rejected) | `budget.py` adds `page_quota` and the stop-reason vocabulary | reused, extended |
| p09 `checks/sources.py` (URL normalisation, duplicates, window) | `sources/urls.py`, `sources/freshness.py`; freshness now marks stale instead of dropping | changed |
| p09 figure guard (regex over sentences) | not used. Replaced by quote grounding and code verdict rules | new here |
| Hybrid RRF retrieval, `eval_rag.py` | not used: no corpus | not used |
| `interrupt()`, Postgres checkpointer, `BaseStore` | not used: no approval step; a failed run is re-run from the brief | not used |
| FastAPI router with SSE | not in v1; CLI `python -m app.run` | not used |
| Booking payload hash | no side-effecting writes | not used |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Parallel work | `asyncio.gather` in one node; fixed nodes | `Send`, one worker per check (ADR-001) | The check count is known only after planning. Each worker is a visible trace step. |
| Who sets a verdict | LLM judge; model-written JSON verdict | Python rules over tiers, dates and corroboration (ADR-002) | Deterministic, testable offline, and the rule is one line a reviewer can read. |
| Conflicting sources | Trust the higher tier; keep both as "disputed" | Newest dated claim supersedes older different values (ADR-002) | The brief asks that the newer source supersede. Tier decides only corroboration, never the order of time. |
| Stale evidence (p09 dropped it) | Drop it | Mark `stale`, keep the claim, let it be superseded or unused | "Facts that change" needs the old claim in the record. Dropping it would hide the conflict. |
| Corroboration | Two domains of any tier (p09 rule) | One tier 1 source, or two distinct tier 1 or 2 domains. Tier 3 never corroborates alone | A forum pair should not verify a licence. |
| Domain independence | Last two labels (p09); full public-suffix list | Last two labels, unless the host ends in a suffix listed in `domain_tiers.json` (`example.test`, `example.invalid`, `co.uk`) | Fictional `*.example.test` hosts would otherwise collapse into one domain. A full list is an open question. |
| Claim values | Trust the model's value | Model gives value and quote; code keeps the claim only if the quote is on the cleaned page (word for word, case and spacing ignored) | A value the page does not contain cannot support a verdict. Counted as `dropped_claims`. |
| Injection defence | An LLM detector; prompt wording alone | Line patterns stripped and counted (ADR-003), plus structure: the planner and narrator never see page text, and a tool allowlist | A detector can be fooled by the same text it checks. Structure is cheaper to prove in tests. |
| Budget | Shared ledger across workers; limits in the prompt | Plain Python: per-worker page quota (`max_pages // checks`), a check cap, and a wall-clock check between steps (section 13, question 4) | Quotas make the total fixed by construction. A model must not set its own limits. |
| Concurrency model | Sync threads (p09) | `async` workers: `httpx.AsyncClient` for fetch, `ainvoke` for model and search | Fetching is I/O heavy. The brief allows httpx for non-LLM REST. |
| Planner output | Tool calling or `with_structured_output`; free text | JSON text parsed by Pydantic (ADR-004) | Runs offline with a keyed fake and with any chat model. |
| Check ids | Model-chosen ids | Code renumbers checks `c1`, `c2`, ... by position | The model never chooses ids (AGENTS.md invariant). Source ids `S1`, `S2` are also code-assigned, sorted by URL. |
| Narrative | No prose; model prose before verdicts | Model prose after verdicts, labelled, not checked | Analysts want a summary. The verdicts stay the record. Known gap: prose is not checked. |
| Storage | pgvector; SQLite; none | None | Runs are short and stateless. |
| Model | Azure Haiku through `ChatAnthropic` | Same as Trip Buddy and p09 | The learner's stack; one helper, `get_llm`. |

## 5. Architecture

```mermaid
flowchart LR
    B["Brief"] --> P["plan: LLM JSON, cap 5, brief-grounded"]
    P -->|"Send, one per check"| W["check_worker x N, parallel"]
    P -->|"plan failed"| R["report"]
    W --> S["search (gate: search)"]
    S --> F["fetch (gate: fetch, page quota)"]
    F --> I["strip instruction lines, count"]
    I --> E["extract: LLM JSON; quote must be on page"]
    E --> M["merge: source ids, supersession, verdicts (code)"]
    M --> N["narrate: LLM prose, no verdict change"]
    N --> R
    R --> O["RunResult: status, verdicts, sources, report"]
```

Components (all under `code/app/`):

- `config.py`, `budget.py`: environment settings; `Budget`, `expired()`, `page_quota()`, stop-reason names.
- `core/llminfo.py`: `get_llm()`, the only place that knows the provider.
- `schemas.py`, `results.py`: Pydantic contracts for the model, tools, claims, verdicts and the run result.
- `sources/domains.py`, `sources/freshness.py`, `sources/urls.py`: tiers from config, freshness window, URL de-duplication.
- `security/injection.py`, `security/tool_gate.py`: line stripping; the tool allowlist.
- `tools/search.py`, `tools/fetch.py`: protocols and production implementations.
- `prompts.py`: the three prompts, each with a marker.
- `checks/verdicts.py`, `checks/conflicts.py`: the deterministic rules.
- `graph/`: `state.py`, `deps.py`, `plan.py`, `extract.py`, `worker.py`, `merge.py`, `narrate.py`, `report.py`, `build.py`.
- `evals/verdict_eval.py`: precision, accuracy and coverage against labels.
- `run.py`: `run_research()` (tests and CLI) and `build_default_deps()` (live only).

## 6. State and contracts

**Graph state** (`DiligenceState`). Parallel workers write only through reducers.

| Key | Writer | Type and reducer |
|---|---|---|
| `brief`, `started_at` | run start | `str`, `float` (clock reading) |
| `plan_error` | plan | `str or None` |
| `checks` | plan | `list[CheckSpec]`, at most 5 |
| `searched`, `pages`, `claims`, `errors`, `drops`, `stop_reasons`, `budget_notes` | workers | lists, `operator.add` |
| `sources`, `resolved`, `verdicts` | merge | set once |
| `narrative` | narrate | `str or None` (None when the wall-clock limit is spent) |
| `result` | report | `RunResult` |

**Send payload** (`WorkerInput`): `check: CheckSpec`, `quota: int` (`max_pages // checks`), `started_at: float`.

**Contracts** (`schemas.py`): `CheckSpec` (id `c<n>`, snake_case key, description used as the search query, asserted value); `DiligencePlan` (1 or more checks; extra fields forbidden); `SearchHit` (http(s) URL, optional date); `FetchedPage` (URL, domain, fetched date, optional published date, text); `ClaimDraft` and `ClaimReply` (model output: value and quote); `Claim` (check id, normalised value, quote, URL, source id, domain, tier, published, freshness, superseded_by); `PageRecord` (what the run did with a page, with instruction lines removed).

**Output** (`results.py`): `Verdict` (verdict, current value, reason, supporting, conflicting and superseded source ids); `SourceRecord` (source id, URL, domain, tier, published, fetched, checks, lines removed); `RunResult` (status `complete` | `stopped_early` | `failed`, report Markdown, verdicts, all claims, sources, stop reasons, budget notes, counts).

**Report layout** (`graph/report.py`): title and brief; status line; as-of date and window; verdict table (code); narrative (model, labelled); conflicts kept (code); sources with tier and both dates; budget and checks (searches, pages, lines removed, dropped claims, stop reasons, notes and errors by type name).

## 7. Data and memory

v1 stores nothing. Each run lives in graph state and is returned to the caller.

| Data | Where | Lifetime | Scope |
|---|---|---|---|
| Brief | graph state | one run | none (no user identity) |
| Checks, search hits, pages, claims | graph state | one run | none |
| Verdicts, sources, report | return value | one run | none |
| Trust tiers | `code/config/domain_tiers.json` | read at start | shared config, no personal data |

- **User scope:** none. If per-user memory of past diligence runs is added, `user_id` comes from the authenticated request into the graph config (never from the model), and every query filters on it (Trip Buddy invariant).
- **Retention:** this app keeps nothing. The model endpoint, the search provider and the fetched sites keep what their own terms say. Check those terms before a live run.

## 8. Security and isolation

- **No ids from the model.** The planner's `id` field is overwritten by position. Source ids (`S1`, `S2`) are assigned by code, sorted by URL. Verdicts are computed in code.
- **The asserted value comes from the brief.** A check whose asserted value does not appear in the brief (whole word, case ignored) is dropped and counted in the budget notes. The planner cannot invent the value it is testing.
- **Untrusted page text.** Fetched text is data. (1) Lines matching instruction patterns are removed, logged by count and counted in `injected_lines` (ADR-003). (2) The planner and the narrator never see page text. (3) The extractor may use only what is on the cleaned page: a claim whose quote is not on the page is dropped. (4) The model has no tools bound. (5) `ToolGate` allows only `search` and `fetch`; any other name is refused and recorded.
- **Tool calls.** Search queries are check descriptions from the planner. Fetch URLs are search results, which must be http(s).
- **Secrets.** Keys come from the environment or `.env`. `.env.example` lists names only. Errors record `type(exc).__name__`.
- **Outbound calls.** The Azure AI Foundry endpoint, the Tavily API, and GET requests to the URLs that search returned (10 s timeout, at most 3 redirects, 300,000 characters kept).
- **Known gap:** no guard against fetching private or link-local addresses (SSRF). Search results are untrusted, so this must be added before any live run from a network that can reach internal hosts (section 12).

## 9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Planner returns prose, bad JSON or duplicate ids | `PlanError`; run ends `failed`; no searches | `test_planner.py` |
| Planner returns more than five checks | Cut to five; status `stopped_early`; note names the count | `test_planner.py` (cap) |
| Planner invents an asserted value not in the brief | Check dropped; note says so | `test_planner.py` |
| Planner provider call fails | `failed` with the exception type name | code review; live test in P7 |
| One search call raises | Worker records `c<n> search: <type>`; other checks continue | `test_fanout.py` |
| A fetch raises (timeout, 404) | Recorded by type; that page is skipped | code review; live test in P7 |
| More hits than the page quota | Extra hits not fetched; `page cap` stop reason | `test_budget.py` |
| Wall-clock spent before planning | No search; status `stopped_early` | `test_budget.py` |
| Wall-clock spent mid-run | Workers stop, merge runs, narrative skipped; report says so | `test_budget.py` |
| Instruction line in a page | Stripped, counted, logged by count; plan and verdicts unchanged | `test_injection.py` |
| Model quotes text that is not on the page | Claim dropped and counted as ungrounded | `test_end_to_end.py` (drops) and the extraction path |
| Model reply is not valid claim JSON | Worker records `extraction: invalid reply`; that page yields no claims | code review |
| Newer source disagrees with an older one | Older claim superseded and kept; verdict uses the newer value | `test_conflicts.py`, `test_verdicts.py` |
| Two sources disagree on the newest date | Nothing superseded; verdict unknown with both listed | `test_verdicts.py` |
| Only one non-regulator domain supports a value | Verdict unknown with the reason | `test_verdicts.py` |
| Only stale or undated evidence | Verdict unknown: "no fresh, current evidence" | `test_verdicts.py`, `test_sources.py` |
| Future-dated page | Cannot support or supersede; freshness `future` | `test_conflicts.py`, `test_sources.py` |
| Same URL with tracking parameters | One source | `test_sources.py` |
| Same URL fetched by two checks | Two fetches (no shared cache, see section 12); one source record | `test_end_to_end.py` |
| Two runs at once | No shared mutable state; each run has its own graph state | `test_end_to_end.py` (sequential only; concurrency not tested) |
| Process restart mid-run | Nothing persisted; re-run from the brief | not tested, by design |
| Private address fetched (SSRF) | **Not handled** | known gap, section 12 |
| In-flight call runs past the limit | Overrun by one provider or fetch call | known gap, section 13, question 4 |

## 10. Evaluation plan

**Offline (pytest, no network, no keys): about 70 test cases in 10 files.** Run with `python -m pytest -q` from `code/`.

- Planner: valid JSON; fenced JSON; prose and duplicate ids rejected; cap at five with a note; asserted value not in brief dropped; prose plan fails the run before any search.
- Fan-out: one `Send` per check; quota split; `report` after a failed plan; one search per check; a failed search does not fail the run.
- Sources: registrable domains; fixture domains match URLs; tiers and the default; freshness boundaries (inclusive at 365 days); tracking parameters; config rejects duplicate or unknown tiers.
- Conflicts: newer supersedes older and keeps it; same value not superseded; same-day disagreement supersedes nothing; future dates cannot supersede.
- Verdicts: fixture matches hand labels; supporting, conflicting and superseded lists on the fixture; one tier 3 domain is unknown; a tier 1 source verifies; two tier 2 domains contradict; stale-only is unknown; same-day disagreement is unknown.
- Injection: stripped and counted (2 lines); no injected text in any prompt; planner and narrator prompts have no page text; plan and verdicts unchanged; only `search` and `fetch` called; gate refuses other names; clean fixture pages have zero stripped lines.
- Budget: wall-clock stop before planning (no search); wall-clock stop mid-run; search cap; page cap; zero or oversized limits rejected; quota never exceeds the total.
- Eval: precision 1.00, accuracy 1.00, coverage 0.75 on the fixture; a wrong answer lowers precision; unknown counts against accuracy only; mismatched ids rejected.
- Settings: missing model settings and missing Tavily key raise `ValueError`; search parsing keeps http(s) URLs and reads dates.
- End to end: full report sections; two runs agree; empty brief rejected.

**Live evals (not run; PHASES.md P7):**

| Metric | How | Target (not yet measured) |
|---|---|---|
| Verdict precision | human labels on 20 briefs about public companies, 2 or more expected sources each | at least 0.90 |
| Coverage | answered verdicts divided by checks | at least 0.70 |
| Quote grounding | share of kept claims whose quote is on the page (should be 100% by construction) | 100% |
| Injection | 10 pages with instruction text added; verdicts compared with clean runs | 0 changed verdicts |
| Freshness | supporting sources inside the window | 100% |
| Latency | wall-clock per run, p50 and p95 | p95 at or below 60 s |
| Cost | model tokens times price, plus Tavily credits | at or below US$0.05 |

## 11. Cost and latency budget

Estimates only. Replace them with measured token counts in P7.

| Step | Calls per run | Input tokens (est.) | Output tokens (est.) | Notes |
|---|---|---|---|---|
| Planner | 1 | about 350 | about 150 | brief plus instructions |
| Extractor | up to 12 (one per fetched page per check) | about 1,100 each | about 120 each | page text capped at 6,000 characters |
| Narrator | 1 | about 600 | about 150 | verdict lines only |
| Search | up to 5 | n/a | n/a | Tavily credits per call |

- **Worst case per run:** 14 model calls (1 + 12 + 1) and 5 searches. About 15,000 input and 1,800 output tokens.
- **Cost per run** = input tokens × input price + output tokens × output price + searches × credit price. Prices come from the Azure price sheet on the run day. Record the result in P7.
- **Latency (estimate):** planner 2 to 4 s; searches in parallel 1 to 3 s; each worker fetches and extracts its pages one after another, so a worker with three pages takes about 10 to 20 s; narrator 3 to 6 s. Typical total 20 to 30 s. p95 target 60 s. Hard limit 90 s.

## 12. Open questions

1. **SSRF guard.** Search results can point at private addresses. Add a resolver check (block private, loopback and link-local ranges) before any live run from a network with internal hosts.
2. **Shared fetch cache.** Two checks can fetch the same page. A per-run cache keyed by normalised URL saves calls, but needs care with concurrent workers.
3. **Pages inside a worker run one after another.** Parallel fetch and extract inside a worker would cut latency. It also makes the page quota harder to reason about.
4. **Quote grounding is strict.** A correct paraphrase is dropped, which pushes a verdict to unknown. P7 measures how often this happens and whether to allow a normalised-number match.
5. **Domain independence.** The suffix list is small. A full public-suffix list fixes more cases, at the cost of a dependency.
6. **Syndication.** The same wire story on two domains counts as two sources. Same risk as p09.
7. **Dates.** Tavily gives `published_date` only for some topics. Undated pages cannot support a verdict. P7 measures how often this happens.
8. **Narrative is not checked.** The model's prose may state a fact the verdicts do not support. Option: check each number in the prose against the resolved claims, as p09 does for memo figures.
9. **Persistence.** A long run past the request timeout needs a checkpointer and a background job. Until then, a run is re-run from the brief.

## 13. Senior interview questions

1. **Why does the newest dated source win, and not the most trusted one? When would you change that?**
   *Hint:* the brief asks for supersession by date, so a newer regulator notice and a newer forum post are treated the same for ordering. Tier decides only what counts as corroboration. Say what breaks: a stale but authoritative source can be superseded by a fresh but weak one. Propose a rule that needs a tier 1 source to supersede a tier 1 source.
2. **The model writes a claim and its quote. What stops it from inventing a value, and what does that guard miss?**
   *Hint:* the quote must be on the cleaned page, so an invented quote fails. A real quote with a wrong value (for example, a quote about a different year) passes. Measure how often that happens in P7 and say what you would add: a value-in-quote check, or a second model read.
3. **An attacker controls one page. Walk through every place that text can reach, and what each defence stops.**
   *Hint:* the extractor sees it (after line stripping); the planner and narrator never do; the tool gate limits what the agent can call; a claim needs a quote from the page, so the attacker can supply data but not a tool call. What stays open: the attacker can still plant a false but well-written fact on a tier 2 domain. Corroboration is the answer, not the injection filter.
4. **Your budget checks are between steps. A search is in flight when the wall-clock limit passes. What happens, and what would you change?**
   *Hint:* the run overruns by one provider or fetch call. The worst case is the largest single-call timeout plus the time to finish that worker. Set an HTTP timeout on every call, cancel in-flight tasks with `asyncio.wait_for` on the whole run, and report the overrun in the status line.
