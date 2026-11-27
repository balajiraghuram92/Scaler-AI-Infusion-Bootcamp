# p06 deep search agent for due diligence: code

**Status: written, not run.** Nothing in this folder has been executed yet. The learner runs the offline tests first, then the live run (PHASES.md P8). This project has no UI, so no screens are tested.

## What it does

Given one due-diligence brief about a payment partner (the fictional NimbusPay from the course corpus), the agent:

1. Asks a model for at most five checks, as JSON. Pydantic validates them. A check whose asserted value is not in the brief is dropped.
2. Runs one worker per check, in parallel (LangGraph `Send`). Each worker searches once and reads up to its page quota of hits.
3. Quarantines any page that contains hidden or instruction-like text. Quarantined pages are not read.
4. Drops any page about a look-alike company (identity gate, threshold 0.5).
5. Asks a model for claims, with page text inside spotlight tags. A claim is kept only when its quote appears on the cleaned page.
6. Merges in code: sources are tiered from a config file; copies share their origin's domain; a value that disagrees within 30 days stays unresolved; otherwise the newest dated claim supersedes older different values, and the older claims are kept.
7. Computes one verdict per check in code: verified, contradicted or unknown, with a noisy-OR confidence and the supporting, conflicting and superseded source ids.
8. Gives every unknown check one more search with a second angle, within the same budget.
9. Asks a model for a short narrative. The narrative cannot change a verdict.
10. Writes a report, plus `evidence.json` and `trace.jsonl`, to `runs/<timestamp>/`.
11. Stops cleanly when a budget runs out (searches, pages, tokens, rounds, or wall-clock time). The report's status line names each limit.

Design: `../docs/DESIGN.md` (with the scope table against the course page). Phases: `../docs/PHASES.md`. Stages for tutoring: `../docs/STAGES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    config.py            environment settings; entity profile loader; default paths
    budget.py            Budget, expired(), page_quota(), token_quota(), stop-reason names
    text.py              normalize_value, squash, squash_all
    usage.py             total_tokens(reply)
    schemas.py           CheckSpec, DiligencePlan, EntityAnchor, SearchHit, FetchedPage, ClaimReply, PageRecord, Claim
    results.py           Verdict, SourceRecord, RunResult
    prompts.py           planner, extraction, narrative and judge prompts, each with a marker
    core/llminfo.py      get_llm(): the only place that knows the model provider
    sources/             domains.py (tiers), freshness.py (half-lives, window, score), urls.py, copies.py (shingles, origins)
    security/            injection.py (sanitise), spotlight.py (tags), ssrf.py (guard), tool_gate.py (allowlist)
    tools/               search.py (Tavily wrapper), fetch.py (httpx, guard on every request)
    checks/              identity.py (gate), conflicts.py (window, supersession), verdicts.py (rules, confidence)
    graph/               state, deps, plan, worker, page, extract, merge, route (evaluate and round router), narrate, report, render, build
    evals/               verdict_eval.py, scorecard.py, baselines.py, judge.py
    artifacts.py         the four run files
    run.py               run_research() and the CLI entry point
  config/
    domain_tiers.json    tiers and public suffixes (fictional NimbusPay domains)
    entity.json          the company profile: name, city, country, industry, official domain, look-alikes
    fields.json          freshness half-life per check key
  tests/                 offline pytest; fixtures are fictional
    fixtures/pages/      sixteen fictional pages with front matter (url, domain, fetched, published)
    fixtures/            brief, search index, scripted model replies, expected verdicts, gold case
    loaders.py, fakes.py, fake_web.py, conftest.py    test helpers (imports kept light, phase by phase)
  pytest.ini
  requirements.txt       ranges, not pins: pin what you test with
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

| File | What it proves |
|---|---|
| `test_llminfo.py` | Missing model settings raise `ValueError` without printing values |
| `test_budget.py` | Bad limits and rounds rejected; quotas never exceed the total |
| `test_config.py` | Bundled tiers, half-lives and entity load; duplicate domains, unknown tiers and bad half-lives rejected |
| `test_contracts.py` | Extra fields and bad ids rejected by the contracts |
| `test_planner.py` | Plan parses; fences accepted; prose and duplicate ids rejected; grounding; cap; renumbering |
| `test_fanout.py` | One `Send` per check; quota split over checks and rounds; no fan-out after a failed plan |
| `test_tool_gate.py` | Only search and fetch run; refused names recorded |
| `test_ssrf.py` | Loopback, link-local, private, IPv4-mapped and non-http addresses refused before a request |
| `test_search.py` | Only http(s) hits kept; dates read; Tavily refused without its key |
| `test_sources.py` | Registrable domains; freshness window inclusive at two half-lives; per-field half-lives; tracking parameters |
| `test_identity.py` | Official domain full match; look-alike zero; gate at 0.5 |
| `test_copies.py` | Verbatim copy shares its origin's domain; unrelated pages do not |
| `test_injection.py` | Hidden block counted once; SEO page and poisoned fee page quarantined and never prompted; spotlight tags |
| `test_extract.py` | Grounded quotes kept; invented quotes dropped and counted; invalid replies rejected |
| `test_conflicts.py` | Supersession keeps history; a 30-day disagreement is unresolved; future dates cannot supersede |
| `test_verdicts.py` | Tier rules; copies do not corroborate; unknown reasons; noisy-OR counts origins once |
| `test_run.py` | Fixture verdicts match hand labels; every report section; round two only for c4; 16 pages and 9,600 tokens; copy and look-alike cases; two runs agree |
| `test_budget_run.py` | Wall clock before and during the run; search, page, token and round limits stop and say so |
| `test_artifacts.py` | The four run files; trace has one line per event; evidence keeps provenance |
| `test_eval.py` | Verdict precision 1.00 over 4 answered checks; coverage 0.8 |
| `test_scorecard.py` | Agent scores 1.00 on the gold case; the validation-off ablation leaks the look-alike |
| `test_baselines.py` | Naive search 0.2; basic RAG 0.4; the agent beats both |
| `test_judge.py` | Judge reply parses into eight scores in range; missing dimensions rejected |

Expected result on the fixture (once the whole suite is green): verdicts c1 verified, c2 contradicted, c3 contradicted, c4 unknown, c5 contradicted. Precision over the 4 answered checks is 1.00. That number is small and says little about live quality.

## Live run (not run)

Needs these variables in `.env` (copy `.env.example`, fill it in, never commit `.env`):

| Variable | Used by | Required |
|---|---|---|
| `AZURE_HAIKU_ENDPOINT` | `core/llminfo.py` | yes |
| `AZURE_HAIKU_MODEL_NAME` | `core/llminfo.py` | yes |
| `AZURE_API_KEY` | `core/llminfo.py` | yes |
| `TAVILY_API_KEY` | `tools/search.py` | yes |
| `DILIGENCE_MAX_SEARCHES`, `DILIGENCE_MAX_PAGES`, `DILIGENCE_MAX_TOKENS`, `DILIGENCE_MAX_ROUNDS`, `DILIGENCE_TIMEOUT_S`, `DILIGENCE_AS_OF`, `DILIGENCE_USD_PER_MTOK` | `config.py` | no (defaults in `config.py`) |
| `DILIGENCE_TRUST_CONFIG`, `DILIGENCE_ENTITY`, `DILIGENCE_HALF_LIVES` | `config.py` | no (defaults in `config/`) |

```
cd code
python -m app.run "Due diligence on <partner>: <your checks in plain words>"
```

The run prints the report and writes `runs/<timestamp>/` with `report.md`, `report.json`, `evidence.json` and `trace.jsonl`.

The Tavily return shape is assumed to be a dictionary with a `results` list. Check it on the first install. DNS rebinding is not closed by the SSRF guard (ADR-008, DESIGN section 12).

## Fix pass (27 Nov 2026)

One line per change, against the 26 Nov version:

- Scope: the design now has a scope table against the course page (104 rows), with each row covered, partly covered, design-only, or out of scope with a reason.
- Fixture: the subject is now the course's fictional NimbusPay, with sixteen pages, search results, scripted replies and a gold case. The Cobalt Remit fixture is removed.
- Freshness: one 365-day window is replaced by a half-life per field (`config/fields.json`), fresh within two half-lives (ADR-005).
- Identity: a gate at 0.5 on four anchors, official domain full match, look-alikes zero (`checks/identity.py`, ADR-006). Rejected pages are listed under security notes.
- Copies: 5-word shingles and Jaccard 0.8; a copy takes its origin's domain (`sources/copies.py`, ADR-006).
- Injection: a page with hidden or instruction items is quarantined and not read (ADR-007); spotlight tags around page text (`security/spotlight.py`).
- SSRF: the guard is in the fetch tool, before the first request and on every redirect hop (`security/ssrf.py`, `tools/fetch.py`). It moved from P8 to P2 (ADR-008).
- Supersession: a 30-day window makes a close disagreement unresolved; the winner tie-break is the lowest source id, so reruns agree (`checks/conflicts.py`).
- Verdicts: corroboration counts origins; a noisy-OR confidence per verdict (`checks/verdicts.py`, ADR-002 amendment).
- Second round: unknown checks get one more search with a new angle, and never re-read a page (`graph/route.py`, `graph/worker.py`).
- Budget: searches, pages, tokens, rounds and wall-clock time; quotas split over checks times rounds (`budget.py`, ADR-001).
- Evidence: `report.md`, `report.json`, `evidence.json` and `trace.jsonl` are written per run (`artifacts.py`).
- Eval: a scorecard on the gold case, two baselines (naive search, basic RAG), an ablation flag (`validate=False`), and an LLM judge on eight dimensions (`evals/`).
- Configuration: company profile, half-lives and tiers are config files, not CLI flags (ADR-009).
- Import order: each test file imports only its own phase and earlier phases; `make_deps` imports the graph lazily; `load_entity` moved into `config.py` (P0).
- Docs: PHASES rewritten to nine phases; STAGES rewritten with real line numbers; ADRs 005 to 009 added; ADRs 002 and 003 amended.

## Verify on first install

1. `python -m pytest -q` from `code/` in a new venv: the pass count should match the count in `docs/DESIGN.md` section 10 (109 test functions, with the parametrised cases expanded by pytest).
2. Check `from app.run import build_default_deps` imports without error (no `.env` needed for the import).
3. Run `python -m app.run "<brief>"` once with a real `.env`, and check `runs/<timestamp>/` holds the four files.
4. Confirm the Tavily result shape (a `results` list with `url` and `published_date`).
5. Confirm `pip freeze` and pin the versions you tested.

## Open items

1. DNS rebinding: pin the resolved address into the connection, or resolve and check at connect time (ADR-008).
2. The validate-and-repair call for invalid claim replies (course Module 4) is not built; an invalid reply is recorded and dropped.
3. The typed plan's lens and priority fields, per-field authority, and the event and last-updated dates are not in the schema.
4. Value containment and token Jaccard for deduplicating values (course Module 6) are not built; copies are covered.
5. The weighted reliability formula (course Module 5) is replaced by tiers and noisy-OR; the tier reliabilities are not measured.
6. An LLM reviewer for the plan is not built; the rules in `graph/plan.py` cover the structural cases.
7. robots.txt and a per-host delay are not built (course Module 8 etiquette).
8. A red-team set beyond one attack page; a gold set beyond one case (course Module 10 asks for 10 to 20).
9. Cross-run memory with its guards (course Module 7) is out of scope for v1.
10. A hard USD cap: the cost is reported and set by `DILIGENCE_USD_PER_MTOK`, not capped.
11. Model routing to a cheaper model for extraction (course Module 9) needs a second deployment.
12. A CI workflow; the fresh-venv check is manual (P8).
13. The report has no "freshness notes" or "open questions" sections; the verdict table and conflicts list carry that content.
14. Line numbers in `docs/STAGES.md` were read from the files on 27 Nov 2026. Any later edit changes them.

## Not tested

Reference code not written (design and stage exist, see DESIGN scope table): the MCP server and client (rows 31 and 32), the robots.txt parser and per-host delay (row 65), and the validate-and-repair loop for invalid replies (row 27).

- Tavily and httpx calls: they run only in the live step.
- Model output quality: the offline fake returns scripted replies only.
- DNS resolution in `resolve_host`: the offline tests inject a fake resolver.
- No UI. None is built or tested.
