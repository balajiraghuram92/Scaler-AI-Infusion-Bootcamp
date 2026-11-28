# p22 ClaimSense: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep every `<details>` answer key hidden until the learner has answered.

Learner folder: `excersices/Capstone-Practice/p22-claimsense-claims-agent/`. Reference: `excersices/AWS-Capstone-Projects/p22-claimsense-claims-agent/code/`.

Layout rule: the learner's tree mirrors the reference `code/` folder, with `code/` removed. So `app/schemas.py` in a stage means `excersices/Capstone-Practice/p22-claimsense-claims-agent/app/schemas.py`. Paths in "Reference" are relative to the project folder (`code/...`).

Tests are the spec. The learner may read the reference `tests/` files for the test names and expected values, but the learner writes the code under test. The reference `tests/helpers.py` imports only the standard library and `langchain_core` at module level (fix pass). App modules are imported inside `make_deps` and `make_graph`, so a Phase 1 test collects before later phases exist. Phase 7 and later test files import the app directly, as their stages say.

Never read `.env` or `.env.txt`. Never put a real key in `.env.example`, in a test, or in chat.

## Module warm-up (once, before Phase 1)

Ask these four before Stage 1.1. Let the learner answer first.

1. Why does `calculate_payable` use `Decimal` and `quantize` rather than `float`? Check `code/app/domain/money.py:11-13` (`to_cents`).
   <details><summary>Answer key (tutor only)</summary>
   Binary floats cannot store 0.01 exactly, so totals drift. `Decimal` keeps the decimal digits. `ROUND_HALF_UP` rounds 0.005 to 0.01. Python's default for `Decimal.quantize` is `ROUND_HALF_EVEN` (banker's rounding), which would give 0.00. Money in this design is never LLM output (DESIGN section 4, D3).
   </details>
2. Why must `interrupt()` be the first effect in `reviewer_interrupt`? Check `code/app/graph/nodes_review.py:26-36`.
   <details><summary>Answer key (tutor only)</summary>
   LangGraph re-runs the node from its first line when the graph resumes. Any write above `interrupt()` runs again on resume. The reference has no write above the interrupt.
   </details>
3. Why does the citation validator fail closed? Check `code/app/domain/citations.py:14-21` and ADR-003.
   <details><summary>Answer key (tutor only)</summary>
   An id the model invented means the decision rests on a basis nobody validated. Routing the claim to a human costs reviewer time, not money. Silently dropping the bad id would decide on a partial basis, which ADR-003 rejects.
   </details>
4. Why does a cross-user read return 404, but a non-reviewer's resume returns 403 for any claim id? Check `code/tests/test_api.py:54-62`.
   <details><summary>Answer key (tutor only)</summary>
   A 403 on a read tells the caller the id exists. 404 hides that. For resume, the role is checked first, so a non-reviewer gets 403 whether or not the claim exists, and learns nothing about the id.
   </details>

---

## Phase 0: Scaffold and fixtures (extra, not in Trip Buddy)

Delivers: the learner folder with requirements, pytest config, a `.env.example` with names only, and fictional fixtures with hand-worked expected values. Done when (PHASES.md): `pytest` collects and loads both fixtures, and the path test runs for all 4 claims. Note the gap under Stage 0.2.

### Stage 0.1: Layout, requirements and pytest config

1. **Goal:** the learner folder has `requirements.txt`, `pytest.ini`, `.env.example` (names only) and empty package folders, and `pytest` collects with no import error.
2. **Files the learner creates or edits:** `requirements.txt`, `pytest.ini`, `.env.example`, `app/__init__.py`, `app/core/__init__.py`, `app/domain/__init__.py`, `app/graph/__init__.py`, `app/api/__init__.py`, `tests/__init__.py`, `deploy/` (folder only).
3. **Reference:** `code/requirements.txt:1-11` (Runtime pins 2-7, Tests 10-11); `code/pytest.ini:1-4`; `code/app/__init__.py:1`; `code/tests/__init__.py:1`; `code/README.md:31-33` (layout). There is no `.env.example` in the reference (see known issues).
4. **Concepts to look up:** `pytest.ini` options `testpaths`, `pythonpath`, `addopts`; `pip install -r requirements.txt`; `python -m venv`; PEP 420 vs `__init__.py` packages; exact pins (`==`) vs ranges (`>=2.7,<3`).
5. **Concept questions before coding:**
   1. Why does `pythonpath = .` matter for `from app.schemas import ...` inside tests?
   2. Why do Runtime pins use `==` but Pydantic uses `>=2.7,<3`?
   3. Why does `.env.example` hold names and empty values only?
   <details><summary>Answer key (tutor only)</summary>
   1. `pythonpath` puts the project root on `sys.path`, so `app` imports without installing the package. Without it, pytest gives `ModuleNotFoundError: app`.
   2. `==` makes a build repeatable. The range lets Pydantic 2.x patch releases through while blocking a future major change.
   3. A committed example file must never hold a value. The learner's real `.env` is the only place for values, and it is never committed.
   </details>
6. **Pseudocode:**
   1. Create `app/`, `app/api/`, `app/core/`, `app/domain/`, `app/graph/`, `tests/`, `deploy/`.
   2. Write `requirements.txt` with a `# Runtime` block and a `# Tests` block. Use the same pins as `code/requirements.txt`, after checking each pin exists on PyPI.
   3. Write `pytest.ini` with `testpaths`, `pythonpath` and `addopts`.
   4. Write `.env.example` with four names: `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `POLICY_PATH`. Leave each value empty.
   5. Create the empty `__init__.py` files.
7. **Learner writes:**
   - `requirements.txt`: FastAPI, uvicorn[standard], pydantic, langgraph, langchain-core, langchain-anthropic (Runtime); pytest, httpx (Tests).
   - `pytest.ini`: the three options.
   - `.env.example`: the four names, values empty.
   - Empty `__init__.py` files in each package folder.
8. **Review checklist (tutor):**
   1. `requirements.txt` has both blocks, and `httpx` is listed (FastAPI `TestClient` needs it).
   2. `pytest.ini` sets `pythonpath = .`.
   3. `.env.example` has exactly the four names and no value longer than a few characters.
   4. No `.env` file is staged or committed.
   5. No file prints or logs an environment variable value.
9. **Common mistakes:**
   1. A real key pasted into `.env.example`. Spot it by any value that looks like a key. Make the learner blank it and rotate the key.
   2. Missing `pythonpath` gives `ModuleNotFoundError: app`. Check `pytest.ini`.
   3. `httpx` missing from Tests, so `TestClient` import fails in Stage 7.2.
10. **Verify:** from the learner folder, `pip install -r requirements.txt` then `pytest -q`. Pass: the install finishes and pytest reports no collection errors. "no tests ran" (exit code 5) is expected at this stage.
11. **Known reference issues:**
    - `.env.example` is named in `code/README.md:33`, `:59`, the `haikuEndpoint` description in `code/deploy/main.bicep:22`, and PHASES.md Phase 0, but the file is missing from the reference. The learner writes it here.
    - The pins are unverified (`code/README.md:94`, open item 6). Check each on PyPI before the first install, and do not assume they exist.
    - `code/README.md:45-47` lists the import paths written from memory: `langgraph.types`, `langgraph.graph`, `langgraph.checkpoint.base`, `langgraph.checkpoint.memory`, `langchain_core.language_models.fake_chat_models`, `langchain_anthropic`. If an import fails later, check these first.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Name the three `pytest.ini` options and what each does. Points: `testpaths` (where to look), `pythonpath` (import root), `addopts` (default flags).
    2. Why is `.env.example` safe to commit but `.env` not? Points: names only, no values; `.env` holds real values and is git-ignored.
    3. What does pytest exit code 5 mean? Points: no tests were collected; expected at this stage.
    </details>
13. **Done when:** the install finishes and `pytest -q` collects without an import error.

### Stage 0.2: Fixtures and the loader helpers

1. **Goal:** `tests/fixtures/policy.json` (12 clauses, 2 policies, fraud rules) and `tests/fixtures/claims.json` (4 claims, each with a hand-worked `expected` block) exist, and `tests/helpers.py` can load a claim by id.
2. **Files the learner creates or edits:** `tests/fixtures/policy.json`, `tests/fixtures/claims.json`, `tests/helpers.py` (loader part only), `tests/test_fixtures.py` (learner-written check).
3. **Reference:** `code/tests/fixtures/policy.json:1-24` (clauses at 8-19; 6 core and 6 non-core); `code/tests/fixtures/claims.json:1-89` (claims at 8-87); `code/tests/helpers.py:29-42` (`load_claims` 29, `claim_by_id` 33, `claim_input` 40), `:17` (`REVIEWER_ID`).
4. **Concepts to look up:** `json.loads`, `Path(__file__).resolve().parent`, `dict` comprehension, `KeyError`, why amounts are JSON strings (`Decimal(str)`), `str(uuid.UUID(...))` lowercase form.
5. **Concept questions before coding:**
   1. Why are amounts stored as JSON strings and not numbers?
   2. Why does `claim_input` strip everything except the claim fields?
   3. Work out the payable for CLM-1001 by hand from `policy.json` (parts 40000, labour 10000, age 2, deductible 5000, co-pay 10%, depreciation 10% per year). What do you get?
   <details><summary>Answer key (tutor only)</summary>
   1. A JSON number becomes a float in Python. `Decimal` should be built from the string.
   2. `ClaimIn` forbids extra fields (`code/app/schemas.py:19`). Posting the raw fixture with `expected` and `user_id` would fail with 422.
   3. Depreciation 20% of 40000 = 8000. Net 40000 - 8000 + 10000 = 42000. Minus 5000 = 37000. Co-pay 10% = 3700. Payable 33300.00.
   </details>
6. **Pseudocode:**
   1. Write `policy.json` with `policies` (MP-1001, MP-1002, each with start date, sum insured, deductible, co-pay percent, depreciation per year and cap), `clauses` (12 items with `clause_id`, `text`, `core`), `class_medians`, `fraud_rules` (new policy days, median multiple) and `auto_approve_limit`.
   2. Write `claims.json` with `users` (two canonical lowercase UUID strings) and `claims`. Each claim has the claim fields, `scripted_coverage` (the fake LLM reply) and an `expected` block.
   3. Work each `expected` payable by hand and write the working in a comment or in your notes. Do not copy the reference numbers without the working.
   4. In `tests/helpers.py`, write `load_claims()` (read the file, return the list), `claim_by_id(claim_id)` (search the list, raise `KeyError` if missing) and `claim_input(fixture)` (keep only the seven claim fields).
   5. Write `tests/test_fixtures.py` with one test: load all four claims and check their ids and user ids.
7. **Learner writes:**
   - `tests/fixtures/policy.json`: 12 clauses, 6 with `core: true` (C-1.1, C-2.1, C-2.2, C-3.1, C-3.2, C-6.1), 2 policies, median 30000.00 for `hatchback`.
   - `tests/fixtures/claims.json`: four claims labelled clear approve, clear reject, suspicious and partial.
   - `tests/helpers.py`: the three loader functions and `CLAIM_FIELDS`.
   - `tests/test_fixtures.py`: one test that loads the four claims by id.
8. **Review checklist (tutor):**
   1. Every amount is a JSON string, for example `"40000.00"`.
   2. Both user ids are lowercase canonical UUIDs (36 characters, lowercase hex, hyphens in the standard places). Uppercase ids cause 404s later, because the repo compares against `str(UUID(...))`.
   3. CLM-1003 is 11 days after the MP-1002 start (2026-10-01 to 2026-10-12).
   4. Each `expected` block has a working you can show.
   5. Names, ids and places are fictional. No real personal data.
9. **Common mistakes:**
   1. Uppercase user id: the repo lookup fails and every read gives 404 (`code/app/store.py:29-35`). Check with the lowercase rule above.
   2. Amounts as JSON numbers: float drift. Check that every amount has quotes.
   3. Expected values copied without working. Ask for the arithmetic.
10. **Verify:** from the learner folder, `pytest tests/test_fixtures.py -q`. Pass: `1 passed`. Also run `python -c "import json; d=json.load(open('tests/fixtures/claims.json')); print(len(d['claims']))"` and expect `4`.
11. **Known reference issues:**
    - PHASES.md Phase 0 says `test_fixture_claim_takes_its_expected_path` runs for all 4 claims. That test is in `code/tests/test_graph_flow.py:28-45` and needs the whole graph (Phase 6). Phase 0 can only prove the fixtures load. Tell the learner this now, so the gap is not a surprise.
    - `code/tests/helpers.py:7-12` imports only the standard library and `langchain_core` at the top. `make_deps` (line 54) and `make_graph` (line 62) import app modules when they are called, so Phase 1 to 5 tests collect alone (fix pass).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why are amounts strings in the fixture? Points: exact `Decimal`, no float drift.
    2. What breaks if a user id is uppercase? Points: store lookup compares with `str(UUID)`, which is lowercase; 404 on every read.
    3. Why work expected values by hand? Points: otherwise the test checks the code against its own output and proves nothing.
    </details>
13. **Done when:** `tests/test_fixtures.py` passes, and the learner's hand-worked CLM-1001 payable matches 33300.00.

**Phase 0 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (`test_fixtures.py`, install), *Read statically* (requirements pins, `.env.example` contents) and *Untested* (the path test, which needs Phase 6).
- **Senior interview questions:**
  1. Why are the expected values worked by hand?
   <details><summary>Hint (tutor only)</summary>Hint: a test that reads the code's output checks nothing.</details>
  2. How do you keep seed or fixture data out of Python code?
   <details><summary>Hint (tutor only)</summary>Hint: JSON loaded by a helper; the repo's seed-data rule.</details>
  3. What is the risk in an `.env.example` file?
   <details><summary>Hint (tutor only)</summary>Hint: names only; a real value there is a leak.</details>
  4. Which pins would you verify before a demo?
   <details><summary>Hint (tutor only)</summary>Hint: unverified pins, PyPI check, import paths.</details>
  Critique the learner's answers bluntly.

---

## Phase 1: Intake contract and audit trail (extra)

Delivers: the Pydantic request and verdict contracts, and the audit entry plus the intake node. Done when (PHASES.md): `test_intake_rejects_a_negative_amount` gives 422, and `test_clear_approve_audit_has_one_entry_per_node` passes. Both tests live in the reference's `test_api.py` and `test_graph_flow.py`, so they run in Phases 6 and 7. In this phase, use the hand checks below.

### Stage 1.1: Pydantic contracts

1. **Goal:** `app/schemas.py` defines `DocumentIn`, `ClaimIn`, `CoverageVerdict`, `ReviewerAction`, `ClaimOut`, `ClaimDetail`. Request models forbid extra fields.
2. **Files the learner creates or edits:** `app/schemas.py`.
3. **Reference:** `code/app/schemas.py:10-53` (`DocumentIn` 10-15; `ClaimIn` 18-27, `extra="forbid"` at 19, `claimed_amount` at 28; `CoverageVerdict` 30-33; `ReviewerAction` 38-43, `payload_hash` at 43; `ClaimOut` 44-48; `ClaimDetail` 51-53).
4. **Concepts to look up:** `pydantic.BaseModel`, `ConfigDict(extra="forbid")`, `Field(pattern=..., min_length=..., max_length=..., ge=..., le=..., gt=..., max_digits=..., decimal_places=...)`, `Literal`, `datetime.date`, `Decimal`, `model_validate`, `model_dump(mode="json")`, `default_factory`.
5. **Concept questions before coding:**
   1. What does `extra="forbid"` stop, and which test proves it?
   2. Why `Decimal` with `max_digits=12, decimal_places=2` instead of `float`?
   3. Why does `CoverageVerdict` have no amount field?
   <details><summary>Answer key (tutor only)</summary>
   1. A client sending `user_id` in the body gets 422, so the body cannot set the tenant (`code/tests/test_api.py:124-129`).
   2. Exact money and a bound on size. Floats round.
   3. The LLM only returns clause ids, a verdict and a reason. Money is never LLM output (DESIGN D3).
   </details>
6. **Pseudocode:**
   1. `DocumentIn`: `doc_id` text of 1 to 40 characters; `kind` is one of `invoice`, `estimate`, `police_report`; `text` is 1 to 4000 characters; forbid extra fields.
   2. `ClaimIn`: `policy_id` must match `MP-` plus four digits, anchored with `^` and `$`; `incident_date` is a date; `incident_description` is 1 to 500 characters; `vehicle_class` is 1 to 40 characters; `vehicle_age_years` is an int from 0 to 40; `claimed_amount` is a `Decimal` greater than 0, at most 12 digits, 2 decimal places; `documents` is a list of 1 to 10 `DocumentIn`; forbid extra fields.
   3. `CoverageVerdict`: `verdict` is one of `covered`, `not_covered`, `unclear`; `clause_ids` is a list of up to 10 strings, default empty; `reason` is up to 400 characters, default empty.
   4. `ReviewerAction`: `action` is `approve` or `reject`; `note` up to 500 characters; `payload_hash` exactly 64 characters; forbid extra fields.
   5. `ClaimOut` holds `claim_id`, `status`, optional `decision` and `payable`. `ClaimDetail` extends it with `audit` (a list of dicts) and optional `review`.
7. **Learner writes:**
   - `DocumentIn`, then `ClaimIn`, then `CoverageVerdict`, then `ReviewerAction`, then `ClaimOut` and `ClaimDetail`, in that order.
   - No `user_id` field in any request model.
8. **Review checklist (tutor):**
   1. `ClaimIn`, `DocumentIn` and `ReviewerAction` each set `extra="forbid"`.
   2. `claimed_amount` is `Decimal` with `gt=0`, not `ge=0` and not `float`.
   3. `payload_hash` has both min and max length 64.
   4. `policy_id` pattern is anchored with `^` and `$`.
   5. `documents` has min 1 and max 10.
   6. No model has a `user_id` field.
9. **Common mistakes:**
   1. `ge=0` instead of `gt=0` lets a zero claim through. Check the `Field` call on `claimed_amount`.
   2. `float` for the amount. Check the annotation.
   3. A pattern without `^` and `$` is not anchored and accepts extra text. Check the regex.
10. **Verify:** from the learner folder, run `python -c "from app.schemas import ClaimIn; ClaimIn.model_validate({'policy_id':'MP-1001','incident_date':'2026-06-15','incident_description':'x','vehicle_class':'hatchback','vehicle_age_years':2,'claimed_amount':'-5.00','documents':[{'doc_id':'a','kind':'invoice','text':'x'}]})"`. Pass: a `ValidationError` naming `claimed_amount`. Then add `'user_id': 'x'` to the dict and expect a `ValidationError` on `user_id`.
11. **Known reference issues:** none in the README for this stage. Design note: `CoverageVerdict` does not forbid extra keys. That is acceptable for LLM output, because extra keys are dropped, but say so in the review.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does `extra="forbid"` protect? Points: the tenant id from the body; 422.
    2. Why `Decimal`? Points: exact arithmetic; `max_digits` and `decimal_places` bound the input.
    3. Why no amount in `CoverageVerdict`? Points: the LLM never sets money.
    </details>
13. **Done when:** both `ValidationError` checks in Verify behave as described.

### Stage 1.2: Audit entries and the intake node

1. **Goal:** `append_audit` returns a new list with one entry added. The graph state, config helper and dependency holder exist. The intake node validates again, sets `owner_id` from the config, and appends an `intake` entry.
2. **Files the learner creates or edits:** `app/domain/audit.py`, `app/graph/state.py`, `app/graph/config.py`, `app/graph/deps.py`, `app/graph/nodes_intake.py` (the `make_intake` function only).
3. **Reference:** `code/app/domain/audit.py:6-21`; `code/app/graph/state.py:6-21`; `code/app/graph/config.py:6-10` (`user_id_from`); `code/app/graph/deps.py:11-15`; `code/app/graph/nodes_intake.py:13-31`.
4. **Concepts to look up:** `TypedDict(total=False)`, `datetime.now(timezone.utc).isoformat()`, list unpacking `[*audit, entry]`, `RunnableConfig` and `config["configurable"]`, `@dataclass(frozen=True)`.
5. **Concept questions before coding:**
   1. Why does `append_audit` return a new list and not change the one it gets?
   2. Why does `owner_id` come from the config and not from `state["claim"]`?
   3. Why are money values stored as strings in the state?
   <details><summary>Answer key (tutor only)</summary>
   1. LangGraph merges node output into state, and the checkpointer stores each version. Mutating the old list can corrupt an earlier checkpoint.
   2. The body is the client's data. The authenticated id is only in the config (DESIGN section 8, invariant).
   3. The checkpointer stores JSON. `Decimal` is not JSON-safe. Strings keep exact values.
   </details>
6. **Pseudocode:**
   1. `append_audit(audit, *, step, user_id, summary, tokens=0)`: build a dict with `step`, `user_id`, `at` (UTC ISO time), `summary`, `tokens`; return the old list plus this dict.
   2. `ClaimState`: a `TypedDict` with `total=False` and the keys in `code/app/graph/state.py`. Keep money as strings.
   3. `user_id_from(config)`: read `configurable.user_id`; raise `RuntimeError` if missing; return it as a string.
   4. `Deps`: a frozen dataclass with `llm`, `repo` and `policies`. Until Phases 2 and 7, type these as `Any` and tighten them later.
   5. `make_intake(deps)` returns `intake(state, config)`: get `owner_id` from the config; validate `state["claim"]` with `ClaimIn`; call `deps.policies.terms_for` (raises for an unknown policy); check the vehicle class is in `class_medians`; return the dumped claim, `owner_id` and the audit list with an `intake` entry.
7. **Learner writes:**
   - `append_audit` in `app/domain/audit.py`.
   - `ClaimState` in `app/graph/state.py`, with all keys from DESIGN section 6.
   - `user_id_from` in `app/graph/config.py`.
   - `Deps` in `app/graph/deps.py`.
   - `make_intake` in `app/graph/nodes_intake.py`.
8. **Review checklist (tutor):**
   1. `append_audit` returns a new list (`[*audit, entry]`), and the input is not changed.
   2. `owner_id` comes from `user_id_from(config)`, never from `state["claim"]`.
   3. An unknown policy and an unknown vehicle class both raise `ValueError`.
   4. The `intake` audit entry has `step="intake"`.
   5. The node writes nothing to a database.
   6. `user_id_from` raises `RuntimeError` when the id is missing.
9. **Common mistakes:**
   1. `audit.append(entry)` mutates the list the caller holds. Check for `.append` in `audit.py`.
   2. `owner_id = state["claim"]["user_id"]`. The body must not carry an owner. Check the source of `owner_id`.
   3. A naive `datetime.now()` with no timezone. Check for `timezone.utc`.
10. **Verify:** from the learner folder, `python -c "from app.domain.audit import append_audit; print(append_audit([], step='intake', user_id='u', summary='ok'))"`. Pass: one dict with keys `step`, `user_id`, `at`, `summary`, `tokens`. The clear-approve audit test (`test_clear_approve_audit_has_one_entry_per_node`) runs in Stage 6.1.
11. **Known reference issues:** the reference audit keeps no input hash (DESIGN F10). The repository behind `Deps` is SQLite since the fix pass (`code/app/store.py`, ADR-007), so restart survival is tested in `code/tests/test_restart.py`. Neither blocks this stage.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why return a new list? Points: checkpoints and state merge; no shared mutation.
    2. Where does `owner_id` come from and why? Points: authenticated config; the body is untrusted.
    3. Why strings for money in state? Points: JSON-safe checkpoint; exact decimal text.
    </details>
13. **Done when:** the audit print in Verify shows one entry, and a hand call with an unknown policy id raises `ValueError`.

**Phase 1 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the two `ValidationError` checks and the audit print), *Read statically* (`make_intake`, state keys) and *Untested* (the 422 and audit tests, which run in Phases 6 and 7).
- **Senior interview questions:**
  1. Why is `extra="forbid"` a security control and not only validation?
   <details><summary>Hint (tutor only)</summary>Hint: body cannot set the tenant; name the test.</details>
  2. Why `Decimal` in the schema?
   <details><summary>Hint (tutor only)</summary>Hint: exact money; `max_digits` bounds input.</details>
  3. Why keep the audit as an append-only list in the state?
   <details><summary>Hint (tutor only)</summary>Hint: replay on resume; the reviewer reads it.</details>
  4. What belongs in an audit summary, and what must stay out?
   <details><summary>Hint (tutor only)</summary>Hint: outcome and clause ids, not raw claim text or personal data.</details>
  Critique the learner's answers bluntly.

---

## Phase 2: Extract and retrieve clauses (extra)

Delivers: a deterministic parser for the three money lines, and keyword plus core clause retrieval. Done when (PHASES.md): `test_extract_reads_labelled_amounts_for_partial_claim`, `test_keyword_match_adds_wear_and_tear_exclusion_for_rejection` and `test_core_clauses_are_always_retrieved` pass. These tests import helpers, so they need the Phase 6 import chain. Until then, use the hand checks.

### Stage 2.1: Deterministic extraction

1. **Goal:** `extract_facts(documents)` returns `parts_covered`, `labour` and `excluded_total` as two-decimal strings. Conflicting values and missing labels raise `ExtractionError`. `to_cents` rounds half up.
2. **Files the learner creates or edits:** `app/domain/extract.py`, `app/domain/money.py` (the `to_cents` function and `CENT` only, for now), `app/graph/nodes_intake.py` (the `extract_documents` function).
3. **Reference:** `code/app/domain/extract.py:7-43` (`LABELS` 7-12; `ExtractionError` 15-16; `extract_facts` 19-43, with the disagreement check at 37-38 and the missing check at 40-42); `code/app/domain/money.py:6-13`; `code/app/graph/nodes_intake.py:34-44`.
4. **Concepts to look up:** `str.splitlines`, `str.split(":", 1)`, `str.strip`, `Decimal(...)`, `Decimal.is_finite`, `decimal.InvalidOperation`, `Decimal.quantize`, `decimal.ROUND_HALF_UP`, `raise ... from exc`.
5. **Concept questions before coding:**
   1. Why is there no LLM call in extraction?
   2. Why `split(":", 1)` and not `split(":")`?
   3. What does `is_finite` catch that `InvalidOperation` does not?
   <details><summary>Answer key (tutor only)</summary>
   1. Money is never LLM output, and a parser gives the same answer every run (DESIGN D3, NF2 cost 0).
   2. A value with a colon would split into more than two parts and fail to unpack. The limit of 1 keeps the rest of the line.
   3. `Decimal("NaN")` and `Decimal("Infinity")` parse without error, so `is_finite` is the only check that rejects them (`code/tests/test_citations_and_retrieval.py:78-82`).
   </details>
6. **Pseudocode:**
   1. For each document, read its text line by line. Skip lines without a colon.
   2. Split each line once on the colon, strip both parts, and look up the label in `LABELS`. Skip labels not in the table.
   3. Parse the value as `Decimal`. If it is not finite, raise `InvalidOperation`. Round with `to_cents`.
   4. Convert the parse failure to `ExtractionError` with the document id and label. Do not echo the amount.
   5. If the key is already set to a different amount, raise `ExtractionError`. If it is set to the same amount, keep it.
   6. After all documents, raise `ExtractionError` if any of the three keys is missing.
   7. `extract_documents(state, config)` calls `extract_facts` on `state["claim"]["documents"]` and appends an audit entry with the sorted fact names.
7. **Learner writes:**
   - `to_cents(value)` and `CENT` in `app/domain/money.py`.
   - `LABELS`, `REQUIRED`, `ExtractionError`, `extract_facts` in `app/domain/extract.py`.
   - `extract_documents` in `app/graph/nodes_intake.py`.
8. **Review checklist (tutor):**
   1. The label table maps `Parts (covered)`, `Labour` and `Accessories (excluded)` to the three keys.
   2. `NaN` and `Infinity` are rejected, not stored.
   3. Two documents with the same value for a key do not raise. Two different values raise.
   4. The error message names the document and label and never echoes the amount.
   5. `to_cents` uses `ROUND_HALF_UP`.
   6. No float appears anywhere on this path.
9. **Common mistakes:**
   1. `float(value)` instead of `Decimal`. Check every conversion.
   2. Raising on the same value in two documents. Check the comparison at the disagreement step.
   3. Missing `from exc` on the re-raise. Check the `except` block.
10. **Verify:** from the learner folder, `python -c "from app.domain.extract import extract_facts; print(extract_facts([{'doc_id':'A','text':'Parts (covered): 30000\nLabour: 15000\nAccessories (excluded): 8000'}]))"`. Pass: `{'parts_covered': '30000.00', 'labour': '15000.00', 'excluded_total': '8000.00'}`. After Phase 6, `pytest tests/test_citations_and_retrieval.py -k extract -q` should pass 7 extract cases.
11. **Known reference issues:**
    - No test covers a line without a colon, a thousands separator such as `1,000.00`, or a missing label with a value of zero. Ask the learner to decide the behaviour for `1,000.00` (the reference raises `ExtractionError`).
    - Extraction reads three lines only (README open item 5; DESIGN section 12 item 10). Dates and damage are not extracted.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is extraction not an LLM call? Points: money is never LLM output; repeatable; zero cost.
    2. What do `is_finite` and `InvalidOperation` each stop? Points: non-finite values; malformed text.
    3. What happens when two documents disagree? Points: `ExtractionError`; the API maps it to 422 and the claim becomes `failed`.
    </details>
13. **Done when:** the Verify print gives the three strings, and the learner has written a decision for `1,000.00`.

### Stage 2.2: Policy store and clause retrieval

1. **Goal:** `load_policy(path)` returns a `PolicyStore`. `select_clauses(query, top_k=3)` returns all core clauses plus up to `top_k` non-core clauses with keyword overlap, highest first, ties by clause id. The retrieve node writes the clause list to state.
2. **Files the learner creates or edits:** `app/domain/policy.py` (tokenizer, `Clause`, `PolicyStore` with `select_clauses` and `_row`, `load_policy`), `app/graph/nodes_intake.py` (`make_retrieve`).
3. **Reference:** `code/app/domain/policy.py:12-18` (`STOPWORDS`, `tokenize`), `:21-25` (`Clause`), `:28-35` (`PolicyStore` fields), `:50-62` (`select_clauses`), `:64-68` (`_row`), `:71-81` (`load_policy`); `code/app/graph/nodes_intake.py:47-61`.
4. **Concepts to look up:** `frozenset`, `re.findall(r"[a-z]+", text.lower())`, set intersection `&`, `sorted(..., key=lambda ...)`, `@dataclass(frozen=True)`, `tuple`, `dict` lookup and `ValueError`.
5. **Concept questions before coding:**
   1. Why are core clauses always retrieved?
   2. Why do ties sort by clause id?
   3. Why keywords and not embeddings for this corpus?
   <details><summary>Answer key (tutor only)</summary>
   1. The payable maths needs them, so the verdict must be able to cite them (ADR-004).
   2. A stable order makes the tests deterministic and the audit repeatable.
   3. Twelve clauses (the fixture) or a few dozen (the design) need no vector store. Fewer moving parts means fewer things to fail offline (ADR-004).
   </details>
6. **Pseudocode:**
   1. `tokenize(text)`: lowercase words of letters only, minus stopwords, as a set.
   2. `select_clauses(query, top_k)`: take core clauses sorted by id. For each non-core clause, score = size of the intersection of query tokens and clause tokens. Keep only scores above 0. Sort by minus score, then clause id. Return core plus the top `top_k` scored clauses.
   3. `_row(policy_id)`: return the row or raise `ValueError("unknown policy: ...")`.
   4. `load_policy(path)`: read JSON, build `Clause` tuples with `core` as bool, build the policy dict keyed by `policy_id`, convert the class medians and limits to `Decimal`.
   5. `make_retrieve(deps)`: call `select_clauses` on the incident description, return rows with `clause_id` and `text`, and append an audit entry listing the ids.
7. **Learner writes:**
   - `STOPWORDS`, `tokenize`, `Clause`, `PolicyStore`, `load_policy` in `app/domain/policy.py`.
   - `make_retrieve` in `app/graph/nodes_intake.py`.
8. **Review checklist (tutor):**
   1. Core clauses are always in the result, whatever the query.
   2. `top_k` limits only the non-core matches.
   3. Zero-overlap clauses are excluded (the `score > 0` check).
   4. The sort key is `-score` then `clause_id`.
   5. The tokenizer lowercases before matching.
   6. The retrieved clause text is kept as data and never used as an instruction.
9. **Common mistakes:**
   1. `top_k` applied to the whole list, which drops core clauses. Check where the slice is taken.
   2. Missing `score > 0`, so unrelated clauses come back.
   3. Sorting by score only, so ties come back in an unstable order.
10. **Verify:** from the learner folder, `python -c "from pathlib import Path; from app.domain.policy import load_policy; print([c.clause_id for c in load_policy(Path('tests/fixtures/policy.json')).select_clauses('Front bumper damaged in a collision')])"`. Pass: exactly `['C-1.1', 'C-2.1', 'C-2.2', 'C-3.1', 'C-3.2', 'C-6.1']`. After Phase 6, run `pytest tests/test_citations_and_retrieval.py -k "core or keyword or top_k" -q`.
11. **Known reference issues:**
    - `tokenize` does no stemming, so "damage" and "damaged" do not match (ADR-004 consequence). The live recall check (not built) is the way to measure it.
    - `test_keyword_match_adds_accessory_exclusion_for_partial` depends on the single token "roof" (`code/tests/test_citations_and_retrieval.py:48-49`). Check that the learner understands why it passes.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why are core clauses always included? Points: the payable maths depends on them.
    2. What does `top_k` limit? Points: only the non-core matches.
    3. What does the tokenizer miss? Points: word forms such as "damage" and "damaged".
    </details>
13. **Done when:** the Verify print gives exactly the six core ids, and the learner can explain why the keyword test passes.

**Phase 2 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the Verify prints), *Read statically* (extraction and retrieval code) and *Untested* (the reference extract and retrieval tests until the Phase 6 import chain exists).
- **Senior interview questions:**
  1. Why does the parser, not the LLM, read the money?
   <details><summary>Hint (tutor only)</summary>Hint: determinism, cost, the audit.</details>
  2. What does keyword retrieval miss, and how would you measure it?
   <details><summary>Hint (tutor only)</summary>Hint: word forms; recall@5 against labelled clause ids (target 0.9 in DESIGN section 10).</details>
  3. How would you build the labelled set for recall?
   <details><summary>Hint (tutor only)</summary>Hint: 30 labelled claims by an adjuster, fictional in this repo.</details>
  4. What happens when two documents disagree?
   <details><summary>Hint (tutor only)</summary>Hint: `ExtractionError`, 422, claim `failed`, no decision.</details>
  Critique the learner's answers bluntly.

---

## Phase 3: Coverage check with citation validator (extra)

Delivers: the model access helper, the coverage prompt and JSON parser, the citation validator, and the coverage and citation nodes. Done when (PHASES.md): the four citation tests pass, and `test_bad_json_twice_routes_to_review` passes. The second test is in `test_graph_flow.py`, so it needs Phase 6.

### Stage 3.1: Model access, prompt and JSON parsing

1. **Goal:** `get_llm()` builds a `ChatAnthropic` from env and raises `ValueError` that names missing variables. `enquire_llm` returns the reply text and token count. `build_messages` keeps instructions in the system message and claim text in the user message. `parse_verdict` turns JSON text into `CoverageVerdict`.
2. **Files the learner creates or edits:** `app/core/llminfo.py`, `app/domain/coverage.py`, `app/graph/nodes_coverage.py` (the `_ask_model` function only; split out of `nodes_decision.py` on 28 Nov).
3. **Reference:** `code/app/core/llminfo.py:10-36` (`get_llm`; missing check 15-25; base URL strip 26-27; `ChatAnthropic` 28-36, `temperature=0` at 33), `:39-44` (`enquire_llm`); `code/app/domain/coverage.py:7-14` (prompts), `:17-32` (`build_messages`), `:35-37` (`parse_verdict`); `code/app/graph/nodes_coverage.py:18-25`.
4. **Concepts to look up:** `ChatAnthropic` keyword arguments `model`, `base_url`, `api_key`, `max_tokens`, `timeout`, `max_retries`; `str.removesuffix`; `SystemMessage`, `HumanMessage`; `BaseChatModel.invoke`; `usage_metadata`; `message.text`; `json.loads`; `json.dumps(sort_keys=True)`; `ValueError` from Pydantic.
5. **Concept questions before coding:**
   1. Why are the system and user messages separate?
   2. Why raise `ValueError` for missing config instead of returning a fallback reply?
   3. Why `ChatAnthropic` and not a raw HTTP call?
   <details><summary>Answer key (tutor only)</summary>
   1. Instructions stay in the system message, and claim text is data in the user message. The prompt tells the model to ignore instructions inside the claim (AGENTS rule; DESIGN section 8).
   2. A fallback reply hides a broken deploy. Fail fast (AGENTS rule).
   3. The repo rule: LLM calls go through LangChain integrations, never `httpx` or `requests`.
   </details>
6. **Pseudocode:**
   1. `get_llm(max_tokens=500)`: read three env names (`AZURE_HAIKU_ENDPOINT`, `AZURE_API_KEY`, `AZURE_HAIKU_MODEL_NAME`) with `os.environ.get` and strip them. Collect the names that are empty. If any, raise `ValueError` that lists the names only. Remove a trailing `/v1/messages` from the endpoint. Return `ChatAnthropic` with timeout 30 and `max_retries=2`.
   2. `enquire_llm(llm, system, user)`: invoke with a system and a human message. Read `usage_metadata` (it may be None). Sum input and output tokens. Return `(message.text, tokens)`.
   3. `build_messages(...)`: format clause lines, the facts as sorted JSON, and the description. Add the strict suffix when `strict` is true. Return `(system, user)`.
   4. `parse_verdict(text)`: `json.loads` on the stripped text, then `CoverageVerdict.model_validate`.
   5. `_ask_model(deps, state, strict)`: build the messages from state and call `enquire_llm` on `deps.llm`.
7. **Learner writes:**
   - `get_llm` and `enquire_llm` in `app/core/llminfo.py`.
   - `SYSTEM_PROMPT`, `STRICT_SUFFIX`, `build_messages`, `parse_verdict` in `app/domain/coverage.py`.
   - `_ask_model` in `app/graph/nodes_coverage.py`.
8. **Review checklist (tutor):**
   1. The `ValueError` message lists the missing variable names and never prints a value.
   2. There is no fallback reply anywhere.
   3. The claim description and facts appear only in the user message.
   4. The system prompt says to use only the listed clause ids and to ignore instructions in the claim.
   5. `enquire_llm` handles `usage_metadata` being None.
   6. The model is built only through `ChatAnthropic`.
9. **Common mistakes:**
   1. `os.environ["AZURE_API_KEY"]` raises `KeyError` with no clear message. Ask for the `ValueError` the AGENTS rule requires.
   2. The description placed in the system message. Check the `build_messages` return values.
   3. An exception message that includes the key. Check every `raise`.
10. **Verify:** from the learner folder, run `python -c "from app.domain.coverage import parse_verdict; print(parse_verdict('{\"verdict\":\"covered\",\"clause_ids\":[\"C-1.1\"],\"reason\":\"ok\"}'))"`. Pass: a `CoverageVerdict`. Then run `parse_verdict('{"verdict":"maybe"}')` and expect a `ValidationError`. For `get_llm`, run it in a shell with `AZURE_API_KEY` unset and expect a `ValueError` naming it (the learner sets the variable only in their own shell, never in chat).
11. **Known reference issues:**
    - No test covers the `get_llm` `ValueError` path, though PHASES.md Phase 3 names it. Ask the learner to write one with `monkeypatch.delenv`.
    - `base_url` handling for Azure AI Foundry is unverified (README "Verify on first install", `code/README.md:47`, `langchain_anthropic`).
    - `max_tokens=500` is set, while DESIGN section 11 budgets 300 output tokens. Consistent in practice; check the cost figure before quoting it.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Where does the claim text go, and why? Points: user message, as data; the prompt says to ignore instructions in it.
    2. What does `get_llm` do when config is missing? Points: `ValueError` naming the variables; never a fallback.
    3. Why `ChatAnthropic`? Points: the LangChain-only rule; the same code path runs with a fake model.
    </details>
13. **Done when:** the parse checks pass, the `get_llm` missing-name error is confirmed, and the learner has a note on how the `base_url` strip works.

### Stage 3.2: Citation validator and the coverage and citation nodes

1. **Goal:** `assert_cited` raises for an empty citation or any id outside the retrieved set. `coverage_check` tries once, retries once with a stricter prompt, then returns `unclear`. `check_citations` turns a bad citation into `unclear`.
2. **Files the learner creates or edits:** `app/domain/citations.py`, `app/graph/nodes_coverage.py` (`_verdict_or_unclear`, `make_coverage`, `check_citations`).
3. **Reference:** `code/app/domain/citations.py:6-21` (`CitationError` 6-7; `UnknownClauseError` 10-11; `assert_cited` 14-21); `code/app/graph/nodes_coverage.py:28-40` (`_verdict_or_unclear`), `:42-57` (`make_coverage`), `:59-75` (`check_citations`).
4. **Concepts to look up:** exception subclasses (`CitationError(ValueError)`, `UnknownClauseError(CitationError)`), set comprehension, `sorted`, `for strict in (False, True)`, `CoverageVerdict(...)` construction, `model_dump()`.
5. **Concept questions before coding:**
   1. Why is an empty citation an error and not a pass?
   2. Why is `check_citations` a separate node from `coverage_check`?
   3. Why does the retry use a stricter prompt, and what does it cost?
   <details><summary>Answer key (tutor only)</summary>
   1. A verdict with no clause has no basis that can be checked. ADR-003 fails closed.
   2. One job per node: the audit then shows which step changed the verdict.
   3. The stricter suffix fixes most bad JSON. The retry costs one more call and is counted in the budget (ADR-002, DESIGN section 11).
   </details>
6. **Pseudocode:**
   1. `assert_cited(cited, retrieved)`: turn `cited` into a list. If empty, raise `CitationError`. Build the sorted set of ids not in `retrieved`. If any, raise `UnknownClauseError` with that list.
   2. `_verdict_or_unclear(deps, state)`: for `strict` in false then true: ask the model, add the tokens to a running total, try `parse_verdict`, return the verdict and total on success. If both fail, return an `unclear` `CoverageVerdict` with a reason and the total.
   3. `make_coverage(deps)`: call `_verdict_or_unclear`, store `verdict.model_dump()`, append a `coverage_check` audit entry with the verdict and tokens.
   4. `check_citations(state, config)`: rebuild the verdict. If it is not `unclear`, build the retrieved id set from state and call `assert_cited`. On `CitationError`, replace the verdict with `unclear` and the reason `citation check failed`. Append a `check_citations` audit entry.
7. **Learner writes:**
   - `CitationError`, `UnknownClauseError`, `assert_cited` in `app/domain/citations.py`.
   - `_verdict_or_unclear`, `make_coverage`, `check_citations` in `app/graph/nodes_coverage.py`.
8. **Review checklist (tutor):**
   1. `assert_cited` uses set membership against the retrieved set.
   2. An empty citation raises.
   3. The unknown-id error lists the ids, sorted.
   4. The retry adds tokens from both calls.
   5. A bad citation never leaves the verdict as `covered`. Unknown ids are not silently dropped (ADR-003).
   6. `check_citations` skips the check for `unclear` verdicts and says so in its summary.
9. **Common mistakes:**
   1. `cited - retrieved` on a list. A list minus a set fails. Check the type of `cited` before the subtraction.
   2. Dropping the unknown id and keeping `covered` (ADR-003 rejects this). Check the branch.
   3. Summing tokens only for the successful call. Check the running total.
10. **Verify:** after the Phase 6 import chain exists, `pytest tests/test_citations_and_retrieval.py -k citation -q`. Pass: 4 passed (unknown id, unretrieved id, accepted ids, empty). Before that, hand check with `python -c "from app.domain.citations import assert_cited; assert_cited(['C-9.9'], {'C-1.1'})"` and expect `UnknownClauseError`.
11. **Known reference issues:**
    - `test_bad_json_twice_routes_to_review` and `test_uncited_or_unretrieved_clause_routes_to_review` are in `code/tests/test_graph_flow.py:107-115` and `:126-135`. They need the Phase 6 graph.
    - The `unclear` reason from a parse failure is written into `verdict.reason`, and the reviewer sees that reason (`code/app/graph/nodes_review.py:33`). Check that the text has no raw model output in it.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does `assert_cited` reject? Points: empty citations; ids not retrieved for this claim.
    2. What happens after two bad JSON replies? Points: `unclear`, then review; no decision is made.
    3. Why is the citation check a node of its own? Points: one job per node; the audit shows the change.
    </details>
13. **Done when:** the hand check raises `UnknownClauseError`, and the four citation tests pass once the chain exists.

**Phase 3 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (`parse_verdict` checks, the citation hand check), *Read statically* (`get_llm`, the retry loop) and *Untested* (the live model, the `get_llm` error test the learner has not written yet).
- **Senior interview questions:**
  1. How do you stop a hostile claim description from changing the verdict?
   <details><summary>Hint (tutor only)</summary>Hint: data in the user message; the citation check; name the offline test the learner should add with a hostile description.</details>
  2. Why JSON text parsed by Pydantic and not `with_structured_output`?
   <details><summary>Hint (tutor only)</summary>Hint: ADR-002; the fake model runs the same path.</details>
  3. What does a fail-closed citation check cost in review load, and how would you measure it?
   <details><summary>Hint (tutor only)</summary>Hint: review rate from live evals, ADR-003 consequence.</details>
  4. What does a fake model prove, and what does it not prove?
   <details><summary>Hint (tutor only)</summary>Hint: the code path; not model quality or cost.</details>
  Critique the learner's answers bluntly.

---

## Phase 4: Payable calculation (extra)

Delivers: all payable maths in `Decimal`, with rounding half up at each step, and the policy terms lookup. Done when (PHASES.md): the three exact payables are right (33300.00, 27900.00, 211500.00), and rounding is half up. The tests live in `test_money.py`, which imports helpers, so they need the Phase 6 chain. Until then, use the hand checks.

### Stage 4.1: Money core

1. **Goal:** `to_cents`, `PolicyTerms`, `PayableBreakdown` and `calculate_payable` produce each step as an exact two-decimal `Decimal`.
2. **Files the learner creates or edits:** `app/domain/money.py` (complete the file started in Stage 2.1).
3. **Reference:** `code/app/domain/money.py:6-13` (`CENT`, `to_cents`), `:16-22` (`PolicyTerms`), `:25-43` (`PayableBreakdown`, `as_strings`), `:46-70` (`calculate_payable`; depreciation percent 54-57, depreciation 58, net loss 59, after deductible 60, co-pay 61, payable 62-69).
4. **Concepts to look up:** `Decimal.quantize`, `ROUND_HALF_UP`, `Decimal("0.00")`, `min`, `max`, `@dataclass(frozen=True)`, `Decimal` versus `float` (`Decimal(0.1)` keeps the float's error).
5. **Concept questions before coding:**
   1. Why round after each step and not once at the end?
   2. What does `Decimal(0.1)` give, and why do we avoid it?
   3. Why is the depreciation capped with `min`, and why is the deductible floored at zero?
   <details><summary>Answer key (tutor only)</summary>
   1. Each step is a number the reviewer can check by hand, and the audit shows it.
   2. It gives the binary float's long decimal tail, not 0.1. Build from a string.
   3. The cap is a policy rule (40 percent). A loss smaller than the deductible pays zero, never a negative amount (`code/tests/test_money.py:96-104`).
   </details>
6. **Pseudocode:**
   1. `to_cents(value)`: quantize to `CENT` with `ROUND_HALF_UP`.
   2. `calculate_payable(parts_covered, labour, vehicle_age_years, terms)`:
      1. depreciation percent = the smaller of (years times the per-year percent) and the cap;
      2. depreciation = parts times the percent divided by 100, rounded;
      3. net loss = parts minus depreciation plus labour, rounded;
      4. after deductible = the larger of zero and (net loss minus deductible), rounded;
      5. co-pay = after deductible times the co-pay percent divided by 100, rounded;
      6. payable = the smaller of (after deductible minus co-pay) and the sum insured, rounded.
   3. Return a `PayableBreakdown` with each step.
   4. `as_strings()` returns the steps as strings for the state.
7. **Learner writes:** `CENT`, `to_cents`, `PolicyTerms`, `PayableBreakdown` with `as_strings`, and `calculate_payable`, all in `app/domain/money.py`.
8. **Review checklist (tutor):**
   1. Every step is rounded with `to_cents`.
   2. The deductible result is floored at zero.
   3. The sum insured cap is the last step.
   4. The depreciation cap uses `min`.
   5. No float literal appears in the file.
   6. `as_strings` returns strings only.
9. **Common mistakes:**
   1. Builtin `round()` on `Decimal`. Its default is half even, so `round(Decimal('0.005'), 2)` gives `0.00`. Check for `round(`.
   2. Co-pay taken before the deductible. Check the order against the pseudocode.
   3. A float in a percent, for example `10 / 100.0`. Check the literals.
10. **Verify:** from the learner folder, `python -c "from decimal import Decimal; from app.domain.money import to_cents; print(to_cents(Decimal('0.005')))"`. Pass: `0.01`. After Phase 6, `pytest tests/test_money.py -q` (7 tests) passes.
11. **Known reference issues:** none in the README. The reference `dep_percent` is not rounded, which is fine because only money steps are rounded.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why half up and not half even? Points: 0.005 becomes 0.01 with half up; the insurer rule.
    2. Why round each step? Points: checkable steps; audit.
    3. What does the deductible floor prevent? Points: a negative payable.
    </details>
13. **Done when:** the hand check prints `0.01`, and the learner has worked the three fixture payables on paper.

### Stage 4.2: Terms from the policy and the payable node

1. **Goal:** the policy store returns `PolicyTerms` and the start date for a policy id. The payable node uses the facts only for a covered verdict, pays zero otherwise, and records the excluded total.
2. **Files the learner creates or edits:** `app/domain/policy.py` (`terms_for`, `start_for`, `_row` added), `app/graph/nodes_decision.py` (`make_payable`).
3. **Reference:** `code/app/domain/policy.py:37-48` (`terms_for`, `start_for`), `:64-68` (`_row`); `code/app/graph/nodes_decision.py:17-43` (`make_payable`).
4. **Concepts to look up:** `Decimal(str)`, `dict` lookup and `ValueError`, `money.ZERO`, `PayableBreakdown.as_strings`, state keys `payable`, `breakdown`, `excluded_total`.
5. **Concept questions before coding:**
   1. Why does an uncovered claim get a zero payable, and what still gets recorded?
   2. Why does the node read facts and not ask the LLM for an amount?
   3. Where is an unknown policy caught, and what error does it raise?
   <details><summary>Answer key (tutor only)</summary>
   1. Zero because nothing is payable on a rejected or unclear verdict. The excluded total is still recorded, because the reviewer needs it.
   2. Money is never LLM output (DESIGN D3).
   3. `_row` raises `ValueError`. Intake already checks the policy, so this is a second check (`code/app/graph/nodes_intake.py:17`).
   </details>
6. **Pseudocode:**
   1. `terms_for(policy_id)`: fetch the row, build `PolicyTerms` from its string fields as `Decimal`.
   2. `start_for(policy_id)`: parse the `start_date` string as a date.
   3. `make_payable(deps)` returns `calculate_payable(state, config)`: if the verdict is `covered`, run `money.calculate_payable` with the facts and the terms, and take the breakdown strings. Otherwise set payable to `money.ZERO` and breakdown to an empty dict.
   4. Return payable as a string, the breakdown, `excluded_total` from facts, and an audit entry with the payable text.
7. **Learner writes:** `terms_for`, `start_for` and `_row` in `app/domain/policy.py`; `make_payable` in `app/graph/nodes_decision.py`.
8. **Review checklist (tutor):**
   1. Money inputs are built with `Decimal(facts[...])`, never `float`.
   2. The calculation runs only when the verdict is `covered`.
   3. A zero payable is `money.ZERO`, not an integer.
   4. `excluded_total` is copied from facts into state.
   5. Unknown policies raise `ValueError`.
   6. The state holds strings only.
9. **Common mistakes:**
   1. Running the calculation for an `unclear` verdict. Check the `if`.
   2. Using the claimed amount as the payable. The claimed amount is not the payable. Check where `payable` comes from.
   3. Storing a `Decimal` in state. Check the dict values.
10. **Verify:** from the learner folder, `python -c "from pathlib import Path; from app.domain.policy import load_policy; print(load_policy(Path('tests/fixtures/policy.json')).terms_for('MP-1001').deductible)"`. Pass: `5000.00`. After Phase 6, `pytest tests/test_money.py -q` passes all 7.
11. **Known reference issues:** the threshold `auto_approve_limit` is 50000 in fictional currency. Who sets it is a business decision (DESIGN section 12 item 1, README open item 1). Say so when the learner reaches Stage 5.2.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What is the payable for a rejected claim, and why? Points: zero; excluded total still recorded.
    2. Where do the money inputs come from? Points: facts parsed from documents, never the LLM.
    3. What does an unknown policy raise? Points: `ValueError`, caught at intake.
    </details>
13. **Done when:** the terms hand check prints `5000.00`, and the three fixture payables match the working once the chain exists.

**Phase 4 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (`to_cents` and `terms_for` hand checks), *Read statically* (`calculate_payable` order and the node), and *Untested* (the seven `test_money.py` tests until the chain exists).
- **Senior interview questions:**
  1. Why is the payable never LLM output?
   <details><summary>Hint (tutor only)</summary>Hint: D3; the LLM picks clauses and a verdict only.</details>
  2. What is the difference between ROUND_HALF_UP and banker's rounding, and why does it matter here?
   <details><summary>Hint (tutor only)</summary>Hint: 0.005.</details>
  3. Why round at each step?
   <details><summary>Hint (tutor only)</summary>Hint: each figure is checkable; the audit.</details>
  4. How do you test money at the boundaries?
   <details><summary>Hint (tutor only)</summary>Hint: the deductible larger than the loss; the sum insured cap; the depreciation cap.</details>
  Critique the learner's answers bluntly.

---

## Phase 5: Fraud rules and decision routing (extra)

Delivers: three pure fraud rules plus the before-start check, the decision routing, and the payload hash. Done when (PHASES.md): the fraud tests pass, and `test_clear_claims_raise_no_flags` passes. Note the gap under Stage 5.2.

### Stage 5.1: Pure fraud rules

1. **Goal:** `fraud_flags` returns the names of the rules that fired: before start, new policy (within 30 days), amount above 3 times the class median, and duplicate within the same user's claims.
2. **Files the learner creates or edits:** `app/domain/fraud.py`.
3. **Reference:** `code/app/domain/fraud.py:6-9` (flag names), `:12-14` (`is_new_policy_claim`), `:17-18` (`is_over_median`), `:21-27` (`is_duplicate`), `:30-51` (`fraud_flags`; before start 43-44, median 47-48, duplicate 49-50).
4. **Concepts to look up:** `date.fromisoformat`, `timedelta` (`.days`), `Decimal` comparison, `any()` with a generator, strict `>` versus `>=`, `elif` chains.
5. **Concept questions before coding:**
   1. Does the new-policy window include day 0 and day 30?
   2. Is the median rule `>` or `>=`, and what does the test say?
   3. Why is the duplicate check given a list of one user's prior claims?
   <details><summary>Answer key (tutor only)</summary>
   1. Both ends count (`0 <= days <= days_limit`; `code/tests/test_fraud.py:35-39`).
   2. Strictly above. Equal to three times the median does not fire (`code/tests/test_fraud.py:49-54`).
   3. The duplicate rule is per user for now (DESIGN section 12 item 6). Cross-user duplicates need a privileged query.
   </details>
6. **Pseudocode:**
   1. `is_new_policy_claim(incident, start, days)`: true when the day difference is from 0 to `days`, inclusive.
   2. `is_over_median(claimed, median, multiple)`: true when claimed is greater than median times multiple.
   3. `is_duplicate(claim, prior)`: true when policy id, incident date and `Decimal` amount all match.
   4. `fraud_flags(...)`: parse the incident date and claimed amount. If the incident is before the start, add the before-start flag. Else if it is a new-policy claim, add the new-policy flag. If over the median, add the median flag. If any prior claim is a duplicate, add the duplicate flag. Return the list.
7. **Learner writes:** the four flag constants, `is_new_policy_claim`, `is_over_median`, `is_duplicate`, `fraud_flags`, in `app/domain/fraud.py`.
8. **Review checklist (tutor):**
   1. The before-start and new-policy checks are an `if`/`elif` pair, so an incident before the start raises only the before-start flag.
   2. The median check is strictly greater than.
   3. Amounts are compared as `Decimal`, never as strings.
   4. Dates are compared as dates.
   5. The function makes no database call and reads no env var.
   6. The flags come back in a fixed order: new policy, then median.
9. **Common mistakes:**
   1. `>=` on the median. Check the operator against the test at lines 49-54.
   2. Comparing `"50000.00"` with `"50000"` as strings. Check that `Decimal(...)` wraps both sides.
   3. Two separate `if`s for before-start and new-policy. The test at `code/tests/test_fraud.py:42-46` fails. Check the branch.
10. **Verify:** after the Phase 6 chain exists, `pytest tests/test_fraud.py -q`. Pass: 7 passed. Before that, hand check `python -c "from datetime import date; from app.domain.fraud import is_new_policy_claim; print(is_new_policy_claim(date(2026,10,31), date(2026,10,1), 30))"` and expect `True`.
11. **Known reference issues:** the median is one fixed number for one class (`class_medians`), not claims history (DESIGN section 12 item 2, README open item for the fraud median). Duplicates are checked per user only (DESIGN section 12 item 6).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does the before-start branch skip the new-policy flag? Points: it is an `elif`; the test asserts it.
    2. Why strictly above for the median? Points: the test at 49-54.
    3. Why are fraud rules pure functions? Points: testable with dates and amounts; no database; no LLM.
    </details>
13. **Done when:** the hand check prints `True`, and the learner can name which of the seven tests covers each rule.

### Stage 5.2: Decision routing and the payload hash

1. **Goal:** `choose_decision` returns `auto_approve`, `reject` or `review`. `decision_hash` gives a SHA-256 over the decision shown. The fraud node excludes the claim itself from its prior list. The decide node writes the decision and the hash.
2. **Files the learner creates or edits:** `app/domain/decision.py`, `app/graph/nodes_decision.py` (`make_fraud`, `make_decide`).
3. **Reference:** `code/app/domain/decision.py:12-27` (`choose_decision`), `:30-47` (`decision_hash`); `code/app/graph/nodes_decision.py:45-72` (`make_fraud`; prior list 48-52, self-exclusion at 51), `:74-104` (`make_decide`).
4. **Concepts to look up:** `hashlib.sha256`, `json.dumps(..., sort_keys=True, separators=(",", ":"))`, `.encode("utf-8")`, `hexdigest`, `sorted` on lists, `hmac.compare_digest` (Phase 6).
5. **Concept questions before coding:**
   1. Why sort the lists inside the hash body?
   2. Why does a `not_covered` verdict route to `reject`, and an `unclear` verdict to `review`?
   3. What happens to a claim that is fraud-free and covered but over the limit?
   <details><summary>Answer key (tutor only)</summary>
   1. The same decision must hash the same way every time. Sorting makes order irrelevant.
   2. `not_covered` is a decision that always goes to a human under DESIGN F9. `unclear` has no basis, so it goes to review.
   3. It routes to `review` (`code/app/domain/decision.py:25-26`). Auto-approve needs every check to be clean.
   </details>
6. **Pseudocode:**
   1. `choose_decision`: if verdict is `not_covered`, return reject. If not `covered`, return review. If any fraud flag, excluded total above zero, or payable above the limit, return review. Otherwise return auto_approve.
   2. `decision_hash`: build a dict with claim id, decision, payable string, sorted flags and sorted clause ids. Serialise with sorted keys and compact separators. Return the SHA-256 hex digest.
   3. `make_fraud`: build the prior list from the user's rows, excluding the row whose claim id is this claim's id. Call `fraud_flags` with the start date, median, new-policy window, multiple and prior list.
   4. `make_decide`: validate the verdict, call `choose_decision` with the payable and excluded total as `Decimal`, compute the hash, and return decision, hash and an audit entry.
7. **Learner writes:** `choose_decision` and `decision_hash` in `app/domain/decision.py`; `make_fraud` and `make_decide` in `app/graph/nodes_decision.py`.
8. **Review checklist (tutor):**
   1. Routing order: not covered gives reject; anything but covered gives review; fraud, excluded or over-limit gives review; only then auto_approve.
   2. The hash body includes sorted flags and sorted clause ids.
   3. The payable enters the hash as the string from state, not a `Decimal`.
   4. The prior list excludes the current claim id.
   5. The decide node passes `Decimal` values to `choose_decision`.
9. **Common mistakes:**
   1. No self-exclusion. Every claim then matches itself as a duplicate and goes to review. This is the most damaging bug in the stage. Check the filter in `make_fraud`.
   2. `payable > auto_limit` written as `>=`. The limit is "at or below" for auto-approve, so the check is `>`. Check the operator.
   3. A hash that skips the payable or the decision. Check the body dict.
10. **Verify:** write `tests/test_decision.py` (learner-written) with three checks: covered with payable 33300 and no flags gives `auto_approve`; the same with one flag gives `review`; a `not_covered` verdict gives `reject`. Run `pytest tests/test_decision.py -q`. Pass: 3 passed. Then add a check that the self-excluded duplicate case does not flag.
11. **Known reference issues:**
    - The reference has no direct test for `choose_decision` or `decision_hash`. PHASES.md Phase 5 does not list them. Ask the learner to add them (Verify above).
    - `decision_hash` does not bind `reason` or `excluded_total`, but the reviewer is shown `reason` (`code/app/graph/nodes_review.py:33`). The reviewer's approval therefore covers the decision and payable, not the reason text. Decide with the learner whether to add the reason to the hash, and record the decision in an ADR.
    - The duplicate rule is per user (`code/app/graph/nodes_decision.py:48-52`, DESIGN section 12 item 6).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What routes a covered, clean, under-limit claim to auto-approve? Points: all checks clean; `choose_decision` order.
    2. Why must the prior list exclude the claim itself? Points: otherwise self-duplicate.
    3. What does the payload hash bind? Points: claim id, decision, payable, flags, clause ids; not the reason.
    </details>
13. **Done when:** the three decision checks pass, the self-exclusion case is tested, and the learner has written the reason-binding decision in their notes.

**Phase 5 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the seven fraud tests once the chain exists; the learner's decision tests), *Read statically* (`make_fraud` self-exclusion, routing order) and *Untested* (the reason-binding question, which is open).
- **Senior interview questions:**
  1. Why are the fraud rules pure functions, and what does that buy you?
   <details><summary>Hint (tutor only)</summary>Hint: testable with dates; no DB; no LLM.</details>
  2. What does a false positive cost, and who pays?
   <details><summary>Hint (tutor only)</summary>Hint: reviewer time; DESIGN section 1.</details>
  3. Why do auto-approve need two independent checks?
   <details><summary>Hint (tutor only)</summary>Hint: D8; LLM verdict and deterministic rules.</details>
  4. What bug does a missing self-exclusion cause, and how would a test catch it?
   <details><summary>Hint (tutor only)</summary>Hint: every claim becomes a duplicate of itself; a test with one claim in the store.</details>
  Critique the learner's answers bluntly.

---

## Phase 6: LangGraph flow and reviewer gate

Delivers: the 10-node graph with one conditional edge after `decide`, and the reviewer interrupt with the owner refusal and the payload-hash check. Done when (PHASES.md): the rejection gate, the resume finish, the new graph over the same checkpointer, the wrong-hash refusal and the graph-level owner refusal all pass. The approval limit of header-based roles is taught in Stage 7.1.

### Stage 6.1: State, dependencies and the linear pipeline

1. **Goal:** `build_claim_graph(deps, checkpointer)` compiles a `StateGraph` with ten nodes. Eight run in a line from `START`. `decide` branches: a clean auto-approve goes to `finish`, anything else to `reviewer_interrupt`, which then goes to `finish` and `END`.
2. **Files the learner creates or edits:** `app/graph/build.py`. Check `state.py`, `deps.py`, `nodes_intake.py`, `nodes_decision.py` against Phases 1 to 5.
3. **Reference:** `code/app/graph/build.py:20-29` (`PIPELINE`), `:32-34` (`route_after_decide`), `:37-56` (`build_claim_graph`; edges 50-55).
4. **Concepts to look up:** `StateGraph(ClaimState)`, `add_node`, `add_edge`, `add_conditional_edges`, `START`, `END`, `compile(checkpointer=...)`, `Literal[...]` return type, `InMemorySaver` (`langgraph.checkpoint.memory`), `graph.invoke(input, config)`.
5. **Concept questions before coding:**
   1. Why can a clean auto-approve skip the reviewer, but a reject or review cannot?
   2. Why does the graph need a checkpointer?
   3. Why are the nodes built by factories such as `make_intake(deps)`?
   <details><summary>Answer key (tutor only)</summary>
   1. DESIGN F8 and F9. `route_after_decide` is the only place that decides it (`code/app/graph/build.py:32-34`).
   2. `interrupt()` pauses the graph and saves its state. Without a checkpointer, the pause cannot be resumed.
   3. Closures take `deps` once, so tests pass a fake model and an in-memory repo without touching the nodes.
   </details>
6. **Pseudocode:**
   1. `PIPELINE` lists the eight linear node names in order.
   2. `route_after_decide(state)` returns `finish` when the decision is `auto_approve`, else `reviewer_interrupt`. Its return type is a `Literal`.
   3. `build_claim_graph(deps, checkpointer)`: create `StateGraph(ClaimState)`; add each node (factories get `deps`); add an edge from `START` to the first node; chain the pipeline with a loop over pairs; add the conditional edges from `decide`; add an edge from `reviewer_interrupt` to `finish`; add an edge from `finish` to `END`; return `compile(checkpointer=checkpointer)`.
7. **Learner writes:** `PIPELINE`, `route_after_decide`, `build_claim_graph` in `app/graph/build.py`.
8. **Review checklist (tutor):**
   1. There is exactly one conditional edge, after `decide`.
   2. Every name in `add_node` matches the names used in the edges.
   3. The checkpointer is passed to `compile`.
   4. The route function returns only the two names.
   5. No node reads an env var.
9. **Common mistakes:**
   1. A typo in an edge name fails at compile time with a `ValueError` naming the node. Read the error.
   2. The route returns the wrong string. Check the `if`.
   3. `compile()` without `checkpointer=`. Then the interrupt cannot pause. Check the last line.
10. **Verify:** after the Phase 6 chain exists, `pytest tests/test_graph_flow.py::test_clear_approve_audit_has_one_entry_per_node -q`. Pass: 1 passed. The audit steps must be, in order: intake, extract_documents, retrieve_clauses, coverage_check, check_citations, calculate_payable, check_fraud, decide, finish.
11. **Known reference issues:** the graph's checkpointer is `SqliteSaver` on the claims file since the fix pass (`code/app/main.py:40-47`, ADR-007). The restart test is a same-machine simulation; a real process restart is a live step.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Which decisions skip the reviewer? Points: clean auto-approve only.
    2. What does the checkpointer give you? Points: pause and resume state.
    3. Why factories? Points: dependency injection; tests swap the model.
    </details>
13. **Done when:** the audit test passes, or the learner's hand-run of `build_claim_graph(...)` compiles without error.

### Stage 6.2: Reviewer interrupt, finish and the gate

1. **Goal:** the reviewer interrupt validates the resume with `ReviewerAction`, refuses the owner, compares the payload hash with `hmac.compare_digest`, and only then continues. `finish` writes the final status to the owner's row.
2. **Files the learner creates or edits:** `app/graph/nodes_review.py`.
3. **Reference:** `code/app/graph/nodes_review.py:21-22` (`PayloadMismatchError`), `:25-26` (`OwnerReviewError`), `:29-30` (`PolicyFailedApprovalError`, added 28 Nov), `:33-62` (`reviewer_interrupt`; the interrupt at 44, owner check 47-48, hash check 49-50, policy guard 51-52), `:64-` (`make_finish`).
4. **Concepts to look up:** `langgraph.types.interrupt`, `langgraph.types.Command(resume=...)`, `hmac.compare_digest`, node re-run on resume, `PermissionError` subclasses, `RuntimeError`.
5. **Concept questions before coding:**
   1. Why can no status write sit above `interrupt()`?
   2. What value does `interrupt()` return on resume?
   3. What does the owner check in the graph protect, and what does it not protect?
   <details><summary>Answer key (tutor only)</summary>
   1. The node re-runs from the top on resume, so the write would happen twice.
   2. The value passed in `Command(resume=...)`. The reference passes `body.model_dump()`.
   3. It stops the owner's own id from approving. It does not stop a caller who sends a different id. The actor id is only as trustworthy as the caller's identity. Stage 7.1 covers this.
   </details>
6. **Pseudocode:**
   1. Build the `shown` dict from state: claim id, decision, payable, flags, clause ids, reason and payload hash.
   2. Call `interrupt(shown)` and store the return value.
   3. Validate the return value with `ReviewerAction`.
   4. Get the actor id from the config. If it equals `owner_id`, raise `OwnerReviewError`.
   5. Compare the action's hash with the state's hash using `hmac.compare_digest`. If different, raise `PayloadMismatchError`.
   6. Return the reviewer action and an audit entry naming the actor.
   7. `make_finish`: if the decision is `auto_approve`, status is `auto_approved` with the payable. Else if the reviewer approved, status is `approved` with the payable. Else status is `rejected` with `0.00`. Write status, decision and payable to the owner's row. If the update returns False, raise `RuntimeError`.
7. **Learner writes:** `PayloadMismatchError`, `OwnerReviewError`, `reviewer_interrupt`, `make_finish` in `app/graph/nodes_review.py`.
8. **Review checklist (tutor):**
   1. No write, log or repo call sits above `interrupt()`.
   2. The hash comparison uses `hmac.compare_digest`, not `==`.
   3. The owner check uses `owner_id` from state.
   4. `finish` writes to `owner_id`, not to the actor id.
   5. The status mapping covers all three paths.
   6. Both error classes subclass the right base (`ValueError`, `PermissionError`).
9. **Common mistakes:**
   1. Writing a status above the interrupt. It replays on resume. Check the function's first lines.
   2. `==` on the hash. Check for `compare_digest`.
   3. `finish` writing with the reviewer's id. The owner's row is not found, and `RuntimeError` is raised. Check the `update` call.
10. **Verify:** after the Phase 6 chain exists, `pytest tests/test_graph_flow.py -q`. Pass: 14 passed (4 parametrised fixture paths and 10 other tests).
11. **Known reference issues:**
    - `code/app/graph/nodes_review.py:59-62`: a `reject` decision (not covered) that a reviewer approves ends as `approved` with payable `0.00`. This may be wrong. Ask the learner what "approve" should mean for a not-covered claim, and record the answer in an ADR before changing the code.
    - The owner check reads the actor id from config (`code/app/graph/nodes_review.py:38`). That id comes from the request header, so it is forgeable. Stage 7.1 covers the limit and the token fix.
    - A claim left in `resuming` after a crash between `begin_resume` and the graph call has no retry path (`code/app/api/claims.py:93-96`). Stage 7.3 covers it.
    - `decision_hash` does not bind `reason` (Stage 5.2).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What happens if a status write sits above `interrupt()`? Points: it runs again on resume.
    2. Why `compare_digest`? Points: constant-time comparison; no timing leak.
    3. Whose row does `finish` write, and why? Points: the owner's; the reviewer is only the actor.
    </details>
13. **Done when:** `pytest tests/test_graph_flow.py -q` gives 14 passed, and the learner has written the answer to the not-covered-approve question.

**Phase 6 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the 14 graph tests, once the chain exists), *Read statically* (the gate order), and *Untested* (a real process restart; the checkpointer is SQLite, ADR-007).
- **Senior interview questions:**
  1. What happens if a side effect sits above `interrupt()`?
   <details><summary>Hint (tutor only)</summary>Hint: replay on resume; name the line the reference avoids.</details>
  2. How does a resume reach a different instance?
   <details><summary>Hint (tutor only)</summary>Hint: SQLite checkpointer here (ADR-007); PostgreSQL in production; ADR-001.</details>
  3. Why `compare_digest` for the hash, and what does it prevent?
   <details><summary>Hint (tutor only)</summary>Hint: timing; the reviewer approves exactly what was shown.</details>
  4. Where should the owner check sit, and why in two places?
   <details><summary>Hint (tutor only)</summary>Hint: API and graph; defence in depth; name what neither layer proves about identity.</details>
  Critique the learner's answers bluntly.

---

## Phase 7: API and tenant isolation

Delivers: the header-based identity dependencies, the store with a per-user filter, the create and read routes, the resume route, and the app factory. Done when (PHASES.md): the user A/B 404, the non-reviewer 403, the owner 403 with and without the role, the reviewer 200, the 401 for a bad header, the double-resume 409, and the body user id 422 all pass. The approval limit is taught here and is required.

### Stage 7.1: Identity headers and the approval limit

> **Superseded on 28 Nov 2026.** The reference no longer reads `X-User-Id` or `X-User-Roles`. Identity comes from a signed bearer token (ADR-009, Stage F8.1). Keep this stage as history: it is the limit that F8.1 fixes, and the learner should still be able to explain why the header version was unsafe.

1. **Goal:** `get_current_user` requires a UUID in `X-User-Id` (401 otherwise). `get_current_roles` reads `X-User-Roles`. `require_reviewer` gives 403 without the reviewer role, and runs before any claim lookup. The learner can state the approval limit and sketch the token fix.
2. **Files the learner creates or edits:** `app/auth.py`, and `tests/test_auth_limit.py` (learner-written, documents the limit).
3. **Reference (pre-F8 header version, superseded; the current signed-token code is `code/app/auth.py:84-99`):** `code/app/auth.py:1-5` (module docstring; the limit), `:12` (`REVIEWER_ROLE`), `:15-22` (`get_current_user`), `:25-27` (`get_current_roles`), `:30-37` (`require_reviewer`); `code/tests/test_api.py:24-30` (the header helpers), `:117-121` (401 test).
4. **Concepts to look up:** `typing.Annotated[str | None, Header()]`, FastAPI `Depends`, FastAPI header-name mapping (`x_user_id` becomes `X-User-Id`), `uuid.UUID(...)` and `ValueError`, `HTTPException`, `frozenset`. For the token fix, look up `fastapi.security.HTTPBearer`, `PyJWT` (`jwt.decode`, `jwt.PyJWKClient`, `jwt.PyJWTError`), the `aud`, `iss`, `exp` and `sub` claims, and Entra ID app roles (the `roles` claim).
5. **Concept questions before coding:**
   1. Why must the role check run before the claim lookup?
   2. Why does owning a claim grant no role?
   3. Using only these two headers, what can a claimant do to approve their own claim?
   <details><summary>Answer key (tutor only)</summary>
   1. A non-reviewer gets 403 for any id, so the response never reveals whether the claim exists (`code/tests/test_api.py:59-61`).
   2. Separation of duties. Ownership and approval are different powers.
   3. Send `X-User-Id` set to a second UUID they make up, plus `X-User-Roles: reviewer`. The owner check compares only that string. The payload hash is in the owner's own GET response. See the walkthrough below.
   </details>
6. **Pseudocode, current header version:**
   1. `get_current_user(x_user_id)`: if missing, 401. Parse as UUID; if that fails, 401. Return the UUID.
   2. `get_current_roles(x_user_roles)`: split on commas, strip spaces, drop empties, return a frozenset.
   3. `require_reviewer(user_id, roles)`: `user_id` depends on `get_current_user` and `roles` on `get_current_roles`. If `reviewer` is not in roles, 403. Return the user id.
   4. Docstring: say the headers are not authentication (`code/app/auth.py:3-4`).
   **The approval limit (teach this explicitly).** Walk the learner through this path on paper first, then write the test in Learner writes.
   1. The owner creates a claim with `X-User-Id` = A.
   2. The owner reads the claim with A. The response includes `review.payload_hash` (`code/app/api/claims.py:61-71`), the hash the reviewer must echo.
   3. The owner sends `POST .../resume` with `X-User-Id` = B, a UUID they made up, and `X-User-Roles: reviewer`, plus the hash from step 2.
   4. The API compares the owner (A) with the actor (B) at `code/app/api/claims.py:87-88`. They differ, so it passes.
   5. The hash check at `code/app/api/claims.py:90-92` passes, because the hash is the right one.
   6. The graph compares its actor (B) with `owner_id` (A) at `code/app/graph/nodes_review.py:38-40`. They differ, so it passes.
   7. The claim is approved. The owner approved their own claim.
   8. Why the hash does not help: it binds the decision shown, not who approved it. A forged id still gets a valid hash.
   9. What the current code does protect: the owner's own real id. The reference README says so (`code/README.md:74`), and DESIGN section 12 items 5 and 9 record it as a limit.
   **The token fix (not in the reference; design it first, then record it in an ADR).**
   1. The caller signs in with the identity provider (Entra ID in production) and sends `Authorization: Bearer <token>`.
   2. The server reads only that header. It does not read `X-User-Id` or `X-User-Roles` for identity or roles.
   3. Verify the token with `jwt.decode` using the provider's public keys (`jwt.PyJWKClient` fetches them from the JWKS URL), `algorithms=["RS256"]`, the expected `audience` and `issuer`, and checks `exp`.
   4. On `jwt.PyJWTError`, return 401.
   5. Take `sub` as the user id (parsed as UUID) and the app role `reviewer` from the `roles` claim.
   6. Tests: generate an RSA key pair inside the test, sign tokens with it, and never commit a private key. Cover: a valid token with the reviewer role passes; the same token without the role gets 403; an expired token gets 401; the owner's token gets 403 on their own claim; a forged second id in headers is ignored.
   7. Record the decision in `docs/adr/ADR-005-*.md` (ADR-005 does not exist in the reference). Do not build this before the header version passes Stage 7.2 and 7.3.
7. **Learner writes:**
   - `app/auth.py`: `REVIEWER_ROLE`, `get_current_user`, `get_current_roles`, `require_reviewer`, with the docstring.
   - `tests/test_auth_limit.py`: one test named `test_owner_with_a_second_id_and_reviewer_role_can_resume_own_claim`. It asserts the forged resume returns 200. This documents the gap. When the token fix lands, the learner flips the assertion to 401.
8. **Review checklist (tutor):**
    1. `get_current_user` returns 401 for a missing or non-UUID value.
    2. `require_reviewer` depends on `get_current_user`, so a missing id gives 401, not 403.
    3. The roles parser strips spaces and drops empty items.
    4. No default role is granted.
    5. The docstring says the headers are not authentication.
    6. The forged-id test asserts the current behaviour and says why in a comment.
9. **Common mistakes:**
    1. A default of `reviewer` in the roles header. Anyone gets the role. Check the default value.
    2. A parameter named `user_id` maps to the header `user-id`, not `X-User-Id`. Check the parameter name.
    3. Accepting any string as the user id. Check the UUID parse.
10. **Verify (superseded 28 Nov):** the header test was replaced by `tests/test_auth_tokens.py` (see Stage F8.1). `pytest tests/test_auth_limit.py` no longer exists.
11. **Known reference issues:**
    - Both headers are forgeable (`code/README.md:72`, open item 4; DESIGN section 12 item 9).
    - Roles are case-sensitive: `Reviewer` does not match `reviewer`. The reference has no test for this.
    - The reference has no test for a forged second id, which is the limit above.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is a header not authentication? Points: any caller can send any value; no signature.
    2. What does the token fix check that the header does not? Points: signature, issuer, audience, expiry, and a role the identity provider issued.
    3. Why does the owner check fail to stop a forged id? Points: it compares a string the caller chose.
    </details>
13. **Done when:** the 401 test passes, the limit test passes and shows the forged resume succeeds, and the learner has a one-paragraph token-fix plan.

### Stage 7.2: Store, create and read routes, and the app factory

1. **Goal:** `ClaimRepository` filters every call by `user_id` except the reviewer lookup. `POST /claims` creates a claim and runs the graph. `GET /claims/{id}` returns 404 for another user's claim. The body cannot set `user_id`. `create_app` wires the dependencies without reading env at import time.
2. **Files the learner creates or edits:** `app/store.py`, `app/api/claims.py` (`_config`, `_out`, `create_claim`, `get_claim`, `_review_view`), `app/main.py`.
3. **Reference:** `code/app/store.py:12-22` (`SCHEMA`), `:24-33` (class, `__init__` with SQLite connection and lock), `:35-40` (`_row`), `:42-48` (`create`), `:50-56` (`get_for_user`), `:58-62` (`get_for_reviewer`), `:64-67` (`list_for_user`), `:69-77` (`begin_resume`), `:79-93` (`update`, fields allow-list); `code/app/api/claims.py:16-26` (router, `_config`, `_out`), `:29-47` (`create_claim`), `:50-58` (`get_claim`), `:61-71` (`_review_view`); `code/app/main.py:26-64` (`create_app`; token secret 38-40 and `app.state.token_secret` at 55; db path 43-44 in the current file; `SqliteSaver` graph at 57; router at 58).
4. **Concepts to look up:** `threading.Lock` used with `with`, `dict(row)` copies, FastAPI `APIRouter`, `response_model`, `status_code=201`, `Request.app.state`, `raise ... from None`, `TestClient`, `ClaimDetail(**...)`.
5. **Concept questions before coding:**
   1. Why 404 and not 403 for another user's read?
   2. Why return a copy of the row from the store?
   3. Why does `create_claim` mark the row `failed` and return 422 or 503, instead of letting the exception escape?
   <details><summary>Answer key (tutor only)</summary>
   1. A 403 confirms the id exists. A 404 does not (`code/tests/test_api.py:42-51`).
   2. Callers cannot change the store's internal state by changing what they got back.
   3. The store stays truthful about the claim's state, and the response is a clean status with no internal detail.
   </details>
6. **Pseudocode:**
   1. Store: each method takes the `user_id` as a string and checks it against the row. `get_for_user` returns None on a mismatch. `get_for_reviewer` is the only method without an owner check, and its docstring says it runs after the role check. `update` returns False on a mismatch.
   2. `create_claim(body, request, user_id)`: create a claim id; dump the body to JSON; write the row as `processing`; run the graph with the claim and config. On `ExtractionError` or `ValueError`, mark `failed` and return 422 with a fixed message. On any other exception, log it, mark `failed` and return 503 with a fixed message, using `from None`. If the result has `__interrupt__`, mark `awaiting_review`. Return the row as `ClaimOut`.
   3. `get_claim`: look up the row for this user; if None, 404. Read graph state. If the row is `awaiting_review`, build the review view. Return `ClaimDetail`.
   4. `_review_view`: pick decision, payable, flags, clause ids, reason and payload hash from state.
   5. `create_app(llm=None, policy_path=None, checkpointer=None)`: if no llm, call `get_llm()`; if no policy path, read `POLICY_PATH` and raise `ValueError` if unset; build `Deps`; build the graph; include the router under `/api`; add `/api/health`.
7. **Learner writes:** `app/store.py` (the SQLite connection, `create`, `get_for_user`, `get_for_reviewer`, `list_for_user`, `begin_resume`, `update`); `_config`, `_out`, `create_claim`, `get_claim`, `_review_view` in `app/api/claims.py`; `create_app` with the `db_path` argument and the `SqliteSaver` in `app/main.py`.
8. **Review checklist (tutor):**
   1. Every store method except `get_for_reviewer` filters by `user_id`.
   2. `user_id` comes only from `Depends(get_current_user)`, never from the body.
   3. The graph config is built from the authenticated id as a string.
   4. The 422 and 503 messages are fixed and never include `str(exc)`.
   5. `main.py` reads no env var at import time, and has no module-level app object.
   6. Store reads return copies.
9. **Common mistakes:**
   1. `get_for_user` checks the claim id only. That leaks other users' claims. Check the `if` on `user_id`.
   2. Returning the internal dict and letting a caller mutate it. Check for `dict(row)`.
   3. A module-level `app = create_app()` that reads env at import time, which breaks the tests. Check `main.py`.
10. **Verify:** `pytest tests/test_api.py -k "cannot_read or body_cannot or negative or clear_approve or unknown_claim or health" -q`. Pass: 6 passed.
11. **Known reference issues:**
    - The store and checkpointer are SQLite files since the fix pass (ADR-007). A restart keeps them on one replica.
    - `code/app/api/claims.py:37`: `ExtractionError` is a subclass of `ValueError`, so the first name in the tuple is redundant. Harmless. Mention it in the review.
    - `list_for_user` is used only by the fraud check.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a cross-user read return? Points: 404; no existence leak.
    2. Why copy rows? Points: caller cannot change internal state.
    3. What does a 503 tell the client? Points: temporary failure; no internal detail.
    </details>
13. **Done when:** the six selected tests pass, and the learner can name which store method skips the owner filter and why.

### Stage 7.3: The resume route (the reviewer gate over HTTP)

1. **Goal:** `POST /claims/{id}/resume` checks, in this order: the reviewer role (dependency), the claim lookup, the owner refusal (403), the hash match (409), the atomic `begin_resume` (409 on a second click), then the graph resume. Each failure path returns the right status and restores the state.
2. **Files the learner creates or edits:** `app/api/claims.py` (`resume_claim`).
3. **Reference:** `code/app/api/claims.py:74-107` (owner 87-88; hash 90-92; `begin_resume` 93-94; `graph.invoke(Command(...))` 95-96; `OwnerReviewError` 97-99; `PayloadMismatchError` 100-102; generic error 103-106). `code/app/store.py:47-54` (`begin_resume`).
4. **Concepts to look up:** `langgraph.types.Command(resume=...)`, `hmac.compare_digest`, `HTTPException` with `status_code=409`, `except` ordering (specific classes first, generic last), `raise ... from None`.
5. **Concept questions before coding:**
   1. Why is the role check a dependency and not an `if` inside the route?
   2. Why compare the hash with `compare_digest`?
   3. Why call `begin_resume` before `invoke`, and what does a second click get?
   <details><summary>Answer key (tutor only)</summary>
   1. A dependency runs before the body and the lookup, and it is reused by any route that needs the role.
   2. Constant-time comparison, so a caller cannot learn the hash one character at a time.
   3. It is the atomic step: the first click moves `awaiting_review` to `resuming`, and a second click finds the wrong status and gets 409 (`code/tests/test_api.py:124-134`).
   </details>
6. **Pseudocode:**
   1. Fetch the row for reviewer lookup (no owner filter). If None, 404.
   2. If the row's owner equals the reviewer's id, 403.
   3. Read the pending hash from graph state for this claim, with the reviewer's config. If empty or it does not match the body hash using `compare_digest`, 409.
   4. Call `begin_resume(claim_id, owner)`. If False, 409.
   5. Call `graph.invoke(Command(resume=body.model_dump()), config)`.
   6. Catch `OwnerReviewError` first: restore `awaiting_review`, return 403. Catch `PayloadMismatchError`: restore, return 409. Catch any other exception: log it, restore `awaiting_review`, return 503 with a fixed message.
   7. On success, return the owner's row as `ClaimOut`.
7. **Learner writes:** `resume_claim` in `app/api/claims.py` with its decorator and signature.
8. **Review checklist (tutor):**
   1. The role check is the `require_reviewer` dependency.
   2. Order is: lookup, owner refusal, hash, `begin_resume`, invoke.
   3. The hash comparison uses `compare_digest`.
   4. Exception handlers run from specific to generic.
   5. Every failure path that happens after `begin_resume` restores `awaiting_review`.
   6. The success response reads the owner's row.
9. **Common mistakes:**
   1. Comparing the hash with `==`. Check the comparison.
   2. Catching `Exception` first, so the 403 and 409 never fire. Check the order.
   3. Returning 200 when the graph raised. Check the `except` blocks.
10. **Verify:** `pytest tests/test_api.py -q`. Pass: 8 passed (after the 28 Nov split; the intake and health tests moved to `test_api_intake.py`). Then `pytest tests/test_auth_limit.py -q` (still passes, showing the forged resume returns 200).
11. **Known reference issues:**
    - A crash between `begin_resume` and the graph call leaves the claim in `resuming` with no retry path (`code/app/api/claims.py:93-96`). Ask the learner how a reviewer would recover, and record the answer.
    - `maxReplicas` is 1 in `code/deploy/main.bicep:109` (fix pass), because the claims and checkpoints share one SQLite file. A second replica would not see that file, so a resume there returns 404 (`code/app/api/claims.py:84-85`). See Stage 8.2.
    - The 503 path restores `awaiting_review`. The checkpoint survives a restart (SQLite, ADR-007).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a second click get, and why? Points: 409 from `begin_resume`.
    2. Why is the owner check before the hash? Points: the owner gets a clear 403 without a hash signal.
    3. What happens on a graph error? Points: restore `awaiting_review`; 503 with no detail.
    </details>
13. **Done when:** `pytest tests/test_api.py -q` gives 8 passed, and the learner has written down the `resuming` recovery question.

**Phase 7 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the 15 API tests, once the chain exists; the limit test showing 200), *Read statically* (the resume order, the header dependencies), and *Untested* (the token fix, live auth, a real restart).
- **Senior interview questions:**
  1. Why 404 for reads and 403 for resume?
   <details><summary>Hint (tutor only)</summary>Hint: existence leak; role first; name the tests.</details>
  2. Why is a header not authentication?
   <details><summary>Hint (tutor only)</summary>Hint: forgeable; a signed token from the identity provider is the fix.</details>
  3. What does the payload hash prove and not prove?
   <details><summary>Hint (tutor only)</summary>Hint: it binds the decision shown; it does not bind the approver's identity.</details>
  4. How does the code make a double click safe?
   <details><summary>Hint (tutor only)</summary>Hint: atomic `begin_resume`; 409 on the second call.</details>
  Critique the learner's answers bluntly.

---

## Phase 8: Bicep deploy and teardown (extra)

Delivers: a minimal Bicep file for a registry, a managed environment and one container app, with the Key Vault secret referenced by name only. Done when (PHASES.md): `test_no_secret_values_or_key_like_literals` and `test_key_vault_is_referenced_by_name_not_by_url_or_value` pass. The file is static-checked only. It has never been compiled or deployed.

### Stage 8.1: Parameters, registry and environment

1. **Goal:** `deploy/main.bicep` declares the parameters (names and config, no secret values), a Basic registry with the admin user off, and a managed environment.
2. **Files the learner creates or edits:** `deploy/main.bicep` lines 1 to 48.
3. **Reference:** `code/deploy/main.bicep:5-29` (parameters, including `keyVaultName` at 13-14 and `policyPath` at 28-29), `:31` (`registryName` var), `:33-42` (registry), `:44-48` (managed environment).
4. **Concepts to look up:** Bicep `@description`, `@minLength`, `@maxLength`, `param ... = resourceGroup().location`, `uniqueString(resourceGroup().id)`, `toLower`, `Microsoft.ContainerRegistry/registries`, `adminUserEnabled`, `Microsoft.App/managedEnvironments`.
5. **Concept questions before coding:**
   1. Why is `adminUserEnabled` false?
   2. Why is Key Vault a name parameter and not a URL?
   3. Where do the secret values go, and where do the config values go?
   <details><summary>Answer key (tutor only)</summary>
   1. The admin user is a shared password. The app pulls images with its managed identity instead.
   2. A name keeps the host out of the template. The URL is built from `environment().suffixes.keyvaultDns` (`code/deploy/main.bicep:73`).
   3. Secrets go in Key Vault and are referenced by name. Non-secret config (endpoint, model name, policy path) can be parameters. No secret value appears in the repo or a parameter file.
   </details>
6. **Pseudocode:**
   1. Parameters: `namePrefix` (3 to 12 characters), `location` (default to the resource group), `keyVaultName`, `llmApiKeySecretName`, `imageTag`, `haikuEndpoint`, `haikuModelName`, `policyPath` (default `/app/policy.json`).
   2. Variable `registryName`: the prefix plus `acr` plus `uniqueString(resourceGroup().id)`, lowercased.
   3. Registry: Basic SKU, `adminUserEnabled: false`.
   4. Managed environment named from the prefix.
7. **Learner writes:** the parameters, the `registryName` variable, the registry and the managed environment in `deploy/main.bicep`.
8. **Review checklist (tutor):**
   1. No parameter has a default that looks like a secret.
   2. `keyVaultName` is a name, not a URL.
   3. `adminUserEnabled` is false.
   4. The registry name is lowercase.
   5. `policyPath` default matches the path the image must contain.
   6. The haikuEndpoint description refers to the env example, which the learner must create (Stage 0.1).
9. **Common mistakes:**
   1. A key as a default parameter value. Check every `=` default.
   2. An uppercase registry name, which ACR rejects. Check the `toLower`.
   3. Missing `@maxLength` on the prefix. Check the decorators.
10. **Verify:** from the learner folder, `grep -n "^param" deploy/main.bicep`. Pass: 8 `param` lines. Then `pytest tests/test_deploy_bicep.py -q` after Stage 8.2 (the first test needs the container app).
11. **Known reference issues:**
    - `code/deploy/main.bicep:22` says the endpoint is "as in .env.example". That file is missing from the reference (Stage 0.1).
    - The Key Vault role and the registry pull role are not in the template (see Stage 8.2).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why no admin user on the registry? Points: shared password; managed identity instead.
    2. Why a Key Vault name? Points: no host or secret in the template.
    3. What can go in a parameter file? Points: config only; never secret values.
    </details>
13. **Done when:** the grep shows the eight parameters, and the learner has checked each default for secret-looking values.

### Stage 8.2: Container app, Key Vault reference, environment and scaling

1. **Goal:** the container app has a system-assigned identity, pulls from the registry with that identity, reads the API key through a Key Vault secret reference, gets the config as plain env values, and scales to zero.
2. **Files the learner creates or edits:** `deploy/main.bicep` lines 50 to 116.
3. **Reference:** `code/deploy/main.bicep:50-113` (app), `:53-55` (identity), `:64-69` (registry), `:70-76` (secret; `keyVaultUrl` at 73), `:87-104` (env; `secretRef` at 89-90), `:107-110` (scale), `:115-116` (outputs).
4. **Concepts to look up:** `identity: { type: 'SystemAssigned' }`, `secretRef`, `keyVaultUrl`, `environment().suffixes.keyvaultDns`, `json('0.5')`, `minReplicas`, `maxReplicas`, `ingress.external`, `targetPort`, `az deployment group create`.
5. **Concept questions before coding:**
   1. Why is the API key a secret reference, and not an `env` value?
   2. What does scale to zero cost this app, given the claims live in one SQLite file?
   3. Which role lets the app pull its image, and which role lets it read the secret?
   <details><summary>Answer key (tutor only)</summary>
   1. A value in the template is a secret in the repo. A secret reference keeps the value in Key Vault and the container gets it at run time.
   2. Cold starts, and a reviewer's resume may reach an instance with no claim (ADR-001 consequences).
   3. The registry pull needs AcrPull on the registry. The secret read needs Key Vault Secrets User on the vault. The reference grants neither in the template.
   </details>
6. **Pseudocode:**
   1. `api` resource: system identity; managed environment id; ingress external on port 8000; registry entry with the system identity; one secret named `llm-api-key` with the Key Vault URL built from the name and the suffix, using the system identity.
   2. Container: name `claimsense-api`; image from the registry login server and `imageTag`; CPU 0.5 and memory 1Gi; env `AZURE_API_KEY` with `secretRef`; env `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `POLICY_PATH` as plain values.
   3. Scale: minimum 0 and maximum set by the learner (see review item 4).
   4. Outputs: the app's FQDN and the registry login server.
7. **Learner writes:** the `api` resource, the outputs, in `deploy/main.bicep`. Set the maximum replica count to the value the learner decides (see Known reference issues).
8. **Review checklist (tutor):**
   1. `AZURE_API_KEY` uses `secretRef`, and there is no `value:` for it.
   2. The `secretRef` name matches the secret name `llm-api-key`.
   3. The app has a system-assigned identity.
   4. `maxReplicas` must match one SQLite file. The fix pass sets 1; the earlier reference set 2, which was unsafe (see below).
   5. `targetPort` 8000 matches the uvicorn port in the README (`code/README.md:60`).
   6. `POLICY_PATH` matches the image path the learner builds.
9. **Common mistakes:**
   1. `value:` for the API key. Check the env entry.
   2. A `secretRef` name that does not match the secret. Check both names.
   3. Missing AcrPull, so the first deploy cannot pull the image. Check the registry role assignment (not in the template).
10. **Verify:** `pytest tests/test_deploy_bicep.py -q`. Pass: 4 passed. These are static text checks; the file is not compiled. If the learner wants a compile check, they can run `az bicep build --file deploy/main.bicep` in their own shell. The reference has never been compiled.
11. **Known reference issues:**
    - The fix pass sets `maxReplicas: 1` (`code/deploy/main.bicep:109`) because the SQLite file is local to one replica. Ask the learner why 2 would return 404 on resume, and keep 1 until PostgreSQL (ADR-007).
    - The image pull role (AcrPull on the registry) is not granted in the template. The README mentions only the Key Vault role (`code/README.md:69`). A first deploy can fail on the pull.
    - The Key Vault role "Key Vault Secrets User" is not in the template (`code/README.md:69`).
    - No Dockerfile exists. The image must contain the policy JSON at `/app/policy.json` (`code/README.md:70`).
    - `.env.example` is missing (Stage 0.1).
    - The static tests check for the text `vault.azure.net` being absent and for `keyVaultUrl: 'https://${keyVaultName}`. They do not check the role assignments.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. How does the container get the API key? Points: secret reference; Key Vault; system identity.
    2. Why is `maxReplicas` a design decision here? Points: a local SQLite file; resume on another replica gives 404.
    3. What two roles does the first deploy need? Points: AcrPull on the registry; Key Vault Secrets User on the vault.
    </details>
13. **Done when:** `pytest tests/test_deploy_bicep.py -q` gives 4 passed, and the learner has written down the AcrPull and replica count decisions.

**Phase 8 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the four static Bicep tests), *Read statically* (the registry, identity, secret and scale blocks), and *Untested* (the compile, the deploy, the role assignments).
- **Senior interview questions:**
  1. Why does the Key Vault reference use a name and not a value?
   <details><summary>Hint (tutor only)</summary>Hint: no secret in the repo; the URL is built from the name.</details>
  2. Why is scale to zero a risk for a local SQLite file?
   <details><summary>Hint (tutor only)</summary>Hint: ADR-001; `maxReplicas`; a 404 on resume.</details>
  3. How does a managed identity replace a password?
   <details><summary>Hint (tutor only)</summary>Hint: AcrPull and Key Vault Secrets User, granted to the identity.</details>
  4. Why is a static test of Bicep weaker than a deploy?
   <details><summary>Hint (tutor only)</summary>Hint: it checks text, not the resource graph or the role assignments.</details>
  Critique the learner's answers bluntly.

---

## Phase 9: Ship and retro (+ optional reviewer page)

Delivers: a full offline pytest run, an Evidence Ledger, and a retro with the live numbers still missing. Done when (PHASES.md): `pytest` passes offline, the Evidence Ledger is written, and the retro lists the live numbers still missing (latency, cost, decision agreement, clause recall). The Streamlit reviewer page is not built in this batch.

### Stage 9.1: Full offline run and Evidence Ledger

1. **Goal:** the whole offline suite runs from the learner folder with no network and no LLM, and the learner writes the Evidence Ledger in chat.
2. **Files the learner creates or edits:** none new. Fix only what the run shows, in the learner's files.
3. **Reference:** `code/README.md:49-55` (offline tests and what they cover); `code/pytest.ini:1-4`.
4. **Concepts to look up:** `pytest -q`, `pytest --co -q` (collect only, to count), `pytest -k`, `pytest -x`, `-p no:cacheprovider` (optional), offline testing with a fake chat model (`GenericFakeChatModel`).
5. **Concept questions before coding:**
   1. What are the three evidence buckets in the ledger?
   2. Why is an offline suite with a fake model the right first gate?
   3. What does a passing offline suite not prove?
   <details><summary>Answer key (tutor only)</summary>
   1. *Ran & Passed*, *Read statically*, *Untested*.
   2. It is deterministic, costs nothing, and runs the same code path as production (ADR-002).
   3. Model quality, cost, latency, deployment, persistence across restarts, and the live token flow.
   </details>
6. **Pseudocode:**
   1. From the learner folder, collect the tests with `pytest --co -q` and count them.
   2. Run `pytest -q`.
   3. For each failure, read the first line of the traceback. Fix the learner's file and rerun only that test.
   4. Write the ledger: *Ran & Passed* (the names of the tests that passed), *Read statically* (files reviewed but not run), *Untested* (live LLM, Azure deploy, restart, the Streamlit page).
7. **Learner writes:** the ledger in chat. No new file.
8. **Review checklist (tutor):**
   1. The ledger lists all three buckets.
   2. Nothing is called *Ran & Passed* unless it was run.
   3. The live LLM and the deploy are under *Untested*.
   4. The token-auth test, if the learner built it, is named in the ledger.
   5. No `.env` value is pasted into the ledger or the chat.
9. **Common mistakes:**
   1. Calling a file *Ran & Passed* because it was read. Check the ledger wording.
   2. Running the suite with a real key in the environment and calling it offline. Check that `get_llm` is not called in tests.
   3. Counting the reference's 110 tests without checking the learner's names match. Check the list.
10. **Verify:** from the learner folder, `pytest --co -q | tail -1`, then `pytest -q`. Pass: the reference suite collects 110 tests (7 money, 7 fraud, 15 citations and retrieval, 14 graph flow, 15 API, 4 Bicep, 2 Dockerfile, 2 restart, 10 normalisation, 7 motor, 6 policy check, 10 motor fraud, 6 motor route, 5 letter and scorecard). The learner's count may differ if they added tests. Pass means all collected tests pass, with no network call.
11. **Known reference issues:**
    - The reference has never been run (`code/README.md:3`). The count of 110 is from reading the test files and their `parametrize` lines, not from a run.
    - PHASES.md Phase 0 and Phase 1 name tests that live in the Phase 6 and 7 files. The suite needs the full chain before the early phases' tests can run.
    - The reference's `tests/helpers.py` imports app modules inside functions (fix pass), so Phase 1 to 5 files collect alone. The Phase 7 API test imports the whole app.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does *Untested* mean in the ledger? Points: not run; not claimed.
    2. Why 110? Points: the count of test items in the reference, parametrised cases included.
    3. What must a passing run not be used to claim? Points: quality, cost, latency, production readiness.
    </details>
13. **Done when:** `pytest -q` passes (or every failure has a written reason), and the ledger is written.

### Stage 9.2: Retro, open items and the live steps

1. **Goal:** the retro says what broke, what is still unmeasured, what the open items are, and what the live run needs. No live call is made without the learner's go-ahead.
2. **Files the learner creates or edits:** none. The retro goes in chat unless the learner asks for a file.
3. **Reference:** `code/README.md:57-63` (live run steps), `:87-94` (open issues); `docs/DESIGN.md:182-188` (eval plan), `:190-202` (cost budget), `:204-215` (open questions); `excersices/AWS-Capstone-Projects/README.md:62` (P22 open item).
4. **Concepts to look up:** decision agreement, clause recall@5, faithfulness, p95 latency, cost per claim, the NF targets in DESIGN section 2 (NF1 p95 under 6 s; NF2 under US$0.02 per claim; NF3 citation validity 100%).
5. **Concept questions before coding:**
   1. Which NF targets have no measurement yet?
   2. Why is the reviewer resume target under 300 ms, and what is on that path?
   3. Which number would you measure first, and why?
   <details><summary>Answer key (tutor only)</summary>
   1. NF1 latency, NF2 cost, decision agreement, clause recall, faithfulness. Only the fixture-level payable (NF3 exactness) and citation validity on the fixture are measured offline, and even those only in a run.
   2. No LLM call on resume. The path is the hash check, a lock and a graph resume with a checkpoint read.
   3. Clause recall or decision agreement, because a wrong basis is the risk that costs money (DESIGN section 10).
   </details>
6. **Pseudocode:**
   1. List what the run proved (Ran & Passed) and what is still open.
   2. Write the retro: what broke, what changed in the learner's version, which decisions need an ADR (the not-covered approval, the reason in the hash, the token fix, the replica count).
   3. List the missing live numbers with their targets from DESIGN section 10 and section 2.
   4. Write the live-run plan from `code/README.md:57-63`: set env values in the learner's own `.env` (names are in `.env.example`), start the API, create one claim, read it as the owner, resume as a reviewer with a different id. Note the forged-id limit applies to this demo.
   5. Ask the learner to confirm before any live call.
7. **Learner writes:** the retro in chat. No file unless asked.
8. **Review checklist (tutor):**
   1. Every number in the retro is marked as measured or as a target.
   2. The cost figure is an estimate, with the price basis named (DESIGN section 11).
   3. The live run waits for the learner's go-ahead, and the learner supplies any key in their own shell.
   4. The retro names the forged-id limit and the token fix as open.
   5. The Streamlit reviewer page is listed as not built.
9. **Common mistakes:**
   1. Quoting the DESIGN cost as a measured number. Check the wording.
   2. Pasting an API key into chat, a log or a command. Check every command the learner plans.
   3. Treating fixture passes as evidence of answer quality.
10. **Verify:** after a live run is approved and done, `GET /api/health` returns `{"status": "ok"}`. The learner's one claim returns a status, and no key appears in the log. Until then, the verify is the retro checklist above.
11. **Known reference issues:**
    - The live steps are untested (`code/README.md:57`).
    - The Bicep deploy is untested, and the role assignments are missing (Stage 8.2).
    - `.env.example` is missing (Stage 0.1).
    - Open items from `excersices/AWS-Capstone-Projects/README.md:62`: the owner and roles are header-based; storage is SQLite on one replica (ADR-007).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Which NF targets are unmeasured? Points: NF1 latency, NF2 cost, decision agreement, clause recall, faithfulness.
    2. What does the resume latency target depend on? Points: no LLM call; hash and graph resume.
    3. What is the forged-id limit in one sentence? Points: headers are chosen by the caller, so the owner check only stops the owner's real id.
    </details>
13. **Done when:** the retro is written with each number marked measured or target, and the learner has decided whether to run the live steps.

**Phase 9 end.**
- **Evidence Ledger prompt:** the tutor reviews the ledger for the three buckets and checks that nothing in *Ran & Passed* was only read.
- **Senior interview questions (DESIGN section 13, reused for this phase only):**
  1. **What does one claim cost, and how do you know?**
   <details><summary>Hint (tutor only)</summary>Hint: calls times tokens times the Foundry price; the price table is a stage, not a guess (DESIGN section 13, Q5).</details>
  2. How does a rejection avoid being finished without a human?
   <details><summary>Hint (tutor only)</summary>Hint: `interrupt()` before the final write; nodes re-run on resume, so no side-effecting write sits above the interrupt (`code/app/graph/nodes_review.py:26-36`).</details>
  3. What happens if the model cites a clause that was never retrieved?
   <details><summary>Hint (tutor only)</summary>Hint: the citation validator fails closed to review; name the test; ask what a grader would do with an unknown id.</details>
  4. How do you prove user A cannot read user B's claim?
   <details><summary>Hint (tutor only)</summary>Hint: filter by `user_id` in the query; return 404; name the test; ask what breaks if someone adds a join without the filter. Then ask the learner to prove the reviewer-header limit is still open, and how a token would close it.</details>
  Critique the learner's answers bluntly.

## Fix pass phases (27 Nov 2026): F1 to F6

These phases come from the site pages (DESIGN.md section 0). Each stage has the 13 blocks. The phase numbers are F1 to F6 so the original numbers do not move. Reference line numbers were read from the files as they are after the fix pass.

## Phase F1: Durable state across restarts (extra)

Delivers: SQLite-backed claims and a SQLite graph checkpointer on one file. Done when (PHASES.md): `test_waiting_claim_survives_a_restart` and `test_checkpoint_file_is_sqlite_not_memory` pass offline.

### Stage F1.1: The SQLite repository

1. **Goal:** after this stage, `ClaimRepository` stores claims in a SQLite file, every write is committed, and a second repository over the same file reads back the same claim.
2. **Files the learner creates or edits:** `app/store.py` (the `SCHEMA` string, `__init__`, `create`, `get_for_user`, `get_for_reviewer`, `list_for_user`, `begin_resume`, `update`).
3. **Reference:** `code/app/store.py:12-22` (`SCHEMA`), `:24-33` (class and `__init__`), `:42-48` (`create`), `:50-56` (`get_for_user`), `:58-62` (`get_for_reviewer`), `:64-67` (`list_for_user`), `:69-77` (`begin_resume`), `:79-93` (`update`).
4. **Concepts to look up:** `sqlite3.connect(path, check_same_thread=False)`, `sqlite3.Row`, `cursor.rowcount`, parameter binding with `?`, `threading.Lock`, `json.dumps` for the claim column.
5. **Concept questions before coding:**
   1. Why does `begin_resume` check the status inside one `UPDATE`, not with a `SELECT` first? <details><summary>Answer key (tutor only)</summary>Points: one statement is atomic; a second click sees `rowcount == 0`, so it gets 409 with no race.</details>
   2. Why `check_same_thread=False`, and what does the lock add? <details><summary>Answer key (tutor only)</summary>Points: FastAPI may run handlers on other threads; the lock serialises the writes on one connection.</details>
   3. What must `update` refuse, and why? <details><summary>Answer key (tutor only)</summary>Points: any column that is not on the allow-list (`status`, `decision`, `payable`); a dynamic SQL column name is an injection risk.</details>
6. **Pseudocode:**
   1. Open the connection in `__init__`, set `row_factory = sqlite3.Row`, run `SCHEMA`, commit.
   2. In `create`, insert the row with status `processing`, the claim as JSON, and `NULL` decision and payable.
   3. In each read, select by `claim_id` and `user_id` together, return `None` for no row, and decode the JSON `claim` column.
   4. In `begin_resume`, run one `UPDATE ... WHERE status = 'awaiting_review'` and return `rowcount == 1`.
   5. In `update`, build the SET clause only from keys on the allow-list.
7. **Learner writes:**
   1. The `SCHEMA` string with the `claims` table (columns `claim_id`, `user_id`, `claim`, `status`, `decision`, `payable`).
   2. `__init__` with the connection, lock and `row_factory`.
   3. `create`, `get_for_user`, `get_for_reviewer`, `list_for_user`.
   4. `begin_resume` and `update` with the allow-list.
8. **Review checklist (tutor):**
   - Every per-user read has both `claim_id` and `user_id` in the `WHERE` clause (`store.py`, the `get_for_user` body).
   - `get_for_reviewer` is the only read without `user_id`, and its docstring says it runs after the role check.
   - `update` never builds SQL from a caller's key without the allow-list check.
   - `begin_resume` uses one `UPDATE`, not a `SELECT` followed by an `UPDATE`.
   - Every write is followed by `commit()`.
9. **Common mistakes:**
   - Calling `commit()` missing after a write, so the restart test sees nothing. Spot it: the test passes in one process and fails in the restart test.
   - Building the SQL `SET` clause from the caller's keys. Spot it: `update` accepts a column name that is not on the allow-list.
   - Using a `SELECT` before `begin_resume`. Spot it: two clicks can both pass the check.
10. **Verify:** from the learner folder, `python -c "from app.store import ClaimRepository"` gives no `ImportError`. Then a short script of your own, using the constructor as `code/app/store.py:24-33` shows: create a claim for user A, read it as user B (expect `None`), then call `begin_resume` twice (expect `True`, then `False`). The restart test runs in Stage F1.2.
11. **Known reference issues:** none for this part. The restart simulation and the one-replica limit are in Stage F1.2.
12. **Recall questions after the stage:**
    1. What does a second click on resume get? <details><summary>Answer key (tutor only)</summary>Points: 409 from `begin_resume` returning `False`.</details>
    2. Why does `update` refuse keys that are not on the allow-list? <details><summary>Answer key (tutor only)</summary>Points: a caller's key used as a column name is an injection risk.</details>
    3. Why does the lock sit around the connection? <details><summary>Answer key (tutor only)</summary>Points: FastAPI may run handlers on other threads; `check_same_thread=False` allows the shared connection, and the lock serialises the writes.</details>
13. **Done when:** the import check passes, the hand check shows `None` for user B and `True` then `False` for `begin_resume`, and the learner can explain why `begin_resume` is one statement.

### Stage F1.2: The app factory and the shared file

1. **Goal:** `create_app(db_path=...)` opens the claims table and the `SqliteSaver` checkpointer on the same file, so a waiting claim survives a restart (simulated).
2. **Files the learner creates or edits:** `app/main.py` (`create_app` with `db_path`, and the `SqliteSaver` connection).
3. **Reference:** `code/app/main.py:24-54` (`create_app`; db path 40-41; `SqliteSaver` 46-47); `code/tests/test_restart.py` (the two tests).
4. **Concepts to look up:** `sqlite3.connect` on a file path, `langgraph.checkpoint.sqlite.SqliteSaver`, `build_claim_graph(deps, checkpointer)`, `":memory:"`.
5. **Concept questions before coding:**
   1. Why must claims and checkpoints use the same file? <details><summary>Answer key (tutor only)</summary>Points: a restart needs both to match the same waiting claim; two files could drift.</details>
   2. What does `":memory:"` do on a restart? <details><summary>Answer key (tutor only)</summary>Points: each connection gets its own empty database, so the restart test finds no claim.</details>
6. **Pseudocode:**
   1. In `create_app`, take `db_path` as an argument (default `":memory:"`).
   2. Open the claims repository on `db_path`.
   3. Open a second connection on the same `db_path` and pass `SqliteSaver(conn)` to `build_claim_graph`.
   4. Simulate a restart the way the test does: build a second repository and graph over the same file, then read the waiting claim.
7. **Learner writes:**
   1. `create_app(db_path=...)` with the `SqliteSaver` and the `":memory:"` default.
   2. Nothing else: the repository code is from Stage F1.1.
8. **Review checklist (tutor):**
   - `create_app` uses the same `db_path` for the claims and the checkpointer.
   - The `":memory:"` default is for tests that do not restart; the restart test passes a real file path.
9. **Common mistakes:**
   - Building the `SqliteSaver` with a connection to another file. Spot it: the graph state is missing after the restart.
   - Using `":memory:"` for the restart test. Spot it: the restart test finds no claim.
10. **Verify:** from the learner folder, `pytest tests/test_restart.py -q`. Pass: both tests pass with no network. A hand check: `sqlite3 claimsense.db ".tables"` after a run shows `claims` and the checkpoint tables.
11. **Known reference issues:** the restart test is a same-machine simulation (ADR-007). The reference keeps one replica (`code/deploy/main.bicep:109`). Neither blocks this stage.
12. **Recall questions after the stage:**
    1. Why is the same file used for claims and checkpoints? <details><summary>Answer key (tutor only)</summary>Points: a restart needs both to match the same waiting claim; two files could drift.</details>
    2. What does the restart test not prove? <details><summary>Answer key (tutor only)</summary>Points: a real process restart and a second replica; both are live steps.</details>
    3. Why can `":memory:"` never survive a restart? <details><summary>Answer key (tutor only)</summary>Points: every connection gets its own empty database.</details>
13. **Done when:** `tests/test_restart.py` passes and the learner can say why `":memory:"` cannot survive a restart.

**Phase F1 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (`tests/test_restart.py` and the Stage F1.1 hand checks), *Read statically* (the `SCHEMA` and the allow-list in `update`), and *Untested* (a real process restart and a second replica).
- **Four senior interview questions:**
  1. Why is the restart test a simulation, and what would a real one prove? <details><summary>Hint (tutor only)</summary>Hint: a second process over the same file; a second replica would not see the file (ADR-007).</details>
  2. What does one SQLite file cost you at scale, and what is the migration path? <details><summary>Hint (tutor only)</summary>Hint: a single writer; one replica (`maxReplicas: 1`); PostgreSQL later (ADR-007; DESIGN sections 9 and 12).</details>
  3. How do you make a resume safe against a double click without a transaction across the graph? <details><summary>Hint (tutor only)</summary>Hint: one conditional `UPDATE`, `rowcount`, and 409 on the second call.</details>
  4. What happens to a claim already on disk when the schema changes? <details><summary>Hint (tutor only)</summary>Hint: a migration step; old checkpoints lack new keys, so read them with defaults and say so (Stage F8.2).</details>
  Critique the learner's answers bluntly.

## Phase F2: Intake normalisation (extra)

Delivers: Indian dates, 12-hour times and rupee amounts turned into ISO dates, 24-hour times and `Decimal`. Done when (PHASES.md): `tests/test_normalise.py` passes.

### Stage F2.1: Dates and times

1. **Goal:** `to_iso_date` and `to_24h` return the site's worked values, and an impossible date raises `ValueError` instead of being swapped.
2. **Files the learner creates or edits:** `app/domain/normalise.py` (`to_iso_date`, `to_24h`, and the two regex patterns they use).
3. **Reference:** `code/app/domain/normalise.py:12-13` (regex patterns), `:16-25` (`to_iso_date`), `:28-40` (`to_24h`); `code/tests/test_normalise.py:10-43`.
4. **Concepts to look up:** `re.compile`, `re.fullmatch`, `date.fromisoformat`, `date(year, month, day)`, and the `ValueError` that `date` raises for an impossible day.
5. **Concept questions before coding:**
   1. Why is `21/10/2026` day first, and how does the code tell it from an ISO date? <details><summary>Answer key (tutor only)</summary>Points: the Indian format is day, month, year; ISO is `YYYY-MM-DD` and matched by its own pattern first.</details>
   2. Why does `12:05 AM` become `00:05`? <details><summary>Answer key (tutor only)</summary>Points: 12 AM is midnight, so the hour is 12 modulo 12 with no PM offset.</details>
6. **Pseudocode:**
   1. `to_iso_date`: strip; if it matches `YYYY-MM-DD`, return it; else match `DD/MM/YYYY` and build `date(y, m, d)`; `date` raises for 31/02.
   2. `to_24h`: match `H:MM AM|PM`; check the hour is 1 to 12; hour = hour modulo 12, plus 12 for PM.
7. **Learner writes:**
   1. `to_iso_date` with the two patterns.
   2. `to_24h` with the 12-hour pattern and a 24-hour pass-through.
8. **Review checklist (tutor):**
   - `to_iso_date` raises `ValueError` for `31/02/2026` (through `date`), not a silent swap.
   - `to_24h` treats `12 PM` as 12 and `12 AM` as 0.
   - The ISO pattern is tried before the day-first pattern.
9. **Common mistakes:**
   - Reading `21/10/2026` as month first. Spot it: the test expects `2026-10-21`.
   - Adding 12 to 12 PM. Spot it: `12:30 PM` becomes `24:30`.
10. **Verify:** from the learner folder, `python -c "from app.domain.normalise import to_iso_date, to_24h; print(to_iso_date('21/10/2026'), to_24h('6:40 PM'), to_24h('12:05 AM'))"`. Pass: `2026-10-21 18:40 00:05`. Then `to_iso_date('31/02/2026')` must raise `ValueError`.
11. **Known reference issues:** none for this part. The rupee normaliser and the test file are in Stage F2.2.
12. **Recall questions after the stage:**
    1. Why must dates be normalised before the rules run? <details><summary>Answer key (tutor only)</summary>Points: the policy and fraud rules compare dates; a string compare on `21/10` is wrong.</details>
    2. How does `to_24h` turn `12:05 AM` into `00:05`? <details><summary>Answer key (tutor only)</summary>Points: 12 AM is midnight: the hour is taken modulo 12, with no PM offset.</details>
    3. What happens to `31/02/2026`? <details><summary>Answer key (tutor only)</summary>Points: `date` raises `ValueError`; the input is not swapped or guessed.</details>
13. **Done when:** the Verify print gives `2026-10-21 18:40 00:05`, the `31/02/2026` check raises, and the learner can say why the ISO pattern is tried first.

### Stage F2.2: Rupee amounts and the normaliser tests

1. **Goal:** `to_rupees` turns text such as `Rs. 22,500` into a two-decimal `Decimal`, bad text raises `ValueError` that names the input, and the whole normaliser test file passes.
2. **Files the learner creates or edits:** `app/domain/normalise.py` (`to_rupees`; the same file as Stage F2.1).
3. **Reference:** `code/app/domain/normalise.py:43-52` (`to_rupees`); `code/tests/test_normalise.py:10-43`.
4. **Concepts to look up:** `str.removeprefix`, `Decimal(text)`, `InvalidOperation`, `Decimal.quantize` (through `to_cents`), `raise ... from exc`.
5. **Concept questions before coding:**
   1. Why is `Rs. twenty thousand` an error and not zero? <details><summary>Answer key (tutor only)</summary>Points: a silent zero would pay or reject the wrong amount; the error goes to review.</details>
   2. Why strip the commas before `Decimal`? <details><summary>Answer key (tutor only)</summary>Points: `Decimal("22,500")` raises `InvalidOperation`; cleaning the text first keeps the parse exact.</details>
6. **Pseudocode:**
   1. `to_rupees`: remove `Rs.` or `Rs` and the commas; `Decimal(text)`; catch `InvalidOperation` and raise `ValueError` that names the input; `to_cents`.
7. **Learner writes:** `to_rupees` with the prefix and comma cleaning.
8. **Review checklist (tutor):**
   - `to_rupees` returns a `Decimal` with two places, never a `float`.
   - Every error path in the file raises `ValueError` with the input in the message, and never prints a secret.
9. **Common mistakes:**
   - Using `float()` for money. Spot it: `Decimal` is not used and the cents differ.
   - Removing the prefix after the parse. Spot it: `Decimal("Rs. 22,500")` raises `InvalidOperation`.
10. **Verify:** from the learner folder, `pytest tests/test_normalise.py -q`. Pass: 10 collected items, all green. This runs the Stage F2.1 functions too.
11. **Known reference issues:** none for this stage. The LLM that reads the PDF is not written (DESIGN.md section 0, row 29).
12. **Recall questions after the stage:**
    1. What does `to_cents` add? <details><summary>Answer key (tutor only)</summary>Points: it quantises to two places, half up.</details>
    2. What is the risk of a silent default? <details><summary>Answer key (tutor only)</summary>Points: a wrong amount reaches a payout.</details>
    3. Which error path does a non-numeric amount take? <details><summary>Answer key (tutor only)</summary>Points: `ValueError`, with the input named and no amount guessed.</details>
13. **Done when:** `tests/test_normalise.py` passes and the learner can explain each error path.

**Phase F2 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (`tests/test_normalise.py` and the Stage F2.1 hand checks), *Read statically* (the regex patterns and the error paths), and *Untested* (the LLM reader that would read a PDF, which is not written).
- **Four senior interview questions:**
  1. Where is the line between normalising an input and rejecting it? <details><summary>Hint (tutor only)</summary>Hint: a silent default pays or rejects the wrong amount; a `ValueError` goes to review.</details>
  2. Why is day-first parsing a risk, and how would you test it? <details><summary>Hint (tutor only)</summary>Hint: `05/06/2026` is ambiguous in isolation; test with real document samples and keep the rule in one function.</details>
  3. Why parse money straight from text to `Decimal`? <details><summary>Hint (tutor only)</summary>Hint: no float step on the path; `to_cents` rounds half up.</details>
  4. What does the system do with an input format it has never seen? <details><summary>Hint (tutor only)</summary>Hint: it raises and does not guess; the PDF reader is not built (DESIGN section 12, item 13).</details>
  Critique the learner's answers bluntly.

## Phase F3: Line depreciation, deductible and total loss (extra)

Delivers: per-line depreciation, the deductible by engine size, the IDV cap and the total-loss rule, all in `Decimal`. Done when (PHASES.md): the CLM-1001 payable is 12,050 and the CLM-1010 total loss is 239,000.

### Stage F3.1: Per-line depreciation and the deductible

1. **Goal:** `assess_lines` gives each line's depreciation and net, rounded half up, using the deductible and metal-rate lookups from the site's tables.
2. **Files the learner creates or edits:** `app/domain/motor.py` (`AssessedLine`, `deductible_for`, `metal_rate`, `line_rate`, `assess_lines`).
3. **Reference:** `code/app/domain/motor.py:17-26` (`AssessedLine`), `:29-31` (`deductible_for`), `:34-39` (`metal_rate`), `:42-47` (`line_rate`), `:50-60` (`assess_lines`); `code/tests/test_motor.py:25` (CLM-1001 lines).
4. **Concepts to look up:** `dataclass(frozen=True)`, `@property`, `Decimal` arithmetic, `quantize(..., rounding=ROUND_HALF_UP)`, `sum(..., Decimal("0"))`.
5. **Concept questions before coding:**
   1. Why is depreciation rounded per line and not on the total? <details><summary>Answer key (tutor only)</summary>Points: each line is checkable against the surveyor's table; the audit shows every rupee.</details>
   2. What does `metal_rate` return for an age past every band? <details><summary>Answer key (tutor only)</summary>Points: the last band's rate.</details>
6. **Pseudocode:**
   1. `deductible_for`: 1000 when cc is 1500 or less, else 2000.
   2. `metal_rate`: walk the age bands in order and return the rate of the first band that covers the age.
   3. `line_rate`: zero dep gives 0; metal uses the bands; other categories use the table.
   4. `assess_lines`: for each item, amount in `Decimal`, rate, depreciation = amount times rate over 100, rounded half up. The division by 100 happens here, once.
7. **Learner writes:**
   1. `AssessedLine` with `net` as a property.
   2. `deductible_for`, `metal_rate`, `line_rate`.
   3. `assess_lines`.
8. **Review checklist (tutor):**
   - Rates are percentages everywhere; the division by 100 happens once in `assess_lines`.
   - `metal_rate` returns the first band that covers the age, and the last rate for ages past every band.
   - Zero depreciation gives rate 0 on the parts line.
   - No `float` appears in any money path.
9. **Common mistakes:**
   - Dividing by 100 twice. Spot it: the CLM-1001 depreciation is 0.5 rupees instead of 3,250.
   - Forgetting the zero-dep case. Spot it: `test_zero_dep_removes_depreciation_on_parts` fails.
10. **Verify:** from the learner folder, a short `python -c` call to `assess_lines` with 6,500 at 50 percent and 1,200 at 25 percent (the CLM-1001 items in `tests/test_motor.py:25`). Pass: depreciation 3,250.00 and 300.00. The full `tests/test_motor.py` run needs Stage F3.2 first.
11. **Known reference issues:** the metal bands in `tests/test_motor.py` are a FICTIONAL test table. Only the 38-month to 25% point is the site's. The DEP-1 table comes from the data pack (DESIGN.md section 0, row 4).
12. **Recall questions after the stage:**
    1. Why is the LLM kept out of this function? <details><summary>Answer key (tutor only)</summary>Points: money is code; the LLM supplies only clause ids and a verdict.</details>
    2. What does `deductible_for(1501)` return? <details><summary>Answer key (tutor only)</summary>Points: 2000.</details>
    3. Why is the division by 100 done only once? <details><summary>Answer key (tutor only)</summary>Points: a second division makes the CLM-1001 depreciation 0.5 rupees instead of 3,250.</details>
13. **Done when:** the hand check prints 3,250.00 and 300.00, and the learner can say which table each rate comes from.

### Stage F3.2: Claim totals and the total-loss rule

1. **Goal:** `assess_claim` gives gross, depreciation, deductible, the total-loss flag and the payable. The normal path reproduces the site's 12,050, and a total loss pays IDV minus the deductible.
2. **Files the learner creates or edits:** `app/domain/motor.py` (`TOTAL_LOSS_RATIO`, `assess_claim`).
3. **Reference:** `code/app/domain/motor.py:13` (`TOTAL_LOSS_RATIO`), `:63-81` (`assess_claim`); `code/tests/test_motor.py:31` (payable 12,050), `:46` (total loss 239,000).
4. **Concepts to look up:** `sum(..., Decimal("0"))`, `min` and `max` with `Decimal`, a strict `>` comparison on `Decimal`.
5. **Concept questions before coding:**
   1. What does `TOTAL_LOSS_RATIO` compare, and what is paid? <details><summary>Answer key (tutor only)</summary>Points: the gross against 75% of IDV; the payable is IDV minus the deductible.</details>
   2. Why is the payable capped at IDV on the normal path? <details><summary>Answer key (tutor only)</summary>Points: the insurer never pays above the declared value.</details>
6. **Pseudocode:**
   1. `assess_claim`: gross and depreciation sums; total loss when gross is above 75% of IDV; else `min(max(gross - dep - deductible, 0), idv)`.
   2. On total loss, return `idv - deductible` and do not cap it again.
7. **Learner writes:** `TOTAL_LOSS_RATIO` and `assess_claim`, returning the keys `gross`, `depreciation`, `deductible`, `total_loss`, `payable`.
8. **Review checklist (tutor):**
   - Total loss uses `>` against the 75% line, so exactly 75% is not a total loss.
   - The payable on total loss is `idv - deductible` and is not capped again.
   - `assess_claim` returns exactly the five keys.
9. **Common mistakes:**
   - Using `>=` for the total-loss line. Spot it: a claim at exactly 75% is wrongly a total loss.
   - Dropping the `max(..., 0)` floor on the normal path. Spot it: a loss smaller than the deductible gives a negative payable.
10. **Verify:** from the learner folder, `pytest tests/test_motor.py -q`. Pass: 7 collected, all green. This run also covers Stage F3.1.
11. **Known reference issues:** none beyond the fictional metal bands noted in Stage F3.1.
12. **Recall questions after the stage:**
    1. Why is the total-loss payable not capped again? <details><summary>Answer key (tutor only)</summary>Points: it is already IDV minus the deductible, so it cannot exceed IDV.</details>
    2. Which number is compared with 75% of IDV? <details><summary>Answer key (tutor only)</summary>Points: the gross.</details>
    3. Why is exactly 75% not a total loss? <details><summary>Answer key (tutor only)</summary>Points: the check is strictly greater than.</details>
13. **Done when:** `tests/test_motor.py` passes and the learner can recompute 12,050 by hand.

**Phase F3 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the Stage F3.1 hand checks and `tests/test_motor.py`), *Read statically* (the rate lookups and the total-loss branch), and *Untested* (the depreciation table against the insurer's real table, and the rupee rates).
- **Four senior interview questions:**
  1. Why is depreciation rounded per line? <details><summary>Hint (tutor only)</summary>Hint: each line is checkable against the surveyor's table; the audit shows every rupee.</details>
  2. What is the total-loss rule, and who owns the 75 percent number? <details><summary>Hint (tutor only)</summary>Hint: gross above 75% of IDV; a business rule to confirm with the insurer, not a code decision.</details>
  3. How would you prove the depreciation table is the insurer's and not a guess? <details><summary>Hint (tutor only)</summary>Hint: the DEP-1 table comes from the data pack (DESIGN section 0, row 4); the test bands are fictional.</details>
  4. How does a reviewer dispute one depreciation line? <details><summary>Hint (tutor only)</summary>Hint: the assessed lines in state, the rate they used, and the audit trail.</details>
  Critique the learner's answers bluntly.

## Phase F4: Policy check, scored fraud and three queues (extra)

Delivers: hard policy checks, the scored fraud signals with the site's points, and the three queues. Done when (PHASES.md): the CLM-1019 score is 70, the 25 and 50 bands hold, and the override needs a note.

### Stage F4.1: Policy check and scored fraud

1. **Goal:** `check_policy_facts` returns the issue codes, and `score_signals` sums the site's points.
2. **Files the learner creates or edits:** `app/domain/policy_check.py`, `app/domain/motor_fraud.py`.
3. **Reference:** `code/app/domain/policy_check.py:9-10` (`_d`), `:13-37` (`check_policy_facts`); `code/app/domain/motor_fraud.py:10-18` (`POINTS`), `:20` (`INCONSISTENCY_POINTS`), `:23-24` (`late_intimation`), `:27-28` (`estimate_inflated`), `:31-34` (`repeat_claimant`), `:37-41` (`unwitnessed_night`), `:44-52` (`score_signals`); `code/tests/test_policy_check.py:21`, `code/tests/test_motor_fraud.py:44`.
4. **Concepts to look up:** `date.fromisoformat`, `datetime.time`, `set(...)`, `dict` payloads, `ValueError` for unknown keys, `Decimal` comparison.
5. **Concept questions before coding:**
   1. Why is `TP-1` cited on a third-party own-damage issue? <details><summary>Answer key (tutor only)</summary>Points: the adjuster and the letter need a clause for every rejection.</details>
   2. Why does an unknown fraud code raise? <details><summary>Answer key (tutor only)</summary>Points: a typo would score zero and hide a signal.</details>
   3. Why is the 7-day rule "more than" and not "at least"? <details><summary>Answer key (tutor only)</summary>Points: the site says more than seven days; day seven is still on time.</details>
6. **Pseudocode:**
   1. `check_policy_facts`: compare registrations without dashes and case; check the loss date in the policy period; flag third-party own damage with `TP-1`; flag a licence that ended before the loss with `EXC-5`.
   2. `late_intimation`: `(intimated - loss).days > 7`.
   3. `repeat_claimant`: count prior dates 0 to 365 days before the loss; two or more is true.
   4. `unwitnessed_night`: parse the time; true for 22:00 to 04:59, with no FIR and no witness.
   5. `score_signals`: reject unknown codes; sum the points of the distinct codes; add the inconsistency points for medium or high.
7. **Learner writes:**
   1. `check_policy_facts` with the four issue codes and the registration comparison.
   2. The five detector functions.
   3. `POINTS` (copy the site's values from the table in the module docstring) and `score_signals`.
8. **Review checklist (tutor):**
   - Each issue dict has `code`, `clause` and `detail`.
   - Comparisons on dates use `>=` and `<=` for the period, so the start and end days count.
   - `score_signals` raises `ValueError` for an unknown code.
   - The inconsistency severity maps through `INCONSISTENCY_POINTS` and not through an `if` chain that forgets `high`.
   - No LLM call is in either module.
9. **Common mistakes:**
   - Using `<` for the end of the policy period. Spot it: a loss on the last day is wrongly rejected.
   - Summing a duplicated code twice. Spot it: `set(codes)` removes duplicates in `score_signals`.
   - Checking the night window with string times. Spot it: `"9:30"` compares wrongly against `"22:00"`.
10. **Verify:** from the learner folder, `pytest tests/test_policy_check.py tests/test_motor_fraud.py -q`. Pass: 16 collected items, all green. A hand check: `score_signals(["WATCHLIST_GARAGE", "SURVEYOR_DOUBTS_CAUSE"], "high")["score"]` is 70.
11. **Known reference issues:** `check_policy_facts` takes a `claim` argument it does not use. It is kept for the later LLM step, and the learner may delete it. The earlier `domain/fraud.py` flags and the scored `motor_fraud.py` are two paths until the graph uses the score (ADR-006).
12. **Recall questions after the stage:**
    1. Why is a policy failure a reject without a coverage call? <details><summary>Answer key (tutor only)</summary>Points: the policy is a fact; the graph skips the LLM and the amount (M3 acceptance).</details>
    2. What does `repeat_claimant` count? <details><summary>Answer key (tutor only)</summary>Points: earlier claims on the policy in 12 months before the loss.</details>
    3. Why is the score in code and not from the LLM? <details><summary>Answer key (tutor only)</summary>Points: the score sets a queue; it must be explainable and repeatable.</details>
13. **Done when:** both test files pass and the learner can list the points from memory.

### Stage F4.2: The three queues and the override note

1. **Goal:** `choose_queue` sends each claim to AUTO_APPROVE, ADJUSTER_REVIEW or SIU_INVESTIGATION by the site's rules, and `override_needs_note` flags an override with no note.
2. **Files the learner creates or edits:** `app/domain/motor_route.py`.
3. **Reference:** `code/app/domain/motor_route.py:10-14` (queue names and thresholds), `:17-32` (`choose_queue`), `:35-38` (`override_needs_note`); `code/tests/test_motor_route.py:23-53`.
4. **Concepts to look up:** keyword-only arguments (`*`), `Decimal` comparison, `str.strip`, the order of `if` branches.
5. **Concept questions before coding:**
   1. Why is the SIU check the first `if`? <details><summary>Answer key (tutor only)</summary>Points: the highest risk must win over every other reason.</details>
   2. Why does a total loss go to the adjuster even when auto-approve looks clean? <details><summary>Answer key (tutor only)</summary>Points: the site says a total loss always needs a claims officer.</details>
   3. Why is a payable exactly at the limit still auto-approve? <details><summary>Answer key (tutor only)</summary>Points: the site says at or under 50,000.</details>
6. **Pseudocode:**
   1. If score is 50 or more, return SIU.
   2. If score is 25 or more, or the recommendation is REJECT, or total loss, return ADJUSTER.
   3. If payable is above the limit, or coverage is not confident, return ADJUSTER.
   4. Otherwise return AUTO_APPROVE.
   5. `override_needs_note`: map approve to APPROVE and reject to REJECT; true when they differ and the note is blank after stripping.
7. **Learner writes:**
   1. The three queue names and the two thresholds.
   2. `choose_queue` with keyword-only arguments in the order of the checks above.
   3. `override_needs_note`.
8. **Review checklist (tutor):**
   - The SIU branch comes before every adjuster branch.
   - A recommended rejection can never reach AUTO_APPROVE.
   - `payable > auto_limit` is strict, so the limit itself is auto-approve.
   - The note check strips whitespace before the test.
   - The function returns a plain `bool`.
9. **Common mistakes:**
   - Checking the score with `>` instead of `>=`. Spot it: a score of 50 is wrongly an adjuster claim.
   - Testing `note == ""` without stripping. Spot it: `"   "` passes as a note.
   - Forgetting the total-loss branch. Spot it: `test_total_loss_and_large_payable_go_to_adjuster` fails.
10. **Verify:** from the learner folder, `pytest tests/test_motor_route.py -q`. Pass: 6 collected, all green.
11. **Known reference issues:** `choose_queue` is not called from the graph yet. The API does not call `override_needs_note` (stage F6.2; DESIGN.md section 12 items 11 and 12).
12. **Recall questions after the stage:**
    1. Which queue does a score of 30 go to? <details><summary>Answer key (tutor only)</summary>Points: ADJUSTER_REVIEW.</details>
    2. Why is the AI never allowed to reject alone? <details><summary>Answer key (tutor only)</summary>Points: a rejection harms a customer; a human signs it (ADR-006 and the site's business rules).</details>
    3. What does an override without a note break? <details><summary>Answer key (tutor only)</summary>Points: the audit has no reason for a decision that differs from the AI (site M4).</details>
13. **Done when:** `tests/test_motor_route.py` passes and the learner can name the three thresholds.

**Phase F4 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (`tests/test_policy_check.py`, `tests/test_motor_fraud.py`, `tests/test_motor_route.py`), *Read statically* (the policy check, the points and the queue rules as pure functions), and *Untested* (the queues inside the graph, which are wired in Stage F7.2, and the 25 and 50 bands on real claims).
- **Four senior interview questions:**
  1. Why does the score, not the LLM, pick the queue? <details><summary>Hint (tutor only)</summary>Hint: explainable points; ADR-006; the LLM supplies only the severity.</details>
  2. How would you tune the 25 and 50 bands without moving the goalposts? <details><summary>Hint (tutor only)</summary>Hint: freeze the labelled pack before tuning, and record each change in an ADR (ADR-006).</details>
  3. How would you explain an SIU referral to a customer? <details><summary>Hint (tutor only)</summary>Hint: name the clause and the reason; keep internal signals internal.</details>
  4. How do you know the fraud check works? <details><summary>Hint (tutor only)</summary>Hint: each signal is a pure rule with its own test; CLM-1019 scores 70 by hand; precision and recall come from the labelled scorecard, which has not been run (DESIGN section 13, Q6).</details>
  Critique the learner's answers bluntly.

## Phase F5: Customer letter and scorecard (extra)

Delivers: a template letter whose amounts come from the calculation, and the scorecard metrics. Done when (PHASES.md): the letter test and the scorecard test pass.

### Stage F5.1: The customer letter

1. **Goal:** `render_letter` states the exact payable and breakdown from the calculation, for both the approval and the rejection.
2. **Files the learner creates or edits:** `app/domain/letter.py`.
3. **Reference:** `code/app/domain/letter.py:9-22` (`render_letter`); `code/tests/test_letter_and_scorecard.py:11` (the letter test).
4. **Concepts to look up:** f-string format `{value:,.2f}`, `Decimal` in f-strings, `str.join`.
5. **Concept questions before coding:**
   1. Why are the letter amounts passed in and not computed in the template? <details><summary>Answer key (tutor only)</summary>Points: the template formats only; the calculation stays in `motor.py` (ADR-008).</details>
   2. What does `{Decimal('1234.5'):,.2f}` print? <details><summary>Answer key (tutor only)</summary>Points: `1,234.50`.</details>
6. **Pseudocode:**
   1. `render_letter`: branch on APPROVED or not; build the lines; join with blank lines and the team signature.
7. **Learner writes:** `render_letter` with the approval and rejection branches.
8. **Review checklist (tutor):**
   - The approval letter prints the payable with `,.2f` and the breakdown keys from `breakdown`.
   - The file does formatting only, with no arithmetic (ADR-008).
   - No LLM call is in the file.
9. **Common mistakes:**
   - Computing the amount inside the template. Spot it: the letter has arithmetic, not only formatting (ADR-008).
   - Printing the payable without two decimal places. Spot it: `1234.5` instead of `1,234.50`.
10. **Verify:** from the learner folder, `pytest tests/test_letter_and_scorecard.py -k approval_letter -q`. Pass: 1 passed. The whole file runs in Stage F5.2.
11. **Known reference issues:** the template letter differs in wording from the site's LLM letter (ADR-008).
12. **Recall questions after the stage:**
    1. Why is the letter not written by an LLM? <details><summary>Answer key (tutor only)</summary>Points: the amounts must match the calculation; the template cannot invent one.</details>
    2. What does the approval branch need that the rejection branch does not? <details><summary>Answer key (tutor only)</summary>Points: the breakdown keys; a policy-failed claim has none (Stage F7.3).</details>
    3. Which text must the approval letter print exactly? <details><summary>Answer key (tutor only)</summary>Points: the payable to two decimal places, and the breakdown lines.</details>
13. **Done when:** the approval-letter test passes and the learner can say which amounts come from the calculation.

### Stage F5.2: The scorecard metrics

1. **Goal:** `scorecard` computes route accuracy, recommendation accuracy, precision, recall, payable accuracy, straight-through rate, average cost and average latency over labelled rows. `wrong_answers` lists the ids that missed.
2. **Files the learner creates or edits:** `evals/scorecard.py`.
3. **Reference:** `code/evals/scorecard.py:11-12` (`_pct`), `:15-39` (`scorecard`), `:42-48` (`wrong_answers`); `code/tests/test_letter_and_scorecard.py:46` (metrics on four rows), `:57` (wrong answers).
4. **Concepts to look up:** `round`, `sum` with a start value, zero-division guards, list comprehensions.
5. **Concept questions before coding:**
   1. What does `_pct` return when the denominator is zero? <details><summary>Answer key (tutor only)</summary>Points: `None`, so an empty class is not shown as 0 percent.</details>
   2. Why keep the wrong answers list? <details><summary>Answer key (tutor only)</summary>Points: the site says explain every wrong answer; the list names the claims to open.</details>
6. **Pseudocode:**
   1. `_pct`: return `None` for a zero denominator; else the percentage rounded to one place.
   2. `scorecard`: refuse an empty list; count the route, recommendation, precision, recall, payable and straight-through matches; average the cost and latency.
   3. `wrong_answers`: list the ids whose route or recommendation missed.
7. **Learner writes:** `_pct` and `scorecard` with every metric key named as in the test, and `wrong_answers`.
8. **Review checklist (tutor):**
   - `scorecard` raises `ValueError` for no rows.
   - Payable accuracy counts only rows whose expected payable is not `None`.
   - Cost is summed as `Decimal`, not `float`.
   - No LLM call is in the file.
9. **Common mistakes:**
   - Counting rejected claims in payable accuracy. Spot it: the denominator includes rows with no payable.
   - Dividing by the row count when the class is empty. Spot it: a zero-division error.
   - Summing cost as floats. Spot it: the average is off by a cent.
10. **Verify:** from the learner folder, `pytest tests/test_letter_and_scorecard.py -q`. Pass: 5 collected, all green. Hand check: the four-row fixture gives route accuracy 50.0 and average cost `Decimal("0.45")`.
11. **Known reference issues:** the scorecard runner that feeds 20 labelled claims is written on 28 Nov (Stage F8.3). Before that it was not.
12. **Recall questions after the stage:**
    1. What does the straight-through rate measure? <details><summary>Answer key (tutor only)</summary>Points: the share of claims auto-approved without a human.</details>
    2. Why is one scorecard number not enough? <details><summary>Answer key (tutor only)</summary>Points: precision and recall trade off; the wrong-answer list explains the misses.</details>
    3. Why must payable accuracy skip rows with no expected payable? <details><summary>Answer key (tutor only)</summary>Points: those rows would count as misses for a number that does not exist.</details>
13. **Done when:** all five tests pass and the learner can explain each metric from its numerator and denominator.

**Phase F5 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the five tests in `tests/test_letter_and_scorecard.py` once both stages are done), *Read statically* (the template letter wording against the LLM letter in ADR-008), and *Untested* (the scorecard over 20 labelled claims, which Stage F8.3 runs, and any live scorecard).
- **Four senior interview questions:**
  1. How do you know a scorecard number is honest? <details><summary>Hint (tutor only)</summary>Hint: labelled rows, the denominator, and the wrong-answer list; the runner in Stage F8.3 covers 20 claims.</details>
  2. How do you keep the template letter honest when an LLM letter reads differently? <details><summary>Hint (tutor only)</summary>Hint: the amounts come from the calculation (ADR-008); compare wording, not figures.</details>
  3. How would you test that a letter never states a payable different from the calculation? <details><summary>Hint (tutor only)</summary>Hint: assert the string built from the breakdown; a disagreement is a finding.</details>
  4. What sample size would make these scorecard numbers trustworthy? <details><summary>Hint (tutor only)</summary>Hint: a small labelled set gives wide error bars; state the sample size next to every number.</details>
  Critique the learner's answers bluntly.

## Phase F6: Container, wiring and the open steps (not built)

Delivers: a Dockerfile checked statically, and the wiring steps that are designed but not written. Done when (PHASES.md): `test_dockerfile_runs_the_api_factory_on_port_8000` passes, and the wiring stage is recorded as open.

### Stage F6.1: The Dockerfile and its static test

1. **Goal:** the Dockerfile starts the API factory on port 8000 with no key inside, and the static test proves both.
2. **Files the learner creates or edits:** `deploy/Dockerfile`, `tests/test_deploy_files.py`.
3. **Reference:** `code/deploy/Dockerfile:1-13` (whole file); `code/tests/test_deploy_files.py:9` (no key and the policy path), `:17` (the factory and port); `code/deploy/main.bicep:109` (`maxReplicas: 1`).
4. **Concepts to look up:** `FROM python:3.12-slim`, `COPY`, `RUN pip install --no-cache-dir`, `CMD` in exec form, `uvicorn --factory`, `re.search`.
5. **Concept questions before coding:**
   1. Why is `requirements.txt` copied before the code? <details><summary>Answer key (tutor only)</summary>Points: the dependency layer is cached when only code changes.</details>
   2. Why is no key in the image? <details><summary>Answer key (tutor only)</summary>Points: an image is shared; the key comes from Key Vault at run time.</details>
   3. Why the factory flag? <details><summary>Answer key (tutor only)</summary>Points: `app.main` has no module-level app, so the factory builds it with the environment.</details>
6. **Pseudocode:**
   1. Base image, working folder, and the two environment flags.
   2. Copy `requirements.txt` and install.
   3. Copy `app` and the policy JSON to `/app/policy.json`.
   4. Expose 8000 and run the factory.
   5. The test reads the file text and checks the key is absent, the policy path matches the Bicep default, and the factory and port appear.
7. **Learner writes:**
   1. `deploy/Dockerfile` in the order above.
   2. `tests/test_deploy_files.py` with the two functions.
8. **Review checklist (tutor):**
   - No `AZURE_API_KEY=` line anywhere in the Dockerfile.
   - The policy path is `/app/policy.json` in both the Dockerfile and the Bicep parameter.
   - The `CMD` uses `--factory` and port 8000.
   - The test reads text only and never runs Docker.
9. **Common mistakes:**
   - Copying `.env` into the image. Spot it: the static test should fail if you add the file.
   - Forgetting `--factory`. Spot it: uvicorn looks for a module-level `app` that does not exist.
   - Testing the image by building it. Spot it: this stage is static; a build is a live step.
10. **Verify:** from the learner folder, `pytest tests/test_deploy_files.py -q`. Pass: 2 collected, green. Build and run are a live step and are not run here.
11. **Known reference issues:** the image is not built or run (`code/README.md`, not built or tested).
12. **Recall questions after the stage:**
    1. Why does the Dockerfile not hold the key? <details><summary>Answer key (tutor only)</summary>Points: secrets stay in Key Vault; the image is shared.</details>
    2. Why is the Bicep replica count tied to the image? <details><summary>Answer key (tutor only)</summary>Points: one SQLite file means one replica (ADR-007).</details>
    3. What does a static test prove about a Dockerfile? <details><summary>Answer key (tutor only)</summary>Points: the text rules; not that the image builds.</details>
13. **Done when:** the static test passes and the learner can say what the build step would prove that the test does not.

### Stage F6.2: Wiring the new steps into the graph (written in the open-items pass; the walk-through is F7.1 to F7.3)

1. **Goal:** the learner designs, and then writes if they choose, the wiring of `policy_check`, `motor_fraud` and `motor_route` into the graph, and the override check in the resume route. The reference code does not do this.
2. **Files the learner creates or edits:** `app/graph/build.py`, `app/graph/nodes_decision.py`, `app/api/claims.py` (the resume route), plus new node functions.
3. **Reference:** `code/app/graph/build.py:37-55` (`build_claim_graph`, current two-state routing at 32-34); `code/app/api/claims.py:74-107` (resume; hash check 102-104; owner check 98-99). The reference has no wiring for the fix-pass modules.
4. **Concepts to look up:** `add_node`, `add_conditional_edges`, `Command(resume=...)`, `interrupt()` placement (no write above it), `HTTPException(400)`.
5. **Concept questions before coding:**
   1. Which node must run before `interrupt()`, and which must not write? <details><summary>Answer key (tutor only)</summary>Points: decisions and checks run first; no database write above `interrupt()` (the node re-runs on resume).</details>
   2. Where should the override note check run, and why there? <details><summary>Answer key (tutor only)</summary>Points: in the API before resume, and in the graph too, so no caller skips it.</details>
   3. What must the queue decide that the current two-state router cannot? <details><summary>Answer key (tutor only)</summary>Points: SIU as a separate queue with its own reviewer.</details>
6. **Pseudocode:**
   1. Add a node that calls `choose_queue` from the score and facts, and stores the queue in state.
   2. Route the queue: AUTO_APPROVE to finish; the other two to `reviewer_interrupt`.
   3. In `resume_claim`, after the owner check, call `override_needs_note` with the stored recommendation; if true, return 400 before any state change.
   4. Attach the letter to `finish` from the template in `letter.py`.
7. **Learner writes:** the node, the router change, the API check and the letter call, each with a test first. Write the tests before the wiring.
8. **Review checklist (tutor):**
   - No write sits above `interrupt()`.
   - The override check returns 400 before `begin_resume`, so the claim status does not change.
   - The owner check still runs before the note check.
   - Each new edge has a test that proves the route.
9. **Common mistakes:**
   - Writing the queue to the database before `interrupt()`. Spot it: the write runs again on resume.
   - Checking the note after `begin_resume`. Spot it: a 400 leaves the claim stuck in `resuming`.
   - Changing the API without a test. Spot it: the existing resume tests still pass and hide the gap.
10. **Verify:** after the wiring, `pytest -q` from the learner folder. Pass: the existing 110 tests still pass, plus the new tests. Until then, the check is `grep -n "choose_queue" app/graph/*.py`, which should find a call.
11. **Known reference issues:** this stage is open (DESIGN.md section 12, items 11 and 12). The reference routes on the earlier two-state decision.
12. **Recall questions after the stage:**
    1. Why does the graph need the queue and not only the API check? <details><summary>Answer key (tutor only)</summary>Points: a direct caller of the graph must not skip the review.</details>
    2. What happens if the note check runs after `begin_resume`? <details><summary>Answer key (tutor only)</summary>Points: the claim is stuck in `resuming`.</details>
    3. Which test proves the owner still cannot resume? <details><summary>Answer key (tutor only)</summary>Points: `test_claim_owner_cannot_resume_own_claim_even_with_the_reviewer_role`.</details>
13. **Done when:** the learner's wiring passes the full suite, or the learner records in the retro that the wiring is still open.

**Phase F6 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (`tests/test_deploy_files.py`, 2 tests, if the learner wrote them), *Read statically* (the Dockerfile text and the wiring design in Stage F6.2), and *Untested* (the image build and run, and the graph wiring, which is still open).
- **Four senior interview questions:**
  1. Why does the Dockerfile not hold the key, and how is that checked? <details><summary>Hint (tutor only)</summary>Hint: secrets stay in Key Vault and the image is shared; a static test reads the text, and the build is a live step.</details>
  2. How do you keep a new graph step from skipping review? <details><summary>Hint (tutor only)</summary>Hint: write the edge test first; no write sits above `interrupt()`; the route test proves the edge.</details>
  3. What would you check before a container image goes to a registry? <details><summary>Hint (tutor only)</summary>Hint: no key or `.env` in the image; the policy file is at `/app/policy.json`; the build itself is a live step.</details>
  4. Which is riskier to wire first, the override note or the queue route, and why? <details><summary>Hint (tutor only)</summary>Hint: an unchecked override lets a note-free change through; a wrong queue sends the claim to the wrong reviewer.</details>
  Critique the learner's answers bluntly.

## Phase F7: Open-items pass (27 Nov 2026): motor wiring, override note, list endpoint

Delivers: the motor path in the graph, read through a `DocumentReader` interface with a fake, the override note in the resume route, and `GET /api/claims`. Done when (PHASES.md): `test_motor_graph.py`, `test_motor_api.py` and `test_readers.py` pass with the fake reader. The LLM reader is not in this stage.

### Stage F7.1: Reading documents and the policy check

1. **Goal:** a motor claim's facts come from a `DocumentReader`, merge without overwriting, and a failed policy check skips coverage and the amount.
2. **Files the learner creates or edits:** `app/domain/readers.py`, `app/schemas_motor.py`, `app/graph/nodes_motor.py`, `tests/fakes.py`, `tests/test_readers.py`.
3. **Reference:** `code/app/domain/readers.py:17` (`DocumentReader.read`), `:22-32` (`read_motor_facts`: merge at 26-28, validation at 30-32); `code/app/schemas_motor.py:13` (`SurveyLine`), `:23` (`MotorFacts`); `code/app/graph/nodes_motor.py:23-43` (`motor_extract`), `:45-72` (`motor_policy_check`), `:75-76` (`route_after_motor_policy`); `code/tests/fakes.py` (whole file).
4. **Concepts to look up:** `typing.Protocol`, pydantic `ValidationError`, `Literal`, `Decimal` fields, `model_dump(mode="json")`, a conditional edge function.
5. **Concept questions before coding:**
   1. Why does the merge raise on a conflict instead of letting the later document win? <details><summary>Answer key (tutor only)</summary>Points: two documents that disagree are a contradiction, and contradictions are fraud evidence; silent overwrite hides it.</details>
   2. Why is the FIR date a separate field and not compared inside the reader? <details><summary>Answer key (tutor only)</summary>Points: a different FIR date is a fraud signal (25 points), not a read error; the fraud node compares the two dates.</details>
   3. Why does a failed policy check go straight to fraud and not to coverage? <details><summary>Answer key (tutor only)</summary>Points: no coverage call is paid for a claim the policy already fails; the fraud score and the queue still apply.</details>
6. **Pseudocode:**
   1. For each document, ask the reader for its fields and merge them; raise if a key already has a different value.
   2. Validate the merged dict as `MotorFacts`; wrap a validation error as `ExtractionError`.
   3. In `motor_extract`, dump the facts to JSON-safe state and build the three money facts the coverage prompt reads.
   4. In `motor_policy_check`, call `check_policy_facts`; on issues, write a `not_covered` verdict and zero payable.
   5. The conditional edge returns `motor_fraud` when there are issues, else `retrieve_clauses`.
7. **Learner writes:** the merge loop with its conflict check; the `FakeDocumentReader`; the two node factories; the edge function. Write `test_readers.py` first.
8. **Review checklist (tutor):**
   - The conflict check runs before the overwrite.
   - `model_dump(mode="json")` is used before anything enters the graph state.
   - The failed-policy verdict has zero payable and an empty breakdown.
   - The edge function names only nodes that exist in `build.py`.
9. **Common mistakes:**
   - Letting `merged[key] = value` run before the check. Spot it: `test_documents_that_disagree_on_a_field_raise_and_do_not_overwrite` fails.
   - Passing `Decimal` objects into state. Spot it: the SQLite checkpointer cannot store them as plain JSON.
   - Calling the coverage model on the failed path. Spot it: `test_failed_policy_check_skips_coverage_and_the_amount` raises because the fake model has no reply.
10. **Verify:** `pytest tests/test_readers.py tests/test_motor_graph.py -q`. Pass: the reader tests pass; `test_failed_policy_check_skips_coverage_and_the_amount` passes.
11. **Known reference issues:** the LLM reader is not written, so there is no production read of a PDF (DESIGN.md section 12, item 13).
12. **Recall questions after the stage:**
    1. Which document-merge case would be silently wrong without the check? <details><summary>Answer key (tutor only)</summary>Points: two different loss dates; the second would overwrite the first.</details>
    2. Why does `motor_policy_check` write `payable` as a string? <details><summary>Answer key (tutor only)</summary>Points: graph state must be JSON-safe; Decimal is stored as a string (ADR-002 style).</details>
    3. What does the failed-policy test prove that a passing test would not? <details><summary>Answer key (tutor only)</summary>Points: that no model call happens; an empty fake model would raise if one did.</details>
13. **Done when:** the reader tests and the failed-policy test pass, and the learner can say why the FIR date is not an error.

### Stage F7.2: The motor amount, fraud score, queues and the wiring

1. **Goal:** the motor amount is line by line in Decimal, the fraud score is points, the queue sets the decision, and `build.py` joins the two paths.
2. **Files the learner creates or edits:** `app/graph/nodes_motor.py` (`motor_assess`), `app/graph/nodes_motor_route.py`, `app/graph/build.py`, `app/domain/decision.py`.
3. **Reference:** `code/app/graph/nodes_motor.py:83-118` (`motor_assess`), `:79-80` (`route_after_citations`); `code/app/graph/nodes_motor_route.py:29-52` (`_signal_codes`), `:55-86` (`make_motor_fraud`), `:88-123` (`make_motor_route`); `code/app/graph/build.py:43-49` (`route_by_claim_type`, `route_after_decide`), `:52-86` (`build_claim_graph`; the edge wiring is at 71-82); `code/app/domain/decision.py:30-` (`decision_hash` with `queue`); `code/app/domain/motor.py:17-22` (`age_in_months`).
4. **Concepts to look up:** `add_conditional_edges`, a router that returns a node name, a `zip` over a pipeline list, `Decimal` quantize, a payload hash over sorted lists.
5. **Concept questions before coding:**
   1. Why is `check_citations` taken out of the zip edges? <details><summary>Answer key (tutor only)</summary>Points: it now branches to `motor_assess` or `calculate_payable`; a single outgoing edge cannot do both.</details>
   2. Why must the queue sit inside the payload hash? <details><summary>Answer key (tutor only)</summary>Points: a reviewer must approve the queue they were shown; otherwise an SIU claim could be approved as an adjuster claim.</details>
   3. Why is the age counted in whole months and not days? <details><summary>Answer key (tutor only)</summary>Points: DEP-1 bands are in months; the day-of-month rule decides whether the current month counts.</details>
6. **Pseudocode:**
   1. If covered, compute the age, call `assess_lines` with the policy's depreciation table, then `assess_claim`; otherwise write zero payable.
   2. Score the fraud rules into codes, then `score_signals` with the inconsistency severity.
   3. Call `choose_queue`; the decision is `auto_approve` only for AUTO_APPROVE.
   4. Hash the decision, payable, flags, clauses and the queue.
   5. In `build.py`, branch after intake, keep `check_citations` out of the zip, and send `motor_route` through `route_after_decide`.
7. **Learner writes:** `motor_assess`, `_signal_codes`, `make_motor_route`, the three edits in `build.py`. Write `test_motor_graph.py` assertions first.
8. **Review checklist (tutor):**
   - Money is `Decimal` from the policy table and survey strings only.
   - The SIU claim scores 70 and reaches the SIU queue.
   - No edge leaves a node twice (`check_citations` has one conditional edge).
   - The queue is in the hash.
9. **Common mistakes:**
   - Forgetting `check_citations` in the zip, which keeps the general edge and skips the motor path. Spot it: `test_clean_motor_claim_runs_every_motor_node_in_order` shows no `motor_assess`.
   - Using floats for depreciation. Spot it: the quantized totals stop matching 12,050.00.
   - Leaving the queue out of the hash. Spot it: `test_payload_hash_binds_the_queue` fails.
10. **Verify:** `pytest tests/test_motor.py tests/test_motor_graph.py tests/test_age_and_prices.py -q`. Pass: CLM-M1001 is 12,050.00 and CLM-M1019 scores 70.
11. **Known reference issues:** the rates in `core/prices.py` are assumptions and are not checked (DESIGN.md section 0, row 24). `nodes_decision.py` was 167 lines and is split on 28 Nov (Stage F8.3).
12. **Recall questions after the stage:**
    1. Which motor edge would a missing `check_citations` change break? <details><summary>Answer key (tutor only)</summary>Points: the edge from citations to `motor_assess`; the claim would skip the amount.</details>
    2. Why is the recommendation derived from the verdict and not stored by the LLM? <details><summary>Answer key (tutor only)</summary>Points: the LLM only judges coverage; the recommendation is a code mapping (ADR-006).</details>
    3. Which test shows that the owner cannot approve an SIU claim? <details><summary>Answer key (tutor only)</summary>Points: `test_owner_cannot_resume_own_motor_claim_in_the_graph`.</details>
13. **Done when:** the motor graph tests pass and the learner can name the queue for score 50 and for payable above 50,000.

### Stage F7.3: The override note, the claims list and the letter

1. **Goal:** a reviewer cannot override the AI without a note; a caller sees only their claims; the detail carries the letter.
2. **Files the learner creates or edits:** `app/api/claims.py`, `app/graph/nodes_review.py`, `tests/test_motor_api.py`.
3. **Reference:** `code/app/api/claims.py:51-56` (`list_claims`), `:101-107` (`pending` and the override check), `:85-107` (`resume_claim`, the order of checks); `code/app/graph/nodes_review.py:75-84` (the letter block in `finish`); `:34` (the queue in the reviewer payload).
4. **Concepts to look up:** `response_model=list[...]`, a route with `""` under a prefix, `HTTPException(400)`, the order of checks in a handler.
5. **Concept questions before coding:**
   1. Why is the override check placed before `begin_resume` and after the hash check? <details><summary>Answer key (tutor only)</summary>Points: a 400 must leave the claim `awaiting_review`; the hash check comes first so a wrong hash is still a 409.</details>
   2. What does the list query filter on, and why is that enough? <details><summary>Answer key (tutor only)</summary>Points: `user_id` from the header via `list_for_user`; no body value is read.</details>
   3. Why can an empty AI recommendation never satisfy the override rule? <details><summary>Answer key (tutor only)</summary>Points: `""` is not `APPROVE` or `REJECT`, so any action needs a note: a safe default.</details>
6. **Pseudocode:**
   1. Route `GET /claims`: call `list_for_user` with the header user id; map each row to `ClaimOut`.
   2. In `resume_claim`, after the owner check and the hash check, call `override_needs_note` with the stored recommendation; raise 400 if true.
   3. In `finish`, for a motor claim, render the letter from the approval status and breakdown.
   4. In `get_claim`, return `letter` from the graph state.
7. **Learner writes:** the list route, the override check, the letter block; `test_motor_api.py` before the code.
8. **Review checklist (tutor):**
   - The override check runs after the owner refusal.
   - It runs before `begin_resume`.
   - The list route takes no user id from the query or the body.
   - The letter's approved branch only runs when the breakdown has its keys.
9. **Common mistakes:**
   - Checking the note after `begin_resume`. Spot it: `test_override_without_a_note_is_400_and_the_claim_keeps_waiting` shows `resuming`.
   - Reading `user_id` from a query parameter. Spot it: the cross-user list test fails.
   - Rendering the approved letter for a policy-failed claim (no breakdown keys). Spot it: a KeyError at finish.
10. **Verify:** `pytest tests/test_motor_api.py -q`. Pass: 4 tests green. Then `pytest -q` for the whole suite.
11. **Known reference issues (closed 28 Nov):** a reviewer can no longer approve a policy-failed motor claim (DESIGN.md section 12, item 16; Stage F8.2). Signed tokens are the decided default (item 15; Stage F8.1).
12. **Recall questions after the stage:**
    1. What stays unchanged in the database after a 400 on resume? <details><summary>Answer key (tutor only)</summary>Points: the status stays `awaiting_review`; `begin_resume` never ran.</details>
    2. How does a caller see another user's claim in the list? <details><summary>Answer key (tutor only)</summary>Points: they cannot: the filter is the header user id, and the test shows the separation.</details>
    3. Why does the letter use the payable from the calculation and not from the LLM? <details><summary>Answer key (tutor only)</summary>Points: money is never LLM output (DESIGN.md section 4, D3).</details>
13. **Done when:** the four API tests pass and the learner can say what the 400 protects against.

**Phase F7 end.**

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (only what the learner ran), *Read statically* (the reader, the motor nodes, the wiring, the resume route) and *Untested* (the LLM reader, the 20-claim scorecard, the teardown script, the rupee rates, a real process restart).
- **Four senior interview questions:**
  1. Why does a reader's disagreement raise instead of being resolved by the model? <details><summary>Hint (tutor only)</summary>Hint: a contradiction between documents is fraud evidence (ADR-003 style: fail closed).</details>
  2. Why is the queue bound into the payload hash? <details><summary>Hint (tutor only)</summary>Hint: the reviewer must approve what they saw; test `test_payload_hash_binds_the_queue`.</details>
  3. What does the header-role limit allow, and what would signed tokens change? <details><summary>Hint (tutor only)</summary>Hint: any caller can send another id with the reviewer header; a validated token fixes it (DESIGN.md section 12, items 9 and 15).</details>
  4. Why does the cost function carry assumed rates, and what must happen before a cost is quoted? <details><summary>Hint (tutor only)</summary>Hint: check the provider's live price and today's rate; the test checks arithmetic, not the price.</details>


## Phase F8: Signed tokens, policy-failed approval, node split and the scorecard (28 Nov 2026, extra)

Delivers: HMAC bearer tokens for identity and role, a guard that stops a reviewer approving a policy-failed motor claim, the coverage nodes split out of `nodes_decision.py`, and the 20-claim labelled pack with its scorecard runner. Done when (PHASES.md row F8): `test_auth_tokens.py`, `test_policy_failed_approval.py` and `test_scorecard_runner.py` pass, and the full offline suite is green.

### Stage F8.1: Signed bearer tokens

1. **Goal:** `get_identity` reads `Authorization: Bearer <token>`, verifies the HMAC-SHA256 signature in constant time, checks `exp`, and returns the user id and role from the token. `X-User-Id` and `X-User-Roles` are never read. The reviewer gate is `require_reviewer`.
2. **Files the learner creates or edits:** `app/auth.py`, `app/main.py` (the `token_secret` argument), `tests/test_auth_tokens.py`.
3. **Reference:** `code/app/auth.py:31-38` (`check_secret`, fail fast), `:54-61` (`issue_token`), `:63-82` (`verify_token`; signature 65-70, expiry 79-80), `:84-89` (`get_identity`), `:91-93` (`get_current_user`), `:95-101` (`require_reviewer`); `code/app/main.py:38-40` (secret from env or argument), `:55` (`app.state.token_secret`); `code/tests/helpers.py` (`bearer`, `TEST_TOKEN_SECRET`); `docs/adr/ADR-009-signed-bearer-tokens.md`.
4. **Concepts to look up:** `hmac.new(key, msg, hashlib.sha256)`, `hmac.compare_digest`, `base64.urlsafe_b64encode` and why the padding is stripped, `str.split(".")`, `time.time()`, FastAPI `Request.app.state`, `Depends` chaining (`get_current_user` depends on `get_identity`), `HTTPException(401)` versus `403`.
5. **Concept questions before coding:**
   1. Why compare signatures with `compare_digest` and not `==`? <details><summary>Answer key (tutor only)</summary>Points: `==` returns early at the first differing byte, so timing leaks how much of a forged signature matched. `compare_digest` takes the same time for any input of the same length.</details>
   2. Why check the signature before reading the payload? <details><summary>Answer key (tutor only)</summary>Points: an unverified payload is attacker-controlled. Parsing it before the signature check can run code paths on forged data. Verify first, then trust.</details>
   3. Why does a forged `X-User-Roles` header not matter any more? <details><summary>Answer key (tutor only)</summary>Points: the role comes from the signed payload only. The header is not read, so changing it changes nothing.</details>
6. **Pseudocode:**
   1. Read `Authorization`; if missing or not `Bearer `, raise 401.
   2. Split the token on `.` into body and signature; anything else is 401.
   3. Compute the expected signature over the body; compare with `compare_digest`; mismatch is 401.
   4. Decode the body; read `sub`, `role`, `exp`; any missing key or bad UUID is 401.
   5. If `exp` is not in the future, 401 ("token expired").
   6. Return the identity. `require_reviewer` checks the role is `reviewer`, else 403.
   <details><summary>View code: app/auth.py lines 63-82</summary>

   ```python
   63  def verify_token(secret: str, token: str, now: float | None = None) -> Identity:   # <-- line 63: the only trust entry point
   70      if not hmac.compare_digest(signature, expected):                                  # <-- line 70: constant-time compare
   79      if exp <= (time.time() if now is None else now):                                  # <-- line 79: expiry after the signature
   ```
   </details>
   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   # Compare the signature before decoding the payload, so forged data is never parsed.
   # The reference does this in verify_token; compare your version against lines 63-82.
   ```
   </details>
   <details><summary>Full reference code: app/auth.py (try it yourself first, then compare)</summary>

   See `code/app/auth.py` in full (99 lines). It is the reference; compare after writing your own.
   </details>
7. **Learner writes:** `verify_token` and `issue_token` (with a reason for every `401`), then `get_identity`, then the tests in `tests/test_auth_tokens.py`. Write the forged-header test first.
8. **Review checklist (tutor):**
   - Is `exp` checked after the signature?
   - Is every parse error a 401, not a 500?
   - Does `CLAIMSENSE_TOKEN_SECRET` fail fast when unset or shorter than 32 characters?
   - Are `X-User-Id` and `X-User-Roles` read nowhere in `app/`?
9. **Common mistakes:** comparing with `==`; decoding the payload before checking the signature; catching `Exception` and returning 401 for everything (hides bugs); forgetting base64 padding when decoding.
10. **Verify:** `python -m pytest -o addopts="" tests/test_auth_tokens.py -q`. Pass: 8 passed. Then `grep -rn "X-User" app/` returns nothing.
11. **Known reference issues:** no login endpoint exists; a token is valid until it expires (no revocation). The secret is the trust root and belongs in Key Vault in the deploy step. Production uses Entra ID tokens instead (ADR-009).
12. **Recall questions after the stage:**
    1. Why is the reviewer role inside the signed payload and not in a header? <details><summary>Answer key (tutor only)</summary>Points: a header is set by the caller. A signed payload can only be changed by someone who holds the secret.</details>
    2. What does a 401 mean here, and what does a 403 mean? <details><summary>Answer key (tutor only)</summary>Points: 401 is no valid identity. 403 is a valid identity without the role.</details>
    3. Name one thing this design still does not protect against. <details><summary>Answer key (tutor only)</summary>Points: a leaked secret or a stolen unexpired token; no revocation list.</details>
13. **Done when:** the eight token tests pass, the learner can say why the header version was unsafe, and `grep` finds no identity header read in `app/`.

### Stage F8.2: A reviewer cannot approve a policy-failed motor claim

1. **Goal:** when `policy_issues` is non-empty, a reviewer's `approve` is refused with 400 before any state change. `reject` is still allowed. The graph refuses it too.
2. **Files the learner creates or edits:** `app/domain/motor_route.py` (`approval_blocked_by_policy`), `app/api/claims.py` (the guard before `begin_resume`), `app/graph/nodes_review.py` (`PolicyFailedApprovalError` and the backstop), `tests/test_policy_failed_approval.py`.
3. **Reference:** `code/app/domain/motor_route.py:41-47` (`approval_blocked_by_policy`); `code/app/api/claims.py:110-111` (route guard), `:122-124` (the 400 on the backstop path); `code/app/graph/nodes_review.py:29-30` (`PolicyFailedApprovalError`), `:51-52` (graph guard); `code/tests/test_policy_failed_approval.py:43` (pure guard), `:50` (API), `:76` (graph).
4. **Concepts to look up:** a pure predicate for a business rule, a guard placed before the atomic state change (`begin_resume`), a backstop in a lower layer, `pytest.raises`.
5. **Concept questions before coding:**
   1. Why is the guard before `begin_resume` and not after? <details><summary>Answer key (tutor only)</summary>Points: after `begin_resume` the claim is `resuming`. A refusal would then need a status rollback. Before it, a 400 leaves the claim `awaiting_review` with no write.</details>
   2. Why keep a second check inside the graph? <details><summary>Answer key (tutor only)</summary>Points: a future route or script could call `graph.invoke` directly. The rule should hold at the lowest layer that decides the outcome.</details>
   3. Why is `reject` allowed on a policy-failed claim? <details><summary>Answer key (tutor only)</summary>Points: a rejection pays nothing, so it cannot pay out money that the policy does not cover. It still needs a human (the route never auto-rejects).</details>
6. **Pseudocode:**
   1. `approval_blocked_by_policy(issues, action)`: true when issues exist and the action is `approve`.
   2. In the route, after the owner and hash checks and the override note check, call it with the pending `policy_issues`; if true, raise 400 and stop.
   3. In `reviewer_interrupt`, after the hash check, call it again; if true, raise `PolicyFailedApprovalError`.
   4. In the route's `except`, map `PolicyFailedApprovalError` to 400 and set the claim back to `awaiting_review`.
   <details><summary>View code: app/api/claims.py lines 109-112</summary>

   ```python
   109  # Item 16: a claim that failed the policy check has no coverage and no amount, so it cannot be approved.
   110  if approval_blocked_by_policy(pending.get("policy_issues", []), body.action):   # <-- line 110: the guard
   111      raise HTTPException(status_code=400, detail="a claim that failed the policy check cannot be approved")
   ```
   </details>
   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   # The guard runs before begin_resume (line 110), so a refusal writes nothing.
   # Compare your order of checks with lines 104-112 of app/api/claims.py.
   ```
   </details>
   <details><summary>Full reference code: app/api/claims.py (try it yourself first, then compare)</summary>

   See `code/app/api/claims.py` in full (129 lines).
   </details>
7. **Learner writes:** the predicate, the route guard and the test for "approve refused, reject accepted" first.
8. **Review checklist (tutor):** is the guard before `begin_resume`? Does a refusal leave the claim `awaiting_review`? Is the test on a real policy-failed fixture (`CLM-M1014`)?
9. **Common mistakes:** placing the guard after `begin_resume`; checking `policy_issues` on the general path (it is only set for motor claims); returning 409 where the brief asks for 400.
10. **Verify:** `python -m pytest -o addopts="" tests/test_policy_failed_approval.py -q`. Pass: 3 passed.
11. **Known reference issues:** the guard relies on `policy_issues` being stored in the checkpoint. A checkpoint written before this pass would not have the key and would pass the guard; `pending.get(..., [])` defaults to no issues, so this is a real gap for old checkpoints. Note it in the retro.
12. **Recall questions after the stage:**
    1. Why does `reject` stay allowed? <details><summary>Answer key (tutor only)</summary>Points: no money leaves; a human still signs.</details>
    2. Which layer enforces the rule if someone removes the route guard? <details><summary>Answer key (tutor only)</summary>Points: `reviewer_interrupt` raises `PolicyFailedApprovalError`; the route maps it to 400 with the claim left waiting.</details>
    3. What does the old checkpoint gap teach? <details><summary>Answer key (tutor only)</summary>Points: state written by old code can lack new keys; read with defaults and say so.</details>
13. **Done when:** the three policy tests pass and the learner can explain the order of the checks in one sentence.

### Stage F8.3: Splitting the decision nodes and the 20-claim scorecard runner

1. **Goal:** `nodes_decision.py` holds only the payable, fraud and decide nodes, and the coverage and citation nodes move to `nodes_coverage.py` (each file under 150 lines). Then `data/claims_pack.json` (20 labelled motor claims) runs through the graph with fakes, and `python -m app.scorecard` prints the metrics.
2. **Files the learner creates or edits:** `app/graph/nodes_coverage.py` (new), `app/graph/nodes_decision.py` (trimmed), `app/graph/build.py` (imports), `app/scorecard.py`, `tests/test_scorecard_runner.py`. `data/claims_pack.json` is read-only for the learner: check the labels, do not change them to match the code.
3. **Reference:** split: `code/app/graph/nodes_coverage.py:18-25` (`_ask_model`), `:28-40` (`_verdict_or_unclear`), `:42-57` (`make_coverage`), `:59-75` (`check_citations`); `code/app/graph/nodes_decision.py:17-43` (`make_payable`), `:45-72` (`make_fraud`), `:74-104` (`make_decide`); `code/app/graph/build.py` (the two import lines). Scorecard: `code/app/scorecard.py:33-43` (`RecordingFake`, counts tokens per call), `:46-53` (`ScriptedReader`), `:64-97` (`run_claim`; the `try` at 74), `:99-104` (`run_pack`), `:107-117` (`by_outcome`), `:120-131` (`render`), `:134-` (`main`); `code/data/claims_pack.json` (20 claims); `code/tests/test_scorecard_runner.py:21` (pack shape), `:35` (metrics), `:45` (exact payables), `:52` (cost).
4. **Concepts to look up:** module cohesion (one reason to change per file); `from app.graph.nodes_coverage import ...`; the node factory pattern (`make_x(deps)` returns a function); `usage_metadata` on an AI message; `time.perf_counter`; an `argparse` entry point under `python -m`.
5. **Concept questions before coding:**
   1. Why split by "what changes together" rather than by line count? <details><summary>Answer key (tutor only)</summary>Points: the coverage nodes change with the prompt and the model; the decision nodes change with the money and fraud rules. Those are different reasons to change.</details>
   2. What breaks if `build.py` still imports from the old module? <details><summary>Answer key (tutor only)</summary>Points: an `ImportError` at graph build time, which the tests catch at collection.</details>
   3. Why are the expected payables computed by hand and not read from the app? <details><summary>Answer key (tutor only)</summary>Points: a label copied from the output proves nothing. An independent calculation can disagree with the code, and that disagreement is the finding.</details>
   4. Why does the cost come out to Rs. 0.30 and not Rs. 0.35? <details><summary>Answer key (tutor only)</summary>Points: three claims fail the policy check before any model call (no cost). 17 calls at Rs. 0.35 is Rs. 5.95; over 20 claims that is Rs. 0.30.</details>
   5. Why is the fraud precision 100% with four SIU routes, and what does that not prove? <details><summary>Answer key (tutor only)</summary>Points: precision is 4 of 4 flagged claims being fraud in this pack. Twenty claims cannot show a real false-positive rate; say so.</details>
6. **Pseudocode:**
   Split (coverage and decision nodes):
   1. Cut the coverage functions (and their helpers) into the new file with the same imports they use.
   2. Leave the payable, fraud and decide factories in the old file.
   3. Point `build.py` at the right module for each name.
   4. Check both files with `wc -l`.

   Scorecard runner:
   5. Load the pack. For each claim: validate the claim body with the request model, seed prior claims for the user, create the claim row.
   6. Build the graph with a fake that records tokens and returns the scripted reply.
   7. Invoke the graph; read the final state; catch any exception and record it as an error for that claim only.
   8. Build one row per claim: got and expected route, recommendation, fraud flag, payable, cost, latency, error.
   9. Pass the rows to the metrics and to the per-outcome report; print them.

   <details><summary>View code: app/graph/build.py import block</summary>

   ```python
   12  from app.graph.nodes_decision import (        # <-- line 12: the coverage names must come from the new module
   13      check_citations,
   14      make_coverage,
   ```
   </details>
   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   from app.graph.nodes_coverage import check_citations, make_coverage            # <-- changed
   from app.graph.nodes_decision import make_decide, make_fraud, make_payable     # <-- changed
   ```
   </details>
   <details><summary>Full reference code: app/graph/build.py (try it yourself first, then compare)</summary>

   See `code/app/graph/build.py` in full (86 lines).
   </details>
   <details><summary>View code: app/scorecard.py lines 64-79</summary>

   ```python
   64  def run_claim(item: dict[str, Any], repo: ClaimRepository, policies: Any, saver: SqliteSaver) -> dict[str, Any]:
   65      claim = ClaimIn.model_validate(item["claim"]).model_dump(mode="json")  # <-- line 65: the same contract as the API
   ...
   74      try:                                                                    # <-- line 74: one bad claim does not stop the run
   ```
   </details>
   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   # Record the error per claim (lines 74-79) rather than letting it end the run.
   # Compare with your own loop over the pack.
   ```
   </details>
   <details><summary>Full reference code: app/scorecard.py (try it yourself first, then compare)</summary>

   See `code/app/scorecard.py` in full (145 lines).
   </details>
7. **Learner writes:**
   1. The new `nodes_coverage.py` with the moved functions, and the two import lines in `build.py`.
   2. `RecordingFake`, then `run_claim` (the row fields), then `by_outcome`.
   3. Check two labels by hand before running: CLM-2001 (9,025.00) and CLM-2013 (total loss, 499,000.00).
8. **Review checklist (tutor):**
   - No name is defined twice; no unused import in either file; the graph still compiles.
   - Both split files are under 150 lines (`wc -l`).
   - The labels are not changed to match the output; every row has an error field; the fake records one tuple per call; the cost uses both token counts.
9. **Common mistakes:**
   - Leaving the moved function in both files. Spot it: a duplicate name.
   - Forgetting `CoverageVerdict` in the new file's imports.
   - A circular import from `nodes_decision` back to `nodes_coverage`.
   - Copying the output into the labels. Spot it: labels that match the code exactly, with no hand working.
   - Counting straight-through as "auto-approved" when a claim was recommended but routed elsewhere.
   - Forgetting that a retry is a second model call, and so a second cost.
   - Computing payable from the claimed amount instead of the survey lines.
10. **Verify:** from the learner folder, `wc -l app/graph/nodes_*.py` (both under 150) and `python -m pytest -o addopts="" -q` (all green). Then `python -m app.scorecard`. Pass: `Route accuracy: 100.0%`, `Cost per claim: Rs. 0.30`, `Wrong answers: none`. Then `python -m pytest -o addopts="" tests/test_scorecard_runner.py -q` (7 passed).
11. **Known reference issues:**
    - `tests/test_graph_flow.py` (154 lines) is over the 150-line guideline and was not split on 28 Nov.
    - The pack has motor claims only, because the site asks for motor claims (a health path is not in the site's scope). The generator that wrote the pack is not committed; the labels are the reviewed data.
    - The fake's fixed token count (2,500 in, 300 out) is the DESIGN section 11 estimate, not a measured count. Latency is near zero on fakes and is not a live measurement.
12. **Recall questions after the stage:**
    1. Which file would you open to change the coverage prompt? <details><summary>Answer key (tutor only)</summary>Points: `nodes_coverage.py`, through `app/domain/coverage.py` for the prompt text.</details>
    2. Why do the payable nodes not call the LLM? <details><summary>Answer key (tutor only)</summary>Points: money is plain Python (DESIGN section 6); the LLM only picks clause ids.</details>
    3. What would a wrong answer on CLM-2017 tell you? <details><summary>Answer key (tutor only)</summary>Points: the EARLY and WATCHLIST points (50) were not both scored, or the route rule changed. Check `motor_fraud` and `choose_queue`.</details>
    4. Why report accuracy per outcome as well as the overall number? <details><summary>Answer key (tutor only)</summary>Points: an overall 90% can hide a 0% on fraud. The per-outcome line shows which group fails.</details>
    5. What is the difference between a fake run and a live run here? <details><summary>Answer key (tutor only)</summary>Points: the fake returns the scripted reply, so routing is tested and the model's judgement is not. A live run measures the model.</details>
13. **Done when:** `python -m app.scorecard` prints 20 claims with no wrong answers, both split files are under 150 lines, the learner has hand-checked two payables, and the learner can say which module changes for a new fraud rule and which for a new prompt, and what the offline run does not prove.

**Phase F8 end.**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (only what the learner ran: `tests/test_auth_tokens.py`, `tests/test_policy_failed_approval.py`, `tests/test_scorecard_runner.py`), *Read statically* (the token code, the guard, the split modules), and *Untested* (a live sign-in, the Entra ID token path, key rotation, and a live model run).
- **Four senior interview questions:**
  1. Why is the signature checked before the payload is parsed? <details><summary>Hint (tutor only)</summary>Hint: an unverified payload is attacker-controlled; verify first, then trust (Stage F8.1).</details>
  2. Why does a policy-failed approval need a server-side guard, not only a UI? <details><summary>Hint (tutor only)</summary>Hint: the guard runs before `begin_resume`; the graph backstop covers a direct caller (Stage F8.2).</details>
  3. How would you rotate the signing secret without logging every user out? <details><summary>Hint (tutor only)</summary>Hint: two valid secrets during an overlap window; the secret lives in Key Vault. The reference has one secret and no rotation step (ADR-009).</details>
  4. What makes a 20-claim pack trustworthy, and what would you not claim from it? <details><summary>Hint (tutor only)</summary>Hint: labels worked by hand, independent of the code; 20 claims cannot show a real false-positive rate.</details>
  Critique the learner's answers bluntly.
