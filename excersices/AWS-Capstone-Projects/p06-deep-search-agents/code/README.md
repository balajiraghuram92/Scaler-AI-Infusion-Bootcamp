# p06 deep search agent for due diligence: code

**Status: written, not run.** Nothing in this folder has been executed yet. The learner runs the offline tests first, then the live run (PHASES.md P7). This project has no UI, so no screens are tested.

## What it does

Given one due-diligence brief about a payment partner (the fictional Cobalt Remit Ltd in the fixtures), the agent:

1. Asks a model for at most five checks, as JSON. Pydantic validates them. A check whose asserted value is not in the brief is dropped.
2. Runs one worker per check, in parallel (LangGraph `Send`). Each worker searches once and fetches up to its page quota.
3. Removes instruction-like lines from fetched text, and counts them.
4. Asks a model for claims. A claim is kept only when its quote appears on the cleaned page.
5. Merges the claims in code. Sources are tiered from a config file and marked fresh, stale, undated or future. The newest dated claim supersedes older different values, and the older claims are kept.
6. Computes one verdict per check in code: verified, contradicted or unknown, with supporting, conflicting and superseded source ids.
7. Asks a model for a short narrative. The narrative cannot change a verdict.
8. Stops cleanly when a budget runs out (checks, searches, pages or wall-clock time). The report's status line names each limit.

Design: `../docs/DESIGN.md`. Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    config.py            environment settings (budget, freshness window, as-of date, trust config path)
    budget.py            Budget, expired(), page_quota(), MAX_CHECKS, stop-reason names
    schemas.py           CheckSpec, DiligencePlan, SearchHit, FetchedPage, ClaimReply, Claim, PageRecord
    results.py           Verdict, SourceRecord, RunResult
    prompts.py           planner, extraction and narrative prompts, each with a marker
    core/llminfo.py      get_llm(): the only place that knows the model provider
    sources/             domains.py (tiers), freshness.py (window), urls.py (de-duplication)
    security/            injection.py (strip and count), tool_gate.py (allowlist: search, fetch)
    tools/               search.py (Tavily wrapper), fetch.py (httpx)
    checks/              verdicts.py (rules), conflicts.py (supersession)
    graph/               state, deps, plan, extract, worker, merge, narrate, report, build
    evals/verdict_eval.py  precision, accuracy and coverage against labels
    run.py               run_research() and the CLI entry point
  config/domain_tiers.json   tiers and public suffixes (fictional domains in the fixture)
  tests/                 offline pytest; fixtures are fictional
    fixtures/pages/      six fictional pages with front matter (url, domain, fetched, published)
    fixtures/            search index, scripted model replies, expected verdicts, brief
  pytest.ini
  requirements.txt       ranges, not pins: pin what you test with
  .env.example           variable names only
```

## Setup

Python 3.11 or newer.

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
| `test_planner.py` | JSON plan parses; fences accepted; prose and duplicate ids rejected; cap at five; ungrounded asserted value dropped; prose plan fails before search |
| `test_fanout.py` | One `Send` and one search per check; quota split; a failed search does not fail the run |
| `test_sources.py` | Fictional domains kept apart; fixture domains match URLs; tiers from config; freshness boundaries; tracking parameters; bad tier config rejected |
| `test_conflicts.py` | Newer source supersedes older and the older is kept; same value not superseded; same-day tie supersedes nothing; future dates cannot supersede |
| `test_verdicts.py` | Fixture verdicts match hand labels; supporting, conflicting and superseded lists; one tier 3 domain is unknown; tier 1 verifies; two tier 2 domains contradict; stale-only is unknown |
| `test_injection.py` | Injected lines stripped and counted; no injected text in any prompt; plan and verdicts unchanged; only `search` and `fetch` called; gate refuses other names |
| `test_budget.py` | Wall-clock stop before planning (no search); mid-run stop skips narrative; search cap and page cap reported; zero or oversized limits rejected |
| `test_eval.py` | Fixture precision 1.00 over answered checks; wrong answers lower precision; mismatched ids rejected |
| `test_llminfo.py` | Missing model settings and missing Tavily key raise `ValueError`; search results parse |
| `test_end_to_end.py` | Full report sections; two runs agree; empty brief rejected |

Expected result on the fixture: 4 verdicts (c1 verified, c2 verified, c3 contradicted, c4 unknown). Precision over the 3 answered checks is 1.00. That number is small and says little about live quality.

## Live run (not run)

Needs these variables in `.env` (copy `.env.example`, fill it in, never commit `.env`):

| Variable | Used by | Required |
|---|---|---|
| `AZURE_HAIKU_ENDPOINT` | `core/llminfo.py` | yes |
| `AZURE_HAIKU_MODEL_NAME` | `core/llminfo.py` | yes |
| `AZURE_API_KEY` | `core/llminfo.py` | yes |
| `TAVILY_API_KEY` | `tools/search.py` | yes |
| `DILIGENCE_MAX_SEARCHES`, `DILIGENCE_MAX_PAGES`, `DILIGENCE_TIMEOUT_S`, `DILIGENCE_MAX_AGE_DAYS`, `DILIGENCE_AS_OF`, `DILIGENCE_TRUST_CONFIG` | `config.py` | no (defaults in `config.py`) |

```
cd code
python -m app.run "Due diligence on <partner>: <your checks in plain words>"
```

The Tavily return shape is assumed to be a dictionary with a `results` list, as in p09. Check it on the first install. The fetch step has no SSRF guard yet (DESIGN section 12, item 1). Do not run the live fetch from a network that can reach internal hosts until P8 adds the guard.

## Not tested

- Tavily and httpx calls: they run only in the live step.
- Model output quality: the offline fake returns scripted replies only.
- No UI. None is built or tested.
