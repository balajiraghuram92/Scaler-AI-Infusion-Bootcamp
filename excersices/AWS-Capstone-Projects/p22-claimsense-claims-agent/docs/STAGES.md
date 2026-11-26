# p22 ClaimSense: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep every `<details>` answer key hidden until the learner has answered.

Learner folder: `excersices/Capstone-Practice/p22-claimsense-claims-agent/`. Reference: `excersices/AWS-Capstone-Projects/p22-claimsense-claims-agent/code/`.

Layout rule: the learner's tree mirrors the reference `code/` folder, with `code/` removed. So `app/schemas.py` in a stage means `excersices/Capstone-Practice/p22-claimsense-claims-agent/app/schemas.py`. Paths in "Reference" are relative to the project folder (`code/...`).

Tests are the spec. The learner may read the reference `tests/` files for the test names and expected values, but the learner writes the code under test. The reference tests import `tests/helpers.py`, which imports `app.graph.build`. So any test that imports helpers needs the whole import chain (Phases 0 to 6 modules) to exist first. Until then, verify with the "hand check" command given in each stage.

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
3. **Reference:** `code/tests/fixtures/policy.json:1-24` (clauses at 8-19; 6 core and 6 non-core); `code/tests/fixtures/claims.json:1-89` (claims at 8-87); `code/tests/helpers.py:31-44` (`load_claims`, `claim_by_id`, `claim_input`), `:19` (`REVIEWER_ID`).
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
    - `code/tests/helpers.py:12` imports `app.graph.build`, so any test that imports helpers needs the Phase 6 chain to exist. This is the reason the verify commands in later stages say "hand check" first.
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
  1. Why are the expected values worked by hand? Hint: a test that reads the code's output checks nothing.
  2. How do you keep seed or fixture data out of Python code? Hint: JSON loaded by a helper; the repo's seed-data rule.
  3. What is the risk in an `.env.example` file? Hint: names only; a real value there is a leak.
  4. Which pins would you verify before a demo? Hint: unverified pins, PyPI check, import paths.
  Critique the learner's answers bluntly.

---

## Phase 1: Intake contract and audit trail (extra)

Delivers: the Pydantic request and verdict contracts, and the audit entry plus the intake node. Done when (PHASES.md): `test_intake_rejects_a_negative_amount` gives 422, and `test_clear_approve_audit_has_one_entry_per_node` passes. Both tests live in the reference's `test_api.py` and `test_graph_flow.py`, so they run in Phases 6 and 7. In this phase, use the hand checks below.

### Stage 1.1: Pydantic contracts

1. **Goal:** `app/schemas.py` defines `DocumentIn`, `ClaimIn`, `CoverageVerdict`, `ReviewerAction`, `ClaimOut`, `ClaimDetail`. Request models forbid extra fields.
2. **Files the learner creates or edits:** `app/schemas.py`.
3. **Reference:** `code/app/schemas.py:10-53` (`DocumentIn` 10-15; `ClaimIn` 18-27, `extra="forbid"` at 19, `claimed_amount` at 26; `CoverageVerdict` 30-33; `ReviewerAction` 36-41, `payload_hash` at 41; `ClaimOut` 44-48; `ClaimDetail` 51-53).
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
11. **Known reference issues:** the reference audit keeps no input hash (DESIGN F10). The in-memory repo behind `Deps` is open item 1 in the README (lost on restart). Neither blocks this stage.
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
  1. Why is `extra="forbid"` a security control and not only validation? Hint: body cannot set the tenant; name the test.
  2. Why `Decimal` in the schema? Hint: exact money; `max_digits` bounds input.
  3. Why keep the audit as an append-only list in the state? Hint: replay on resume; the reviewer reads it.
  4. What belongs in an audit summary, and what must stay out? Hint: outcome and clause ids, not raw claim text or personal data.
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
  1. Why does the parser, not the LLM, read the money? Hint: determinism, cost, the audit.
  2. What does keyword retrieval miss, and how would you measure it? Hint: word forms; recall@5 against labelled clause ids (target 0.9 in DESIGN section 10).
  3. How would you build the labelled set for recall? Hint: 30 labelled claims by an adjuster, fictional in this repo.
  4. What happens when two documents disagree? Hint: `ExtractionError`, 422, claim `failed`, no decision.
  Critique the learner's answers bluntly.

---

## Phase 3: Coverage check with citation validator (extra)

Delivers: the model access helper, the coverage prompt and JSON parser, the citation validator, and the coverage and citation nodes. Done when (PHASES.md): the four citation tests pass, and `test_bad_json_twice_routes_to_review` passes. The second test is in `test_graph_flow.py`, so it needs Phase 6.

### Stage 3.1: Model access, prompt and JSON parsing

1. **Goal:** `get_llm()` builds a `ChatAnthropic` from env and raises `ValueError` that names missing variables. `enquire_llm` returns the reply text and token count. `build_messages` keeps instructions in the system message and claim text in the user message. `parse_verdict` turns JSON text into `CoverageVerdict`.
2. **Files the learner creates or edits:** `app/core/llminfo.py`, `app/domain/coverage.py`, `app/graph/nodes_decision.py` (the `_ask_model` function only).
3. **Reference:** `code/app/core/llminfo.py:10-35` (`get_llm`; missing check 15-25; base URL strip 26-27; `ChatAnthropic` 28-35), `:38-43` (`enquire_llm`); `code/app/domain/coverage.py:7-14` (prompts), `:17-32` (`build_messages`), `:35-37` (`parse_verdict`); `code/app/graph/nodes_decision.py:20-27`.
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
   - `_ask_model` in `app/graph/nodes_decision.py`.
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
2. **Files the learner creates or edits:** `app/domain/citations.py`, `app/graph/nodes_decision.py` (`_verdict_or_unclear`, `make_coverage`, `check_citations`).
3. **Reference:** `code/app/domain/citations.py:6-21` (`CitationError` 6-7; `UnknownClauseError` 10-11; `assert_cited` 14-21); `code/app/graph/nodes_decision.py:30-41` (`_verdict_or_unclear`), `:44-58` (`make_coverage`), `:61-77` (`check_citations`).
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
   - `_verdict_or_unclear`, `make_coverage`, `check_citations` in `app/graph/nodes_decision.py`.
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
  1. How do you stop a hostile claim description from changing the verdict? Hint: data in the user message; the citation check; name the offline test the learner should add with a hostile description.
  2. Why JSON text parsed by Pydantic and not `with_structured_output`? Hint: ADR-002; the fake model runs the same path.
  3. What does a fail-closed citation check cost in review load, and how would you measure it? Hint: review rate from live evals, ADR-003 consequence.
  4. What does a fake model prove, and what does it not prove? Hint: the code path; not model quality or cost.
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
3. **Reference:** `code/app/domain/policy.py:37-48` (`terms_for`, `start_for`), `:64-68` (`_row`); `code/app/graph/nodes_decision.py:80-105`.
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
  1. Why is the payable never LLM output? Hint: D3; the LLM picks clauses and a verdict only.
  2. What is the difference between ROUND_HALF_UP and banker's rounding, and why does it matter here? Hint: 0.005.
  3. Why round at each step? Hint: each figure is checkable; the audit.
  4. How do you test money at the boundaries? Hint: the deductible larger than the loss; the sum insured cap; the depreciation cap.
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
3. **Reference:** `code/app/domain/decision.py:12-27` (`choose_decision`), `:30-47` (`decision_hash`); `code/app/graph/nodes_decision.py:108-134` (`make_fraud`; prior list 111-115, self-exclusion at 114), `:137-166` (`make_decide`).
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
    - The duplicate rule is per user (`code/app/graph/nodes_decision.py:111-115`, DESIGN section 12 item 6).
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
  1. Why are the fraud rules pure functions, and what does that buy you? Hint: testable with dates; no DB; no LLM.
  2. What does a false positive cost, and who pays? Hint: reviewer time; DESIGN section 1.
  3. Why do auto-approve need two independent checks? Hint: D8; LLM verdict and deterministic rules.
  4. What bug does a missing self-exclusion cause, and how would a test catch it? Hint: every claim becomes a duplicate of itself; a test with one claim in the store.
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
11. **Known reference issues:** the graph uses `InMemorySaver`, which loses every checkpoint on restart (`code/app/main.py:39-40`, DESIGN section 9, README open item 1). The restart test is a same-process simulation only.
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
3. **Reference:** `code/app/graph/nodes_review.py:18-19` (`PayloadMismatchError`), `:22-23` (`OwnerReviewError`), `:26-51` (`reviewer_interrupt`; the interrupt at 36, owner check 38-40, hash check 41-42), `:54-73` (`make_finish`; status mapping 57-62, write 63-65).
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
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the 14 graph tests, once the chain exists), *Read statically* (the gate order), and *Untested* (restart; the checkpointer is in memory).
- **Senior interview questions:**
  1. What happens if a side effect sits above `interrupt()`? Hint: replay on resume; name the line the reference avoids.
  2. How does a resume reach a different instance? Hint: Postgres checkpointer in production; `InMemorySaver` here; ADR-001.
  3. Why `compare_digest` for the hash, and what does it prevent? Hint: timing; the reviewer approves exactly what was shown.
  4. Where should the owner check sit, and why in two places? Hint: API and graph; defence in depth; name what neither layer proves about identity.
  Critique the learner's answers bluntly.

---

## Phase 7: API and tenant isolation

Delivers: the header-based identity dependencies, the store with a per-user filter, the create and read routes, the resume route, and the app factory. Done when (PHASES.md): the user A/B 404, the non-reviewer 403, the owner 403 with and without the role, the reviewer 200, the 401 for a bad header, the double-resume 409, and the body user id 422 all pass. The approval limit is taught here and is required.

### Stage 7.1: Identity headers and the approval limit

1. **Goal:** `get_current_user` requires a UUID in `X-User-Id` (401 otherwise). `get_current_roles` reads `X-User-Roles`. `require_reviewer` gives 403 without the reviewer role, and runs before any claim lookup. The learner can state the approval limit and sketch the token fix.
2. **Files the learner creates or edits:** `app/auth.py`, and `tests/test_auth_limit.py` (learner-written, documents the limit).
3. **Reference:** `code/app/auth.py:1-5` (module docstring; the limit), `:12` (`REVIEWER_ROLE`), `:15-22` (`get_current_user`), `:25-27` (`get_current_roles`), `:30-37` (`require_reviewer`); `code/tests/test_api.py:24-30` (the header helpers), `:117-121` (401 test).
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
7. **The approval limit (teach this explicitly).** Walk the learner through this path on paper first, then write the test in Learner writes.
   1. The owner creates a claim with `X-User-Id` = A.
   2. The owner reads the claim with A. The response includes `review.payload_hash` (`code/app/api/claims.py:61-71`), the hash the reviewer must echo.
   3. The owner sends `POST .../resume` with `X-User-Id` = B, a UUID they made up, and `X-User-Roles: reviewer`, plus the hash from step 2.
   4. The API compares the owner (A) with the actor (B) at `code/app/api/claims.py:87-88`. They differ, so it passes.
   5. The hash check at `code/app/api/claims.py:90-92` passes, because the hash is the right one.
   6. The graph compares its actor (B) with `owner_id` (A) at `code/app/graph/nodes_review.py:38-40`. They differ, so it passes.
   7. The claim is approved. The owner approved their own claim.
   8. Why the hash does not help: it binds the decision shown, not who approved it. A forged id still gets a valid hash.
   9. What the current code does protect: the owner's own real id. The reference README says so (`code/README.md:74`), and DESIGN section 12 items 5 and 9 record it as a limit.
8. **The token fix (not in the reference; design it first, then record it in an ADR).**
   1. The caller signs in with the identity provider (Entra ID in production) and sends `Authorization: Bearer <token>`.
   2. The server reads only that header. It does not read `X-User-Id` or `X-User-Roles` for identity or roles.
   3. Verify the token with `jwt.decode` using the provider's public keys (`jwt.PyJWKClient` fetches them from the JWKS URL), `algorithms=["RS256"]`, the expected `audience` and `issuer`, and checks `exp`.
   4. On `jwt.PyJWTError`, return 401.
   5. Take `sub` as the user id (parsed as UUID) and the app role `reviewer` from the `roles` claim.
   6. Tests: generate an RSA key pair inside the test, sign tokens with it, and never commit a private key. Cover: a valid token with the reviewer role passes; the same token without the role gets 403; an expired token gets 401; the owner's token gets 403 on their own claim; a forged second id in headers is ignored.
   7. Record the decision in `docs/adr/ADR-005-*.md` (ADR-005 does not exist in the reference). Do not build this before the header version passes Stage 7.2 and 7.3.
9. **Learner writes:**
   - `app/auth.py`: `REVIEWER_ROLE`, `get_current_user`, `get_current_roles`, `require_reviewer`, with the docstring.
   - `tests/test_auth_limit.py`: one test named `test_owner_with_a_second_id_and_reviewer_role_can_resume_own_claim`. It asserts the forged resume returns 200. This documents the gap. When the token fix lands, the learner flips the assertion to 401.
10. **Review checklist (tutor):**
    1. `get_current_user` returns 401 for a missing or non-UUID value.
    2. `require_reviewer` depends on `get_current_user`, so a missing id gives 401, not 403.
    3. The roles parser strips spaces and drops empty items.
    4. No default role is granted.
    5. The docstring says the headers are not authentication.
    6. The forged-id test asserts the current behaviour and says why in a comment.
11. **Common mistakes:**
    1. A default of `reviewer` in the roles header. Anyone gets the role. Check the default value.
    2. A parameter named `user_id` maps to the header `user-id`, not `X-User-Id`. Check the parameter name.
    3. Accepting any string as the user id. Check the UUID parse.
12. **Verify:** `pytest tests/test_api.py -k "header or 401" -q` (the name is `test_missing_or_invalid_user_header_is_401`). Pass: 1 passed. Then `pytest tests/test_auth_limit.py -q`. Pass: 1 passed, and the test shows the forged resume succeeds. That pass is the proof of the limit.
13. **Known reference issues:**
    - Both headers are forgeable (`code/README.md:72`, open item 4; DESIGN section 12 item 9).
    - Roles are case-sensitive: `Reviewer` does not match `reviewer`. The reference has no test for this.
    - The reference has no test for a forged second id, which is the limit above.
14. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is a header not authentication? Points: any caller can send any value; no signature.
    2. What does the token fix check that the header does not? Points: signature, issuer, audience, expiry, and a role the identity provider issued.
    3. Why does the owner check fail to stop a forged id? Points: it compares a string the caller chose.
    </details>
15. **Done when:** the 401 test passes, the limit test passes and shows the forged resume succeeds, and the learner has a one-paragraph token-fix plan.

### Stage 7.2: Store, create and read routes, and the app factory

1. **Goal:** `ClaimRepository` filters every call by `user_id` except the reviewer lookup. `POST /claims` creates a claim and runs the graph. `GET /claims/{id}` returns 404 for another user's claim. The body cannot set `user_id`. `create_app` wires the dependencies without reading env at import time.
2. **Files the learner creates or edits:** `app/store.py`, `app/api/claims.py` (`_config`, `_out`, `create_claim`, `get_claim`, `_review_view`), `app/main.py`.
3. **Reference:** `code/app/store.py:11-16` (class and lock), `:18-27` (`create`), `:29-35` (`get_for_user`), `:37-41` (`get_for_reviewer`), `:43-45` (`list_for_user`), `:47-54` (`begin_resume`), `:56-63` (`update`); `code/app/api/claims.py:16-26` (router, `_config`, `_out`), `:29-47` (`create_claim`), `:50-58` (`get_claim`), `:61-71` (`_review_view`); `code/app/main.py:22-47` (`create_app`; `Deps` at 35; graph at 40; router at 41).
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
7. **Learner writes:** `app/store.py` (all six methods); `_config`, `_out`, `create_claim`, `get_claim`, `_review_view` in `app/api/claims.py`; `create_app` and the health route in `app/main.py`.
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
    - The store and checkpointer are in memory, so a restart loses every claim (README open item 1; DESIGN section 12 item 7).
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
   3. It is the atomic step: the first click moves `awaiting_review` to `resuming`, and a second click finds the wrong status and gets 409 (`code/tests/test_api.py:147-156`).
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
10. **Verify:** `pytest tests/test_api.py -q`. Pass: 15 passed (the reference has 15 tests in `test_api.py`). Then `pytest tests/test_auth_limit.py -q` (still passes, showing the forged resume returns 200).
11. **Known reference issues:**
    - A crash between `begin_resume` and the graph call leaves the claim in `resuming` with no retry path (`code/app/api/claims.py:93-96`). Ask the learner how a reviewer would recover, and record the answer.
    - `maxReplicas` is 2 in `code/deploy/main.bicep:109` while the store is in memory. A resume that lands on the other replica returns 404 (`code/app/api/claims.py:84-85`). See Stage 8.2.
    - The 503 path restores `awaiting_review`, but the in-memory checkpoint is lost on restart (DESIGN section 9).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a second click get, and why? Points: 409 from `begin_resume`.
    2. Why is the owner check before the hash? Points: the owner gets a clear 403 without a hash signal.
    3. What happens on a graph error? Points: restore `awaiting_review`; 503 with no detail.
    </details>
13. **Done when:** `pytest tests/test_api.py -q` gives 15 passed, and the learner has written down the `resuming` recovery question.

**Phase 7 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the 15 API tests, once the chain exists; the limit test showing 200), *Read statically* (the resume order, the header dependencies), and *Untested* (the token fix, live auth, a real restart).
- **Senior interview questions:**
  1. Why 404 for reads and 403 for resume? Hint: existence leak; role first; name the tests.
  2. Why is a header not authentication? Hint: forgeable; a signed token from the identity provider is the fix.
  3. What does the payload hash prove and not prove? Hint: it binds the decision shown; it does not bind the approver's identity.
  4. How does the code make a double click safe? Hint: atomic `begin_resume`; 409 on the second call.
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
   2. What does scale to zero cost this app, given the store is in memory?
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
   4. `maxReplicas` is consistent with the in-memory store. The reference sets 2, which is unsafe (see below).
   5. `targetPort` 8000 matches the uvicorn port in the README (`code/README.md:60`).
   6. `POLICY_PATH` matches the image path the learner builds.
9. **Common mistakes:**
   1. `value:` for the API key. Check the env entry.
   2. A `secretRef` name that does not match the secret. Check both names.
   3. Missing AcrPull, so the first deploy cannot pull the image. Check the registry role assignment (not in the template).
10. **Verify:** `pytest tests/test_deploy_bicep.py -q`. Pass: 4 passed. These are static text checks; the file is not compiled. If the learner wants a compile check, they can run `az bicep build --file deploy/main.bicep` in their own shell. The reference has never been compiled.
11. **Known reference issues:**
    - `maxReplicas: 2` (`code/deploy/main.bicep:109`) with an in-memory claim store means a resume can hit a replica that has no claim, and it returns 404. Ask the learner to set it to 1 until the store moves to PostgreSQL (ADR-001 consequence). Do this in the learner's file, not the reference.
    - The image pull role (AcrPull on the registry) is not granted in the template. The README mentions only the Key Vault role (`code/README.md:69`). A first deploy can fail on the pull.
    - The Key Vault role "Key Vault Secrets User" is not in the template (`code/README.md:69`).
    - No Dockerfile exists. The image must contain the policy JSON at `/app/policy.json` (`code/README.md:70`).
    - `.env.example` is missing (Stage 0.1).
    - The static tests check for the text `vault.azure.net` being absent and for `keyVaultUrl: 'https://${keyVaultName}`. They do not check the role assignments.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. How does the container get the API key? Points: secret reference; Key Vault; system identity.
    2. Why is `maxReplicas` a design decision here? Points: in-memory state; resume on another replica gives 404.
    3. What two roles does the first deploy need? Points: AcrPull on the registry; Key Vault Secrets User on the vault.
    </details>
13. **Done when:** `pytest tests/test_deploy_bicep.py -q` gives 4 passed, and the learner has written down the AcrPull and replica count decisions.

**Phase 8 end.**
- **Evidence Ledger prompt:** the tutor reports *Ran & Passed* (the four static Bicep tests), *Read statically* (the registry, identity, secret and scale blocks), and *Untested* (the compile, the deploy, the role assignments).
- **Senior interview questions:**
  1. Why does the Key Vault reference use a name and not a value? Hint: no secret in the repo; the URL is built from the name.
  2. Why is scale to zero a risk for the in-memory store? Hint: ADR-001; `maxReplicas`; a 404 on resume.
  3. How does a managed identity replace a password? Hint: AcrPull and Key Vault Secrets User, granted to the identity.
  4. Why is a static test of Bicep weaker than a deploy? Hint: it checks text, not the resource graph or the role assignments.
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
   3. Counting the reference's 62 tests without checking the learner's names match. Check the list.
10. **Verify:** from the learner folder, `pytest --co -q | tail -1`, then `pytest -q`. Pass: the reference suite collects 62 tests (7 money, 7 fraud, 15 citations and retrieval, 14 graph flow, 15 API, 4 Bicep). The learner's count may differ if they added tests. Pass means all collected tests pass, with no network call.
11. **Known reference issues:**
    - The reference has never been run (`code/README.md:3`). The count of 62 is from reading the test files, not from a run.
    - PHASES.md Phase 0 and Phase 1 name tests that live in the Phase 6 and 7 files. The suite needs the full chain before the early phases' tests can run.
    - The reference's `tests/helpers.py` imports the full graph, so every test file that imports helpers needs every module to import cleanly.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does *Untested* mean in the ledger? Points: not run; not claimed.
    2. Why 62? Points: the count of test items in the reference, parametrised cases included.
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
    - Open items from `excersices/AWS-Capstone-Projects/README.md:62`: the owner and roles are header-based; storage is in memory.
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
  1. Why does the LLM never compute the payable amount? Hint: money must be deterministic and auditable; the LLM only picks clause ids; show `calculate_payable` and its tests (`code/app/domain/money.py:46-70`).
  2. How does a rejection avoid being finished without a human? Hint: `interrupt()` before the final write; nodes re-run on resume, so no side-effecting write sits above the interrupt (`code/app/graph/nodes_review.py:26-36`).
  3. What happens if the model cites a clause that was never retrieved? Hint: the citation validator fails closed to review; name the test; ask what a grader would do with an unknown id.
  4. How do you prove user A cannot read user B's claim? Hint: filter by `user_id` in the query; return 404; name the test; ask what breaks if someone adds a join without the filter. Then ask the learner to prove the reviewer-header limit is still open, and how a token would close it.
  Critique the learner's answers bluntly.
