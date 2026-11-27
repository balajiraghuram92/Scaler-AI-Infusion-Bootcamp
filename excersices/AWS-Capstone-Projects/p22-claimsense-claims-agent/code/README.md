# ClaimSense (P22): motor claims agent code

Status: **written, not run.** Nothing in this folder has been installed, executed or tested. The learner runs the offline tests first, then the live steps. All names, clauses, claims and amounts are **fictional** except the worked numbers the site gives (noted in the test files).

## What it does

A motor claim goes through a LangGraph pipeline:

intake → extract documents → retrieve clauses → coverage check (LLM returns JSON with clause ids) → check citations → calculate payable (`Decimal`) → fraud rules → decide

- `auto_approve` only when the verdict is covered, no fraud rule fired, nothing was excluded, and the payable is under the limit.
- `reject` and `review` pause at `interrupt()` until a reviewer with the `reviewer` role resumes with `approve` or `reject`. The reviewer must echo the `payload_hash` they were shown. The claim owner is refused with 403, even with the role.
- Claims and graph checkpoints live in SQLite, so a waiting claim survives a restart (ADR-007).
- Every step appends to an audit trail (step, user id, time, summary, tokens).
- Every claim read filters by `user_id` from the `X-User-Id` header. The body cannot set `user_id`.

The site's motor rules (depreciation by line, deductible, IDV cap, total loss, scored fraud, three queues, policy check, normalisation, letter, scorecard) are reference modules with offline tests. They are **not yet nodes of the graph** (open item 1 below).

Design: `../docs/DESIGN.md` (section 0 maps every item on the site page). Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    main.py              create_app(): FastAPI app, SQLite checkpointer, fail-fast config
    auth.py              X-User-Id, X-User-Roles, require_reviewer (dev stand-ins)
    schemas.py           Pydantic contracts (request models forbid extra fields)
    api/claims.py        POST /claims, GET /claims/{id}, POST /claims/{id}/resume (reviewer role)
    core/llminfo.py      get_llm() (ChatAnthropic, temperature 0), enquire_llm()
    domain/              pure logic:
                           money.py, fraud.py, decision.py, citations.py, policy.py, extract.py, coverage.py, audit.py  (Phases 1 to 6)
                           normalise.py, motor.py, policy_check.py, motor_fraud.py, motor_route.py, letter.py           (fix pass)
    graph/               LangGraph state, dependencies, node files, build.py
    store.py             claim repository on SQLite (per-user filter on every call, except the reviewer lookup)
  evals/scorecard.py     scorecard metrics over labelled rows (no runner yet)
  tests/               offline pytest; fixtures/ holds the FICTIONAL policy and 4 claims
  deploy/main.bicep    Azure Container Apps (registry, environment, app, Key Vault reference by name), one replica
  deploy/Dockerfile    API image (no key inside)
  requirements.txt, pytest.ini, .env.example
```

## Set up (later, on your machine)

```bash
cd code
python -m venv .venv
. .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Verify on first install

Nothing has been installed, so these are unchecked.

1. `langgraph.types` (`Command`, `interrupt`), `langgraph.graph` (`StateGraph`, `START`, `END`), `langgraph.checkpoint.base`, `langgraph.checkpoint.memory` (`InMemorySaver`) and `langchain_core.language_models.fake_chat_models` (`GenericFakeChatModel`) resolve.
2. `langgraph.checkpoint.sqlite` (`SqliteSaver`) exists and accepts a `sqlite3` connection in the installed version. `langgraph-checkpoint-sqlite` is pinned as a range (`>=2.0,<4`), not an exact version: check the version that matches `langgraph==1.2.22` and pin it.
3. `langchain_anthropic` (`ChatAnthropic`) accepts `temperature=0`.
4. Each pinned version in `requirements.txt` exists on PyPI.
5. `az bicep build --file deploy/main.bicep` compiles (the offline test only reads the text).

## Offline tests (no network, no LLM)

```bash
pytest
```

Test files and what they cover:

| File | Covers | Phase |
|---|---|---|
| `test_money.py`, `test_citations_and_retrieval.py`, `test_fraud.py` | the Trip Buddy-style percentage model, citations, keyword retrieval, labelled extraction, the 3 flag rules | 2 to 5 |
| `test_graph_flow.py`, `test_api.py` | the 4 fixture claims' paths, the reviewer gate, owner refusal, double resume, wrong hash, 401/403/404/409, provider timeout | 6 to 7 |
| `test_deploy_bicep.py`, `test_deploy_files.py` | static checks: Key Vault by name, no key in the Dockerfile, policy path | 8 |
| `test_restart.py` | a waiting claim survives a restart (same-machine simulation) | F1 |
| `test_normalise.py` | 21/10/2026, 6:40 PM, Rs. 22,500 | F2 |
| `test_motor.py` | CLM-1001 payable 12,050 and CLM-1010 total loss 239,000 (site worked numbers) | F3 |
| `test_policy_check.py`, `test_motor_fraud.py`, `test_motor_route.py` | policy issues, fraud points (CLM-1019 = 70), the 25 and 50 bands, the override note | F4 |
| `test_letter_and_scorecard.py` | letter text, scorecard metrics on 4 fictional rows | F5 |

The tests use `GenericFakeChatModel` with scripted JSON replies. They do not read `.env`.

## Live run (later, not run)

1. Copy `.env.example` to `.env` and fill in the values. The names are `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `POLICY_PATH`, and optionally `CLAIMSENSE_DB_PATH`.
2. Start the API: `uvicorn app.main:create_app --factory --port 8000`
3. Create a claim: `POST /api/claims` with `X-User-Id: <uuid>` and the claim fields from `tests/fixtures/claims.json`.
4. Stop the server and start it again. The waiting claim must still be there (`GET /api/claims/{id}` as its owner).
5. Read `review.payload_hash` as the owner. Resume as a reviewer: `POST /api/claims/{id}/resume` with `X-User-Id: <reviewer uuid>`, `X-User-Roles: reviewer`, and body `{"action": "approve" | "reject", "payload_hash": "..."}`. The owner's call returns 403.
6. Teardown (Azure): `az group delete -n <resource-group> --yes` removes everything in the group. Not a script yet (open item 6).

## Fix pass (27 Nov 2026)

- `app/store.py`: rewritten on SQLite with the same method names. Empty `update` is a no-op. Only `status`, `decision` and `payable` can be updated.
- `app/main.py`: `create_app(db_path=...)`. The claims and the `SqliteSaver` share one file. `CLAIMSENSE_DB_PATH` sets it, default `:memory:` for tests. Fixes the audit bug (`InMemorySaver` lost the restart test).
- `app/core/llminfo.py`: `temperature=0`.
- `app/domain/normalise.py`, `motor.py`, `policy_check.py`, `motor_fraud.py`, `motor_route.py`, `letter.py`: new pure modules (site scope, rows 2 to 18, 35).
- `evals/scorecard.py`: scorecard metrics and wrong answers.
- `tests/helpers.py`: app imports moved inside functions, so Phase 1 tests collect with only Phase 1 files. Restart test added.
- `deploy/main.bicep`: `maxReplicas` 1 (one SQLite file). `deploy/Dockerfile` added.
- `requirements.txt`: `langgraph-checkpoint-sqlite` added.
- Docs: DESIGN section 0 (scope table, 52 rows: covered 33, added 13, out of scope 6), sections 3, 5, 7, 9, 12, 13; PHASES F1 to F6; ADR-005 to ADR-008.

## Not built or not tested

- **Graph wiring:** the new domain modules are not graph nodes yet. The graph still uses the earlier decision (open item 1).
- **Override note:** `override_needs_note` is tested, but the resume route does not check it yet (open item 2).
- **PDF intake and reading:** the LLM PDF call, FIR reading and survey table reading are not written. Normalisation is written.
- **Data pack:** the 19 clauses, 25 policies, 13 garages, prior claims and the 20 labelled claims are not in this repo. The fixtures are 4 fictional claims and 12 fictional clauses.
- **Scorecard runner:** `evals/scorecard.py` has the metrics, not the command that runs the 20 claims.
- **Portal:** Streamlit is UI work, out of scope.
- **Cost check:** the rupee price table is not written. Latency is not measured.
- **Persistence:** SQLite on one replica. PostgreSQL is design only.
- **Auth:** `X-User-Id` and `X-User-Roles` are dev headers. Any caller can send any role (DESIGN.md section 12, item 9).
- **Container and deploy:** the Dockerfile is checked statically, not built. The Bicep is not compiled or deployed. The Key Vault role for the app's identity is not in the template.

## Open items

1. Wire `policy_check`, `motor_fraud` (scored), `motor_route` (three queues) and `letter` into the graph (stage 6.2).
2. Check the override note in `resume_claim` and return 400 without a note.
3. A reviewer cannot read a claim they do not own, so the reviewer screen has no payload hash (DESIGN.md section 12, item 8).
4. Roles and user ids come from headers. They are forgeable and are not authentication.
5. PDF intake, FIR and survey reading, and the claims list endpoint are not written.
6. Teardown is a documented command, not a script. The scorecard runner is not written.
7. Nothing is installed, run or measured: call counts, prices, LLM behaviour and pinned versions are unchecked.
