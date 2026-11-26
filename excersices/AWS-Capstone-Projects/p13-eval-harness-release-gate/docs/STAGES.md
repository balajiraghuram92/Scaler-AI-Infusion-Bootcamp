# p13 Eval harness and release gate: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Phases 0 to 8 match `docs/PHASES.md`. Stages marked "Prerequisite" depend on a file from a later phase; do the named stage first.
Learner folder: `excersices/Capstone-Practice/p13-eval-harness-release-gate/` (same layout as the reference `code/`: `app/`, `tests/`, `pytest.ini`, `requirements.txt` at the folder root). Reference: `excersices/AWS-Capstone-Projects/p13-eval-harness-release-gate/code/`. Paths below are relative to the reference `code/` folder unless marked "learner".

All applicants and fixtures are FICTIONAL. Never print or paste a value from `.env`. Check key names only.

## Import-order warning (read before Stage 1.2)

The reference imports later modules from earlier files, so a test file can fail to import before its module exists. The learner must not write everything in phase order without these pre-steps:

| File (reference line) | Imports that need a later stage | Fix in the learner's order |
|---|---|---|
| `tests/helpers.py:11-14` | `app.eval.cost`, `app.eval.dataset`, `app.eval.models`, `app.kyc.graph` | Stage 1.2 keeps helpers to `AS_OF` and a sanctions loader that uses `json`. Stage 2.2 adds graph helpers. Stage 3.1 adds case loaders. |
| `app/kyc/nodes.py:15` | `app.observability.masking` | Stage 2.2 writes `mask_applicant_id` first. Stage 7.1 completes the file. |
| `app/eval/runner.py:7-11` | `cost`, `resilience`, `tracer`, `masking` | Before Stage 3.3, do Stages 4.1, 4.2 and the `Tracer`/`NoOpTracer` part of Stage 7.2. |
| `tests/test_harness.py:2-3` | `app.eval.gate`, `app.eval.thresholds` | Stage 3.3 builds the run by hand. Stage 6.3 switches to `run_harness`. |
| `tests/test_resilience.py:6-16` | `app.eval.runner` and helpers | Stages 4.1 and 4.2 test the pure parts first. Runner tests run after Stage 3.3. |
| `tests/test_judge.py:4-7` | `app.eval.calibration` | Stage 5.1 keeps the judge tests and imports only `judge`. Stage 5.2 adds calibration. |
| `tests/test_drift.py:5` | `app.eval.gate` | Stage 6.1 leaves out the gate import and the shipped-baseline test. Stage 6.3 restores them. |
| `app/eval/gate.py:19` | `app.observability.masking` (full file) | Stage 7.1 before Stage 6.3. |
| `tests/test_config.py:7` | `app.observability.tracer` | Stage 0.1 leaves out the tracer import. Stage 7.2 adds it. |
| `tests/test_masking.py:6-9` | `runner`, `tracer` | Only the first three tests run after Stage 7.1. The tracer test runs after Stage 7.2 and 3.3. |

Recommended learner order: 0.1, 0.2, 1.1, 1.2, 2.1, 2.2, 3.1, 4.1, 4.2, 7.1 (masking part), 7.2 (tracer part), 3.2, 3.3, 5.1, 5.2, 6.1, 6.2, 7.1 (finish), 6.3, 7.2 (finish), 8.1, 8.2. Each stage below still lists its own order.

## Module warm-up (once, before Phase 1)

Ask these four questions first. The learner answers before you show the key.

1. Why should `get_llm()` raise `ValueError` when config is missing, instead of returning a canned reply?
<details><summary>Answer key (tutor only)</summary>
Fail fast. A canned reply would look like a model decision and could approve an applicant with no real check. AGENTS.md forbids silent fallbacks. Reference: `code/app/core/llminfo.py:20-24`.
</details>

2. In this project, who decides approve, refer or reject: the rules or the LLM? Why?
<details><summary>Answer key (tutor only)</summary>
The rules decide. The LLM can add a referral, never a reject or an approval it has no rule basis for. The decision is auditable and testable offline. ADR-001 (`docs/adr/ADR-001-rules-decide-llm-advises.md`) and `code/app/kyc/decision.py:21-40`.
</details>

3. Why does the rationale come back as JSON text parsed by Pydantic, not `with_structured_output`?
<details><summary>Answer key (tutor only)</summary>
One code path for offline fakes and live models. `FakeListChatModel` cannot run structured output. A parse failure becomes a measurable schema-validity metric. ADR-002 and `code/app/core/structured.py:13-19`.
</details>

4. Why does the false-approve rate count both refer and reject cases in its denominator, not reject only?
<details><summary>Answer key (tutor only)</summary>
A refer case that gets approved is also a control failure. In the fixtures the denominator is 9 refer plus 9 reject, which is 18. DESIGN section 4 and `code/app/eval/scorecard.py:7,29-30`.
</details>

---

## Phase 0: Scaffold

Delivers: `pytest` collects; `get_llm` fails fast; every test runs with sockets refused. Done when (PHASES.md): `pytest` collects, `tests/test_config.py` passes the `get_llm` check, and a test proves a socket call is refused.

### Stage 0.1: LLM factory and project config

1. **Goal:** `get_llm(max_tokens)` returns a `ChatAnthropic` for the Azure endpoint, or raises `ValueError` naming the missing variables.
2. **Files the learner creates or edits:** learner `requirements.txt`, learner `pytest.ini`, learner `app/__init__.py`, learner `app/core/__init__.py`, learner `app/core/llminfo.py`, learner `tests/test_config.py` (only the `get_llm` test for now).
3. **Reference:** `code/app/core/llminfo.py:1-31` (env helper 11-12, `get_llm` 15-31); `code/requirements.txt:1-6`; `code/pytest.ini:1-4`; `code/tests/test_config.py:10-14`.
4. **Concepts to look up:** `os.getenv`, `str.strip`, `str.rstrip`, `str.removesuffix`, `dotenv.load_dotenv`, `langchain_anthropic.ChatAnthropic` (params `model`, `api_key`, `base_url`, `max_tokens`, `temperature`), `langchain_core.language_models.BaseChatModel`, `pytest.raises(match=...)`, `monkeypatch.delenv`.
5. **Concept questions before coding:**
   1. Why read the env variables inside the function and not at module import time?
   2. Why must the error message name the variables but never print their values?
   3. Why set `temperature=0` for the rationale model?
<details><summary>Answer key (tutor only)</summary>
1. So a test can change the env with `monkeypatch` after import. Import-time reads freeze the first value.
2. Error text ends up in logs and terminals. Printing a key leaks it. The reference names the three variables only.
3. Repeatable output, so drift in the gate means a code or model change, not sampling noise.
</details>
6. **Pseudocode:**
   1. Helper: read one env name with `os.getenv`, then `strip`. Return an empty string when unset.
   2. Endpoint: `rstrip("/")`, then `removesuffix("/v1/messages")`.
   3. If endpoint, key or model name is empty, raise `ValueError`. The message lists the three variable names.
   4. Return `ChatAnthropic(model=..., api_key=..., base_url=endpoint, max_tokens=max_tokens, temperature=0)`.
   5. Call `load_dotenv()` once at module import.
7. **Learner writes:**
   - `requirements.txt` with six lines: `langgraph`, `langchain-core`, `langchain-anthropic`, `pydantic`, `python-dotenv`, `pytest`, each with a minimum version.
   - `pytest.ini` with `pythonpath = .` and `testpaths = tests`.
   - `app/__init__.py` and `app/core/__init__.py`, each with a one-line docstring.
   - `app/core/llminfo.py` with an env helper and `get_llm(max_tokens: int = 400)`.
   - `tests/test_config.py` with one test: `get_llm` raises `ValueError` mentioning `AZURE_HAIKU_ENDPOINT` when the three variables are deleted with `monkeypatch`.
8. **Review checklist (tutor):**
   - `get_llm` reads env inside the function, not at module level.
   - Each value is stripped before the emptiness check.
   - The error names the three variables and prints no value.
   - The `/v1/messages` suffix is removed from the endpoint.
   - `temperature=0` is set.
   - No default endpoint or fallback reply exists anywhere.
9. **Common mistakes:**
   - Module-level `ENDPOINT = os.getenv(...)`. Spot it: the test fails when the env is changed. Fix: read inside the function.
   - Checking the value before `strip()`. Spot it: `"   "` passes the check. Fix: strip first.
   - Putting the key in the error text. Spot it: an f-string with `api_key`.
10. **Verify:** in the learner folder, after `pip install -r requirements.txt`: `pytest tests/test_config.py::test_get_llm_fails_fast_without_env -q` shows `1 passed`.
11. **Known reference issues:** `code/README.md:75-77`: the `ChatAnthropic` kwargs and the `langchain-anthropic` version are unverified until a first install. If the install rejects a kwarg, fix it in the learner's version and note it.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why is `strip()` needed before the empty check? (Whitespace-only values pass a bare truthiness check.)
2. What must the error message contain, and what must it never contain? (Variable names; never a value.)
3. Why does `get_llm` accept `max_tokens` as an argument? (Each caller sets its own output budget; the judge and rationale may differ.)
</details>
13. **Done when:** the one `get_llm` test passes and the learner can explain why there is no fallback reply.

### Stage 0.2: Offline network guard

1. **Goal:** every test runs with real socket connections refused, and a test proves it.
2. **Files the learner creates or edits:** learner `tests/__init__.py`, learner `tests/conftest.py`, learner `tests/test_config.py` (add one test).
3. **Reference:** `code/tests/conftest.py:1-13`; `code/tests/__init__.py:1`; `code/tests/test_config.py:31-33`.
4. **Concepts to look up:** `pytest.fixture(autouse=True)`, `monkeypatch.setattr`, `socket.socket.connect`, `socket.socket.connect_ex`, `socket.create_connection`, `pytest.raises(RuntimeError, match=...)`.
5. **Concept questions before coding:**
   1. Why patch the class attribute `socket.socket.connect` and not one socket object?
   2. Why is the fixture `autouse`?
   3. What does a passing block test prove, and what does it not prove?
<details><summary>Answer key (tutor only)</summary>
1. Libraries create their own sockets. A patch on one instance misses them.
2. Every future test gets the guard without asking. A forgotten opt-in would be a silent network call.
3. It proves the Python-level `connect` and `connect_ex` are refused. It does not prove DNS is blocked or that the process has no network. Those need OS-level isolation.
</details>
6. **Pseudocode:**
   1. Write an autouse fixture that takes `monkeypatch`.
   2. Inside it, define a refuse function that raises `RuntimeError` with the word "blocked".
   3. Patch `connect` and `connect_ex` on `socket.socket` to the refuse function.
   4. In the test, call `socket.create_connection(("127.0.0.1", 9), timeout=1)` inside `pytest.raises(RuntimeError, match="blocked")`.
7. **Learner writes:**
   - `tests/__init__.py` with a docstring. This makes `from tests.helpers import ...` work later.
   - `tests/conftest.py` with the autouse fixture that patches both methods.
   - One test in `tests/test_config.py` named `test_network_is_blocked_offline`.
8. **Review checklist (tutor):**
   - The fixture has `autouse=True`.
   - Both `connect` and `connect_ex` are patched.
   - The refuse function raises. It must not return `None`, because a silent return looks like a successful connection.
   - The test uses loopback `127.0.0.1` and never a real host.
   - `tests/__init__.py` exists.
9. **Common mistakes:**
   - Only `connect` is patched. Spot it: one `monkeypatch.setattr` line. Fix: patch `connect_ex` too.
   - Patching `socket.create_connection` only. Spot it: other code calls `socket.socket` directly. Fix: patch the class methods.
   - Refuse function returns `None`. Spot it: the test passes but nothing is blocked. Fix: raise.
10. **Verify:** `pytest tests/test_config.py::test_network_is_blocked_offline -q` shows `1 passed`.
11. **Known reference issues:** none in the reference README. The guard is a Python-level check only (see the recall answer above).
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why patch the class instead of an instance? (Library code creates its own sockets.)
2. What does `autouse=True` protect against? (A test that forgets to opt in and makes a live call.)
3. Name one network path the guard does not block. (DNS lookup via `getaddrinfo`; or any OS-level network the process can reach without `connect`.)
</details>
13. **Done when:** the block test passes and the learner can say what the guard does not cover.

**Phase 0 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the two Phase 0 tests), *Read statically* (`llminfo.py` and `conftest.py`), and *Untested* (the real Azure call; no key is used offline).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Why block sockets in the offline suite, and what does a passing block test prove? *Hint: Python-level `connect` only; not OS isolation.*
2. Why fail fast on missing LLM settings instead of returning a fallback? *Hint: a fallback looks like a model answer and can approve an applicant.*
3. How do you keep secrets out of the repo and out of error messages? *Hint: names only in `.env.example`; `.env` never committed; error text never prints values.*
4. Why is `temperature` set to 0 on the rationale model? *Hint: repeatable output so gate drift means a real change.*
</details>

---

## Phase 1: Intake and rules

Delivers: Pydantic contracts for applicant and rule findings, and four pure rule checks. Done when (PHASES.md): `tests/test_rules.py` passes. Age 17 fails and 18 passes. Expiry on the as-of day passes. Exact name fails. One-letter-off name is review. Address mismatch is review.

### Stage 1.1: Applicant and rule finding contracts

1. **Goal:** `Applicant` and `RuleFinding` validate with Pydantic v2, and the rule ids, statuses and decisions are `Literal` types.
2. **Files the learner creates or edits:** learner `app/kyc/__init__.py`, learner `app/kyc/schemas.py` (the first half only: aliases, `Applicant`, `RuleFinding`).
3. **Reference:** `code/app/kyc/schemas.py:7-25`. (`RationaleOut` and `KycDecision` at lines 28-49 come in Stage 2.1.)
4. **Concepts to look up:** `pydantic.BaseModel`, `pydantic.Field` (`pattern`, `min_length`, `max_length`), `typing.Literal`, `datetime.date`, `BaseModel.model_validate`.
5. **Concept questions before coding:**
   1. Why use `Literal` for rule ids instead of plain `str`?
   2. What does `Field(pattern=...)` reject that a `str` type does not?
   3. Why should `applicant_id` come only from the case record, never from LLM output? (DESIGN section 8.)
<details><summary>Answer key (tutor only)</summary>
1. A typo such as `"Sanctions"` fails at construction. Free strings let bad values travel into the decision.
2. Shape: the `APL-` prefix, six digits, and no extra characters. A `str` accepts anything.
3. The LLM can be steered by applicant text. An id it chooses could point the decision at the wrong record.
</details>
6. **Pseudocode:**
   1. Define `Decision`, `RuleId`, `RuleStatus` as `Literal` aliases. Values come from ADR-001 and DESIGN section 4: approve, refer, reject; age, document_expiry, sanctions, address_match; pass, fail, review.
   2. `Applicant` fields: `applicant_id` (anchored regex `APL-` plus six digits), `full_name` (2 to 120 characters), `date_of_birth` (date), `document_number` (anchored regex `P` plus seven digits), `document_expiry` (date), `declared_address` and `document_address` (5 to 200 characters).
   3. `RuleFinding` fields: `rule_id`, `status`, `evidence` (1 to 300 characters).
7. **Learner writes:**
   - `app/kyc/__init__.py` with a one-line docstring.
   - `app/kyc/schemas.py` with the three `Literal` aliases, the `Applicant` class, and the `RuleFinding` class.
   - Leave `RationaleOut` and `KycDecision` for Stage 2.1.
8. **Review checklist (tutor):**
   - The `applicant_id` regex is anchored with `^` and `$`.
   - The `document_number` regex is exactly `P` plus seven digits.
   - Both date fields are `date`, not `str`.
   - Rule statuses use `review`, not `refer`. The fixtures use `review`.
   - Identity fields have no defaults.
   - Address length limits are 5 and 200.
9. **Common mistakes:**
   - `date_of_birth: str`. Spot it: later age arithmetic fails. Fix: `date`.
   - An unanchored regex such as `APL-\d{6}`. Spot it: it matches inside a longer string. Fix: `^...$`.
   - A capitalised Literal value, such as `"Review"`. Spot it: fixtures fail to validate. Fix: lowercase.
10. **Verify:** from the learner folder, run `python -c "from app.kyc.schemas import Applicant, RuleFinding; print('ok')"`. Expect `ok`. Then validate one applicant dict you type by hand. Expect no error.
11. **Known reference issues:** none. Observation for discussion: `Applicant` does not reject nonsense dates, such as an expiry in 1900. Record it as a design question, not a bug.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why `Literal` over `str`? (Typos fail at construction; the type is the contract.)
2. Why anchor the regex? (Without `^` and `$`, extra text inside the value passes.)
3. Which fields are identity fields, and why do they have no default? (Missing identity must fail, not get a placeholder.)
</details>
13. **Done when:** the import check prints `ok` and the learner can name which fields are `date` and why.

### Stage 1.2: Rule checks and sanctions match

1. **Goal:** four pure rule functions and `run_rules` return the four findings with the statuses in PHASES.md.
2. **Files the learner creates or edits:** learner `app/kyc/rules.py`, learner `tests/test_rules.py` (11 tests), learner `tests/helpers.py` (only `AS_OF` and a sanctions loader that uses `json` directly), learner `tests/fixtures/sanctions_fictional.json` (copy the reference data file; it is data, not code).
3. **Reference:** `code/app/kyc/rules.py:9-74` (constants 9-10, `normalize_text` 13-15, `age_on` 18-20, `check_age` 23-30, `check_document_expiry` 33-39, `check_sanctions` 42-57, `check_address` 60-65, `run_rules` 68-74); `code/tests/test_rules.py:31-84`; `code/tests/helpers.py:17` (`AS_OF`).
4. **Concepts to look up:** `re.sub`, `str.lower`, `str.strip`, `difflib.SequenceMatcher(None, a, b).ratio()`, `date.year`, `date.month`, `date.day`, `date.isoformat`, `Applicant` (Stage 1.1), keyword-only arguments (`*`).
5. **Concept questions before coding:**
   1. Which two numbers decide what counts as a sanctions match? Why do both matter for risk?
   2. Why is an expired document a `review` and not a `fail`?
   3. Why compare `(month, day)` tuples for age instead of subtracting years?
<details><summary>Answer key (tutor only)</summary>
1. Normalisation decides what counts as "the same name", and the 0.88 ratio decides what counts as a near match. Both trade false approvals against referral volume. The 0.88 value is a placeholder (DESIGN open question 2).
2. An expired document is fixable by a fresh document, so a human refers it. Only sanctions and age reject (ADR-001).
3. Subtracting years gives 18 for someone whose birthday is still ahead. The tuple check subtracts one until the birthday has happened on the as-of date.
</details>
6. **Pseudocode:**
   1. `normalize_text`: lowercase; replace each run of characters that are not a-z or 0-9 with one space; strip the ends.
   2. `age_on(dob, as_of)`: take the year difference; subtract one when `(as_of month, as_of day)` is before `(dob month, dob day)`.
   3. `check_age`: if age is below `MINIMUM_AGE`, return status `fail` with evidence naming the age and the as-of date. Otherwise return `pass`.
   4. `check_document_expiry`: if expiry is strictly before as_of, return `review`. Otherwise return `pass`. Expiry on as_of passes.
   5. `check_sanctions`: loop one, exact equality of normalised names over all entries; on a hit, return `fail` with the entry id in the evidence. Loop two, `SequenceMatcher` ratio at or above the threshold; on a hit, return `review` with the ratio to two decimals. Otherwise return `pass`. Loop one must finish before loop two starts.
   6. `check_address`: normalised equality returns `pass`; otherwise `review`.
   7. `run_rules`: call the four checks in this order and return a list of four `RuleFinding` values.
7. **Learner writes:**
   - Constants `MINIMUM_AGE = 18` and `FUZZY_SANCTIONS_RATIO = 0.88`.
   - Functions `normalize_text(value: str) -> str`, `age_on(dob, as_of) -> int`, `check_age(applicant, as_of)`, `check_document_expiry(applicant, as_of)`, `check_sanctions(applicant, sanctions)`, `check_address(applicant)`, and `run_rules(applicant, *, as_of, sanctions)`.
   - `tests/test_rules.py` with 11 tests: 18 on the birthday; 17 the day before the 18th birthday; expiry on the as-of day passes; expired is review; exact sanctions match after normalisation is fail; near match is review; unrelated name passes; address ignores case and punctuation; address mismatch is review; `normalize_text` turns hyphens into spaces; a clean applicant returns four passes.
   - A trimmed `tests/helpers.py` with `AS_OF = date(2026, 11, 26)` and a sanctions loader using `json`. Switch to `app.eval.dataset` in Stage 3.1.
8. **Review checklist (tutor):**
   - Age check uses `<`, so 17 fails and 18 passes.
   - Expiry check uses strict `<` against `as_of`, so expiry on the as-of day passes.
   - All exact-match comparisons run before any fuzzy comparison. A fuzzy review must not return before a later exact fail is checked.
   - Both sides of the exact compare are normalised.
   - Evidence strings contain no full name and no document number (DESIGN section 8).
   - `run_rules` takes `as_of` as an argument. No `date.today()` anywhere.
9. **Common mistakes:**
   - `date.today()` inside a rule. Spot it: `grep` for `today`. Fix: pass `as_of`. Tests then change with the calendar.
   - The fuzzy loop inside the exact loop. Spot it: a `return review` inside the first `for`. Fix: finish the exact loop first.
   - Normalising only one side. Spot it: `name == normalize_text(entry["name"])` with an unnormalised name. Fix: normalise both.
10. **Verify:** `pytest tests/test_rules.py -q` shows `11 passed`.
11. **Known reference issues:**
   - `code/app/kyc/rules.py:15` turns accented letters into separators. `"José García"` becomes `"jos garc a"`. By hand (not run), its ratio against `"Jose Garcia"` is about 0.86, below 0.88. An accented sanctioned name could then pass. Tutor's note: no test covers this. The learner decides: fold accents before the regex, add a test, or record it as an open item. Record it under "Review pass" in the reference README only after a test confirms it.
   - The 0.88 threshold was chosen by hand (DESIGN open question 2).
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why run exact matches before fuzzy ones? (A near match returned first would hide a later exact fail.)
2. What does `normalize_text("Tobias Ferrant-Lind")` return? (`"tobias ferrant lind"`.)
3. Why must `run_rules` take `as_of` as an argument? (Tests stay fixed; the rules do not depend on the day they run.)
</details>
13. **Done when:** `pytest tests/test_rules.py -q` shows 11 passed, and the learner has decided what to do about the accent issue.

**Phase 1 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (11 rule tests and the import check), *Read statically* (`schemas.py`, `rules.py`), and *Untested* (accented names, the 0.88 threshold, and any name that normalises to empty text).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Why are the rules plain Python, and what can they never catch? *Hint: coverage gaps; a case no rule covers is approved.*
2. What does name normalisation do to the false-approve risk? *Hint: accents, punctuation and spacing decide which names match. Ask for a test with an accented name.*
3. Why is 0.88 a guess, and how would you calibrate it? *Hint: a labelled set of near-match pairs; the trade-off curve between referrals and misses.*
4. Why do tests use boundary cases (age 17 and 18, expiry on the as-of day) instead of random applicants? *Hint: boundaries are where rules break; random samples rarely hit them.*
</details>

---

## Phase 2: Decision and LangGraph

Delivers: a pure decision function with invariants, a rationale parser, and a LangGraph that pauses on refer. Done when (PHASES.md): `tests/test_decision.py` and `tests/test_graph.py` pass. A reject without a fail finding raises. An LLM reject suggestion on a clean applicant gives refer. Refer returns `__interrupt__`. Invalid JSON gives refer.

### Stage 2.1: Decision invariants and JSON parsing

1. **Goal:** `KycDecision` enforces the reject and approve invariants, `decide()` returns the right decision for every rule and LLM combination, and `parse_json_model` returns `None` on bad text.
2. **Files the learner creates or edits:** learner `app/core/__init__.py` (already from 0.1, check it), learner `app/core/structured.py`, learner `app/kyc/schemas.py` (add `RationaleOut` and `KycDecision`), learner `app/kyc/decision.py`, learner `tests/test_decision.py` (8 tests).
3. **Reference:** `code/app/core/structured.py:8-19`; `code/app/kyc/schemas.py:28-49`; `code/app/kyc/decision.py:5-51` (`_build` 5-18, `decide` 21-40, `resolve_human` 43-51); `code/tests/test_decision.py:1-56`.
4. **Concepts to look up:** `typing.TypeVar` with `bound=BaseModel`, `re.compile`, `re.sub`, `json.loads`, `json.JSONDecodeError`, `pydantic.ValidationError`, `pydantic.model_validator(mode="after")`, `pytest.raises(ValidationError, match=...)`.
5. **Concept questions before coding:**
   1. Why does `parse_json_model` return `None` instead of raising?
   2. Why does a model validator, not the caller, enforce "reject needs a fail finding"?
   3. Why does `decide()` return refer, not approve, when the rationale is invalid?
<details><summary>Answer key (tutor only)</summary>
1. A bad reply is a measurable outcome (schema validity), not a crash. ADR-002.
2. The invariant travels with the type. Any construction path, including a human resume, is checked.
3. Never approve without a rationale on file. The invalid-rationale branch must come before the approve line.
</details>
6. **Pseudocode:**
   1. `parse_json_model(text, model)`: strip whitespace; remove a leading code fence and a trailing fence with one regex; `json.loads`; `model.model_validate`; on `JSONDecodeError`, `ValidationError` or `TypeError`, return `None`.
   2. `RationaleOut`: `rationale` (1 to 600 characters); `suggested_decision` (`Decision`).
   3. `KycDecision`: fields `decision`, `reasons` (at least one), `rule_findings`, `rationale`, `rationale_valid`. The after-validator raises `ValueError` if decision is reject with no fail finding, or approve with any fail finding.
   4. `_build`: construct `KycDecision` from its parts.
   5. `decide(findings, suggestion, rationale, rationale_valid)`, in this order: any fail gives reject with the fail evidence as reasons; any review gives refer with the review evidence; invalid rationale gives refer; an LLM suggestion of refer or reject on clean rules gives refer; otherwise approve.
   6. `resolve_human(current, choice, note)`: build a new `KycDecision` with the reviewer's choice, a reason line `"human review: <note>"`, and the existing findings. Validation may raise.
7. **Learner writes:**
   - `app/core/structured.py` with `parse_json_model`.
   - `RationaleOut` and `KycDecision` added to `app/kyc/schemas.py`.
   - `app/kyc/decision.py` with `decide` and `resolve_human`.
   - `tests/test_decision.py` with 8 tests: LLM alone cannot reject; a rule fail gives reject with its evidence; reject needs evidence; approve cannot coexist with a fail; a clean case approves; invalid rationale gives refer; a human cannot approve over a fail; a human can approve over a review with a note.
8. **Review checklist (tutor):**
   - `parse_json_model` catches all three exception types and never raises.
   - The two validator messages contain `reject needs` and `approve cannot`, because the tests match on them.
   - `decide` checks fails, then reviews, then the rationale, then the LLM suggestion, then approves. Fail wins over everything.
   - `reasons` has `min_length=1`.
   - `resolve_human` passes the existing findings through unchanged.
   - An LLM approve cannot lift a review or a fail.
9. **Common mistakes:**
   - The approve line placed above the invalid-rationale check. Spot it: an invalid rationale on a clean case approves. Fix: move the check up.
   - `reasons` without `min_length=1`. Spot it: an empty list passes. Fix: add the constraint.
   - Code-fenced JSON rejected because the fence is not removed. Spot it: a test with a fenced reply fails. Fix: strip the fence before `json.loads`.
10. **Verify:** `pytest tests/test_decision.py -q` shows `8 passed`.
11. **Known reference issues:** none in the reference README. Observation: `resolve_human` accepts any string as `choice`. `KycDecision` rejects bad values, so a `"maybe"` answer fails with a `ValidationError`. The tests do not cover that path yet.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Where does a bad LLM reply end up in the decision flow? (`rationale_valid` False, then refer.)
2. Why does a human resume go through `KycDecision` validation? (The same invariants apply to people as to rules.)
3. What is the order of checks in `decide`, and why? (Fail, review, rationale, LLM suggestion, approve. Stricter outcomes come first.)
</details>
13. **Done when:** `pytest tests/test_decision.py -q` shows 8 passed.

### Stage 2.2: LangGraph wiring and the refer pause

1. **Goal:** the graph runs intake, rules, rationale and decide in order, and pauses at `human_review` only for refer.
2. **Files the learner creates or edits:** learner `app/kyc/rationale.py`, learner `app/kyc/state.py`, learner `app/kyc/nodes.py`, learner `app/kyc/graph.py`, learner `app/observability/__init__.py`, learner `app/observability/masking.py` (only `mask_applicant_id` for now), learner `tests/helpers.py` (add `CLEAN_RATIONALE`, `fake_llm`, `build_test_graph`, `config_for`), learner `tests/test_graph.py`.
3. **Reference:** `code/app/kyc/rationale.py:7-28`; `code/app/kyc/state.py:5-13`; `code/app/kyc/nodes.py:20-74` (`intake` 21-26, `rules` 28-31, `rationale` 33-46, `decide_node` 48-56, `human_review` 58-66, dict of nodes 68-74); `code/app/kyc/graph.py:13-33`; `code/app/observability/masking.py:12-15`; `code/tests/helpers.py:18-25, 61-67, 78-79`; `code/tests/test_graph.py:14-58`.
4. **Concepts to look up:** `langgraph.graph.StateGraph`, `START`, `END`, `add_node`, `add_edge`, `add_conditional_edges`, `compile(checkpointer=...)`, `langgraph.types.interrupt`, `langgraph.types.Command` (with `resume=`), `langgraph.checkpoint.memory.MemorySaver`, `graph.get_state(config).next`, `langchain_core.messages.SystemMessage` and `HumanMessage`, `langchain_core.language_models.fake_chat_models.FakeListChatModel`, `typing.TypedDict(total=False)`.
5. **Concept questions before coding:**
   1. Why must `human_review` be the first node that has side effects?
   2. Why do the nodes close over `llm`, `sanctions` and `as_of` instead of reading globals?
   3. Why is `applicant_id` never taken from LLM output?
<details><summary>Answer key (tutor only)</summary>
1. On resume, LangGraph re-runs the interrupted node from its start. A side effect above `interrupt()` would run twice.
2. Tests inject a fake LLM and a fixed date. The same graph runs offline and live with no code change.
3. The applicant record is the source of identity. A model could otherwise point the decision at a different person. DESIGN section 8.
</details>
6. **Pseudocode:**
   1. `state.py`: a `TypedDict` with `total=False` and plain dict and list values, so checkpoints serialise.
   2. `rationale.py`: `SYSTEM_PROMPT` asks for JSON only with the two keys. `build_messages` makes one system and one human message, and the human message lists only `rule_id`, `status` and `evidence` per finding. `message_text` joins text blocks when the content is a list. `parse_rationale` calls `parse_json_model` with `RationaleOut`.
   3. `make_nodes(llm, sanctions, as_of)` returns a dict of five functions: `intake` (validate, store the masked `case_ref`), `rules` (run rules, store findings as dicts), `rationale` (one `llm.invoke`; store rationale, validity, suggestion and token usage, defaulting to 0), `decide` (store the decision dict), and `human_review` (call `interrupt` with case_ref, decision and reasons, then `resolve_human` with the answer).
   4. `build_kyc_graph`: `StateGraph(KycState)`; add the five nodes; edges START to intake, intake to rules, rules to `llm_rationale`, `llm_rationale` to decide; a conditional edge from decide that goes to `human_review` for refer and to END otherwise; `human_review` to END; `compile(checkpointer=...)`.
7. **Learner writes:**
   - `app/kyc/state.py` with `KycState`.
   - `app/kyc/rationale.py` with the prompt, `build_messages`, `message_text` and `parse_rationale`.
   - `app/kyc/nodes.py` with `make_nodes` and its five inner functions.
   - `app/kyc/graph.py` with `route_after_decide` and `build_kyc_graph`.
   - `app/observability/masking.py` with `mask_applicant_id` only: the first 10 hex characters of the SHA-256 of the id, prefixed `case_`.
   - `tests/helpers.py` with `fake_llm`, `build_test_graph` (using `MemorySaver`), `config_for`, and `CLEAN_RATIONALE`. The case loaders wait for Stage 3.1.
   - `tests/test_graph.py` with 6 tests. Run them after Stage 3.1, because they call `case_by_id` and `payload_for`.
8. **Review checklist (tutor):**
   - `human_review` is the only node that calls `interrupt`, and nothing before it writes side effects.
   - The names registered in the node dict match the names in `add_edge`. The dict key is `llm_rationale`, not `rationale`.
   - `intake` stores `case_ref` from `mask_applicant_id`, and no node logs the applicant id.
   - When parsing fails, `rationale_valid` is `False` and `llm_suggestion` is `None`. No exception.
   - `route_after_decide` returns `human_review` only for refer.
   - `compile` receives the checkpointer. Interrupts need it.
9. **Common mistakes:**
   - Name mismatch: `add_edge("rules", "rationale")` when the registered name is `llm_rationale`. Spot it: an error at compile. Fix: use the registered name.
   - Writing a side effect before `interrupt`. Spot it: a write in `decide` or in the rationale node after the LLM call that repeats on resume. Fix: move it after the interrupt.
   - No checkpointer. Spot it: refer raises instead of pausing. Fix: pass `MemorySaver()`.
10. **Verify:** before Stage 3.1, run a hand-typed payload: build the graph with `fake_llm(CLEAN_RATIONALE)` and an applicant dict, then `invoke` once. Expect a decision and no `__interrupt__` for a clean applicant. After Stage 3.1, run `pytest tests/test_graph.py -q` and expect `6 passed`.
11. **Known reference issues:**
   - `code/README.md:76-77`: confirm that `langgraph.types` exports `interrupt` and `Command`, and that `langgraph.checkpoint.memory` exports `MemorySaver`. Used in `nodes.py`, `graph.py` and `gate.py`.
   - The checkpointer is in memory only (`code/README.md:82`; DESIGN open question 4). Production needs Postgres and an authenticated resume path.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why does `human_review` run after `decide` and not before? (It needs the decision to show the reviewer. The interrupt is the last step before any human write.)
2. What does the rationale node store when the reply is not valid JSON? (`rationale` empty, `rationale_valid` False, `llm_suggestion` None.)
3. Why is the LLM prompt limited to findings? (Data minimisation: no name, date of birth or document number reaches the model. DESIGN section 8.)
</details>
13. **Done when:** a hand-typed clean applicant approves without an interrupt, and after Stage 3.1 `pytest tests/test_graph.py -q` shows 6 passed.

**Phase 2 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (8 decision tests; the hand-typed graph run; 6 graph tests after Stage 3.1), *Read statically* (`nodes.py`, `graph.py`, `rationale.py`), and *Untested* (live LLM replies, the Postgres checkpointer, and resume by an unauthenticated user).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Why must the LLM be unable to reject, and what does that do to your false-approve risk? *Hint: rule coverage becomes the risk. Name the rules that could miss a case.*
2. What happens on a server restart in the middle of a refer case? *Hint: the in-memory checkpointer is lost; the case reruns from the start. Production needs a durable checkpointer.*
3. Why does a bad LLM reply route to refer rather than approve? *Hint: approval must always have a rationale on file; a missing rationale is a control gap.*
4. What is the reviewer's power, and where is it limited? *Hint: a reviewer can approve a review case with a note, never a rule fail. The validator enforces this, not the UI.*
</details>

---

## Phase 3: Dataset and scorecard (extra)

Delivers: the 30-case fixture loaders, scorecard arithmetic, and an offline harness run. Done when (PHASES.md): `tests/test_dataset.py` counts 12, 9 and 9. `tests/test_harness.py` gives accuracy 1.0, false-approve 0.0 and schema validity 1.0 offline. Scorecard arithmetic is tested with scripted results.

### Stage 3.1: Eval models and dataset loaders

1. **Goal:** the 30 fixture cases, the sanctions list and the judge labels load through validated models, and bad data fails before any LLM call.
2. **Files the learner creates or edits:** learner `app/eval/__init__.py`, learner `app/eval/models.py`, learner `app/eval/dataset.py`, learner `tests/fixtures/kyc_cases.json`, learner `tests/fixtures/judge_calibration.json`, learner `tests/fixtures/sanctions_fictional.json` (copy the three reference data files), learner `tests/test_dataset.py` (5 tests), learner `tests/helpers.py` (add `FIXTURES`, `load_fixture_cases`, `load_fixture_sanctions`, `case_by_id`, `payload_for`).
3. **Reference:** `code/app/eval/models.py:9-28`; `code/app/eval/dataset.py:11-33` (`load_cases` 15-20, `load_sanctions` 23-29, `load_labelled` 32-33); `code/tests/test_dataset.py:11-41`; `code/tests/fixtures/kyc_cases.json` (30 rows, 1-62); `code/tests/helpers.py:16, 53-58, 70-75`.
4. **Concepts to look up:** `pydantic.BaseModel`, `pydantic.Field` (`pattern`), `typing.Literal`, `json.loads`, `Path.read_text(encoding="utf-8")`, `collections.Counter`, `pytest` `tmp_path`.
5. **Concept questions before coding:**
   1. Why validate every fixture row at load time instead of at first use?
   2. Why check for duplicate case ids after validation, not before?
   3. What does the class count test protect against?
<details><summary>Answer key (tutor only)</summary>
1. A bad row should fail before the first LLM call, so no money is spent on broken data.
2. Validation first means every row is a real case. Then the duplicate check compares valid ids.
3. A silent edit that drops or moves a case. The 12, 9, 9 split is the fixture's contract (PHASES Phase 3).
</details>
6. **Pseudocode:**
   1. `KycCase`: `case_id` (pattern `KYC-` plus three digits), `note` (default empty), `expected_decision` (`Decision`), `applicant` (`Applicant`).
   2. `CaseResult`: `case_id`, `case_ref` (default empty), `expected`, `predicted` (optional), `rationale_valid` (default False), `error` (optional text).
   3. `LabelledRationale`: `facts`, `rationale`, `human_label` (only good or bad).
   4. `load_cases(path)`: read the JSON list; validate each row; if the ids are not unique, raise `ValueError` naming the file.
   5. `load_sanctions(path)`: read rows; each row must have `entry_id` and `name`; otherwise raise `ValueError` naming the missing keys.
   6. `load_labelled(path)`: validate each row as `LabelledRationale`.
7. **Learner writes:**
   - The package `__init__` and the three model and loader pieces above.
   - The three fixture copies (data, not code).
   - `tests/test_dataset.py` with 5 tests: counts 12, 9, 9; ids unique; duplicate case ids rejected; sanctions need id and name; labelled file has five mixed samples.
   - The loader helpers in `tests/helpers.py`.
8. **Review checklist (tutor):**
   - `case_id` pattern is `^KYC-\d{3}$`.
   - `CaseResult.error` defaults to `None`.
   - `load_cases` runs the duplicate check after validation.
   - The class count test asserts exactly `{"approve": 12, "refer": 9, "reject": 9}`.
   - `load_labelled` rejects labels other than good and bad.
   - Every loader reads with `encoding="utf-8"`.
9. **Common mistakes:**
   - Duplicate check on the list instead of the set. Spot it: `len(ids) != len(ids)`. Fix: compare with `set(ids)`.
   - Class names misspelled in the count test, such as `"approved"`. Spot it: the counter test fails with the wrong keys. Fix: use the Literal values.
   - Fixture copy that drifts from the reference (a typo in one id). Spot it: the count test fails. Fix: re-copy the file.
10. **Verify:** `pytest tests/test_dataset.py -q` shows `5 passed`.
11. **Known reference issues:** none in the reference README. The 12, 9, 9 split matches the fixture rows (KYC-001 to 012 approve, 013 to 021 reject, 022 to 030 refer) on reading.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why is `load_cases` a validation point and not just a parser? (A bad row fails before any LLM spend.)
2. Which test catches a silently dropped case? (The count test in `test_dataset.py`.)
3. Why does the sanctions loader check keys by hand, not with a model? (It is a plain list of dicts; the check gives a clearer message.)
</details>
13. **Done when:** `pytest tests/test_dataset.py -q` shows 5 passed.

### Stage 3.2: Scorecard arithmetic

1. **Goal:** `build_scorecard` computes accuracy, accuracy by class, false-approve rate and schema validity from `CaseResult` rows, with no LLM.
2. **Files the learner creates or edits:** learner `app/eval/scorecard.py`, learner `tests/test_scorecard.py` (4 tests).
3. **Reference:** `code/app/eval/scorecard.py:6-39` (`CLASSES` 6, `SHOULD_NOT_APPROVE` 7, `Scorecard` 10-15, `_rate` 18-19, `build_scorecard` 22-39); `code/tests/test_scorecard.py:6-36`.
4. **Concepts to look up:** `pydantic.BaseModel`, `round`, dict comprehension, `sum` over a generator, `CaseResult` (Stage 3.1).
5. **Concept questions before coding:**
   1. Why is the false-approve denominator 18 in the fixture, and not 30?
   2. Why are error rows excluded from schema validity but counted as wrong in accuracy?
   3. What does a rate of 0.0 mean when the denominator is zero?
<details><summary>Answer key (tutor only)</summary>
1. Refer (9) plus reject (9) expected cases. Approvals on those are the false approvals.
2. A timeout says nothing about output format, so schema validity divides by answered cases. Accuracy counts the case wrong because no decision was made.
3. The reference returns 0.0 for an empty denominator, which can hide an empty class. See Known reference issues.
</details>
6. **Pseudocode:**
   1. Correct count: results where `predicted` equals `expected`.
   2. For each class in approve, refer, reject: members are results with that `expected`; hits are members with that `predicted`; rate is hits over members, with a zero guard.
   3. Should-not-approve results: `expected` is refer or reject. False approvals: those with `predicted` approve. Rate over the should-not count.
   4. Answered results: `error` is `None`. Valid: answered results with `rationale_valid`. Rate over answered.
   5. Return a `Scorecard` with `cases = len(results)`, and the rates rounded to four places through one helper.
7. **Learner writes:**
   - `Scorecard` with fields `cases`, `accuracy`, `accuracy_by_class`, `false_approve_rate`, `schema_validity_rate`.
   - `_rate(numerator, denominator)` with a zero guard.
   - `build_scorecard(results)`.
   - `tests/test_scorecard.py` with 4 tests: false-approve uses refer and reject; accuracy by class; errors left out of schema validity; all errors give zero schema validity.
8. **Review checklist (tutor):**
   - Accuracy divides by all results, errors included.
   - The false-approve denominator uses only expected refer or reject.
   - Schema validity uses answered rows only.
   - Rounding happens in one helper, not repeated.
   - A zero denominator does not raise `ZeroDivisionError`.
9. **Common mistakes:**
   - Accuracy over answered rows only. Spot it: accuracy rises when errors are added. Fix: use `results`.
   - Hard-coded `/ 30`. Spot it: a test with a different row count fails. Fix: `len(results)`.
   - Counting `predicted is None` as approve. Spot it: approvals inflate. Fix: compare with the literal `"approve"` only.
10. **Verify:** `pytest tests/test_scorecard.py -q` shows `4 passed`.
11. **Known reference issues:** `code/app/eval/scorecard.py:19` returns `0.0` for an empty denominator. If no case is in the false-approve denominator, `false_approve_rate` reads 0.0 and passes. Accuracy would still be 0.0 and fail the gate on an empty run. Untested. The learner decides: raise, return `None` and handle it in the gate, or record it as an open item.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why separate accuracy from schema validity? (Accuracy is a decision outcome; schema validity measures output format.)
2. Which rows count in the false-approve denominator? (Expected refer and expected reject.)
3. Why round in one helper? (One rule for every rate; no drift between metrics.)
</details>
13. **Done when:** `pytest tests/test_scorecard.py -q` shows 4 passed and the learner has a decision on the zero-denominator case.

### Stage 3.3: Runner and the offline harness

1. **Goal:** `run_cases` runs each case through the graph with retries and metering, and the 30-case offline run with a scripted LLM reproduces accuracy 1.0.
2. **Prerequisite:** Stages 4.1, 4.2 and the `Tracer` and `NoOpTracer` part of Stage 7.2 must exist first, because `runner.py` imports them.
3. **Files the learner creates or edits:** learner `app/eval/runner.py`, learner `tests/test_harness.py` (3 tests), learner `tests/helpers.py` (complete, including `build_test_graph` and `make_meter`).
4. **Reference:** `code/app/eval/runner.py:16-49` (retry call 33; `except` 34-40; meter 42; results 44-47; log 48); `code/tests/test_harness.py:11-31`. Lines 2-3 of that test import from `app.eval.gate`. Do not copy that import yet; see the import-order table.
5. **Concepts to look up:** `Callable[[float], None]` for an injected sleep, `time.sleep`, `logging.getLogger`, `Tracer.start_span(name, attributes)` as a context manager, `CostMeter.record`, `call_with_retries`, `CaseResult`, `MemorySaver`.
6. **Concept questions before coding:**
   1. Why record an error row for a case instead of stopping the whole run?
   2. Why is the meter called after the graph returns? What does that miss?
   3. Why is `sleep` passed in as a parameter?
<details><summary>Answer key (tutor only)</summary>
1. One bad case must not hide the other 29. The error row keeps the run honest: the case counts as wrong.
2. Only finished cases are metered, so a failed attempt's spend is not counted. This is open question 7 in DESIGN.
3. Tests pass a no-op sleep, so the retry test takes no real time.
</details>
7. **Pseudocode:**
   1. For each case: `case_ref` is the masked applicant id; the payload is the applicant dict; the config thread id is `eval-<case_id>`.
   2. Open a tracer span with `case_id` and `case_ref` only.
   3. Call `graph.invoke(payload, config)` through `call_with_retries`. Pass a zero-argument function, not the result of the call.
   4. On `retry.retry_on`, append a `CaseResult` with `error` set to the exception class name and `predicted` None. Continue.
   5. On success, record `input_tokens` and `output_tokens` from `llm_usage` in the meter. Read `decision` with `.get`. Append a `CaseResult` with predicted decision and `rationale_valid`.
   6. Log `case_id`, expected and predicted. No applicant id.
8. **Learner writes:**
   - `run_cases(cases, graph, *, meter, retry, tracer=None, sleep=time.sleep)` returning a list of `CaseResult`.
   - `tests/test_harness.py` with 3 tests: the offline run reproduces the baseline numbers (accuracy 1.0, false-approve 0.0, schema validity 1.0); two runs give equal scorecards; invalid LLM output gives accuracy 0.6, schema validity 0.0 and false-approve 0.0. Build the run by hand here: load cases, sanctions, graph, meter, retry, `run_cases`, `build_scorecard`.
9. **Review checklist (tutor):**
   - The retry call receives a zero-argument function that calls `graph.invoke` with the same payload and config.
   - The `except` catches only `retry.retry_on`. Other exceptions propagate, so a non-transient error stops the run.
   - An error row sets `error` to the class name only. Message text can hold identifiers, so it stays out.
   - The meter is called only on success, with `llm_usage` defaulting to 0.
   - Logs use `case_id`, never the applicant id.
   - Each case has its own thread id.
10. **Common mistakes:**
   - `call_with_retries(graph.invoke(payload, config), ...)`. Spot it: the first argument is a dict, not a function, so the call fails. Fix: wrap it in a `lambda`.
   - Catching `Exception` broadly. Spot it: provider bugs appear as error rows and the gate hides them. Fix: catch `retry.retry_on` only.
   - `state["decision"]` without a default. Spot it: a `KeyError` on a run without a decision. Fix: `.get("decision") or {}`.
11. **Verify:** `pytest tests/test_harness.py -q` shows `3 passed`. Then `pytest tests/test_resilience.py -q` runs the runner tests too.
12. **Known reference issues:**
   - `code/app/eval/runner.py:41-42`: failed attempts are not metered (DESIGN open question 7; `code/README.md:97`). Fix before the first live run.
   - `code/app/eval/resilience.py:15`: only `TimeoutError` and `ConnectionError` retry. Live SDK exceptions do not (DESIGN open question 8).
   - Sequencing: the Phase 3 done-when cannot pass until Stages 4.1, 4.2 and 7.2 (tracer) exist, because of the runner's imports.
13. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why does an error row count as wrong in accuracy? (No decision was made; the case is not correct.)
2. Why must the lambda be zero-argument? (The retry helper calls it once per attempt.)
3. Why is the meter's record placed after a successful run only? (It is the current design. The gap is open question 7.)
</details>
14. **Done when:** `pytest tests/test_harness.py -q` shows 3 passed, and the learner can explain what the offline harness proves and what it does not.

**Phase 3 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (5 dataset, 4 scorecard, 3 harness tests), *Read statically* (`runner.py`, `scorecard.py`), and *Untested* (the live 30-case run, failed-attempt metering, and the empty-denominator behaviour).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. What does an error row do to accuracy and to schema validity, and why are they different? *Hint: accuracy counts it wrong; schema validity excludes it because it measures output format.*
2. What does the offline harness prove, and what does it not prove? *Hint: it proves the logic on a scripted reply; it does not prove the live model's behaviour.*
3. Why report accuracy by class, not only overall? *Hint: an overall 0.9 can hide a class that is always wrong.*
4. What would make the harness non-deterministic? *Hint: a real clock, a random sample, a live model, or shared state between cases.*
</details>

---

## Phase 4: Retries and cost cap (extra)

Delivers: retry with exponential backoff for transient errors, and a `Decimal` cost cap. Done when (PHASES.md): backoff doubles from 0.5 and is capped (0.5, 1.0, 2.0 with 4 attempts; the gate's 3 attempts sleep 0.5 and 1.0). Only transient errors are retried. Exhausted retries become an error row. `CostCapExceeded` stops the run.

### Stage 4.1: Backoff and transient-only retry

1. **Goal:** `RetryPolicy` computes the sleep schedule, and `call_with_retries` retries only the listed exceptions and re-raises the last one.
2. **Files the learner creates or edits:** learner `app/eval/resilience.py`, learner `tests/test_resilience.py` (first four tests only: backoff, transient retry, non-transient not retried, gives up).
3. **Reference:** `code/app/eval/resilience.py:10-39` (`RetryPolicy` 10-23, `delays` 21-23, `call_with_retries` 26-39); `code/tests/test_resilience.py:21-60`.
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `__post_init__`, `min`, `2 ** n` (exponent), tuple of exception classes, `typing.TypeVar`, `pytest.raises`.
5. **Concept questions before coding:**
   1. For 3 attempts, how many sleeps happen, and what are they?
   2. Why is the cap applied with `min()` on each delay, not on the exponent?
   3. Why retry only transient exception classes?
<details><summary>Answer key (tutor only)</summary>
1. Two sleeps, before attempt 2 and before attempt 3: 0.5 and 1.0. There is no sleep after the last failure.
2. `min(max_delay, base * 2**n)` caps each delay. Capping the exponent gives the same result only by accident.
3. A bad input fails the same way every time. Retrying it wastes time and money.
</details>
6. **Pseudocode:**
   1. `RetryPolicy`: a frozen dataclass with `max_attempts` (3), `base_delay_s` (0.5), `max_delay_s` (4.0), and `retry_on` (`TimeoutError`, `ConnectionError`).
   2. `__post_init__`: raise `ValueError` when `max_attempts` is below 1.
   3. `delays()`: a list of length `max_attempts - 1`; element `n` is `min(max_delay_s, base_delay_s * 2**n)`.
   4. `call_with_retries(fn, policy, sleep)`: for each attempt, call `fn()`. On `policy.retry_on`, if this is the last attempt, re-raise. Otherwise call `sleep(delays[attempt])` and go on. After the loop, raise `AssertionError` as unreachable, so type checkers are satisfied.
7. **Learner writes:**
   - `RetryPolicy` and `call_with_retries` in `app/eval/resilience.py`.
   - Four tests in `tests/test_resilience.py`: backoff with `[0.5, 1.0, 2.0]` for 4 attempts and a capped list for 6 attempts; transient retried then succeeds with sleeps `[0.5, 1.0]`; `ValueError` called once; `ConnectionError` gives up after 3 calls.
   - Until Stage 3.3 exists, `test_resilience.py` must not import `app.eval.runner`. Add that import with the runner tests.
8. **Review checklist (tutor):**
   - `delays()` for 3 attempts is `[0.5, 1.0]`. For 4 attempts it is `[0.5, 1.0, 2.0]`.
   - The cap uses `min` on each delay.
   - A non-listed exception propagates on the first attempt.
   - The sleep function is injected, so tests pass a no-op or a list `append`.
   - The final attempt re-raises the original exception, not a wrapper.
9. **Common mistakes:**
   - Sleeping after the last failure. Spot it: an extra delay before the error. Fix: check for the last attempt before sleeping.
   - Off-by-one in `delays`: using `max_attempts` instead of `max_attempts - 1`. Spot it: 3 sleeps for 3 attempts. Fix: `range(max_attempts - 1)`.
   - Catching `Exception` by default. Spot it: `retry_on` default includes `Exception`. Fix: the two named classes.
10. **Verify:** `pytest tests/test_resilience.py -k "backoff or transient or non_transient or gives_up" -q` shows `4 passed`.
11. **Known reference issues:** `code/app/eval/resilience.py:15` and `code/README.md:98`: live SDK exception classes are not in `retry_on`. A live timeout stops the run with exit 2 instead of retrying (DESIGN open question 8). Add the classes after the first live run confirms their names.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. How many sleeps does a 3-attempt policy make on total failure? (Two.)
2. Why does the final attempt re-raise? (The caller must see the real error and record an error row.)
3. Why are the retry classes a tuple and not a single class? (Several transient classes can be listed.)
</details>
13. **Done when:** the four named tests pass and the learner can list the retry classes and why each is there.

### Stage 4.2: Decimal cost meter and cap

1. **Goal:** `CostMeter` sums per-call cost in `Decimal` and raises `CostCapExceeded` once the total is over the cap.
2. **Files the learner creates or edits:** learner `app/eval/cost.py`, learner `tests/test_resilience.py` (add the two cost tests; add the runner-level cost test after Stage 3.3).
3. **Reference:** `code/app/eval/cost.py:5-30` (`TOKENS_PER_MILLION` 5, `CostCapExceeded` 8-9, `CostMeter` 12-17, `cost_of` 19-23, `record` 25-30); `code/tests/test_resilience.py:63-72` and `96-102`.
4. **Concepts to look up:** `decimal.Decimal` (from strings and ints, never floats), `dataclasses.dataclass`, `dataclasses.field(default=...)`, `RuntimeError` subclass, `Decimal` division.
5. **Concept questions before coding:**
   1. Why `Decimal` and not `float` for money?
   2. Why is the cap inclusive, so exactly the cap is allowed?
   3. Where do token counts come from, and why never from LLM text?
<details><summary>Answer key (tutor only)</summary>
1. Floats cannot represent 0.001 exactly, so totals drift. `Decimal` keeps the arithmetic exact.
2. The test at line 65 says exactly the cap is allowed. Only spend above the cap raises.
3. From the provider's usage metadata. The model's text can claim any number, so it is not a billing source.
</details>
6. **Pseudocode:**
   1. `CostCapExceeded` as a `RuntimeError` subclass.
   2. `CostMeter`: a dataclass with `cap_usd`, `input_usd_per_mtok`, `output_usd_per_mtok`, and `spent_usd` starting at `Decimal("0")`.
   3. `cost_of(input_tokens, output_tokens)`: reject negative counts with `ValueError`; billed is input times input price plus output times output price; return billed divided by one million.
   4. `record(input_tokens, output_tokens)`: add `cost_of` to `spent_usd`; if the total is above the cap, raise `CostCapExceeded` with the total and the cap in the message; return the total.
7. **Learner writes:**
   - `cost.py` with `TOKENS_PER_MILLION`, `CostCapExceeded`, `CostMeter` with `cost_of` and `record`.
   - Two tests in `test_resilience.py`: the meter sums in `Decimal` and allows exactly the cap; the cap raises once exceeded (0.0005 then 0.0010 against a cap of 0.001).
   - After Stage 3.3: the test that the cap stops the run and is not retried (lines 96-102).
8. **Review checklist (tutor):**
   - `Decimal` is built from strings or ints. No float literals.
   - The check is `>`, so exactly the cap is allowed.
   - `spent_usd` is updated before the check, so the failing call is in the message.
   - Negative token counts raise.
   - `TOKENS_PER_MILLION` is a `Decimal`, so the division stays `Decimal`.
9. **Common mistakes:**
   - `Decimal(0.001)` from a float. Spot it: the test for exact sums fails by a tiny amount. Fix: `Decimal("0.001")`.
   - `>=` in the check. Spot it: exactly the cap raises, and the first test fails. Fix: `>`.
   - Dividing by a plain `int` mixed with Decimal. Spot it: a `TypeError` in `cost_of`. Fix: keep `TOKENS_PER_MILLION` a `Decimal`.
10. **Verify:** `pytest tests/test_resilience.py -k "cost and not stops" -q` shows `2 passed`. After Stage 3.3, run the full file and expect 9 passed.
11. **Known reference issues:** `code/app/eval/runner.py:41-42` and DESIGN open question 7: a failed attempt's spend is not counted. The cap is not a true cap while retries spend money. The price values are placeholders (`code/app/eval/gate_config.json`).
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why is the check after the addition? (The message can name the true total, and the call that crossed the cap is counted.)
2. Where does a token count for the cap come from? (The provider's usage metadata, passed in by the runner.)
3. Why is the cap "exactly allowed" a tested behaviour? (A boundary the gate depends on; off-by-one errors here change exit codes.)
</details>
13. **Done when:** the two cost tests pass, and the learner can say why failed attempts are not yet billed.

**Phase 4 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (4 backoff tests; 2 cost tests; the runner-level cost test after Stage 3.3), *Read statically* (`resilience.py`, `cost.py`), and *Untested* (live SDK exception classes, failed-attempt billing).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Why retry only timeouts and connection errors? *Hint: a bad request fails the same way every time; retrying wastes money and hides the bug.*
2. Why is a failed attempt's spend not counted, and what is the risk? *Hint: the cap then under-counts during an outage with retries; you can overspend.*
3. Why `Decimal` for money in a cost cap? *Hint: exact sums; a float cap can be crossed or missed by rounding.*
4. What does a retry storm do to a provider during an outage? *Hint: three attempts per case multiply load; backoff and a cap spread it out.*
</details>

---

## Phase 5: LLM judge and calibration (extra)

Delivers: a rationale judge with a parser, and a calibration check against labelled rationales. Done when (PHASES.md): `tests/test_judge.py`: 4 of 5 agreement passes (0.8). 3 of 5 fails. Invalid judge JSON counts as a fail.

### Stage 5.1: LLM judge and parsed verdict

1. **Goal:** `judge_rationale` sends the facts and rationale to the model, and returns a `JudgeVerdict` or `None` for bad output.
2. **Files the learner creates or edits:** learner `app/eval/judge.py`, learner `tests/test_judge.py` (the helper and the two `judge_rationale` tests only).
3. **Reference:** `code/app/eval/judge.py:9-27` (`JUDGE_PROMPT` 9-13, `JudgeVerdict` 16-19, `judge_rationale` 22-27); `code/tests/test_judge.py:10-11` (`verdict` helper) and `40-43`.
4. **Concepts to look up:** `langchain_core.messages.SystemMessage`, `HumanMessage`, `BaseChatModel.invoke`, `message_text` (from `app/kyc/rationale.py`, Stage 2.2), `parse_json_model` (Stage 2.1), `pydantic.Field(ge=1, le=5)`.
5. **Concept questions before coding:**
   1. Why are the facts and the rationale both in the judge's prompt?
   2. Why should a parse failure return `None` and not a default verdict?
   3. Why use `message_text` on the response content?
<details><summary>Answer key (tutor only)</summary>
1. The judge checks support. A rationale can be fluent and still invent a fact not in the facts.
2. A default verdict such as `passes=True` would count bad output as a pass. `None` lets the caller count it as a fail.
3. Providers can return text or a list of content blocks. `message_text` handles both.
</details>
6. **Pseudocode:**
   1. `JUDGE_PROMPT`: grade clarity, support by the facts, and no invented facts; reply with JSON only with `score`, `passes` and `reason`.
   2. `JudgeVerdict`: `score` (integer 1 to 5), `passes` (bool), `reason` (1 to 300 characters).
   3. `judge_rationale(llm, rationale, facts)`: build one system message and one human message with the facts and the rationale; call `llm.invoke`; take `.content`; convert with `message_text`; return `parse_json_model(text, JudgeVerdict)`.
7. **Learner writes:**
   - `app/eval/judge.py` with the prompt, `JudgeVerdict` and `judge_rationale`.
   - In `tests/test_judge.py`: the `verdict` helper and the two tests named `test_judge_returns_none_for_bad_output_and_a_verdict_for_good_output` and the calibration tests later. Import only `judge` and helpers here.
8. **Review checklist (tutor):**
   - `JudgeVerdict.score` has bounds 1 and 5.
   - Bad text returns `None`. It never raises for bad content.
   - `message_text` is used, so list content works.
   - Facts and rationale both appear in the human message.
   - No hidden default verdict.
9. **Common mistakes:**
   - A default `passes=True` on parse failure. Spot it: a bad reply counts as good. Fix: return `None`.
   - Facts missing from the prompt. Spot it: the judge cannot check support. Fix: include both.
   - Reading `.content` as a string only. Spot it: a list reply crashes the parser. Fix: `message_text`.
10. **Verify:** `pytest tests/test_judge.py -k returns_none -q` shows `1 passed`.
11. **Known reference issues:** `code/app/eval/judge.py:27` does not catch provider exceptions. A live timeout in calibration stops the calibration command with a traceback. The gate is not affected, because the gate does not run the judge. DESIGN open question 6: pin the judge and rationale model versions.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. What does `judge_rationale` return for `"nope"`? (`None`.)
2. Which two inputs does the judge prompt need, and why? (Facts and rationale; the judge checks support.)
3. Where does the judge's output go after parsing? (Calibration, Stage 5.2, counts a `None` as not passing.)
</details>
13. **Done when:** the judge test passes and the learner can say how bad judge output is counted.

### Stage 5.2: Calibration against labelled rationales

1. **Goal:** `calibrate` returns agreement, a list of disagreements and a pass flag at the 0.8 threshold.
2. **Files the learner creates or edits:** learner `app/eval/calibration.py`, learner `tests/test_judge.py` (add the three calibration tests and add the calibration import).
3. **Reference:** `code/app/eval/calibration.py:8-41` (`MIN_AGREEMENT` 8, `CalibrationResult` 11-15, `calibrate` 18-41, agreement loop 28-34); `code/tests/test_judge.py:14-37`.
4. **Concepts to look up:** `enumerate(start=1)`, `round`, `pydantic.BaseModel`, `ValueError` on empty input, keyword-only defaults.
5. **Concept questions before coding:**
   1. Why is 4 of 5 a weak signal, and what should you say about it?
   2. What does an unparseable judge count as, and why?
   3. Why compare `judged_good` with `human_label == "good"` as a boolean?
<details><summary>Answer key (tutor only)</summary>
1. Five samples give a wide margin of error. Say "4 of 5 on five labels" and nothing stronger.
2. Not passing. A judge that cannot answer is not trusted on that sample.
3. A boolean comparison keeps the agree or disagree decision in one line that cannot drift.
</details>
6. **Pseudocode:**
   1. If the sample list is empty, raise `ValueError`.
   2. For each sample (numbered from 1): call `judge_rationale`. `judged_good` is true only when the verdict is not `None` and `passes` is true.
   3. If `judged_good` equals `human_label == "good"`, count an agreement. Otherwise append `"sample N: human=..., judge_passes=..."`.
   4. `agreement` is the agreement count over the total, rounded to four places.
   5. `passed` is `agreement >= min_agreement`.
7. **Learner writes:**
   - `CalibrationResult` (`samples`, `agreement`, `disagreements`, `passed`).
   - `calibrate(llm, samples, *, min_agreement=0.8)`.
   - The three calibration tests in `tests/test_judge.py`: 4 of 5 passes; 3 of 5 fails; unparseable output counts as not passing.
8. **Review checklist (tutor):**
   - A `None` verdict is treated as not passing.
   - The disagreement line numbers samples from 1.
   - `passed` uses `>=`, so 0.8 passes.
   - An empty list raises `ValueError`.
   - The judge is called once per sample, with no retry.
9. **Common mistakes:**
   - Reading `verdict.passes` without a `None` check. Spot it: `AttributeError` on bad output. Fix: check `verdict is not None` first.
   - `>` instead of `>=`. Spot it: 4 of 5 fails. Fix: `>=`.
   - Comparing the label string to a bool. Spot it: every sample disagrees. Fix: `human_label == "good"` as a bool.
10. **Verify:** `pytest tests/test_judge.py -q` shows `4 passed`.
11. **Known reference issues:** five samples is a very small set; 0.8 is a choice, not a calibration (PHASES Phase 5). `code/README.md:62-64` has the live calibration command. A live run is not yet done.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. What does `passed` mean for 3 of 5? (False: agreement is 0.6, below 0.8.)
2. What does the disagreement list contain? (Sample number, human label and judge result. No text of the rationale.)
3. Why is the calibration result a rate and not a p-value? (The code's own docstring: a rate on a labelled set, with no inference claimed.)
</details>
13. **Done when:** `pytest tests/test_judge.py -q` shows 4 passed and the learner can state the sample-size limit in one sentence.

**Phase 5 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (4 judge tests), *Read statically* (`judge.py`, `calibration.py`), and *Untested* (the live judge, provider exceptions in calibration, model version pinning).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Why is a judge that is not calibrated worse than no judge? *Hint: it produces confident numbers that look like evidence; a bad judge passes bad rationales.*
2. Why does invalid judge output count as a fail, and what bias does that add? *Hint: it makes the judge stricter; a flaky model can lower agreement without being wrong.*
3. What does 4 of 5 agreement show, and what does it not show? *Hint: a small-sample rate; it does not show the judge is right on new rationales.*
4. How would you pin the judge and rationale model versions? *Hint: name the deployed model version in config; treat a version change as a code change that re-runs calibration.*
</details>

---

## Phase 6: Drift and release gate (extra)

Delivers: a two-sided drift check against a baseline, validated thresholds in JSON, and the gate CLI with exit codes 0, 1 and 2. Done when (PHASES.md): `tests/test_drift.py` and `tests/test_gate.py` pass. The gate exits 0 on a good scorecard and on the offline harness, 1 on false-approve, drift or low schema validity, and 2 on missing config, a missing baseline, a cost-cap stop or any other error that stops the run.

### Stage 6.1: Drift check against the baseline

1. **Goal:** `compare_to_baseline` flags each of the three metrics that moves outside a two-sided tolerance.
2. **Files the learner creates or edits:** learner `app/eval/drift.py`, learner `app/eval/baseline_scorecard.json` (copy the reference data file), learner `tests/test_drift.py` (the five tests that do not need the gate; leave out the `app.eval.gate` import and the shipped-baseline test for now).
3. **Reference:** `code/app/eval/drift.py:8-45` (`DRIFT_METRICS` 8, `MetricDrift` 11-16, `DriftReport` 19-25, `load_baseline` 28-29, `compare_to_baseline` 32-45); `code/tests/test_drift.py:9-52` (shipped-baseline test 43-47 and the gate import at line 5 wait for Stage 6.3).
4. **Concepts to look up:** `round(x, 4)` for float deltas, `abs`, `@property`, `Path.read_text(encoding="utf-8")`, `Scorecard.model_validate_json`, `pytest.raises(FileNotFoundError)`.
5. **Concept questions before coding:**
   1. Why is the check two-sided?
   2. Why is the boundary inclusive, and what problem does `round` solve?
   3. What does a drift failure tell you, and what does it not tell you?
<details><summary>Answer key (tutor only)</summary>
1. A jump up can mean a wrong baseline or a changed dataset, and it needs an explanation too (DESIGN section 4).
2. `abs(delta) <= tolerance` includes the boundary. `round` removes float noise: `0.95 - 1.0` is `-0.050000000000000044` in floats.
3. It says a metric moved. It does not say why, or which value is correct.
</details>
6. **Pseudocode:**
   1. `load_baseline(path)`: read the text and validate with `Scorecard.model_validate_json`.
   2. `compare_to_baseline(current, baseline, *, tolerance)`: for each metric in `DRIFT_METRICS`, `delta` is `round(current - baseline, 4)`.
   3. `within_tolerance` is `abs(delta) <= tolerance`.
   4. Collect one `MetricDrift` row per metric and wrap them in a `DriftReport` with the tolerance.
   5. `DriftReport.drifted` is true when any row is outside tolerance.
7. **Learner writes:**
   - `app/eval/drift.py` with `MetricDrift`, `DriftReport`, `load_baseline`, `compare_to_baseline`.
   - `app/eval/baseline_scorecard.json` as a copy of the reference.
   - `tests/test_drift.py` with 5 tests: outside tolerance flagged; boundary inclusive; two-sided; no movement; missing baseline raises `FileNotFoundError`.
8. **Review checklist (tutor):**
   - The comparison is `abs(delta) <= tolerance`.
   - `delta` is current minus baseline.
   - `round(..., 4)` is applied to the delta.
   - The baseline is loaded as a `Scorecard`, not a raw dict.
   - `drifted` reads the rows, not a separate flag.
9. **Common mistakes:**
   - A one-sided check. Spot it: `delta < -tolerance` only. Fix: use `abs`.
   - No rounding. Spot it: the boundary test fails at 0.95. Fix: `round(..., 4)`.
   - Swapped sign. Spot it: a drop shows as a rise. Fix: current minus baseline.
10. **Verify:** `pytest tests/test_drift.py -q` shows `5 passed`. The shipped-baseline test is added in Stage 6.3, so the total becomes 6.
11. **Known reference issues:** the baseline was derived by hand and re-derived statically in the review pass (`code/README.md:70`; DESIGN section 10). It has not been produced by a run. A drift check against a hand baseline proves consistency, not correctness.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why is the boundary inclusive? (A move of exactly the tolerance is allowed; the gate tests the boundary.)
2. Which way is the delta signed? (Current minus baseline.)
3. What does the baseline's hand derivation mean for the gate's authority? (The gate compares against an unverified number until a live run confirms it.)
</details>
13. **Done when:** `pytest tests/test_drift.py -q` shows 5 passed and the learner can state the drift rule in one sentence.

### Stage 6.2: Thresholds and gate config in JSON

1. **Goal:** `GateConfig` loads thresholds, cost settings, retry settings, as-of date and paths from one JSON file, and rejects bad values.
2. **Files the learner creates or edits:** learner `app/eval/thresholds.py`, learner `app/eval/gate_config.json` (type the keys yourself, then compare with the reference).
3. **Reference:** `code/app/eval/thresholds.py:9-31` (`GateThresholds` 9-13, `CostSettings` 16-19, `GateConfig` 22-31); `code/app/eval/gate_config.json:1-21`.
4. **Concepts to look up:** `pydantic.Field(ge=0, le=1)`, `Decimal` fields read from JSON strings, `date` parsing, `BaseModel.model_validate_json`, `Path.resolve().parent`.
5. **Concept questions before coding:**
   1. Why are thresholds and prices in config instead of constants?
   2. Why are the cost values JSON strings and not numbers?
   3. Relative paths in the config: resolved from where?
<details><summary>Answer key (tutor only)</summary>
1. Changes go through a reviewed config diff, not a code edit (DESIGN section 4).
2. A JSON number is read as a float first, which can lose exactness. A string goes straight into `Decimal`.
3. From the config file's own folder, not the current directory (`gate.py` resolves `base` from the config path).
</details>
6. **Pseudocode:**
   1. `GateThresholds`: `max_false_approve_rate`, `min_schema_validity_rate`, `min_accuracy`, `drift_tolerance`, each a float with bounds 0 to 1.
   2. `CostSettings`: `cap_usd`, `input_usd_per_mtok`, `output_usd_per_mtok`, each `Decimal`.
   3. `GateConfig`: `as_of` (date), `thresholds`, `cost`, `max_attempts` (default 3, at least 1), `base_delay_s` (default 0.5), `max_delay_s` (default 4.0), `dataset_path`, `sanctions_path`, `baseline_path` (strings).
7. **Learner writes:**
   - `app/eval/thresholds.py` with the three models above.
   - `app/eval/gate_config.json` with the same keys, a `_note` that says the thresholds and prices are placeholders, and the paths relative to the config folder.
8. **Review checklist (tutor):**
   - All four thresholds have `ge=0` and `le=1`.
   - Costs are JSON strings.
   - `as_of` is parsed as a date.
   - Paths are plain strings. The caller resolves them.
   - `_note` marks prices and thresholds as placeholders.
   - `max_attempts` has `ge=1`.
9. **Common mistakes:**
   - Costs as JSON numbers. Spot it: a float-looking value in the file. Fix: strings.
   - Missing `ge=1` on `max_attempts`. Spot it: zero attempts accepted. Fix: add the bound.
   - Paths resolved from the current directory in the model. Spot it: the path works only from one folder. Fix: resolve in the gate from the config folder.
10. **Verify:** from the learner folder, run `python -c "from pathlib import Path; from app.eval.thresholds import GateConfig; GateConfig.model_validate_json(Path('app/eval/gate_config.json').read_text(encoding='utf-8')); print('ok')"`. Expect `ok`.
11. **Known reference issues:** the prices and thresholds are placeholders. They are chosen by hand and not calibrated (`code/app/eval/gate_config.json` `_note`; AWS README open items, P13 row at line 65; DESIGN open question 9). Do not sign them off in this stage.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why do thresholds sit in JSON? (Reviewed changes; no code edit moves a gate.)
2. What does `ge=0, le=1` protect against? (A typo such as `90` for `0.90`.)
3. Where are relative paths resolved? (From the config file's folder.)
</details>
13. **Done when:** the config check prints `ok` and the learner can name the four thresholds and their meaning.

### Stage 6.3: Gate CLI and exit codes

1. **Goal:** `python -m app.eval.gate` exits 0 on pass, 1 on gate failure and 2 when it cannot give a verdict, and `--scorecard` gates a saved file with no LLM.
2. **Prerequisites:** Stages 3.3, 6.1, 6.2, and the full Stage 7.1 (`gate.py:19` imports `MaskingFilter` and `mask_text`).
3. **Files the learner creates or edits:** learner `app/eval/gate.py`, learner `tests/test_gate.py` (13 tests), learner `tests/test_drift.py` (restore the gate import and the shipped-baseline test), learner `tests/test_harness.py` (optional: switch to `run_harness`).
4. **Reference:** `code/app/eval/gate.py:21-96` (`DEFAULT_CONFIG` 21, `evaluate_gate` 24-43, `run_harness` 46-61, `main` 64-92, the `try` block 75-84, drift and printing 86-92); `code/tests/test_gate.py:11-126`; `code/tests/test_drift.py:43-47`.
5. **Concepts to look up:** `argparse.ArgumentParser`, `add_argument(type=Path)`, `logging.basicConfig`, `Handler.addFilter`, `sys.stderr`, `Path(__file__).with_name`, `raise SystemExit(main())`, `pytest.MonkeyPatch.setattr` on `app.eval.gate.get_llm`.
6. **Concept questions before coding:**
   1. Why does a gate failure (1) differ from "could not run" (2) in CI?
   2. Why does `main` catch `Exception` broadly before the verdict?
   3. Why print the scorecard before the failure lines?
<details><summary>Answer key (tutor only)</summary>
1. Exit 1 is a verdict: the build failed a rule. Exit 2 means no verdict, so a person must fix the run. An uncaught traceback exits 1 in Python and would read as a verdict.
2. Any failure before a verdict must become exit 2. A narrow list of types lets an unexpected error escape as exit 1.
3. The reviewer sees the numbers that caused the failure, in the same output.
</details>
7. **Pseudocode:**
   1. `evaluate_gate(scorecard, drift, thresholds)`: return failure strings for: false-approve above max (strict `>`); schema validity below min (strict `<`); accuracy below min (strict `<`); each drift row not within tolerance. An empty list is a pass.
   2. `run_harness(config, base, llm)`: load cases and sanctions from paths resolved against `base`; build the graph with `MemorySaver`; build the meter and the retry policy from config; return `build_scorecard(run_cases(...))`.
   3. `main(argv)`: parse `--config` (default `DEFAULT_CONFIG`) and `--scorecard` (optional). Attach `MaskingFilter` to the root handlers. In a `try`: load config and baseline; then either load the scorecard file or run the harness with `get_llm(max_tokens=400)`. In `except Exception`: print the type name and `mask_text` of the message to stderr, and return 2.
   4. After the `try`: compute drift; evaluate the gate; print the scorecard JSON; print each failure as `GATE FAIL: ...`; print `GATE PASSED` or `GATE FAILED`; return 1 or 0.
   5. The module ends with `raise SystemExit(main())` under `if __name__ == "__main__"`.
8. **Learner writes:**
   - `app/eval/gate.py` with `DEFAULT_CONFIG`, `evaluate_gate`, `run_harness`, `main`.
   - `tests/test_gate.py` with 13 tests: good scorecard has no failures; false-approve fails; schema validity fails; exit 0 on a good scorecard; exit 1 on false-approve; exit 1 on drift alone; exit 2 on missing config; exit 2 on a non-JSON scorecard; exit 2 with missing LLM settings; exit 0 on the offline harness; exit 2 on a missing baseline; exit 2 on the cost cap; exit 2 on an unexpected LLM error.
   - Restore the gate import and the shipped-baseline test in `tests/test_drift.py`.
9. **Review checklist (tutor):**
   - `evaluate_gate` uses strict `>` and `<`, so a value exactly at the threshold passes.
   - `main` catches `Exception` and returns 2 before any gate evaluation.
   - The error print runs `mask_text` on the message and prints the type name.
   - `--scorecard` never calls `get_llm`.
   - `MaskingFilter` is on the handlers, not on a logger.
   - Compare and evaluate run after the `try` (see Known reference issues).
10. **Common mistakes:**
   - `return 1` in the `except`. Spot it: a crash reads as a gate failure. Fix: `return 2`.
   - `>=` for false-approve. Spot it: a rate of 0.0 fails a max of 0.0. Fix: `>`.
   - Printing the raw exception without `mask_text`. Spot it: an applicant id appears in stderr. Fix: mask first.
11. **Verify:** `pytest tests/test_gate.py tests/test_drift.py -q` shows `19 passed`. Then `python -m app.eval.gate --scorecard app/eval/baseline_scorecard.json; echo "exit=$?"` shows `exit=0`. Then `python -m app.eval.gate --config /no/such/file.json; echo "exit=$?"` shows `exit=2`.
12. **Known reference issues:**
   - `code/app/eval/gate.py:86-87`: drift and evaluation sit outside the `try`. An error there exits with a traceback, which Python reports as exit 1. Low risk and untested. Move them inside the `try`, or add a test.
   - `code/app/eval/gate.py:70-72`: the masking filter is added to the root handlers on every `main()` call. Harmless in a CLI run; in one process with many calls, the filters pile up.
   - `run_harness` builds the meter and discards it (`gate.py:51-61`), so the gate output has no cost figure. See Stage 8.2.
   - Thresholds and prices are placeholders (DESIGN open question 9).
13. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why must a crash in `main` return 2? (It is "could not run", not "gate failed".)
2. Which comparison makes a 0.0 false-approve rate pass a max of 0.0? (Strict `>`.)
3. What does `--scorecard` skip, and why does that matter in CI? (The LLM. CI gets a deterministic check without keys.)
</details>
14. **Done when:** the three CLI runs give exit codes 0, 0 and 2 as shown, and `pytest tests/test_gate.py tests/test_drift.py -q` shows 19 passed.

**Phase 6 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (5 drift tests plus the shipped-baseline test; 13 gate tests; the CLI exit checks), *Read statically* (`gate.py`, `thresholds.py`), and *Untested* (the live gate, the real thresholds, drift against a real baseline, and the drift and evaluation lines outside the `try`).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Your drift check is two-sided. When is that the wrong choice? *Hint: a metric that should only improve can be one-sided, but a silent regression on another metric can hide behind a rise.*
2. Why are exit codes the contract for CI, and why must a crash be exit 2? *Hint: a crash that looks like a gate failure blocks a release for the wrong reason, and a real failure that looks like a crash gets ignored.*
3. Why are thresholds in reviewed config rather than in code? *Hint: a change to a gate should be a visible, reviewed diff with evidence attached.*
4. How would you show a threshold is calibrated and not guessed? *Hint: a labelled set of cases near the boundary; the rate of the metric at several thresholds; the cost of each false result.*
</details>

---

## Phase 7: Tracing and masking (extra)

Delivers: a masking filter for logs and spans, and a tracer interface with a no-op default and an App Insights stub. Done when (PHASES.md): `tests/test_masking.py`: a log line with an applicant id, email or document number is masked. Tracer attributes carry `case_ref` only.

### Stage 7.1: Identifier masking for logs

1. **Goal:** `mask_text` replaces applicant ids with references, redacts emails and document numbers, and `MaskingFilter` masks each log record before it is written.
2. **Files the learner creates or edits:** learner `app/observability/masking.py` (finish it: `mask_applicant_id` is already there from Stage 2.2), learner `tests/test_masking.py` (first three tests only; the tracer test waits for Stage 7.2).
3. **Reference:** `code/app/observability/masking.py:6-30` (`APPLICANT_ID` 6, `EMAIL` 7, `DOCUMENT_NUMBER` 8, `REDACTED` 9, `mask_applicant_id` 12-15, `mask_text` 18-21, `MaskingFilter` 24-30); `code/tests/test_masking.py:12-30`.
4. **Concepts to look up:** `re.compile`, `\b` word boundary, `re.Pattern.sub` with a function, `hashlib.sha256`, `hexdigest`, `logging.Filter`, `LogRecord.getMessage`, `caplog` fixture, `Handler.addFilter`.
5. **Concept questions before coding:**
   1. Why is an unkeyed SHA-256 of a six-digit id weak?
   2. Why mask at the log handler and also at the call site?
   3. Why does the filter clear `record.args`?
<details><summary>Answer key (tutor only)</summary>
1. There are only a million six-digit ids. A brute force inverts the hash in seconds. Production uses HMAC with a key from Key Vault (DESIGN open question 3).
2. Defence in depth. The call site avoids putting ids in the message. The filter catches a mistake later (DESIGN section 8).
3. Once `getMessage` has formatted the message, the args are not needed. Clearing them stops a second formatting from exposing the raw values.
</details>
6. **Pseudocode:**
   1. `mask_applicant_id(id)`: SHA-256 of the id; the first ten hex characters, prefixed `case_`.
   2. `mask_text(text)`: replace each applicant-id match with its reference; replace each email match with `[redacted]`; replace each document-number match with `[redacted]`.
   3. `MaskingFilter.filter(record)`: set `record.msg` to the masked result of `record.getMessage()`; set `record.args` to an empty tuple; return `True`. The filter masks and keeps the record.
7. **Learner writes:**
   - The full `masking.py` with the three regexes and both functions and the filter.
   - In `tests/test_masking.py`: the three tests (mask text; reference is stable and not the raw id; a log line is masked before it is written).
8. **Review checklist (tutor):**
   - The filter formats with `getMessage()` before masking, so `%`-arguments are masked too.
   - `record.args` is cleared.
   - The filter returns `True`. It masks and keeps the record.
   - The reference is `case_` plus ten hex characters.
   - Regexes use `\b` boundaries.
9. **Common mistakes:**
   - `record.msg = mask_text(record.msg)` without `getMessage`. Spot it: an argument such as `%s` with an id leaks. Fix: use `getMessage()`.
   - A filter on a logger instead of a handler. Spot it: `logger.addFilter` misses records from child loggers. Fix: attach to the handler.
   - Regex without `\b`. Spot it: a longer token matches inside a word. Fix: add the boundaries.
10. **Verify:** `pytest tests/test_masking.py -k "mask_text or stable or log_masks" -q` shows `3 passed`.
11. **Known reference issues:**
   - `code/app/observability/masking.py:13-15`: unkeyed hash (DESIGN open question 3; `code/README.md:81`). Production switches to HMAC with a Key Vault key.
   - The regexes cover only this project's formats: `APL-` ids, `P` plus seven digits, and email addresses. A new id format leaks until a pattern is added.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why filter after `getMessage()` and not on the raw `msg`? (Arguments carry values too.)
2. What does the filter return, and why? (`True`: masking, not dropping, keeps the audit line.)
3. What is the main weakness of the reference scheme? (An unkeyed hash of a small id space.)
</details>
13. **Done when:** the three masking tests pass and the learner can name the hash weakness and its fix.

### Stage 7.2: Tracer interface and App Insights stub

1. **Goal:** a `Tracer` protocol with a no-op default and an `AppInsightsTracer` stub that validates its config, records spans in memory and refuses export.
2. **Files the learner creates or edits:** learner `app/observability/tracer.py`, learner `tests/test_config.py` (add the tracer import and the two tracer tests), learner `tests/test_masking.py` (the tracer test, after Stage 3.3).
3. **Reference:** `code/app/observability/tracer.py:6-33` (`Tracer` 6-7, `NoOpTracer` 10-14, `AppInsightsTracer` 17-33, `export` 32-33); `code/tests/test_config.py:17-28`; `code/tests/test_masking.py:33-41`.
4. **Concepts to look up:** `typing.Protocol`, `typing.Any`, `contextlib.nullcontext`, `contextlib.AbstractContextManager`, `NotImplementedError`, `str.strip`.
5. **Concept questions before coding:**
   1. Why is the tracer an interface and not a direct SDK call?
   2. What may a span attribute carry, and what must never go in one?
   3. Why does `export` raise instead of passing?
<details><summary>Answer key (tutor only)</summary>
1. The harness stays offline and swappable. The Azure Monitor exporter can replace the stub later without changing the runner.
2. Only the masked `case_ref` and the case id. An applicant id or email never goes in an attribute.
3. A silent pass would look like traces were sent. Raising makes the missing exporter visible.
</details>
6. **Pseudocode:**
   1. `Tracer`: a protocol with `start_span(name, attributes)` returning a context manager.
   2. `NoOpTracer.start_span`: return a null context. Records nothing.
   3. `AppInsightsTracer.__init__(connection_string)`: if the value is blank after `strip`, raise `ValueError` naming the variable `APPLICATIONINSIGHTS_CONNECTION_STRING` but not its value. Store the value and an empty spans list.
   4. `start_span`: append `{"name": ..., "attributes": dict(attributes)}` to `spans`; return a null context.
   5. `export()`: raise `NotImplementedError` with a message to wire the exporter.
7. **Learner writes:**
   - `app/observability/tracer.py` with the four classes and methods above.
   - In `tests/test_config.py`: the import, the blank-string test, and the stub test. Keep the `get_llm` and socket tests as they are.
   - In `tests/test_masking.py`: the tracer test (after Stage 3.3).
8. **Review checklist (tutor):**
   - The blank check uses `strip()`.
   - The error names the variable and never prints the value.
   - `start_span` copies the attribute dict with `dict(attributes)`.
   - `export` raises, not passes.
   - `NoOpTracer` stores nothing.
9. **Common mistakes:**
   - Storing the attribute dict by reference. Spot it: later changes to the caller's dict alter the recorded span. Fix: `dict(attributes)`.
   - A raw applicant id in attributes. Spot it: the masking test's `APL-0000` check fails. Fix: pass `case_ref`.
   - Checking `if connection_string:` without `strip`. Spot it: `"   "` is accepted. Fix: strip first.
10. **Verify:** `pytest tests/test_config.py -q` shows `4 passed`. After Stage 3.3, `pytest tests/test_masking.py -q` shows `4 passed`.
11. **Known reference issues:**
   - PHASES.md row 7 says tracer attributes carry `case_ref` only. The reference runner also sends `case_id` (`code/app/eval/runner.py:31`). The `case_id` is a fixture id, not an applicant id, but the doc and the code disagree. Decide, then align the doc.
   - `code/app/observability/tracer.py:32-33`: export is a stub. No trace leaves the process.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. Why keep the App Insights class in the repo if it does not export? (It fixes the interface and config check; the exporter is a later step.)
2. What does the no-op default save you from? (Offline runs that need a connection string.)
3. Which attribute is safe to send, and why? (`case_ref`, a masked hash.)
</details>
13. **Done when:** `pytest tests/test_config.py -q` shows 4 passed and the learner can say what leaves the process today (nothing).

**Phase 7 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (3 masking tests now; the tracer test after Stage 3.3; 4 config tests), *Read statically* (`masking.py`, `tracer.py`), and *Untested* (the Azure Monitor exporter, PII in real logs, and the unkeyed hash's brute-force cost).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Why hash applicant ids, and why is an unkeyed hash weak? *Hint: a small id space can be enumerated; a key held outside the code fixes it.*
2. Why mask at both the handler and the call site? *Hint: one layer fails; defence in depth means a single mistake does not leak.*
3. What may span attributes carry, and what must never go in them? *Hint: the masked reference and the case id; never a name, id, email or document number.*
4. If a log leaked an identifier, where would you look first? *Hint: a new id format not covered by a regex; a `%`-argument path that bypasses `getMessage`; a handler without the filter.*
</details>

---

## Phase 8: Ship and retro

Delivers: an offline-verified project, one live gate run with real numbers, and a retro. Done when (PHASES.md): a live `python -m app.eval.gate` run is recorded in the Evidence Ledger with accuracy, false-approve, schema validity, cost and p95. The retro lists what the baseline got wrong.

### Stage 8.1: Offline verification and timing

1. **Goal:** the full offline suite passes from the learner folder, the run time is recorded (N1), and the suite runs with no live keys.
2. **Files the learner creates or edits:** learner `README.md` (a short evidence note with the pytest counts and timing). Nothing else.
3. **Reference:** `code/README.md:28-42` (offline tests and what each file proves); `docs/DESIGN.md:31` (N1); `code/README.md:99-101` (what is not yet measured).
4. **Concepts to look up:** `pytest -q`, `pytest --durations=5`, `pytest -k`, `pytest.ini` `testpaths`, the `block_network` autouse fixture (Stage 0.2), `env -u` to unset variables for one command.
5. **Concept questions before coding:**
   1. What does a green offline run prove, and what does it not prove?
   2. Why keep the suite under ten seconds (N1)?
   3. Name three ways a network call could sneak into a test, and what stops each one.
<details><summary>Answer key (tutor only)</summary>
1. The logic works on fixed, fake inputs. It does not prove live model behaviour, prompt quality or provider errors.
2. Fast feedback, so the gate can run on every change. N1 is a target, not yet measured.
3. Direct `connect` and `connect_ex` are blocked by the conftest. `socket.create_connection` uses `connect`, so it is blocked too. DNS lookups alone are not blocked by the conftest, so a test that only resolves a name still makes a DNS call.
</details>
6. **Pseudocode:**
   1. From the learner folder, with the venv active, run the full suite quietly.
   2. Run again with `--durations=5` and record the wall-clock total.
   3. Run again with the three `AZURE_` variables unset for one command, to prove no test needs them.
   4. Write the counts and the timing in the learner `README.md`.
7. **Learner writes:** a short evidence section in the learner `README.md`: the pass count, the total time, and the no-key check.
8. **Review checklist (tutor):**
   - The suite collects the expected total for the reference: 77 tests. Count per file on reading: `test_config` 4, `test_rules` 11, `test_decision` 8, `test_graph` 6, `test_harness` 3, `test_gate` 13, `test_drift` 6, `test_resilience` 9, `test_judge` 4, `test_masking` 4, `test_scorecard` 4, `test_dataset` 5. This is a count from reading, not a run.
   - No test reads `.env` or calls `get_llm` without a monkeypatch. The only exception is the missing-env test.
   - The timing line is recorded, not guessed.
   - The evidence note contains no keys, endpoints or identifiers.
9. **Common mistakes:**
   - Running pytest from the wrong folder. Spot it: `ModuleNotFoundError: app`. Fix: run from the learner root, where `pytest.ini` is.
   - Running without the venv. Spot it: `ModuleNotFoundError: langgraph`. Fix: activate the venv and reinstall.
   - A test that passes only with a live key. Spot it: the no-key run fails. Fix: monkeypatch the call.
10. **Verify:** `pytest -q` shows `77 passed` (the reference count). `pytest -q --durations=5` shows the total time; the N1 target is under 10 seconds. The no-key run: `env -u AZURE_HAIKU_ENDPOINT -u AZURE_API_KEY -u AZURE_HAIKU_MODEL_NAME pytest -q` shows the same count.
11. **Known reference issues:** N1 (suite time) is not measured (`docs/DESIGN.md:31`; `code/README.md:100`). The count of 77 is the tutor's count from reading; the first run decides it.
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. What does the no-key run prove? (No test depends on a live credential.)
2. What does the timing line feed? (N1, and whether the gate can run on every change.)
3. What would make the count differ from 77? (A test skipped, a file missing or a test added. Each is a change to explain in the README.)
</details>
13. **Done when:** the pass count, the timing and the no-key run are in the learner README.

### Stage 8.2: Live gate run and retro

1. **Goal:** one live `python -m app.eval.gate` run, recorded with the real numbers, and a retro that says what the baseline got wrong.
2. **Files the learner creates or edits:** learner `.env` (local only, never committed, never pasted in chat), learner `README.md` (the evidence and the retro). Change `app/eval/baseline_scorecard.json` only in a separate reviewed change after the run. Optional: add cost and per-case timing output (see Known reference issues).
3. **Reference:** `code/README.md:52-56` (live run command); `code/README.md:66-71` (config and baseline); `code/README.md:79-84` (known limits); `docs/DESIGN.md:195` (honest note on the baseline); `docs/DESIGN.md:209-217` (open questions 1 to 9); `code/app/eval/gate.py:46-61` (`run_harness`).
4. **Concepts to look up:** `dotenv.load_dotenv`, `python -m` with a module, `$?` for the exit code, `git status --short` to confirm `.env` is not tracked, percentile calculation (p95) over measured per-case times, `CostMeter.spent_usd`.
5. **Concept questions before coding:**
   1. Why is a single run of 30 cases not a p95 you can quote?
   2. What is the difference between "the baseline matches the run" and "the baseline is right"?
   3. Why must the baseline change in its own reviewed change, not in the same commit as the code?
<details><summary>Answer key (tutor only)</summary>
1. Thirty samples give a noisy 95th percentile. Quote it with the sample size, or run more cases and say so.
2. The first can be true because the baseline was copied from a wrong run. Only evidence and review show the second.
3. A reviewer must see the old and new numbers side by side with the run's evidence. Mixing them hides a threshold change inside a code change.
</details>
6. **Pseudocode:**
   1. Check the `.env` names only, with a command that prints names and never values. Confirm `.env` is not in `git status`.
   2. Run `python -m app.eval.gate`; record the exit code with `echo "exit=$?"`.
   3. Record the scorecard JSON and the `GATE` lines.
   4. Record cost from the meter total, and p95 from measured per-case times. Both need the optional additions below.
   5. Compare the scorecard with `baseline_scorecard.json`: which metric moved, by how much.
   6. Write the retro: one baseline assumption the run confirmed or contradicted; the placeholders still open; what goes into a reviewed PR.
7. **Learner writes:**
   - The evidence section in the learner `README.md`: exit code, scorecard, cost, p95 (with sample size), and the comparison with the baseline.
   - The retro section: what the baseline got wrong, and what remains a placeholder.
   - Optional code: expose the meter's `spent_usd` from `run_harness` (the reference discards the meter at `gate.py:51-61`), and time each case in `run_cases`.
   - Four interview answers, written in your own words.
8. **Review checklist (tutor):**
   - The run used the live model through `get_llm`, and the evidence says so.
   - Cost is the meter total, not an estimate.
   - p95 comes from measured per-case times, with the sample size stated.
   - The retro names at least one baseline assumption the run confirmed or contradicted, or states why none was tested.
   - The evidence has no keys, endpoints or applicant identifiers. Masked references only.
   - `.env` does not appear in `git status`.
   - The baseline and thresholds are not changed in the same change as the run.
9. **Common mistakes:**
   - Pasting `.env` values or the endpoint into the retro or chat. Spot it: any value in the README. Fix: remove it and rotate the key if it was shared.
   - Updating the baseline to match the run without review. Spot it: a baseline change with no evidence section. Fix: separate reviewed change.
   - Quoting p95 from one short run as if it were stable. Spot it: no sample size next to the number. Fix: state the sample size.
10. **Verify:** `python -m app.eval.gate; echo "exit=$?"` gives `0`, `1` or `2`, and the output ends with `GATE PASSED` or `GATE FAILED`. A provider error should give `2` with a masked message. `git status --short` must not list `.env`.
11. **Known reference issues:**
   - No live run has happened (`code/README.md:55`). Every number in the evidence is the learner's first.
   - N4 (p95 latency) and the cost output are not produced by the reference code. The reference gate prints neither (`gate.py:86-92`). Add them, or report them as untested.
   - Live SDK exceptions are not retried (DESIGN open question 8). A provider timeout exits 2.
   - Failed attempts are not billed (DESIGN open question 7).
   - Thresholds and prices are placeholders needing sign-off (AWS README open items; DESIGN open question 9).
   - Mid-run restart is a manual check only (DESIGN section 9).
12. **Recall questions after the stage:**
<details><summary>Recall answer key (tutor only)</summary>
1. What does exit code 2 mean for the release decision? (No verdict. The run must be fixed before any decision.)
2. Which open question decides who may resume a refer case? (DESIGN open question 4.)
3. Why is the first live run the evidence for the baseline and the thresholds? (The baseline was derived by hand; the run shows whether it holds.)
</details>
13. **Done when:** the evidence and retro sections are in the learner README, the exit code is recorded, and `.env` is confirmed untracked.

**Phase 8 end**
- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the 77 offline tests from the learner's run; the live gate exit code), *Read statically* (`gate.py`, `runner.py`, the baseline), and *Untested* (the live p95 and cost unless added and measured, provider exception handling, failed-attempt billing, and the baseline itself).
<details><summary>Senior interview questions (tutor asks; answer hints)</summary>

1. Why must the LLM be unable to reject, and what does that do to your false-approve risk? *Hint: rule coverage is the risk; name a case no rule covers. This is also in Phase 2.*
2. How did you choose the false-approve denominator and the zero threshold? *Hint: refer cases count; one false approve in 18 is a visible control failure; say when you would relax it.*
3. What evidence would make you trust this gate on a real release? *Hint: a live run with stated sample size; a labelled boundary set; a reviewed baseline; the failure cases proven by tests.*
4. Who signs off the thresholds and prices, and with what labelled evidence? *Hint: a named owner, a reviewed PR, a labelled set near the thresholds, and the price list version used.*
</details>
