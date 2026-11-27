# ClaimSense (P22): motor claims agent code

Status: the **offline suite ran on 28 Nov 2026** (151 passed after the 28 Nov build pass; see the list below). Nothing has been run live: no server, no Azure, no real LLM. The learner runs the live steps. All names, clauses, claims and amounts are **fictional** except the worked numbers the site gives (noted in the test files).

## What it does

Two paths share one LangGraph graph (`app/graph/build.py`). Both end at the same reviewer gate.

General claims (linear, unchanged):

intake → extract documents → retrieve clauses → coverage check (LLM returns JSON with clause ids) → check citations → calculate payable (`Decimal`, percentage model) → fraud rules → decide

Motor claims (`claim_type: "motor"`, wired in the open-items pass):

intake → motor_extract (reader reads the claim form, survey and FIR) → motor_policy_check → [failed: skip to motor_fraud] → retrieve clauses → coverage check → check citations → motor_assess (depreciation line by line, deductible, IDV cap, total loss; Decimal) → motor_fraud (scored points) → motor_route (three queues) → decision

- `auto_approve` only when no rule sends the claim to a human. Motor: the AUTO_APPROVE queue (score under 25, covered, payable at or under 50,000, no total loss). General: covered, no fraud flag, nothing excluded, payable under the limit.
- Everything else pauses at `interrupt()` until a reviewer with the `reviewer` role resumes with `approve` or `reject`. The reviewer must echo the `payload_hash` they were shown (which binds the decision, payable, flags, clauses and the motor queue). The claim owner is refused with 403, even with the role.
- A reviewer whose action differs from the AI recommendation must give a note, or the route returns 400 before any state change.
- Claims and graph checkpoints live in SQLite, so a waiting claim survives a restart (ADR-007).
- Every step appends to an audit trail (step, user id, time, summary, tokens).
- Every claim read filters by `user_id` from the signed bearer token (`Authorization: Bearer`, ADR-009). The body cannot set `user_id`. `GET /api/claims` lists only the caller's claims.
- Motor claims get a customer letter from a template (`domain/letter.py`) at finish. It is in the claim detail as `letter`.

Design: `../docs/DESIGN.md` (section 0 maps every item on the site page). Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    main.py              create_app(llm, policy_path, db_path, reader): FastAPI app, SQLite checkpointer, fail-fast config
    auth.py              signed bearer tokens (HMAC-SHA256): get_identity, issue_token, require_reviewer
    schemas.py           Pydantic contracts (request models forbid extra fields)
    schemas_motor.py     MotorFacts and SurveyLine: what a document reader returns
    api/claims.py        POST /claims, GET /claims, GET /claims/{id}, POST /claims/{id}/resume (reviewer role, override note)
    core/llminfo.py      get_llm() (ChatAnthropic, temperature 0), enquire_llm()
    core/prices.py       cost_inr(): rupees per call (rates are unchecked assumptions)
    domain/              pure logic:
                           money.py, fraud.py, decision.py (payload hash incl. queue), citations.py, policy.py, extract.py,
                           coverage.py, audit.py                                          (Phases 1 to 6)
                           readers.py                  DocumentReader protocol, read_motor_facts (merge, disagreement raises)
                           normalise.py, motor.py (age_in_months, assess_lines, assess_claim), policy_check.py,
                           motor_fraud.py, motor_route.py, letter.py                       (fix pass)
    graph/               state.py, deps.py (reader), build.py (wiring), nodes_intake.py, nodes_coverage.py, nodes_decision.py,
                         nodes_review.py (reviewer gate, finish with letter), nodes_motor.py, nodes_motor_route.py
    store.py             claim repository on SQLite (per-user filter on every call, except the reviewer lookup)
  app/scorecard.py       runner: the 20 labelled claims through the graph with fakes (python -m app.scorecard, from code/)
  data/claims_pack.json  the 20 labelled motor claims (7 approve, 5 reject, 4 escalate, 4 fraud), fictional
  evals/scorecard.py     scorecard metrics over labelled rows
  tests/               offline pytest; fixtures/ holds the FICTIONAL policy, 4 general claims, 3 motor claims
                       fakes.py: FakeDocumentReader
  deploy/main.bicep    Azure Container Apps (registry, environment, app, Key Vault reference by name), one replica
  deploy/Dockerfile    API image (no key inside)
  deploy/teardown.sh   deletes the resource group (written, not run)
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

1. `langgraph.types` (`Command`, `interrupt`), `langgraph.graph` (`StateGraph`, `START`, `END`), `langgraph.checkpoint.base`, `langgraph.checkpoint.memory` (`InMemorySaver`) and `langchain_core.language_models.fake_chat_models` (`GenericFakeChatModel`) resolve. The conditional edges in `build.py` (`add_conditional_edges`) accept the router functions as written.
2. `langgraph.checkpoint.sqlite` (`SqliteSaver`) exists and accepts a `sqlite3` connection in the installed version. **Version check (27 Nov 2026, PyPI page read, not installed):** the latest release is 3.1.3 (30 Oct 2026), and the range `>=2.0,<4` includes 3.x and 2.x. The range is kept. Still open: which release matches `langgraph==1.2.22` (the PyPI page does not show its `langgraph-checkpoint` requirement). Pin the version that install tests pass with. **Resolved 27 Nov 2026:** installed and run with `langgraph-checkpoint-sqlite==3.1.3` (with `langgraph 1.2.22`, `langgraph-checkpoint 4.3.2`); `requirements.txt` now pins it. `SqliteSaver` creates its tables in `setup()`, so the restart test calls `setup()` explicitly.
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
| `test_graph_flow.py`, `test_api.py` | the 4 general fixture claims' paths, the reviewer gate, owner refusal, double resume, wrong hash, 401/403/404/409, provider timeout | 6 to 7 |
| `test_deploy_bicep.py`, `test_deploy_files.py` | static checks: Key Vault by name, no key in the Dockerfile, policy path | 8 |
| `test_restart.py` | a waiting claim survives a restart (same-machine simulation) | F1 |
| `test_normalise.py` | 21/10/2026, 6:40 PM, Rs. 22,500 | F2 |
| `test_motor.py` | CLM-1001 payable 12,050 and CLM-1010 total loss 239,000 (site worked numbers) | F3 |
| `test_policy_check.py`, `test_motor_fraud.py`, `test_motor_route.py` | policy issues, fraud points (CLM-1019 = 70), the 25 and 50 bands, the override note | F4 |
| `test_letter_and_scorecard.py` | letter text, scorecard metrics on 4 fictional rows | F5 |
| `test_motor_graph.py` | the motor path end to end with the fake reader: CLM-M1001 auto-approved for 12,050 with every node in order; CLM-M1019 to the SIU queue with score 70; owner refused in the graph; failed policy check makes no model call; no reader fails fast; the hash binds the queue | open-items pass |
| `test_motor_api.py` | `GET /api/claims` scoped by user (cross-user test); 400 for an override without a note, claim still waiting; the owner's own id with the reviewer header is 403 on a motor claim; letter in the detail; no reader gives 422 | open-items pass |
| `test_readers.py` | partial reads merge; documents that disagree raise; the FIR date is its own field; a missing field and a bad time raise | open-items pass |
| `test_age_and_prices.py` | vehicle age in whole months (38 for CLM-1001); `cost_inr` on a worked example (Rs. 0.35) | open-items pass |
| `test_auth_tokens.py` | signed tokens: forged role and user id headers ignored; expired, tampered, wrong-secret, missing and malformed tokens are 401; the secret fails fast | 28 Nov |
| `test_api_intake.py` | body cannot set the user id (422); negative amount (422); clear approve; unknown claim (404); health; provider timeout (503) | 28 Nov (moved out of `test_api.py`) |
| `test_policy_failed_approval.py` | a reviewer cannot approve a policy-failed motor claim: 400 at the API with no state change, `PolicyFailedApprovalError` in the graph; reject still allowed | 28 Nov |
| `test_scorecard_runner.py` | the 20 labelled claims: 7/5/4/4 split, no errors, every label matched, scorecard numbers, exact payables, Rs. 0.35 per model call and Rs. 0.30 average, per-outcome report | 28 Nov |

The tests use `GenericFakeChatModel` with scripted JSON replies and `FakeDocumentReader` with scripted fields. They do not read `.env`.

## Live run (later, not run)

1. Copy `.env.example` to `.env` and fill in the values. The names are `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `POLICY_PATH`, `CLAIMSENSE_TOKEN_SECRET` (at least 32 characters; the API will not start without it), and optionally `CLAIMSENSE_DB_PATH`.
2. Start the API: `uvicorn app.main:create_app --factory --port 8000`. Motor claims need a document reader, which is not written, so this step covers general claims only.
3. Create a claim: `POST /api/claims` with `Authorization: Bearer <claimant token>` and the claim fields from `tests/fixtures/claims.json`. Mint a token locally (dev only; production uses the identity provider): `python -c "import os, uuid; from app.auth import issue_token; print(issue_token(os.environ['CLAIMSENSE_TOKEN_SECRET'], uuid.UUID('<your uuid>'), 'claimant'))"`.
4. Stop the server and start it again. The waiting claim must still be there (`GET /api/claims/{id}` as its owner).
5. Read `review.payload_hash` as the owner. Resume as a reviewer: `POST /api/claims/{id}/resume` with a reviewer token (`issue_token(..., uuid.UUID('<reviewer uuid>'), 'reviewer')`), and body `{"action": "approve" | "reject", "note": "...", "payload_hash": "..."}`. The owner's call returns 403. An override with no note returns 400.
6. Teardown (Azure): `RESOURCE_GROUP=<name> bash deploy/teardown.sh`. It deletes the whole group, which cannot be undone. The script is written and has not been run.

## Closed in the 27 Nov open-items pass

- **Graph wiring (was open item 1):** `graph/build.py` branches motor claims after intake. New nodes in `graph/nodes_motor.py` (`motor_extract`, `motor_policy_check` with the skip, `motor_assess`) and `graph/nodes_motor_route.py` (`motor_fraud`, `motor_route`). `ClaimIn.claim_type` picks the path. Test: `test_motor_graph.py`.
- **Override note in the resume route (was open item 2):** `resume_claim` calls `override_needs_note` after the owner and hash checks and before `begin_resume`. The 400 leaves the claim `awaiting_review`. `state["ai_recommendation"]` is set at `decide` and `motor_route`.
- **Header-role limit and owner refusal (item 3):** DESIGN section 12 item 9 states the limit. The owner's own id is refused at the route and in the graph on motor claims too (`test_motor_api.py`, `test_motor_graph.py`). Signed tokens stay an open decision (DESIGN section 12, item 15).
- **Claims list endpoint (item 4):** `GET /api/claims` returns the caller's claims. Cross-user test in `test_motor_api.py`.
- **PDF and FIR reading as an interface (item 6):** `domain/readers.py` (`DocumentReader`, `read_motor_facts`) and `tests/fakes.py` (`FakeDocumentReader`). The merge raises on disagreement. The LLM reader is not written.
- **Payload binding:** the motor queue is part of `payload_hash` (`decision_hash(..., queue=...)`), so a reviewer approves the queue they saw.
- **Letter:** the template runs at finish for motor claims and is returned as `letter`.
- **Rupee cost:** `core/prices.py` `cost_inr`. The rates are assumptions, flagged in the file.
- **Teardown:** `deploy/teardown.sh`, not run.
- **Policy fixture:** motor fields (type, dates, reg, IDV, cc, zero-dep, registration), the DEP-1 table and the garage watchlist (G07) are fictional, in `tests/fixtures/policy.json`.
- **Checkpointer version:** PyPI checked on 27 Nov 2026 (latest 3.1.3); the range is kept. See "Verify on first install" item 2.

## Fix pass (27 Nov 2026)

- `app/store.py`: rewritten on SQLite with the same method names. Empty `update` is a no-op. Only `status`, `decision` and `payable` can be updated.
- `app/main.py`: `create_app(db_path=...)`. The claims and the `SqliteSaver` share one file. `CLAIMSENSE_DB_PATH` sets it, default `:memory:` for tests. Fixes the audit bug (`InMemorySaver` lost the restart test).
- `app/core/llminfo.py`: `temperature=0`.
- `app/domain/normalise.py`, `motor.py`, `policy_check.py`, `motor_fraud.py`, `motor_route.py`, `letter.py`: new pure modules (site scope, rows 2 to 18, 35).
- `evals/scorecard.py`: scorecard metrics and wrong answers.
- `tests/helpers.py`: app imports moved inside functions, so Phase 1 tests collect with only Phase 1 files. Restart test added.
- `deploy/main.bicep`: `maxReplicas` 1 (one SQLite file). `deploy/Dockerfile` added.
- `requirements.txt`: `langgraph-checkpoint-sqlite` added.
- Docs: DESIGN section 0 (scope table, 52 rows: covered 37, added 9, out of scope 6), sections 3, 5, 6, 7, 9, 12, 13; PHASES F1 to F6; ADR-005 to ADR-008.

## Not built or not tested

- **LLM document reader:** the interface and a fake exist. The PDF call, the drunk-driving note and the survey table reading from PDFs are not written.
- **Data pack:** the 19 clauses, 25 policies, 13 garages, prior claims and the 20 labelled claims are not in this repo. The fixtures are 4 general claims, 3 motor claims and 12 fictional clauses.
- **Scorecard runner:** `evals/scorecard.py` has the metrics, not the command that runs the 20 claims. Not written this pass: it needs the 20 labelled claims, which are not in the repo.
- **Portal:** Streamlit is UI work, out of scope.
- **Cost check:** the rates and the FX rate in `core/prices.py` are assumptions, not checked. Latency is not measured.
- **Persistence:** SQLite on one replica. PostgreSQL is design only.
- **Auth:** `X-User-Id` and `X-User-Roles` are dev headers. Any caller can send any role (DESIGN.md section 12, item 9).
- **Container and deploy:** the Dockerfile is checked statically, not built. The Bicep is not compiled or deployed. The Key Vault role for the app's identity is not in the template. The teardown script is not run.

## Closed in the 28 Nov build pass

- **Signed tokens (DESIGN section 12, item 15; ADR-009):** `app/auth.py` verifies an HMAC-SHA256 bearer token (`sub`, `role`, `exp`) signed with `CLAIMSENSE_TOKEN_SECRET`. The user id and role come only from the token. `X-User-Id` and `X-User-Roles` are not read. `create_app` fails fast when the secret is unset or under 32 characters. Tests: `test_auth_tokens.py`. The API tests now mint tokens with `tests/helpers.py:bearer`.
- **Item 9 (headers as identity):** closed by the token change above. A forged role or id header is ignored (`test_forged_role_header_is_ignored`, `test_forged_user_id_header_is_ignored`).
- **Item 16 (reviewer approves a policy-failed motor claim):** refused with 400 before `begin_resume` (`domain/motor_route.py:approval_blocked_by_policy`, `api/claims.py`), and by `PolicyFailedApprovalError` in `graph/nodes_review.py`. Reject is still allowed. Tests: `test_policy_failed_approval.py`.
- **Split of `nodes_decision.py` (was 167 lines):** coverage and citation nodes moved to `graph/nodes_coverage.py`; `nodes_decision.py` is 104 lines.
- **Labelled pack and runner (item 13 in part):** `data/claims_pack.json` (20 motor claims, fictional; expected payables computed by hand, not read from the app) and `app/scorecard.py` (`python -m app.scorecard`). Offline result: 20 of 20 right, Rs. 0.30 per claim on the fixed 2,500 in and 300 out estimate. The pack has motor claims only, because the site's scope is motor. Test: `test_scorecard_runner.py`.
- **Repeat claimant through the repository (DESIGN row 43, M1):** `make_motor_fraud` counts the user's earlier claims on the policy from the repository in 12 months. Tests: `test_repeat_claimant_repo.py` (3 items). The CLM-1018 example is not in any data pack and is not tested.
- **Policy fixture:** two fictional policies added (`MP-1003` zero depreciation, 1600 cc; `MP-1004` 1200 cc, active from 1 Mar 2026) in `tests/fixtures/policy.json`.
- **Test split:** the intake and health tests moved from `test_api.py` to `test_api_intake.py` to keep both under 150 lines.
- **Docs:** DESIGN section 9 rows and section 12 items 9, 13, 15, 16; ADR-009; STAGES Phase F8 (four stages) and the stale line references in Stages 3.1 to 7.3; PHASES F8 row.

Offline suite on 28 Nov 2026: 151 passed (`python -m pytest -o addopts="" -p no:cacheprovider .`, run from `code/`; 148 before the repeat-claimant test).

## Open items

1. Tokens are a local signer. No login endpoint exists, a token is valid until it expires (no revocation), and the secret is the trust root. Production needs Entra ID tokens and the secret in Key Vault; the Bicep does not wire the app identity to Key Vault yet (DESIGN.md section 12, item 15).
2. A reviewer cannot read a claim they do not own, so the reviewer screen has no payload hash (DESIGN.md section 12, item 8).
3. A reviewer can approve a motor claim whose policy check failed, and the letter then says "unable to approve" (DESIGN.md section 12, item 16).
4. The LLM document reader and the portal are not written. The scorecard runner and the 20-claim pack are written and run on fakes only; a live model run is not done.
5. `tests/test_graph_flow.py` is 154 lines, over the 150-line guideline. It was not touched on 28 Nov.
6. Nothing is run live or measured: call counts, prices, LLM behaviour and pinned versions are unchecked. The offline suite and the fake scorecard run are the only runs.

Test run 27 Nov: 131 passed (1 failure fixed: tests/test_restart.py now calls SqliteSaver(conn).setup() before checking the checkpoint table, because the library creates tables lazily; langgraph-checkpoint-sqlite pinned to 3.1.3).

Test run 28 Nov: 151 passed (offline, fakes only).
