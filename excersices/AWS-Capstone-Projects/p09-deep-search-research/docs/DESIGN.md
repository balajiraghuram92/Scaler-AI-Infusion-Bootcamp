# p09: Deep search research agent: system design

Written 26 Nov 2026. Status: code written, **not run**. Every number marked *target* is a goal to measure in phases P6 and P7, not a measured result. Trip Buddy is the reference design (`excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`).

## 1. Problem framing

- **The ask:** turn one research question into a short, sourced memo. Example: "Is the fictional company Harbourline Payments credible on its Q3 guidance?" (fixture; all names are fictional).
- **Who asks:** an analyst who needs a memo they can check in minutes. The analyst reads the sources, not the model's opinion.
- **What good looks like:** every stated figure traces to at least two independent domains, from a fresh source. Anything weaker is withheld and counted. The run stops cleanly when its budget is spent, and the memo says so.
- **Not in scope:** investment advice, trading, personal data, any memory across runs, any UI.

## 2. Requirements

**Functional**

- F1. Accept one research question (text, up to 500 characters).
- F2. A planner asks the model for at most 5 sub-questions as JSON and validates them into a Pydantic model.
- F3. One search worker per sub-question, run in parallel with LangGraph `Send`.
- F4. Search sits behind an interface: `langchain-tavily` in production, a stub in tests.
- F5. Checks in plain Python: freshness window; duplicate URLs; duplicate domains counted once; at least two independent sources for each figure, where a syndicated copy (same normalised title, or same text hash) counts once; every figure in a model sentence must appear in an admitted source.
- F6. The memo writer cites sources as `[S1]`, `[S2]`. Citations must match admitted source ids.
- F7. Budget in plain Python: max searches, max pages, wall-clock limit. A limit stops the run cleanly and the memo says which limit. A run that ends past the wall-clock limit, for example after an in-flight call, has status `stopped: timeout`.
- F8. Output: Markdown memo, source list, withheld list, budget notes.

**Non-functional (targets)**

| Area | Target | How it is measured |
|---|---|---|
| Latency | p95 at or below 45 s for 5 sub-questions; hard stop at 90 s (`RESEARCH_TIMEOUT_S`) | wall-clock per live run, P7 |
| Cost | at or below $0.03 per run in model tokens, plus Tavily credits for at most 5 searches | token counts times price sheet, P7 |
| Figure traceability | 100% of kept sentences pass the number guard (asserted in offline tests) | pytest, plus a check on live output |
| Corroboration | at least 90% of kept sentences judged correct by a human on 20 live questions | labelled live run, P7 |
| Freshness | 100% of admitted sources inside the window | pytest and live output |
| Reliability | one failed search does not fail the run | `test_fanout.py` |
| Retention | the app stores nothing; the question and source text leave the process only to the model endpoint and the search provider | code review; provider terms checked before live use |
| Secrets | keys only in environment or `.env`; never logged; errors record the exception type only | code review |

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `api/core/llminfo.py`: `ChatAnthropic` through the Azure base URL, `_env`, `ValueError` on missing config | `app/core/llminfo.py` with `get_llm(max_tokens)`. No `enquire_llm` (nodes receive the model through `Deps`, so tests inject a fake) and no `get_embeddings` (no vectors in v1) | changed |
| `api/bots/trip_buddy/graph.py`: `StateGraph`, nodes, factory `build_trip_graph(checkpointer, store)` with injected dependencies | `build_research_graph(deps)`; the `Deps` dataclass carries the model, search tool, budget and clock | reused (pattern) |
| `TypedDict` state | `ResearchState` with `operator.add` reducers, because parallel workers write to the same keys | changed |
| Pure-Python maths and checks (no LLM for money) | Figure guard, dedupe and freshness are plain Python | reused (principle) |
| Pydantic for contracts | `ResearchPlan`, `SearchHit`, `Source`, `Withheld`, `MemoCheck` | new here |
| Hybrid RRF retrieval, `eval_rag.py` | not used: no corpus, at most 20 sources per run | not used |
| `interrupt()`, Postgres checkpointer, `BaseStore` | not used: no human approval step; a failed run is re-run from the question | not used |
| FastAPI router with SSE | not in v1; the CLI `python -m app.run` is the entry point | not used |
| Booking payload hash | no side-effecting writes in v1 | not used |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Parallel search | `asyncio.gather` in one node; one fixed node per sub-question | LangGraph `Send` with one payload per sub-question (ADR-001) | The count is known only after planning. Each branch is a visible step. Reducers make fan-in explicit. |
| Planner output | tool calling or `with_structured_output`; free text | JSON text parsed by `ResearchPlan.model_validate_json` (ADR-003) | Runs offline with `FakeListChatModel` and works with any chat model. |
| Figure check | LLM judge over each sentence; no check | Regex and `Decimal` in code, sentence-level withholding (ADR-002) | Deterministic, free, testable offline. A judge is slower and can be wrong in ways we cannot test. |
| Derived figures (growth %, differences) | allow them and compute them in code | Not allowed in v1 | Keeps the rule simple: every figure is copied from a source. Revisit in section 12. |
| Domain independence | public-suffix list (eTLD+1); last two host labels | Last two host labels | No extra dependency. Known limits in section 12 and ADR-002. |
| Syndicated copies | Similarity score (shingles, embeddings); a source-of-origin field from the search provider; exact keys | Exact keys per figure: the normalised title, or a hash of the normalised text (`copy_keys`, `independent_domains`) | Deterministic and testable offline. Misses near-copies, so it is partial (section 12, item 2). |
| Freshness | no check; date window | Window of `RESEARCH_MAX_AGE_DAYS` ending at `RESEARCH_AS_OF`; undated and future dates dropped | Stale or undated evidence must not support a memo. Drop counts appear in the memo. |
| Search provider | Tavily via `langchain-tavily`; Bing grounding in Foundry; DuckDuckGo | `langchain-tavily` (named in the brief) | One call returns URL, text and, with `topic="news"`, a date. Azure option kept in section 12. |
| Storage | pgvector; SQLite; none | None in v1 | Runs are short and stateless. At most 20 sources per run, so no vector search is needed. |
| Budget | limits in the prompt; hard thread kill on timeout | Plain-Python `Budget`, checked between steps, injected clock (ADR-004) | A model must not set its own limits. Tests reach the deadline without sleeping. |
| Checkpointer | Postgres checkpointer | None in v1 | No interrupts. A failed run is re-run from the question, and no step has side effects. |
| Memo format | free text; JSON | Markdown with `[S#]` ids and code-written status lines | Readable for the analyst. The ids let the guard check citations. |
| Model | Azure Haiku through `ChatAnthropic` | Same as Trip Buddy | The learner's stack; one helper, `get_llm`. |

## 5. Architecture

```mermaid
flowchart LR
    Q["Question"] --> P["plan: LLM JSON, max 5 sub-questions"]
    P -->|"Send, one per sub-question"| W["search_worker x N, parallel"]
    P -->|"plan failed"| F["finalize"]
    W --> C["collect: dedupe, freshness, source ids"]
    C -->|"no sources"| F
    C -->|"sources admitted"| D["write: LLM draft with S-ids"]
    D --> F["finalize: number guard, memo, budget lines"]
    F --> R["RunResult: memo, sources, withheld"]
```

Components (all under `code/app/`):

- `config.py`, `budget.py`: environment settings; `Budget` dataclass and `expired()`.
- `core/llminfo.py`: `get_llm()`, the only place that knows the provider.
- `schemas.py`: Pydantic contracts.
- `tools/search.py`: `SearchTool` protocol, `parse_results`, `TavilySearchTool`.
- `checks/sources.py`: `normalize_url`, `domain_of`, `window_reason`, `admit`, `copy_keys`, `independent_domains`.
- `checks/numbers.py`: `numbers_in`, `split_sentences`, `check_memo`.
- `graph/deps.py`, `graph/state.py`: run dependencies and graph state.
- `graph/plan.py`, `graph/workers.py`, `graph/collect.py`, `graph/write.py`, `graph/finalize.py`: one node each.
- `graph/build.py`: graph wiring.
- `run.py`: `run_research()` (used by tests and the CLI) and `build_default_deps()` (live only).

## 6. State and contracts

**Graph state** (`ResearchState`; each key has one writer, except the reducer keys):

| Key | Writer | Type and reducer |
|---|---|---|
| `question`, `started_at` | run start | `str`, `float` (clock reading) |
| `plan_error` | plan | `str or None` |
| `sub_questions` | plan | `list[str]`, at most `min(max_searches, max_pages)` |
| `hits` | workers | `list[SearchHit]`, `operator.add` |
| `searched`, `errors` | workers | `list[str]`, `operator.add` |
| `budget_notes` | plan, workers, write | `list[str]`, `operator.add` |
| `dropped`, `sources` | collect | `dict[str, int]`, `list[Source]` |
| `draft` | write | `str or None` (None when the wall-clock limit is spent) |
| `withheld`, `memo`, `status` | finalize | `list[Withheld]`, `str`, `str` |

**Send payload** (`WorkerInput`): `sub_question: str`, `quota: int` (`max_pages // n`), `started_at: float`.

**Contracts** (`schemas.py`): `ResearchPlan` (1 to 5 non-empty strings, extra fields forbidden); `SearchHit` (http(s) URL, title, text, optional date); `Source` (a hit plus `id` such as `S1` and `domain`); `Withheld` (sentence and reason: `not_in_sources` or `needs_two_domains`); `MemoCheck` (kept sentences, withheld list, unknown citation ids).

**Output** (`RunResult`): `memo` (Markdown), `sources`, `withheld`, `budget_notes`, `status`.

**Memo layout:** Question; Status (`complete`, `stopped early by the budget`, `stopped: timeout`, `no usable sources were found`, or `failed`; `stopped: timeout` is set when the wall-clock limit has passed by the time the memo is rendered, even if the memo is complete); As of and window; Findings (kept sentences only); Withheld for review (counts and reasons, no figures); Sources (`[S#]`, domain, date, URL); Budget and checks (searches, pages, drops, stop notes, search errors, unknown citations).

**Scope of the number guard:** it checks the model's sentences. The header, source list and budget lines are generated by code from run data. They are labelled as system output and are not checked.

## 7. Data and memory

- **v1 stores nothing.** Each run lives in graph state and is returned to the caller. Nothing is written to a database or a file.

| Data | Where | Lifetime | Scope |
|---|---|---|---|
| Question | graph state | one run | none (no user identity) |
| Search hits, sources | graph state | one run | none |
| Memo | return value | one run | none |

- **User scope:** none in v1. If per-user memory of past research is added later, `user_id` comes from the authenticated request into the graph config (never from the model), and every query filters on it. This follows the Trip Buddy invariant.
- **Retention:** this app keeps nothing. The model endpoint and the search provider keep whatever their own terms say. Check those terms before a live run.

## 8. Security and isolation

- **No ids from the model.** The model writes sub-questions and memo text only. It never chooses budgets, page quotas, URLs to fetch, or source ids. Source ids come from code.
- **Search queries are text.** Sub-questions are sent to the search provider as query strings. Nothing in the model's reply is executed.
- **Untrusted source text.** Web text can try to instruct the model (prompt injection). Mitigations: sources are labelled as data in the writer prompt, the writer must cite ids, and any figure the model inserts still has to appear in two independent domains. Wording can still be pushed by injected text, so an injection fixture is planned in P6.
- **Secrets.** Keys come from the environment or `.env`. `.env.example` lists names only. Errors record `type(exc).__name__`, not the message, so provider error text is not stored in the memo.
- **Outbound calls.** Only the Azure AI Foundry endpoint and the Tavily API.

## 9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Planner returns prose, bad JSON, or 6 sub-questions | `PlanError`; the run ends as `failed`, with no searches | `test_planner.py` |
| One search call raises (outage, rate limit, bad key) | Worker records `Search error`; other workers' results still count | `test_fanout.py` (one failed search) |
| Provider returns more hits than the page quota | Worker trims to its quota | `test_budget.py` (quota) |
| Planner proposes more sub-questions than the search cap | Plan is cut to the cap; memo says `stopped early` | `test_budget.py` (search cap) |
| Wall-clock limit spent | Checked before planning, before each search, and before writing; memo says so. A run that ends past the limit has status `stopped: timeout` | `test_budget.py` (wall-clock) |
| Same URL twice (tracking parameters, trailing slash) | Dropped and counted as `duplicate_url` | `test_sources.py` |
| Several articles from one domain | Count as one independent domain | `test_numbers.py`, `test_sources.py` |
| Stale, future or undated source | Dropped with a count | `test_sources.py` (window boundaries) |
| Model writes a figure no admitted source contains | Sentence withheld as `not_in_sources` | `test_numbers.py`, `test_end_to_end.py` |
| Model writes a figure from one domain only | Sentence withheld as `needs_two_domains` | `test_numbers.py` |
| Model cites a source id that does not exist | Id listed as unknown; it does not count as support | `test_numbers.py` |
| No fresh source at all | No draft is written; memo says `no usable sources were found` | `test_end_to_end.py` |
| Same figure in two units (`1.2 billion` and `1,200 million`) | Withheld: a false negative, on the safe side | Known gap, listed in section 12 |
| Figure written in words (`twelve`) | Not checked; treated as no figure | Known gap, listed in section 12 |
| Syndicated copy of one story on a second domain (same normalised title, or same text hash) | Counted once for the two-source rule | `test_numbers.py` (syndicated title, syndicated text) |
| Source text tries to instruct the model | Sources labelled as data; any inserted figure still needs two domains | Untested; planned in P6 |
| Process restart mid-run | Nothing persisted; re-run from the question; no side effects | Untested by design (no checkpointer) |
| Two runs at once | No shared mutable state; each run has its own graph state | Untested; P6 adds the test |
| In-flight search call runs past the limit | **Known limit.** The call is not cut off: Python cannot kill it, and v1 sets no per-call timeout, so the overrun lasts as long as the provider call. Finalize then sets status `stopped: timeout` | `test_budget.py` (in-flight overrun, with a fake clock). Real overrun size: untested (P7) |
| Cross-user access | No user data in v1 | Not applicable until user memory exists |
| Money drift | No money in v1; cost is estimated by hand in section 11 | Not applicable |

## 10. Evaluation plan

**Offline (pytest, no network, no keys): 35 tests.** Run with `python -m pytest -q` from `code/`.

_Review pass, 26 Nov 2026: 31 before, 35 now. Added three syndication tests (`test_numbers.py`) and one in-flight overrun test (`test_budget.py`)._

- Planner: valid JSON, fenced JSON, 6 sub-questions rejected, prose rejected, injected model used.
- Fan-out: one search per sub-question; one failed search does not fail the run.
- Figure guard: kept when cited from two domains; withheld when absent from all sources; withheld when from one domain; duplicate domains counted once; unknown ids reported; number normalisation; quarter labels and ids are not figures; syndicated copies count once, and different stories still count twice; sentence splitting.
- Sources: tracking parameters; drop counts; same-domain count; `www` and subdomains; freshness window boundaries; fixture domains match URLs.
- Budget: search cap; wall-clock stop; page quota trim; zero limits rejected; in-flight overrun ends as `stopped: timeout`.
- End to end on the fixture: 3 admitted sources, 1 kept sentence, 4 withheld; no fresh source ends the run cleanly.
- Model factory: missing settings raise `ValueError`. Tavily: parse rules, date formats, missing key.

**Live evals (after the learner runs them, phases P6 and P7):**

| Metric | How | Target (not yet measured) |
|---|---|---|
| Figure traceability | figures in live memo found in cited admitted sources | 100% |
| Corroboration | human marks each kept sentence correct or not, on 20 questions | at least 90% correct |
| Withheld rate | withheld / (kept + withheld) sentences | recorded, no target yet |
| Citation validity | unknown ids per run | 0 |
| Freshness | admitted sources inside the window | 100% |
| Latency | wall-clock per run, p50 and p95 | p95 at or below 45 s |
| Cost | model tokens times price, plus Tavily credits, per run | at or below $0.03 |
| Injection | fixture with "ignore the rules" text in a source | no unsupported figure in the memo |

The 20 live questions are about public companies and events. The learner labels 2 or more expected sources for each question before the run.

## 11. Cost and latency budget

Estimates only. Replace them with measured token counts in P7.

| Step | Calls per run | Input tokens (est.) | Output tokens (est.) | Notes |
|---|---|---|---|---|
| Planner | 1 | about 250 | about 120 | question plus instructions |
| Writer | 1 | about 1,200 | about 350 | up to 5 sources of about 150 words, plus instructions |
| Search | up to 5 | n/a | n/a | Tavily credits per call; check the plan |

- **Cost per run** = (input tokens × input price + output tokens × output price) + searches × credit price. Prices come from the Azure price sheet on the run day. Record the result in P7.
- **Latency (estimate):** planner 2 to 4 s; workers 3 to 6 s in parallel, so the slowest one sets the time; writer 4 to 8 s. Typical total 10 to 20 s. p95 target 45 s. Hard stop 90 s.

## 12. Open questions

1. **Domain independence.** The last-two-labels rule is wrong for public suffixes such as `.co.uk`. Different publishers collapse into one "domain", which is safe but too strict. A public-suffix list fixes it, at the cost of a dependency.
2. **Syndication (partly fixed).** Copies with the same normalised title, or the same hash of normalised text, count as one source for the two-source rule (`copy_keys` and `independent_domains` in `checks/sources.py`; tests in `test_numbers.py`). Still open: near-copies, such as a reworded title, a site name added to the title, or text that differs by a sentence, still count as two sources. This is the most serious remaining gap in the guard. Generic titles such as "Update" can also merge two stories; that withholds a figure, so it errs on the safe side. Options: a text-similarity score, or a "source of origin" field from the search provider.
3. **Derived figures.** Growth percentages and differences are banned in v1. Allowing a code-computed figure with a visible formula line would add real analyst value. It would need its own check.
4. **In-flight timeouts (known limit in v1).** The wall-clock check runs between steps, not inside a provider call. A search that starts before `RESEARCH_TIMEOUT_S` runs until its call returns, so the run can overrun the limit by that call. v1 sets no per-call timeout on the search client, so this overrun has no bound in our code: it lasts as long as the provider takes. When it happens, finalize sets status `stopped: timeout` (test: `test_budget.py`, in-flight case). Options: set a timeout on the search client (check the `langchain-tavily` and `tavily-python` options), then state the worst case as that timeout; or move the run to async with cancellation.
5. **Dates.** Tavily returns `published_date` only for some topics. Results without dates are dropped as undated. P7 measures how often this happens.
6. **Persistence.** If runs grow past a request timeout, add a checkpointer and run in the background. Until then, a run is re-run from the question.
7. **Azure option.** Foundry Agent Service with Bing grounding could replace Tavily. Decide after P7 numbers. AZURE_REPLACEMENTS.md lists this as a Foundry area (very high priority for agent hosting).

## 13. Senior interview questions

1. **Why `Send` with reducers instead of `asyncio.gather` inside one node?**
   *Hint:* the count is known only after planning, so a fixed graph does not fit. `Send` makes each branch a visible step with its own input. Reducers such as `operator.add` make fan-in explicit, so no two workers write to the same dict. Say what you give up: no per-branch retry in v1.
2. **Your figure guard is a regex. Where does it fail?**
   *Hint:* it misses figures written in words ("twelve"). It treats `1.2 billion` and `1,200 million` as different figures, which is a false negative on the safe side. Dates and footnote numbers can be false positives. Measure with a labelled set. Say when a judge model would be worth its cost.
3. **A search call is in flight when the deadline passes. What happens, and what would you change?**
   *Hint:* Python cannot safely kill a blocking call, so the run overruns by one call. v1 sets no per-call timeout, so the honest worst case is "as long as the provider takes". Set an HTTP timeout on the client, or move to async with cancellation. Then state the worst-case overrun: the largest single-call timeout.
4. **Two outlets publish the same wire story. Does your "two independent domains" rule hold?**
   *Hint:* no, not for copies on another domain. The code now merges exact copies (same normalised title, or same text hash), but near-copies still pass, so the fix is partial. A similarity check or a source-of-origin field would finish it. The last-two-labels rule also fails for `.co.uk`. Say which error you would rather make, and why.
