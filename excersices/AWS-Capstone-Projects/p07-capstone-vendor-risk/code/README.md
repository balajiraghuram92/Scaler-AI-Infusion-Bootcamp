# P7 vendor risk assessor: code

**Status: offline tests run (28 Nov 2026): 200 passed.** The live model, live search and live Azure steps have not been run. The API has been imported and tested through TestClient only.

The assessor answers one question for a support team: *can we use this AI tool with customer data?* It takes a vendor, a requirement list and yes/no answers to controls. It checks the requirements against the vendor's policy clauses, runs open-web checks on the vendor, and produces a review file with a risk level. Medium and high risk pause for a human reviewer, who approves or rejects a specific version of the review. A requester cannot sign their own review. All vendor and person data is fictional.

Read first: `../docs/DESIGN.md` (design, decisions, failure modes) and `../docs/PHASES.md` (what to build and check, in order).

## Layout

```
code/
  app/
    api.py              HTTP: POST /reviews, GET /reviews/{id}, POST /reviews/{id}/resume, GET /health
    config.py           env settings, fail-fast checks, the trusted domain list (re-exported from research/)
    gate.py             decide() and payload_hash_of(): who may sign, and what they sign
    core/llminfo.py     get_llm(), get_embeddings(): the only place that knows the provider; LLM_TRANSIENT (retry types)
    core/retry.py       (28 Nov) call_with_retry(): bounded retry with backoff, then RetryExhausted (S15)
    graph/
      state.py          ReviewState (plain dicts, checkpoint-safe)
      nodes.py          intake, policy_answers, rule_match, combine_findings
      router.py         route_research (code), the two graders (model, fail closed)
      research.py       vendor_checks: run_checks from app/research, with a safe search wrapper
      risk.py           risk level and approval need, in Python
      finish.py         questionnaire drafts, final review
      approval.py       interrupt() pause, refused answers stay paused
      orchestrate.py    build_review_graph(), run_review(), resume_review()
      offline.py        NullChatModel: the offline model, which answers nothing
    policy/, matcher/, questionnaire/, research/, evaluation/, starter/   other agents' packages
    policy/loader.py    (27 Nov) the policy library for one owner: current, trusted, unflagged chunks only
    site/access.py      (28 Nov) groups_for(): groups from the server roster for the authenticated id, never the body (S23)
    site/facts.py       (28 Nov) flag_stale(): per-field as_of and stale flag (rule 8, flag only)
  tests/
    conftest.py         fictional fixtures and the make_graph factory
    fakes.py            RoleFakeModel: scripted GenericFakeChatModel replies by role
    test_graph_flow.py  graph order, the approval pause, the grader path, resume and refusals
    test_gate.py        self-approval, wrong hash, one decision, hash stability
    test_risk.py        risk level rules: low, medium, high; a budget stop needs approval
    test_retry.py       (28 Nov) bounded retry: search, graders, transient vs non-transient, fail closed
    test_access.py      (28 Nov) server-side groups: roster, env parsing, GET /me, body cannot set groups
    test_site_freshness.py (28 Nov) as_of on every fact, stale flag by max age, undated is stale
  requirements.txt      ranges, not pins (pin them after your first install)
  pytest.ini
  .env.example          variable names only
../deploy/Dockerfile    API image (see DESIGN section 5)
```

## Offline tests (run by you, not yet run)

From `code/`, in a virtual environment with `requirements.txt` installed:

```
python -m pytest -q
```

Expected: no network, no keys. The tests use fictional data and scripted model replies. `tests/` also contains the other agents' tests (policy, matcher, questionnaire, research, evaluation).

## Modes

| Variable | Values | What it does |
|---|---|---|
| `VENDOR_RISK_MODE` | `offline` (default), `live` | Offline: no model, no web, so every evidence-based finding is unknown and the review pauses. Live: `get_llm()` and `TavilySearchClient()`; both fail at start-up when their config is missing. |
| `VENDOR_MAX_SEARCHES`, `VENDOR_MAX_PAGES`, `VENDOR_TIMEOUT_S` | numbers | Limits per review. Defaults: 4 searches, 8 pages (each hit read counts as a page, 27 Nov), 60 s. |
| `VENDOR_POLICY_OWNER` | a user id, or unset | The user id that owns the policy library loaded from `data/policies` (27 Nov). Unset means an empty store. |
| `VENDOR_AS_OF` | `YYYY-MM-DD` | The fixed date for check windows. Default 2026-11-26. |
| `VENDOR_REVIEWER_IDS` | comma-separated user ids | Who may read any review and decide one. Requesters can always read their own. |
| `VENDOR_USER_GROUPS` | `user=group1,group2;user2=group3` | (28 Nov) The server's roster of groups per user id. `GET /me` reads it. The request body never sets groups. `all` is refused. |

Names for the live model are in `.env.example`: `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `TAVILY_API_KEY`. Put the values in the repo-root `.env`. Never commit it.

## Run the API

From `code/`:

```
uvicorn app.api:app --reload
```

Send `X-User-Id` on every request. Example body for `POST /reviews` is in `../docs/DESIGN.md` section 6.

## Verify on first install

Nothing here has been run. Check these before you trust a live run:

1. **Tavily reply shape** (`app/research/search.py`, `TavilySearchClient.search`). The code assumes `tool.invoke({"query": ...})` returns a dict with a `results` list, whose items carry `url`, `title`, `content` and `published_date`. It also assumes `TavilySearch(max_results=..., topic="news")` takes those two arguments. If the tool returns a string, a tuple or other keys, `parse_results` raises `ValueError`. Print the return type once, with your own test key.
2. **langchain-tavily** (`requirements.txt`: `langchain-tavily>=0.2,<1`). Check that it installs and that `from langchain_tavily import TavilySearch` works. The import is lazy, so the offline tests never need the package.
3. **LangGraph import paths**: `langgraph.graph` (`END`, `START`, `StateGraph`), `langgraph.types` (`Command`, `interrupt`), `langgraph.checkpoint.base` (`BaseCheckpointSaver`) and `langgraph.checkpoint.memory` (`MemorySaver`). Run `python -c "import langgraph.graph, langgraph.types, langgraph.checkpoint.base, langgraph.checkpoint.memory"`.
4. **Pause and resume**: `graph.invoke` returns `__interrupt__` while paused (`app/graph/orchestrate.py::_outcome`). Run `test_refusals_keep_review_paused_until_a_valid_reviewer` first, because it checks the re-pause loop (ADR-002). `test_nodes_run_in_contract_order` also assumes a paused node is not listed as a finished update.
5. **Test fake**: `GenericFakeChatModel` from `langchain_core.language_models.fake_chat_models` accepts an `itertools.repeat(...)` iterator as `messages` (`tests/fakes.py::scripted`).
6. **Live model**: `langchain_anthropic.ChatAnthropic` takes `model`, `api_key`, `base_url`, `max_tokens` and `temperature`, against the Azure AI Foundry Claude endpoint (`app/core/llminfo.py::get_llm`). `langchain_openai.AzureOpenAIEmbeddings` takes `dimensions` (`get_embeddings`, which the tests do not call).
7. **Python 3.11 or later.** `datetime.UTC` is used in `graph/approval.py` and `graph/finish.py`. The Dockerfile uses 3.12.
8. **Header mapping**: FastAPI maps `x_user_id` to the `X-User-Id` header (`app/api.py::caller`).
9. **Run pytest from `code/`.** `pytest.ini` sets `pythonpath = .`, so `from tests.fakes import ...` works only from there.

## Known limits (v1)

- **Policy store is empty unless `VENDOR_POLICY_OWNER` is set.** With the owner set, `app/policy/loader.py` loads the current, trusted, unflagged policies for that user id. With it unset, every policy answer is unknown in both modes. The offline starter and the tests load clauses directly.
- **Reviews are in memory.** A restart loses them. A paused review cannot be resumed after a restart.
- **Live search is not run.** `TavilySearchClient` follows the package docs; verify the reply shape on first install (Agent C's note).
- **The web UI is not tested.** Not applicable here: the app is an API.
- **The starter** (`app/starter/run_offline.py`) passes `as_of`, which `build_review_graph` requires.
- **Identity is trusted from the header.** Put the API behind a gateway that sets `X-User-Id` from a real sign-in. The app does not authenticate users.

## Review pass (static, 26 Nov 2026)

Nothing was run. This was a read-only pass over every file, with the edits below.

Changes:
- `app/graph/finish.py`: `RiskReview.notes` is now filled from the route reason and the search error type names (`_notes`). It was never set. The approval hash does not use it.
- `app/policy/answer.py`: added `POLICY_ANSWER_MARK = "[POLICY ANSWER]"`. The policy prompt starts with it, so the test fake and the starter route on the same marker.
- `app/starter/run_offline.py`: `CLAUSE_ID` now needs a `#` in the id, so the marker is not read as a clause. `ScriptedModel` routes on the marker and raises on an unknown prompt.
- `tests/fakes.py`: the catch-all policy route is gone. `policy_answer` routes on `POLICY_ANSWER_MARK`.
- `tests/test_graph_flow.py`: the contract-order test no longer expects `approval` to finish, because `interrupt()` pauses it. The grader-refused test gives no L1 answer, so the policy answer decides (a decided rule stands, ADR-003). The low-risk test checks `notes`.
- `tests/test_risk.py` (new): eight tests for `compute_risk`, including a budget stop that forces approval and a contradicted check.
- `app/api.py`: a refused resume now stores the newest pause before it returns 409, so `GET` shows the current payload.
- Docs: DESIGN section 6 (resume returns 200 `complete`), section 9 (proofs point at real tests; `tests/test_budget.py` is the P3 learner file), section 10 (`test_risk.py`), section 11 (M = 7: 18 calls, about 8,750 input and 1,500 output tokens, 36 to 72 s) and section 12 (item 4 resolved; items 11 to 13 added). PHASES total is 7.5 days. ADR-001 says the policy answer also calls the model. `EVAL_REPORT_TEMPLATE.md` says `_SafeSearch` catches search errors.

Checked by hand, no change needed:
- Offline starter, Cobalt Pay: all seven must-have policy answers are `met` and graded, and all four checks are `verified`, so the run is `low`. This matches the fixture label (`expected_risk_level`).
- All six vendor fixtures match their labelled check verdicts.
- The `score_reviews` hand count (accuracy 0.6, false-approve rate 0.25) matches `test_evaluation.py`.

Open issues:
- `max_pages` is not enforced anywhere (DESIGN section 12, item 10).
- The Tavily reply shape and the `langchain-tavily` arguments are unverified.
- The API has no tests in this batch, so the duplicate-id 422 path is untested.
- The policy store is empty in the API, so live reviews come out medium or high.
- `notes` is not in the approval hash (ADR-002).
- A policy `not_met` is not graded; only `met` is.
- The starter prints no eval summary when a run pauses.
- Reviews and paused graphs live in memory, so a restart loses them.

## Closed in the 27 Nov open-items pass

- **Policy loader wired.** `app/policy/loader.py` (new) loads the data pack's policies for the owner in `VENDOR_POLICY_OWNER`. It keeps only current, trusted, unflagged chunks, so the untrusted chat export and the archived 2025 policy are never loaded. `app/api.py::default_graph` calls it. Tests: `tests/test_policy_loader.py` (4 tests; the other user finds nothing).
- **`max_pages` enforced.** `app/research/check.py` counts each hit as a page and stops before the next search at the cap (`STOP_PAGE_CAP`). Test: `tests/test_research.py::test_page_cap_stops_the_run_and_says_so`. The evaluation cases hold at most 7 hits in all, under the 12-page budget they use, so their verdicts do not change.
- **Live items.** Marked out of scope for the reference, with the reason, in `docs/DESIGN.md` (scope section, decision on live items).
- **Open decision.** One shared library or one per team (DESIGN section 12, item 14).

## Fix pass (27 Nov 2026)

Nothing was run. The site layer (`app/site/`, `data/`, `tests/test_site_*`, `tests/test_red_team.py`) is new; the v1 graph is unchanged except as listed.

- `app/schemas.py`: `RiskReview.outcome` added (optional, None on the v1 path).
- `app/gate.py`: a BLOCKED review cannot be approved (`decide`).
- `tests/conftest.py`: imports moved into the fixture. The file imports only `app.schemas` at the top, so Phase 1 tests collect alone.
- `tests/fakes.py`: still imports `app.graph.router` and `app.policy.answer` at the top. Only graph tests import it; site tests do not. Moving those imports is open.
- `requirements.txt`: `pyyaml` added for the site data pack.
- `data/`: fictional Nimbu Mart pack (8 policies, `requirements.yaml` with 11 requirements, `vendor_web/corpus.json` with 23 pages, `gold_set.json` with 5 assessments and 6 questions, `red_team.json` with 15 attacks, a real-vendor template).
- `app/site/`: site types, loaders, gates, facts, eight rules, outcome, guardrails, policy library, report, SQLite decisions, scorecard, CLI.
- `.gitignore`: `runs/`, `*.sqlite3`, `.env`.

**Verify on first install** (not done):
1. `pip install -r requirements.txt` (pyyaml is new).
2. `python -m pytest -q tests/test_site_data.py tests/test_site_gates.py` (fastest first check of the data pack).
3. `python -m pytest -q tests/test_red_team.py` (15 attacks; each catch point is asserted).
4. `python -m app.site.run_assessor --case ledgerlens-t3-security` (writes `runs/<ts>-assess/`).

**Open items:** `app/site/rules.py` is 182 lines, over the 150-line guideline; split the `approved_for_tier` and `no_unresolved_incident` rules into a second module. STAGES.md does not yet have stages for Phases 9 to 12. The pass did not fix the existing STAGES.md answers that sit outside `<details>`. Hybrid search, reranker, LLM router, LLM graders for the site, live web, LangGraph site wiring, queue, UI and CI are out of scope (DESIGN scope table). The policy question `pq-who-approves` is a known keyword-search failure and is expected to fail.

Test run 27 Nov: 171 passed. Fixed: tests/fakes.py return annotation named InMemoryPolicyStore before import (now a string annotation under TYPE_CHECKING); added pytest-timeout.

## Closed in the 28 Nov build pass

- `tests/fakes.py`: the type-only import of `InMemoryPolicyStore` sits after the third-party imports. Runtime graph and policy imports stay inside the functions. Phase 1 tests collect without later phases (checked: `test_matcher.py`, `test_policy_loader.py`, `test_site_data.py` collect 20 tests).
- Stage line references re-checked against the files (`docs/STAGES.md` fakes references now `:65-67` and `:70-82`).
- Learner decisions recorded in `docs/DESIGN.md` section 12 (items 1 to 3, 5 to 7, 9, 11 to 14), each marked "Decided 28 Nov: reference default; learner may change".
- Shared library: each part keeps its own copy of the shared modules (no shared package). Drift between copies is the cost, recorded under item 14.
- Live items (live search, live router and grader, live policy answers, queue, UI, live eval, LLM judge) stay out of scope, as the 27 Nov decision says.

Test run on 28 Nov: `pytest -q -p no:cacheprovider .` from `code/`, 171 passed.

## Closed in the 28 Nov Phase A pass (retry, freshness, groups)

Three gaps from the second audit, each with offline tests. The suite ran offline: **200 passed** (171 before this pass, plus 29 new). No live endpoint was called.

- **S15 bounded retry.** `app/core/retry.py::call_with_retry` retries transient errors 3 times with backoff (0.5 s, 1.0 s), then raises `RetryExhausted`. `_SafeSearch` (`app/graph/research.py`) turns that into a failure state: the check is unknown and `research_errors` says `TimeoutError after 3 attempts`. The graders (`app/graph/router.py::_ask`) retry provider errors listed in `LLM_TRANSIENT` (`app/core/llminfo.py`) and then fail closed. Tests: `tests/test_retry.py` (12 tests).
- **Rule 8 freshness.** `app/site/facts.py::flag_stale` stamps every fact with `as_of` and sets `stale` when its source date is older than `max_age_days` (default 730) or missing. `extract_facts` now requires `as_of`. The trace marks stale facts. Flags only: no verdict changes. Tests: `tests/test_site_freshness.py` (7 tests).
- **S23 server-side groups.** `app/site/access.py::groups_for` maps the authenticated id to groups from the roster `VENDOR_USER_GROUPS` (`app/config.py::user_groups_from_env`). The v1 API has `GET /me`, which shows the derived groups and the reviewer role. A request body that carries `groups` gets 422. Tests: `tests/test_access.py` (10 tests, including the API).

Still open: the stale flag does not change a verdict; the retry numbers and the stale threshold are reference defaults (DESIGN section 12, items 15 to 17); the provider's transient error classes are unverified against a live endpoint. ADR-008 records the Azure and LangChain provider choice.
