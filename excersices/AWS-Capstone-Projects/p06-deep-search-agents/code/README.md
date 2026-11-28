# p06 deep search agent for due diligence: code

**Status: written, not run.** Nothing in this folder has been executed yet. The learner runs the offline tests first, then the live run (PHASES.md P8). This project has no UI, so no screens are tested.

## What it does

Given one due-diligence brief about a payment partner (the fictional NimbusPay from the course corpus), the agent:

1. Asks a model for at most five checks, as JSON, with a lens and a priority for each. Pydantic validates them, with one repair call if the reply is invalid. A check whose asserted value is not in the brief is dropped. When the cap cuts the plan, the high-priority checks are kept.
2. Runs one worker per check, in parallel (LangGraph `Send`). Each worker searches once and reads up to its page quota of hits.
3. Quarantines any page that contains hidden or instruction-like text. Quarantined pages are not read.
4. Drops any page about a look-alike company (identity gate, threshold 0.5).
5. Asks a model for claims, with page text inside spotlight tags. A claim is kept only when its quote appears on the cleaned page. Each claim carries its publication, last-updated and event dates.
6. Merges in code: sources are tiered from a config file; copies share their origin's domain; values that contain each other are one value; a value that disagrees within 30 days stays unresolved; otherwise the newest dated claim supersedes older different values, and the older claims are kept.
7. Computes one verdict per check in code: verified, contradicted or unknown, with a noisy-OR confidence and the supporting, conflicting and superseded source ids. Each source also gets a weighted reliability score, which is reported and does not change a verdict.
8. Gives every unknown check one more search with a second angle, within the same budget.
9. Asks a model for a short narrative. The narrative cannot change a verdict.
10. Writes a report, plus `evidence.json` and `trace.jsonl`, to `runs/<timestamp>/`.
11. Stops cleanly when a budget runs out (searches, pages, tokens, rounds, wall-clock time, or a USD cap turned into tokens). The report's status line names each limit.

Also: an MCP server (`python -m app.mcp.server`) exposes the validated `search` and `fetch` tools, one entity resource and one prompt to any MCP client. An MCP client (`app/mcp/client.py`) starts it over stdio.

Design: `../docs/DESIGN.md` (with the scope table against the course page). Phases: `../docs/PHASES.md`. Stages for tutoring: `../docs/STAGES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    config.py            environment settings; entity profile loader; default paths
    budget.py            Budget (with the USD cap as a token ceiling), expired(), page_quota(), token_quota(), stop-reason names
    text.py              normalize_value, squash, squash_all, same_value, cluster_values
    usage.py             total_tokens(reply)
    schemas.py           CheckSpec (lens, priority), DiligencePlan, EntityAnchor, SearchHit, FetchedPage, ClaimDraft, ClaimReply, PageRecord, Claim
    results.py           Verdict, SourceRecord (reliability), RunResult
    prompts.py           planner, extraction, narrative and judge prompts, each with a marker
    core/llminfo.py      get_llm(): the only place that knows the model provider
    graph/repair.py      ask_structured(): one repair call for an invalid structured reply
    sources/             domains.py (tiers), freshness.py (half-lives, window, score), urls.py, copies.py (shingles, origins)
    checks/              identity.py (gate), conflicts.py (window, supersession), verdicts.py (rules, confidence), reliability.py (weighted score)
    security/            injection.py (sanitise), spotlight.py (tags), ssrf.py (guard, returns the checked address), robots.py (robots.txt policy), tool_gate.py (allowlist)
    tools/               search.py (Tavily wrapper), fetch.py (pinned, hand-followed redirects, robots, retries), retry.py (backoff)
    mcp/                 tools.py (pure handlers), server.py (MCP server, SDK v2), client.py (stdio client)
    graph/               state, deps, plan, worker, page, extract, merge, route (evaluate and round router), narrate, report, render, build, repair
    evals/               verdict_eval.py, scorecard.py, baselines.py, judge.py
    artifacts.py         the four run files
    run.py               run_research() and the CLI entry point
  config/
    domain_tiers.json    tiers and public suffixes (fictional NimbusPay domains)
    entity.json          the company profile: name, city, country, industry, official domain, look-alikes
    fields.json          freshness half-life per check key
  tests/                 offline pytest; fixtures are fictional
    fixtures/pages/      sixteen fictional pages with front matter (url, domain, fetched, published)
    fixtures/redteam/    six fictional attack pages (rt1 to rt6; rt6 is a known evasion)
    fixtures/            brief, search index, scripted model replies, expected verdicts, gold cases (gold_set.json and gold_cases_extra.json)
    loaders.py, fakes.py, fake_web.py, fetch_fakes.py, conftest.py    test helpers (imports kept light, phase by phase)
  pytest.ini
  requirements.txt       ranges, not pins: pin what you test with (mcp 2.x for the MCP server)
  .env.example           variable names only
```

## Setup

Python 3.11 or newer (3.10 works for the syntax, the README is written for 3.11).

```
cd code
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests

No network, no keys, no `.env` needed:

```
python -m pytest -q
```

CI: `.github/workflows/ci.yml` runs this suite with `working-directory` set to `excersices/AWS-Capstone-Projects/p06-deep-search-agents/code` (repo-root relative), so it works only from a root-level `.github/workflows/` copy or link.

A grep count of `def test_` on 27 Nov 2026 gives 211 test functions in 39 files; pytest expands the parametrised cases, so the collected count is higher.

| File | What it proves |
|---|---|
| `test_llminfo.py` | Missing model settings raise `ValueError` without printing values |
| `test_budget.py` | Bad limits and rounds rejected; quotas never exceed the total |
| `test_budget_usd.py` | No cap changes nothing; a cap becomes a token ceiling; a cap without a price is refused; a tight cap stops the run at the token cap |
| `test_config.py` | Bundled tiers, half-lives and entity load; duplicate domains, unknown tiers and bad half-lives rejected |
| `test_contracts.py` | Extra fields and bad ids rejected by the contracts |
| `test_planner.py` | Plan parses; fences accepted; prose and duplicate ids rejected; grounding; cap (with the priority note); renumbering |
| `test_plan_priority.py` | Lens and priority defaults; unknown lens or priority rejected; the cap keeps high-priority checks; ties keep the model's order; ids follow the new order |
| `test_repair.py` | An invalid reply is repaired once with its error; the marker survives the repair; two bad replies stop the loop; extraction and planner both repaired and counted |
| `test_fanout.py` | One `Send` per check; quota split over checks and rounds; no fan-out after a failed plan |
| `test_tool_gate.py` | Only search and fetch run; refused names recorded |
| `test_ssrf.py` | Loopback, link-local, private, IPv4-mapped and non-http addresses refused before a request |
| `test_fetch_pinning.py` | The connection goes to the checked address with the hostname kept; a private name is never requested; credentials refused; a redirect to a private address refused on that hop; redirect limit; robots.txt read before the page; a missing robots file allows; robots rules apply to the right path |
| `test_fetch_retry.py` | A 503 is retried with 0.5 s and 1 s waits, then succeeds; a 404 is not retried; the retry limit is enforced; Last-Modified becomes the last-updated date; a non-transient error stops at once |
| `test_search.py` | Only http(s) hits kept; dates read; Tavily refused without its key |
| `test_sources.py` | Registrable domains; freshness window inclusive at two half-lives; per-field half-lives; tracking parameters |
| `test_identity.py` | Official domain full match; look-alike zero; gate at 0.5 |
| `test_copies.py` | Verbatim copy shares its origin's domain; unrelated pages do not |
| `test_injection.py` | Hidden block counted once; SEO page and poisoned fee page quarantined and never prompted; spotlight tags |
| `test_redteam.py` | All six attack pages quarantined and never prompted; each has a removed item; the French instruction (`rt6`) was a strict xfail until 28 Nov and is caught now |
| `test_extract.py` | Grounded quotes kept; invented quotes dropped and counted; invalid replies rejected |
| `test_dates.py` | Freshness uses the event date, then last-updated, then publication; an event year not in the quote is dropped; `null` text means no date; the claim keeps all four dates |
| `test_values.py` | Equal or contained values are one fact; different facts stay apart; the representative does not depend on order; a contained value is not a conflict in verdicts or supersession |
| `test_reliability.py` | The weights sum to one; a fresh regulator scores high and a weak forum page low; the run reports the score; verdicts do not change |
| `test_conflicts.py` | Supersession keeps history; a 30-day disagreement is unresolved; future dates cannot supersede |
| `test_verdicts.py` | Tier rules; copies do not corroborate; unknown reasons; noisy-OR counts origins once |
| `test_run.py` | Fixture verdicts match hand labels; every report section; round two only for c4; 16 pages and 9,600 tokens; copy and look-alike cases; two runs agree |
| `test_budget_run.py` | Wall clock before and during the run; search, page, token and round limits stop and say so |
| `test_artifacts.py` | The four run files; trace has one line per event; evidence keeps provenance |
| `test_eval.py` | Verdict precision 1.00 over 4 answered checks; coverage 0.8 |
| `test_scorecard.py` | Agent scores 1.00 on the gold case; the validation-off ablation leaks the look-alike |
| `test_gold_extra.py` | The two extra gold cases have every field the scorer reads; verdict values are valid; forbidden strings are not in allowed URLs; every named page is in the corpus (scoring is live, P8) |
| `test_baselines.py` | Naive search 0.2; basic RAG 0.4; the agent beats both |
| `test_judge.py` | Judge reply parses into eight scores in range; missing dimensions rejected |
| `test_mcp_tools.py` | MCP handlers: arguments checked before any call; candidates labelled as not facts; a quarantined page returns no text; a failed fetch reports only the type; the client refuses unlisted tool names; the server builds when `mcp` 2.x is installed (skipped otherwise) |

Expected result on the fixture (once the whole suite is green): verdicts c1 verified, c2 contradicted, c3 contradicted, c4 unknown, c5 contradicted. Precision over the 4 answered checks is 1.00. That number is small and says little about live quality.

## Live run (not run)

Needs these variables in `.env` (copy `.env.example`, fill it in, never commit `.env`):

| Variable | Used by | Required |
|---|---|---|
| `AZURE_HAIKU_ENDPOINT` | `core/llminfo.py` | yes |
| `AZURE_HAIKU_MODEL_NAME` | `core/llminfo.py` | yes |
| `AZURE_API_KEY` | `core/llminfo.py` | yes |
| `TAVILY_API_KEY` | `tools/search.py` (and the MCP server) | yes |
| `DILIGENCE_MAX_SEARCHES`, `DILIGENCE_MAX_PAGES`, `DILIGENCE_MAX_TOKENS`, `DILIGENCE_MAX_ROUNDS`, `DILIGENCE_TIMEOUT_S`, `DILIGENCE_AS_OF`, `DILIGENCE_USD_PER_MTOK` | `config.py` | no (defaults in `config.py`) |
| `DILIGENCE_MAX_USD` | `config.py`, `budget.py` (a token ceiling; needs `DILIGENCE_USD_PER_MTOK`) | no (0 means no cap) |
| `DILIGENCE_TRUST_CONFIG`, `DILIGENCE_ENTITY`, `DILIGENCE_HALF_LIVES` | `config.py` | no (defaults in `config/`) |

```
cd code
python -m app.run "Due diligence on <partner>: <your checks in plain words>"
```

The run prints the report and writes `runs/<timestamp>/` with `report.md`, `report.json`, `evidence.json` and `trace.jsonl`.

The MCP server runs over stdio: `python -m app.mcp.server` (it needs `TAVILY_API_KEY` in `.env`, and `mcp` 2.x installed). The client (`app/mcp/client.py`, `call_tools`) starts it for you.

The Tavily return shape is assumed to be a dictionary with a `results` list. Check it on the first install.

## Fix pass (27 Nov 2026)

One line per change, against the 26 Nov version:

- Scope: the design now has a scope table against the course page (104 rows), with each row covered, partly covered, design-only, or out of scope with a reason.
- Fixture: the subject is now the course's fictional NimbusPay, with sixteen pages, search results, scripted replies and a gold case. The Cobalt Remit fixture is removed.
- Freshness: one 365-day window is replaced by a half-life per field (`config/fields.json`), fresh within two half-lives (ADR-005).
- Identity: a gate at 0.5 on four anchors, official domain full match, look-alikes zero (`checks/identity.py`, ADR-006). Rejected pages are listed under security notes.
- Copies: 5-word shingles and Jaccard 0.8; a copy takes its origin's domain (`sources/copies.py`, ADR-006).
- Injection: a page with hidden or instruction items is quarantined and not read (ADR-007); spotlight tags around page text (`security/spotlight.py`).
- SSRF: the guard is in the fetch tool, before the first request (`security/ssrf.py`, `tools/fetch.py`). It moved from P8 to P2 (ADR-008).
- Supersession: a 30-day window makes a close disagreement unresolved; the winner tie-break is the lowest source id, so reruns agree (`checks/conflicts.py`).
- Verdicts: corroboration counts origins; a noisy-OR confidence per verdict (`checks/verdicts.py`, ADR-002 amendment).
- Second round: unknown checks get one more search with a new angle, and never re-read a page (`graph/route.py`, `graph/worker.py`).
- Budget: searches, pages, tokens, rounds and wall-clock time; quotas split over checks times rounds (`budget.py`, ADR-001).
- Evidence: `report.md`, `report.json`, `evidence.json` and `trace.jsonl` are written per run (`artifacts.py`).
- Eval: a scorecard on the gold case, two baselines (naive search, basic RAG), an ablation flag (`validate=False`), and an LLM judge on eight dimensions (`evals/`).
- Configuration: company profile, half-lives and tiers are config files, not CLI flags (ADR-009).
- Import order: each test file imports only its own phase and earlier phases; `make_deps` imports the graph lazily; `load_entity` moved into `config.py` (P0).
- Docs: PHASES rewritten to nine phases; STAGES rewritten with real line numbers; ADRs 005 to 009 added; ADRs 002 and 003 amended.

## Closed in the 27 Nov open-items pass

Each line names the change, the file, and the test that fails without it. Nothing here was run.

- **MCP server and client (site scope, priority):** `app/mcp/tools.py` (handlers), `server.py` (`build_server`, two tools, the entity resource, the prompt), `client.py` (`call_tools`, refuses unlisted names). Test: `test_mcp_tools.py`. ADR-010.
- **Validate-and-repair loop:** `graph/repair.py` (`ask_structured`, one repair with the parser's error), used by the planner and the extractor. Test: `test_repair.py`.
- **Plan lens and priority:** `CheckSpec.lens` and `priority` (defaults `claim` and `medium`); `cap_checks` keeps the high-priority checks. Test: `test_plan_priority.py`.
- **Four dates per claim:** `ClaimDraft.event_date` (kept only when its year is in the quote), `Claim.event_date`, `Claim.last_updated` (Last-Modified), freshness on event, then last-updated, then published. Test: `test_dates.py`.
- **Value-containment dedup:** `text.same_value` and `cluster_values` (containment with at least two tokens, token Jaccard 0.8) used by the conflict and verdict rules. Test: `test_values.py`.
- **Weighted reliability:** `checks/reliability.py` (0.45, 0.25, 0.15, 0.15), reported as `SourceRecord.reliability`; verdicts unchanged. Test: `test_reliability.py`.
- **Retries:** `tools/retry.py` (three attempts, 0.5 s then 1 s, for timeouts, network errors and 429, 502, 503, 504). Test: `test_fetch_retry.py`.
- **robots.txt:** `security/robots.py`, read once per origin; any 4xx allows, a 200 is parsed, and a 5xx or any other failure denies. Test: `test_fetch_pinning.py`.
- **USD cap:** `DILIGENCE_MAX_USD` becomes a token ceiling (`Budget.with_usd_cap`); refused without a price. Test: `test_budget_usd.py`.
- **Model routing:** not done on 27 Nov. Built on 28 Nov (see the 28 Nov build pass below); the price choice is open (DESIGN section 12, item 3).
- **DNS rebinding:** the connection is pinned to the address the guard checked; redirects are followed by hand, and each hop is checked (`security/ssrf.py` returns the address; `tools/fetch.py`). Tests: `test_fetch_pinning.py`. The live TLS check is open (ADR-011, DESIGN section 12, item 1).
- **Red-team set:** six fictional pages in `tests/fixtures/redteam/`; all six are caught and never reach the model. The sixth (French) was a strict xfail until the 28 Nov build pass (DESIGN section 12, item 4). Test: `test_redteam.py`.
- **More gold cases:** two hand-labelled cases in `tests/fixtures/gold_cases_extra.json`, checked for shape and corpus links. Scoring waits for the live run (P8). Test: `test_gold_extra.py`.
- **Import order:** `fetch_fakes.py` holds the shared fake web; the fetch tests are split into two files under 150 lines each.

Left open on purpose: the LLM plan reviewer, cross-run memory with its guards, and CI (skipped for time; listed in DESIGN section 12, item 12). Also open: the per-host delay (item 9), paraphrased values (item 5), the dollar cap (item 10), and the gold set beyond three cases (item 12).

## Verify on first install

1. `python -m pytest -q` from `code/` in a new venv: the pass count should be at least the grep count (211 `def test_` functions in 39 files; pytest expands the parametrised cases). Expect no xfailed tests (the French instruction was fixed on 28 Nov).
2. Check `from app.run import build_default_deps` imports without error (no `.env` needed for the import).
3. Run `python -m app.run "<brief>"` once with a real `.env`, and check `runs/<timestamp>/` holds the four files.
4. Confirm the Tavily result shape (a `results` list with `url` and `published_date`).
5. MCP SDK: start `python -m app.mcp.server` and check the decorators, the resource argument, the `list_tools()` result shape and the `call_tool()` result shape (`app/mcp/server.py`, `app/mcp/client.py`). The SDK wiring has not been run.
6. Pinned TLS: fetch one public HTTPS page through `HttpxFetchTool`. If the certificate check fails, the `sni_hostname` extension is not doing its job with this httpx version; record the version and revisit ADR-011.
7. Score the two extra gold cases with the scorecard in P8.
8. Confirm `pip freeze` and pin the versions you tested.

## Open items

1. DNS pinning: the live TLS check (ADR-011, DESIGN section 12, item 1).
2. Model-written event dates: measure how often the year check misses (DESIGN section 12, item 2).
3. Model routing to a smaller model for extraction: a decision, and a second deployment (DESIGN section 12, item 3).
4. Red-team evasion: the French instruction in `rt6` is not caught (DESIGN section 12, item 4).
5. Paraphrased values ("chief executive" and "CEO") are not matched; embeddings would help (DESIGN section 12, item 5).
6. Quote grounding is strict (item 6); the narrative is not checked against the verdicts (item 7); the run is not persisted (item 8).
7. The per-host delay for robots-allowed sites is not built (item 9).
8. The dollar cap counts tokens, not dollars (item 10).
9. The LLM plan reviewer, cross-run memory and CI are not built (skipped for time; item 12).
10. The gold set holds three cases; the course asks for 10 to 20 (item 12).
11. Line numbers in `docs/STAGES.md` were read from the files on 27 Nov 2026. Any later edit changes them.

## Not tested

Nothing has been run. In particular, these are read statically only:

- The MCP SDK wiring (`server.py`, `client.py`): the handlers are tested, the wiring is not.
- The pinned TLS path (`sni_hostname`) against a live HTTPS site.
- The event dates that the model writes, and the repair rate on live replies.
- Tavily and httpx calls against real services. The offline tests use `httpx.MockTransport` and stub search.
- Model output quality: the offline fake returns scripted replies only.
- No UI. None is built or tested.

Test run 27 Nov: 208 passed, 2 xfailed. Fixed: budget note test expected "kept the first 2" but cap_checks keeps by priority (test corrected); identity Mumbai case marked strict xfail (name+industry = 0.5 passes the gate, ADR-006 gap); added pytest-timeout.

## Closed in the 28 Nov build pass

Decisions by the owner are recorded in `../docs/DESIGN.md` section 12 as "Decided 28 Nov: reference default; learner may change". Each line names the file and the test.

- **Different city is another company:** `config/entity.json` (`other_cities`), `checks/identity.py` (`mentions`, the city rule: score 0.0). ADR-006 amended. Test: `test_identity.py` (the strict xfail is now a passing test; a page naming two cities is rejected too).
- **Model routing:** `core/llminfo.py` (`get_small_llm`, falls back to the strong name when `AZURE_HAIKU_SMALL_MODEL_NAME` is unset), `graph/deps.py` (`cheap_llm`, `extraction_model()`). Extraction and plan review use the small model; planner and narrative the strong one. ADR-013. Test: `test_routing.py`.
- **LLM plan reviewer:** `graph/review.py` (review node and router, at most three planner calls, a note after the last objection, fail-open on reviewer errors), wired in `graph/build.py`; prompt in `prompts.py`. Test: `test_review.py`.
- **Cross-run memory:** `memory.py` (SQLite, leads only, scoped by `user_id`, score floor 0.6, 365-day window, no page text), used in `run.py` (`run_research(..., user_id=, memory=)`). ADR-012. Test: `test_memory.py`.
- **Per-host delay:** `tools/pacing.py` (`HostPacer`), applied in `tools/fetch.py` `_get` to robots, pages and retries. `DILIGENCE_HOST_GAP_S` (default 1.0 in the CLI; the constructor default is 0, so tests run unpaced). Test: `test_pacing.py`.
- **French injection:** `security/injection.py` (three French patterns, sentence-bounded). `rt6` is caught; the benign sentence passes. The strict xfail is removed. Test: `test_redteam.py`. ADR-003 amended.
- **Gold set:** five cases in all (`gold_set.json` plus four in `gold_cases_extra.json`). Test: `test_gold_extra.py`. Scoring waits for the live run.
- **CI:** `.github/workflows/ci.yml` (install, then `python -m pytest`, in `code/`). Test: `test_ci_workflow.py`. GitHub reads workflows from the repository root only, so the file must be moved or linked before it runs.
- **Token count:** the fixture run is now 10,200 tokens (the plan review adds 600). `test_run.py` and `test_scorecard.py` changed from 9,600 for this reason.

Test run on 28 Nov 2026: 247 passed, 0 xfailed (was 208 passed, 2 xfailed on 27 Nov).

**Still open after this pass:** the live checks (TLS through the pinned path, small-model quality against the strong model, the per-host gap in practice); the `preferred_sources` and `high_stakes` plan fields; the freshness and open-question report sections; the gold set against the course's 10 to 20; line numbers in the earlier Phase 0 to 11 stages for the files changed here (`identity.py`, `injection.py`, `fetch.py`, `plan.py`, `build.py`, `run.py`, `config.py`, `llminfo.py`, `deps.py`, `page.py`) may have moved, and the Phase 12 stages carry the real numbers for the new code.
