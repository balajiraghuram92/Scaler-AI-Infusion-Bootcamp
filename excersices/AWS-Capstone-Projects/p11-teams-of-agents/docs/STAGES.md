# p11 Teams of agents: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p11-teams-of-agents/`. Reference: `excersices/AWS-Capstone-Projects/p11-teams-of-agents/code/`.

The learner folder mirrors `code/`, so `app/` and `tests/` sit at its root. Every path in this file is relative to the learner folder, and every verify command runs there. Copy `code/tests/fixtures/` and `code/pytest.ini` unchanged before Stage 0.2. Copy each `tests/*.py` file unchanged in the stage that names it. Those tests are the acceptance check, not the answer. The reference was never run, so line numbers below are from reading the files on 26 Nov 2026.

## Module warm-up (once, before Phase 1)

**Q1. Why does the co-pay use `Decimal` with `ROUND_HALF_UP` instead of `float`?**
<details><summary>Answer key (tutor only)</summary>Float cannot hold most decimal fractions exactly, so the rounding point drifts. `Decimal` with an explicit rounding rule makes the policy visible. Example: a co-pay of 100.555 rounds to 100.56 (`test_payable.py:17`). Source: ADR-003 point 1.</details>

**Q2. Why must the LLM never compute the payable amount?**
<details><summary>Answer key (tutor only)</summary>A retry can return a different number, and a reviewer cannot re-run the model to check it. The LLM copies amounts as text. Python sums them, checks them against the printed total, and computes the payable. Source: ADR-003 point 3; DESIGN section 4.</details>

**Q3. On resume, what does LangGraph do with the node that called `interrupt()`, and what follows from it?**
<details><summary>Answer key (tutor only)</summary>The node runs again from its top. Any write above the `interrupt()` call would happen twice. So `human_approval` only reads state and then pauses (`nodes_final.py:17-25`). Source: ADR-002 point 5.</details>

**Q4. Why retry twice and then escalate to a queue, instead of letting the exception end the run?**
<details><summary>Answer key (tutor only)</summary>An exception ends the run with no queue entry. The guard turns repeated failure into a state update, and a route then writes the claim to a write-once queue, so the claim is never silently dropped. Source: ADR-002 point 4 and the alternatives section; `core/resilience.py:20-58`.</details>

## Phase 0: Scaffold and contracts (extra)

Delivers: fail-fast `get_llm`, `LLMOutputError` parsing, Pydantic contracts, fixtures loaded into models, and the scripted fake LLM. Done when (PHASES P0): `test_missing_llm_settings_fail_fast` passes; every fixture loads into its model; `test_committee_fixture_has_20_cases_for_known_companies` passes. All three collect in Phase 0 after the 27 Nov fix pass: the settings test is in `tests/test_llm_settings.py` and the 20-case count is in `tests/test_fixtures.py`.

### Stage 0.1: LLM settings and JSON parsing

1. **Goal:** `get_llm()` raises before any call when settings are missing, and `ask_json` turns bad model text into `LLMOutputError`.
2. **Files the learner creates or edits:** `app/core/llminfo.py`, `app/core/llm_json.py`.
3. **Reference:** `code/app/core/llminfo.py:9` (load_dotenv), `12-13` (`_env`), `16-31` (`get_llm`), `34-37` (`enquire_llm`). `code/app/core/llm_json.py:14-15` (`LLMOutputError`), `18-23` (`strip_fence`), `26-30` (`parse_model`), `33-34` (`ask_json`).
4. **Concepts to look up:** `os.getenv`, `str.strip`, `str.removesuffix`, `dotenv.load_dotenv`, `langchain_anthropic.ChatAnthropic` (`base_url`, `max_tokens`, `temperature`), `langchain_core.language_models.BaseChatModel`, `pydantic.BaseModel.model_validate`, `json.JSONDecodeError`, `pydantic.ValidationError`, `raise ... from exc`.
5. **Concept questions before coding:**
   - Q: Why raise in `get_llm()` instead of returning a canned reply? <details><summary>Answer key (tutor only)</summary>Fail fast. A canned reply hides a missing key and turns a config error into fake results (AGENTS rule; ADR-004 point 5).</details>
   - Q: Why does `parse_model` catch two exception types and raise a `ValueError` subclass? <details><summary>Answer key (tutor only)</summary>The guard catches `Exception`, so a `ValueError` subclass is retried like any node failure. `from exc` keeps the cause in the traceback.</details>
   - Q: What does `strip_fence` handle, and what does it refuse to repair? <details><summary>Answer key (tutor only)</summary>It removes a leading and trailing code fence. It does not repair broken JSON, and that is by design: a broken reply is a failure (ADR-004).</details>
6. **Pseudocode:**
   1. Read the three env names through a helper that strips whitespace.
   2. If any value is empty, raise `ValueError` that names the variables and never prints values.
   3. Strip the endpoint's trailing `/v1/messages` with `removesuffix`.
   4. Return `ChatAnthropic` with model, api key, base URL, `max_tokens`, `temperature=0`.
   5. `enquire_llm`: use the injected model if given, else call `get_llm`; invoke; return stripped text.
   6. `strip_fence`: drop a first fence line and a trailing fence, then strip.
   7. `parse_model`: `json.loads` then `model_validate`; on either error raise `LLMOutputError` `from exc`.
   8. `ask_json`: call `enquire_llm` with the injected model, then `parse_model`.
7. **Learner writes:**
   - [ ] Constant or inline tuple of the three names `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`.
   - [ ] `_env(name) -> str`.
   - [ ] `get_llm(max_tokens: int = 400) -> BaseChatModel` that raises `ValueError`.
   - [ ] `enquire_llm(prompt, llm=None, max_tokens=400) -> str`.
   - [ ] `class LLMOutputError(ValueError)`, `strip_fence`, `parse_model`, `ask_json`.
8. **Review checklist (tutor):**
   - The `ValueError` message names the variables and does not print any value.
   - `enquire_llm` calls `get_llm` only when `llm` is None.
   - `parse_model` catches `json.JSONDecodeError` and `ValidationError`, not bare `Exception`.
   - `LLMOutputError` subclasses `ValueError`.
   - `ChatAnthropic` is the client; no `httpx` or `requests` call appears (AGENTS rule).
   - `temperature=0` is set.
   - The settings check runs before the `ChatAnthropic(...)` call.
9. **Common mistakes:**
   - Printing the key or endpoint in the error. Spot it by grepping the message text.
   - Checking settings after building the client. Spot the order of lines in `get_llm`.
   - Calling `json.loads` outside the `try`. A `JSONDecodeError` then escapes as-is, and tests that expect `LLMOutputError` fail.
   - A `strip_fence` that removes every backtick in the text. Spot it on a reply that contains backticks inside a string.
10. **Verify:** from the learner folder, with no `.env` file present (`load_dotenv` at import would otherwise supply values):
    `python -c "import os; from app.core.llminfo import get_llm; [os.environ.pop(k, None) for k in ('AZURE_HAIKU_ENDPOINT','AZURE_HAIKU_MODEL_NAME','AZURE_API_KEY')]; get_llm()"`
    Pass: `ValueError: LLM settings missing: ...` naming the three variables and no values. The reference test `test_missing_llm_settings_fail_fast` is in `tests/test_llm_settings.py` and collects in Phase 0.
11. **Known reference issues:**
    - `code/app/core/llminfo.py:9` runs `load_dotenv(override=True)` at import, so a `.env` file overrides variables already exported in the shell. Read statically; not in the README. Ask the learner whether that override is wanted.
    - `code/app/core/llminfo.py:16` sets `max_tokens=400` by default, and the claims CLI uses that default (`code/app/cli.py:37`). A long invoice's extraction JSON can truncate and fail to parse. Read statically; untested.
    - Resolved in the 27 Nov fix pass: the settings test moved out of `code/tests/test_failure_escalation.py` into `code/tests/test_llm_settings.py`, which imports only Phase 0 modules.
12. **Recall questions after the stage:**
    - Why does `get_llm()` fail before it builds the client? <details><summary>Points a good answer must contain</summary>Fail fast; no canned answer; names the missing settings; no values printed.</details>
    - How does a Pydantic schema error and a JSON syntax error reach the guard? <details><summary>Points a good answer must contain</summary>Both are wrapped in `LLMOutputError`; both are `ValueError`s; the guard treats them as a failure and retries.</details>
    - Why does `enquire_llm` accept an injected `llm`? <details><summary>Points a good answer must contain</summary>Tests pass a fake; production passes nothing; one code path, no test-only branch (ADR-004 point 3).</details>
13. **Done when:** the one-line check raises `ValueError` naming all three variables, and you can state what `strip_fence` does not repair.

### Stage 0.2: Pydantic contracts, state and fixture loaders

1. **Goal:** every fixture row in `claims.json`, `policy.json`, `companies.json` and `committee_cases.json` loads into a model, and the state shapes are written down.
2. **Files the learner creates or edits:** `app/claims/schemas.py`, `app/committee/schemas.py`, `app/claims/data.py`, `app/committee/data.py`, `app/claims/state.py`, `app/committee/state.py`. Copy `code/tests/fixtures/*.json` unchanged into `tests/fixtures/`.
3. **Reference:** `code/app/claims/schemas.py:9-10` (Category, `_LENIENT`), `13-17` (Clause), `20-28` (Policy), `31-38` (ClaimInput; claim_id pattern line 32), `41-42` (IntakeReply), `45-49` (ExtractedLine), `52-55` (ExtractedDoc), `58-61` (Finding), `64-65` (MatchReply), `68-70` (FraudOpinion). `code/app/committee/schemas.py:9-47`. `code/app/claims/data.py:10-16`. `code/app/committee/data.py:9-17`. `code/app/claims/state.py:7-21`. `code/app/committee/state.py:7-20`.
4. **Concepts to look up:** `pydantic.BaseModel`, `Field(min_length=1)`, `Field(pattern=...)`, `Field(default_factory=list)`, `ConfigDict(coerce_numbers_to_str=True)`, `typing.Literal`, `datetime.date`, `decimal.Decimal`, `typing.Annotated`, `operator.add` (state reducer), `TypedDict(total=False)`, `Path.read_text`, `model_dump(mode="json")`.
5. **Concept questions before coding:**
   - Q: Why is `ExtractedLine.amount` a `str` while `Policy.deductible` is a `Decimal`? <details><summary>Answer key (tutor only)</summary>The LLM returns text, so the LLM-facing model keeps text. Python parses it with `parse_amount` later. Policy values come from the fixture file and are parsed when the model loads.</details>
   - Q: Why is `Finding.clause_id` allowed to be `None`? <details><summary>Answer key (tutor only)</summary>So the citation validator, not the parser, rejects a missing citation with a named error. Parsing then cannot hide it (ADR-004 point 2).</details>
   - Q: Why is `gold` a `Literal` and not a string? <details><summary>Answer key (tutor only)</summary>A typo in the gold label fails when the fixture loads, not during scoring.</details>
6. **Pseudocode:**
   1. One class per row shape, with the names listed above.
   2. Money is `Decimal` in fixture-facing models and `str` in LLM-facing models.
   3. `ClaimInput.claim_id` has a regex, so the id is safe as a file name.
   4. Each loader reads the file, `json.loads`, takes the top key (`"claims"`, `"companies"`, `"cases"`), and validates each row.
   5. `load_companies` returns a dict keyed by `company_id`.
   6. Claims loader returns raw dicts, so the `expected` block is kept.
   7. State classes list keys only. `audit` and `transcript` use `Annotated[list[...], operator.add]`.
7. **Learner writes:**
   - [ ] `ClaimInput` (regex `^[A-Za-z0-9_-]{1,40}$`, `prior_claims_12m` with `ge=0`), `Clause` (effect `Literal["covers","excludes"]`), `Policy`.
   - [ ] `IntakeReply`, `ExtractedLine` (with `coerce_numbers_to_str`), `ExtractedDoc`, `Finding`, `MatchReply`, `FraudOpinion`.
   - [ ] `Fact`, `Company` (`facts` with `min_length=1`), `CommitteeCase` (gold `Literal["BUY","PASS"]`), `Point`, `Argument`, `ChairVerdict`, `RiskReport`.
   - [ ] `load_policy`, `load_claims`, `load_companies`, `load_cases`.
   - [ ] `ClaimState` and `CommitteeState` TypedDicts.
8. **Review checklist (tutor):**
   - `ExtractedLine.amount` and `ExtractedDoc.printed_total` are `str`.
   - `load_claims` returns dicts, and the `expected` key is still in them.
   - `ClaimInput.claim_id` uses the same regex as the store's `SAFE_ID` (Stage 4.1).
   - `Company.facts` has `min_length=1`.
   - `audit` and `transcript` use `operator.add`; other state keys are plain types.
   - `CommitteeCase.gold` is a `Literal`.
9. **Common mistakes:**
   - `amount: Decimal` on an LLM-facing model. Spot it by checking the annotation of every field that the LLM fills in.
   - Missing `coerce_numbers_to_str`, so a reply with `9000.0` (a JSON number) fails validation. Spot it with `ExtractedLine.model_validate({"item_id":"L1","description":"x","amount":9000.0})`.
   - `load_companies` returning a list, so `companies[company_id]` fails later.
   - Forgetting the top key (`"cases"`), so the loader raises `KeyError`.
10. **Verify:** from the learner folder:
    `python -c "from pathlib import Path; from app.claims.data import load_claims, load_policy; from app.committee.data import load_cases, load_companies; f=Path('tests/fixtures'); load_policy(f/'policy.json'); print(len(load_claims(f/'claims.json'))); c=load_companies(f/'companies.json'); cs=load_cases(f/'committee_cases.json'); print(len(c), len(cs), all(x.company_id in c for x in cs))"`
    Pass: `4`, then `5 20 True`. The 20-case count is in `code/tests/test_fixtures.py`, which collects in Phase 0.
11. **Known reference issues:**
    - Resolved in the 27 Nov fix pass: the 20-case test moved to `code/tests/test_fixtures.py`, and `code/tests/test_debate.py` now imports only Phase 5 modules.
    - `code/app/claims/schemas.py:32` and `code/app/claims/store.py:14` repeat the same id regex. Two copies can drift apart. Read statically.
12. **Recall questions after the stage:**
    - Where is a text amount parsed, and by which function? <details><summary>Points a good answer must contain</summary>Parsed in Python by `parse_amount` in the extractor node (`nodes_intake.py:26-27`), not in the schema.</details>
    - What does `Field(min_length=1)` on `Company.facts` protect against? <details><summary>Points a good answer must contain</summary>A company with no facts gives the debate nothing to cite, so every argument would fail the citation check.</details>
    - Why do the claims loaders return raw dicts? <details><summary>Points a good answer must contain</summary>The `expected` block is for the live check only and must not reach app logic (`claims.py` loader docstring).</details>
13. **Done when:** the verify command prints `4`, then `5 20 True`, and a deliberately bad gold label (`"HOLD"`) fails validation.

### Stage 0.3: Scripted fake LLM and conftest

1. **Goal:** a strict fake chat model that counts calls and fails loudly on an overrun, plus pytest fixtures for the loaded data.
2. **Files the learner creates or edits:** `tests/helpers.py`, `tests/conftest.py`. Copy `code/pytest.ini` unchanged to the learner folder root.
3. **Reference:** `code/tests/helpers.py:13-14` (ScriptOverrun), `17-26` (RecordingFakeChat), `29-55` (reply builders), `59-92` (`script_c1001` to `script_c1004`). `code/tests/conftest.py:10-28` (fixtures; each imports its later-phase loader inside the fixture). `code/pytest.ini:1-3`.
4. **Concepts to look up:** `langchain_core.language_models.fake_chat_models.FakeListChatModel`, `pydantic.Field(default_factory=list)`, `BaseException` versus `Exception`, `pytest.fixture`, `pytest.ini` `pythonpath`, `json.dumps`, `Path(__file__).resolve().parent`.
5. **Concept questions before coding:**
   - Q: Why is `ScriptOverrun` a `BaseException`? <details><summary>Answer key (tutor only)</summary>The node guard catches `Exception`. An overrun must not become a retry or an escalation that passes by accident (`helpers.py:13-14`).</details>
   - Q: Why count calls through `seen` instead of a mock? <details><summary>Answer key (tutor only)</summary>Call counts are part of the spec (NFR-7). Recorded prompts also let a test check that claim text is wrapped as data.</details>
   - Q: Why is the fake scripted rather than returning a default reply? <details><summary>Answer key (tutor only)</summary>An extra, unexpected call then fails the test. The call count is tested too.</details>
6. **Pseudocode:**
   1. Subclass `FakeListChatModel`. Add a `seen` list field.
   2. Override `_call`. If `len(seen)` is already at the length of `responses`, raise `ScriptOverrun`.
   3. Append the last message's content to `seen`, then delegate to the parent `_call`.
   4. Each builder returns `json.dumps` of a plain dict.
   5. In `conftest.py`, add fixtures: `policy`, `claims` (dict keyed by `claim_id`), `companies`.
7. **Learner writes:**
   - [ ] `class ScriptOverrun(BaseException)`.
   - [ ] `class RecordingFakeChat(FakeListChatModel)` with `seen` and `_call`.
   - [ ] `reply`, `intake`, `extraction`, `findings`, `fraud_clear`, `argument`, `chair`.
   - [ ] `script_c1001` to `script_c1004`, in the order the graph asks (intake, extract, match, fraud). Check against `helpers.py:59-92` after you write them.
   - [ ] `tests/conftest.py` with the three fixtures.
8. **Review checklist (tutor):**
   - `ScriptOverrun` derives from `BaseException`.
   - The length check happens before `seen` is appended.
   - `script_c1002` and `script_c1003` have no fraud reply (the rejection path makes no fraud call).
   - `script_c1001` and `script_c1004` end with a fraud reply.
   - `FIXTURES` is `Path(__file__).resolve().parent / "fixtures"`.
   - `pytest.ini` has `pythonpath = .`, so `from helpers import` works.
9. **Common mistakes:**
   - `ScriptOverrun(Exception)`. Spot it on the base class; then the guard would retry an overrun.
   - A fraud reply left in `script_c1002`. Spot it by counting replies against the `len(llm.seen)` asserts (`test_audit_trail.py:49` expects 3).
   - `seen` as a class-level list shared across tests. Spot it on the field definition.
   - Passing a Pydantic object to `json.dumps` instead of a dict. Spot it in the builders.
10. **Verify:** from the learner folder:
    `python -c "import sys; sys.path.insert(0,'tests'); from helpers import RecordingFakeChat, script_c1001; m=RecordingFakeChat(responses=script_c1001()); [m.invoke('x') for _ in range(4)]; print(len(m.seen)); m.invoke('y')"`
    Pass: prints `4`, then `ScriptOverrun` is raised on the fifth call.
11. **Known reference issues:** none in the README. Read statically: none that change results. The 27 Nov fix pass made `conftest.py`, `test_citations.py` and `test_failure_escalation.py` import later-phase modules inside functions, so a Phase 0 run collects.
12. **Recall questions after the stage:**
    - Why must `ScriptOverrun` escape the node guard? <details><summary>Points a good answer must contain</summary>The guard catches `Exception` only. A `BaseException` passes through, so the test fails instead of retrying or escalating.</details>
    - How does a test assert the number of model calls? <details><summary>Points a good answer must contain</summary>`len(llm.seen)`. Failed attempts count too, because each retry is a call (NFR-7).</details>
    - Why must the scripted replies be in order? <details><summary>Points a good answer must contain</summary>The graph calls the model in a fixed order. A reply in the wrong place shows up as a wrong category or an extra-call failure.</details>
13. **Done when:** the verify command prints `4` and raises `ScriptOverrun` on the fifth call, and all four `script_c100x` functions exist.

**Phase 0 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the one-line settings check and the fixture loads, plus `test_llm_settings.py` and `test_fixtures.py` if run), *Read statically* (schemas, `llm_json.py`, `helpers.py`), and *Untested* (the live model call).
- **Four senior interview questions:**
  1. Why fail fast on missing LLM settings? <details><summary>Answer hint</summary>A canned reply hides a missing key and turns a config error into fake results. The error names the variables and prints no values (AGENTS rule; ADR-004 point 5).</details>
  2. Why do LLM-facing models hold amounts as text? <details><summary>Answer hint</summary>The model's reply is text, and Python parses the amount later with Decimal. A float in the schema would let a rounding error in before the checks run (ADR-003).</details>
  3. Why is the test overrun a `BaseException`? <details><summary>Answer hint</summary>The guard catches `Exception`. An overrun must fail the test, not become a retry that passes by accident (`helpers.py`).</details>
  4. How do you know the fixtures match the models? <details><summary>Answer hint</summary>Load every fixture into its model in a test, and assert counts and keys. A bad label fails at load time, not in a live run (DESIGN section 7).</details>

## Phase 1: Money core (extra)

Delivers: `money.py` with Decimal parsing, paise quantize (ROUND_HALF_UP), and `compute_payable` (deductible, co-pay, cap). Done when (PHASES P1): `test_payable.py` passes: 6 exact cases, sub-paise input rejected, negative input rejected, co-pay range enforced.

### Stage 1.1: Amount parsing, paise and exact sums

1. **Goal:** amounts come in as text, are checked to the paisa, are summed exactly, and are quantized with ROUND_HALF_UP.
2. **Files the learner creates or edits:** `app/claims/money.py` (the top half). Copy `code/tests/test_payable.py` unchanged into `tests/`.
3. **Reference:** `code/app/claims/money.py:7-9` (constants), `12-13` (`q`), `16-17` (`money_str`), `20-27` (`parse_amount`), `30-34` (`sum_amounts`).
4. **Concepts to look up:** `decimal.Decimal`, `Decimal.quantize`, `decimal.ROUND_HALF_UP`, `decimal.InvalidOperation`, `Decimal.is_finite`, `Decimal(str)` versus `Decimal(float)`.
5. **Concept questions before coding:**
   - Q: Why `Decimal(str)` and never `Decimal(float)`? <details><summary>Answer key (tutor only)</summary>A float is binary, so `0.1` is inexact. The string path keeps the decimal text the invoice printed.</details>
   - Q: Why does `parse_amount` reject `12.345` instead of rounding it? <details><summary>Answer key (tutor only)</summary>A sub-paise digit on an invoice is a data error. Rounding it silently changes money. The reference rejects it (`money.py:25-26`; `test_payable.py:33-35`).</details>
   - Q: Why `ROUND_HALF_UP` and not the default? <details><summary>Answer key (tutor only)</summary>The default is `ROUND_HALF_EVEN`. For 100.545 it gives 100.54, while HALF_UP gives 100.55. The policy must be explicit and match what the reviewer expects.</details>
6. **Pseudocode:**
   1. `PAISE = Decimal("0.01")`, `HUNDRED`, `ZERO`.
   2. `q(value)`: quantize to `PAISE` with `ROUND_HALF_UP`.
   3. `money_str(value)`: `str(q(value))`.
   4. `parse_amount(text)`: `Decimal(str(text).strip())`; on `InvalidOperation` raise `ValueError` with the text.
   5. Reject if not finite, negative, or `value != q(value)`. The message says "at most 2 decimals".
   6. `sum_amounts(texts)`: start from `ZERO`, add each parsed amount, return `q(total)`.
7. **Learner writes:**
   - [ ] `PAISE`, `HUNDRED`, `ZERO`.
   - [ ] `q`, `money_str`, `parse_amount`, `sum_amounts`.
   - [ ] Stop before `Payable`. That is Stage 1.2.
8. **Review checklist (tutor):**
   - No `float(` appears in the file.
   - `parse_amount` raises `ValueError` for junk text, not `InvalidOperation`.
   - The sub-paise check compares `value != q(value)`.
   - The negative check comes after the parse.
   - `sum_amounts` starts from `ZERO`, so an empty list still gives a `Decimal`.
   - The total is quantized before it is returned.
9. **Common mistakes:**
   - `Decimal(float_value)`. Spot it by grepping `Decimal(` for a non-string argument.
   - `round(value, 2)`. Spot it by grepping `round(`.
   - Rejecting `"1000"` because it has no decimals. It must pass, because `1000 == 1000.00`. Spot it with `parse_amount("1000")`.
   - Stripping after the parse, so `" 12.00 "` fails. Spot the order of `strip()`.
10. **Verify:** `python -c "from app.claims.money import parse_amount, sum_amounts; print(sum_amounts(['0.10','0.20']), parse_amount(' 1000 '))"`. Pass: prints `0.30 1000`. Then `pytest tests/test_payable.py -q -k "sum or sub_paise or negative"` passes its three selected tests.
11. **Known reference issues:** none in the README. Read statically: none that change results.
12. **Recall questions after the stage:**
    - Why is `sum_amounts(["0.10","0.20"])` exact with Decimal and not with float? <details><summary>Points a good answer must contain</summary>Decimal keeps the decimal digits, so 0.30. Float gives 0.30000000000000004 (`test_payable.py:28`).</details>
    - What is the difference between rounding and rejecting? <details><summary>Points a good answer must contain</summary>Rounding changes the data silently. Rejecting surfaces a data error to the retry path and then the queue (ADR-003).</details>
    - Why quantize after the sum? <details><summary>Points a good answer must contain</summary>One rounding rule at the end. The inputs are already paise, so the sum is exact anyway.</details>
13. **Done when:** the three selected tests pass and the verify command prints `0.30 1000`.

### Stage 1.2: compute_payable and the cap

1. **Goal:** `compute_payable` applies deductible, then co-pay, then cap, in that order, and returns a frozen `Payable`.
2. **Files the learner creates or edits:** `app/claims/money.py` (the bottom half).
3. **Reference:** `code/app/claims/money.py:37-45` (Payable), `48-52` (`_paise`), `55-84` (`compute_payable`; range check 67-68; co-pay line 74; cap 82-83), `87-88` (`as_json`).
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `dataclasses.asdict`, built-in `min`, `Decimal` comparison and division.
5. **Concept questions before coding:**
   - Q: Why deductible, then co-pay, then cap? <details><summary>Answer key (tutor only)</summary>That is the policy wording and the test expectations: the deductible comes off first (`test_payable.py:13`), and the cap applies to the payer share (`test_payable.py:15`). A different order gives a different amount.</details>
   - Q: Why does `_paise` reject a deductible of `0.005` rather than rounding it? <details><summary>Answer key (tutor only)</summary>Policy values must be whole paise. A half-paisa in the policy is a data error. The reference's comment says "Rejected, not rounded."</details>
   - Q: Why `cap_applied = payer > cap` and not `amount == cap`? <details><summary>Answer key (tutor only)</summary>A payer share exactly equal to the cap did not get cut. `>` says the cap actually bit, which is what the reviewer needs.</details>
6. **Pseudocode:**
   1. Raise `ValueError` if any money input is negative, or if `copay_pct` is outside 0 to 100.
   2. Run `_paise` on `eligible`, `deductible_remaining` and `cap`.
   3. `deductible_applied = min(deductible_remaining, eligible)`.
   4. `after = eligible - deductible_applied`.
   5. `copay = q(after * copay_pct / 100)`. This is the only rounding in the function.
   6. `payer = after - copay`; `amount = min(payer, cap)`; `cap_applied = payer > cap`.
   7. `as_json` converts each `Decimal` field to a paise string and leaves `bool` alone.
7. **Learner writes:**
   - [ ] `@dataclass(frozen=True) class Payable` with seven fields.
   - [ ] `_paise(name, value)` with the message "needs at most 2 decimals".
   - [ ] `compute_payable(eligible, deductible_remaining, copay_pct, cap)`.
   - [ ] `as_json(pay)`.
8. **Review checklist (tutor):**
   - `compute_payable` has exactly one `q(...)` call, the co-pay.
   - The copay range `ValueError` happens before any arithmetic.
   - The `_paise` message contains "at most 2 decimals", which the test matches.
   - `amount` is `min(payer, cap)`.
   - `as_json` converts only `Decimal` values.
   - `after` and `payer` are not quantized again.
9. **Common mistakes:**
   - `copay_pct / 100.0`, a float literal. Spot it with a grep for `.0`.
   - Computing the co-pay before the deductible. Spot it with `test_payable.py:13`, which expects 4500.
   - Comparing the cap with an unrounded value.
   - Leaving out `frozen=True`, so the result can be mutated later.
10. **Verify:** `pytest tests/test_payable.py -q` passes every test in the file. Hand check: `python -c "from decimal import Decimal as D; from app.claims.money import compute_payable; print(compute_payable(D('1005.55'),D('0'),D('10'),D('150000.00')).amount)"` prints `904.99`.
11. **Known reference issues:**
    - `code/app/claims/money.py:67-68` checks only that `copay_pct` is between 0 and 100. The policy stores `"10"` (percent). A fraction typed as `0.10` passes the check and means 0.1 percent. Read statically; untested; not in the README.
12. **Recall questions after the stage:**
    - Walk through C-1001 (`claims.json:5-12`): what is the payer share? <details><summary>Points a good answer must contain</summary>Eligible 9000.00 (dental L1; L2 excluded); deductible already met; co-pay 900.00; payer 8100.00; no cap.</details>
    - What does `cap_applied=True` tell a reviewer? <details><summary>Points a good answer must contain</summary>The amount was cut to the per-claim cap, and the payer share before the cap is larger.</details>
    - Why must `copay_pct` be a percent? <details><summary>Points a good answer must contain</summary>The policy stores `"10"`. A fraction passes the range check and gives a near-zero co-pay (the Stage 1.2 known issue).</details>
13. **Done when:** `pytest tests/test_payable.py -q` passes all tests in the file.

**Phase 1 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_payable.py`, all cases), *Read statically* (`money.py` rounding and the cap order), and *Untested* (the co-pay on live invoices).
- **Four senior interview questions:**
  1. Why `Decimal(str)` and never `Decimal(float)`? <details><summary>Answer hint</summary>A float is binary, so 0.10 is inexact. The string path keeps what the invoice printed (`test_payable.py:27-29`).</details>
  2. Why reject a sub-paise amount instead of rounding it? <details><summary>Answer hint</summary>A sub-paise digit is a data error. Rounding it changes money silently. Rejection sends it to the retry and then the queue (ADR-003).</details>
  3. Why deductible, then co-pay, then cap? <details><summary>Answer hint</summary>That is the policy order and the test expectations. A different order gives a different amount, so the order is part of the contract.</details>
  4. How would you prove the payable maths is exact? <details><summary>Answer hint</summary>Six exact cases with known answers, a sub-paise rejection, and a negative rejection. A float version of the same cases fails on the rounding edge.</details>

## Phase 2: Citations and policy matcher (extra)

Delivers: the shared citation gate, the intake and extractor with the sum check, and the policy matcher. Done when (PHASES P2): `test_citations.py` passes; an uncited finding is rejected; an extractor sum mismatch raises (`test_failure_escalation.py`). The first and last checks need committee modules and the graph, so Stage 2.1 and Stage 2.2 say how to check them now.

### Stage 2.1: Citation gate

1. **Goal:** a finding or committee point with a missing or unknown id raises `CitationError`.
2. **Files the learner creates or edits:** `app/core/citations.py`, `app/claims/citations.py`. Copy `code/tests/test_citations.py` unchanged into `tests/` now. Its committee check imports inside the function (fix pass, 27 Nov), so the file collects in Phase 2; only that one test needs Phase 5.
3. **Reference:** `code/app/core/citations.py:4-5` (CitationError), `8-13` (`check_cited`). `code/app/claims/citations.py:8-11` (`validate_citations`). The committee's use is `code/app/committee/debate.py:15-21`.
4. **Concepts to look up:** `class CitationError(ValueError)`, `set` membership, `str.strip`, `dict.get`, `repr` in f-strings (`!r`).
5. **Concept questions before coding:**
   - Q: Why is `CitationError` a `ValueError`? <details><summary>Answer key (tutor only)</summary>The guard retries any `Exception`. A bad citation is one retry, then the human queue.</details>
   - Q: Why does a blank string count as no citation? <details><summary>Answer key (tutor only)</summary>`"   "` is not an id. The reference strips before checking (`core/citations.py:9`; `test_citations.py:20-23`).</details>
   - Q: Why does the check take `known` as an argument? <details><summary>Answer key (tutor only)</summary>Both packages use it: committee facts and claim clauses. Passing the set keeps the function plain and testable with small sets.</details>
6. **Pseudocode:**
   1. `check_cited(label, cited, known)`: if `cited` is None or blank, raise with "no citation".
   2. If `cited` is not in `known`, raise with "cites unknown id" and `repr(cited)`.
   3. Return `cited`.
   4. `validate_citations(findings, clause_ids, item_ids)`: for each finding, check the clause, then check the item.
7. **Learner writes:**
   - [ ] `CitationError(ValueError)`.
   - [ ] `check_cited`.
   - [ ] `validate_citations`, which returns `None` on success.
8. **Review checklist (tutor):**
   - `CitationError` subclasses `ValueError`.
   - The blank check uses `str(cited).strip()`.
   - Messages use the label, not the whole finding dict.
   - `validate_citations` checks the item id as well as the clause id.
   - `check_cited` returns the cited id on success.
9. **Common mistakes:**
   - No `None` branch, so the message says "unknown id None". Spot it in the first `if`.
   - Checking item ids against the clause set. Spot it with `test_citations.py:31-33`.
   - A plain `ValueError`, so `match="no citation"` fails. Spot the exception class.
10. **Verify:** `python -c "from app.claims.citations import validate_citations; validate_citations([{'item_id':'L1','clause_id':None,'finding':'x'}], {'CL-3.4'}, {'L1'})"`. Pass: `CitationError` with "no citation". After Phase 5, `pytest tests/test_citations.py -q` passes 7 cases.
11. **Known reference issues:** Resolved in the 27 Nov fix pass: the committee imports moved into `test_committee_point_without_a_fact_id_is_rejected` (`test_citations.py:38-43`). Until Phase 5, that one test fails on its import; the other six run.
12. **Recall questions after the stage:**
    - Why does a finding with a `None` clause reach the validator and not fail in Pydantic? <details><summary>Points a good answer must contain</summary>The schema allows `None` on purpose, so the validator gives a named error and a retry. A parse failure would hide the cause (ADR-004 point 2).</details>
    - Why check both the clause and the item? <details><summary>Points a good answer must contain</summary>A finding on an item that is not on the invoice invents a line. The reviewer cannot trace it to the document.</details>
    - What does a citation error cost? <details><summary>Points a good answer must contain</summary>One retry, which is one more model call; NFR-7 counts it.</details>
13. **Done when:** the verify command raises `CitationError` with "no citation", and a cited finding passes.

### Stage 2.2: Intake and extractor with the sum check

1. **Goal:** intake returns a category; the extractor returns line items only when their Python sum equals the printed total, and raises otherwise.
2. **Files the learner creates or edits:** `app/claims/prompts.py` (`DATA_NOTE`, `intake_prompt`, `extract_prompt`), `app/claims/nodes_intake.py`.
3. **Reference:** `code/app/claims/prompts.py:7` (DATA_NOTE), `10-15` (intake_prompt), `18-24` (extract_prompt). `code/app/claims/nodes_intake.py:13-19` (`make_intake`), `22-32` (`make_extract`; sum check 26-30).
4. **Concepts to look up:** closure factories (`make_*(llm)`), `ask_json`, `ClaimInput.model_validate`, `sum_amounts`, `parse_amount`, `ValueError`, XML-style tags for untrusted text.
5. **Concept questions before coding:**
   - Q: Why sum the items instead of trusting `printed_total`? <details><summary>Answer key (tutor only)</summary>The model can misread a line. Two numbers are compared, and Python decides. The model never computes the total (ADR-003 point 3).</details>
   - Q: Why wrap the claimant text in tags with `DATA_NOTE`? <details><summary>Answer key (tutor only)</summary>Claim text is untrusted data. The tags and note mark it as data. The reply must still match the schema, so an injected instruction cannot change the output shape.</details>
   - Q: Why `raise` on a mismatch instead of returning a flag? <details><summary>Answer key (tutor only)</summary>The guard then retries, and a persistent mismatch goes to the queue. A flag would let a wrong total flow on to money.</details>
6. **Pseudocode:**
   1. `intake_prompt(description)`: ask for JSON with the category enum; wrap the description in tags; add `DATA_NOTE`.
   2. `extract_prompt(document_text)`: ask for `items` and `printed_total` as strings; forbid computing totals; wrap the document.
   3. `make_intake(llm)` returns a node: validate `ClaimInput` from state, `ask_json` with `IntakeReply`, return `{"category": ...}`.
   4. `make_extract(llm)` returns a node: validate the claim, `ask_json` with `ExtractedDoc`, `sum_amounts` over item amounts, `parse_amount` on the printed total; if they differ, raise `ValueError` with both sums; else return `{"doc": doc.model_dump()}`.
7. **Learner writes:**
   - [ ] `DATA_NOTE`, `intake_prompt`, `extract_prompt`.
   - [ ] `make_intake`.
   - [ ] `make_extract`, with the sum check.
8. **Review checklist (tutor):**
   - The extractor compares Decimals, not strings.
   - The error message contains both sums, in the form `sum to 9000.00 but printed total is 9900.00`. The test matches "sum to 9000.00".
   - Intake returns only `category`.
   - The extract prompt says not to compute totals.
   - Claim text and document text sit inside tags, not concatenated raw.
   - No user id is read from a model reply.
9. **Common mistakes:**
   - Comparing raw strings, so `"9000.00"` and `"9000"` differ. Spot it on the comparison line.
   - Adding `printed_total` into the sum as an item. Spot it in the list comprehension.
   - Storing the Pydantic object in state instead of `model_dump()`. Spot the return value.
   - Forgetting to parse the printed total, so it stays a string. Spot the comparison.
10. **Verify:** the reference test `test_sum_mismatch_is_retried_then_escalated` needs the graph (Phase 4). Until then, write a throwaway script that calls `make_extract(RecordingFakeChat(...))` with one bad-sum reply from `tests/helpers.py`. Pass: `ValueError` containing "sum to 9000.00". Delete the script afterwards.
11. **Known reference issues:**
    - `code/tests/test_failure_escalation.py:45-55` (the sum-mismatch test) needs the graph, so it passes only after Phase 4.
    - `code/app/core/llminfo.py:16` default `max_tokens=400` may truncate a long extraction (Stage 0.1). Read statically; untested.
12. **Recall questions after the stage:**
    - Why are amounts strings in `ExtractedDoc`? <details><summary>Points a good answer must contain</summary>The model copies text; `ExtractedLine` coerces numbers to strings; Python parses to Decimal in the sum check.</details>
    - What happens after one sum mismatch? <details><summary>Points a good answer must contain</summary>The guard retries twice more (three attempts); if it still fails, status is escalated and the claim goes to the queue.</details>
    - Why wrap the claim text in tags? <details><summary>Points a good answer must contain</summary>It is data, not instructions (`DATA_NOTE`); the schema still enforces the reply shape.</details>
13. **Done when:** the throwaway check raises `ValueError` with "sum to 9000.00", and a scripted dental reply makes intake return `{"category": "dental"}`.

### Stage 2.3: Policy matcher with the citation gate

1. **Goal:** the matcher returns findings where each finding cites a real clause and a real invoice item, or the node fails.
2. **Files the learner creates or edits:** `app/claims/prompts.py` (`match_prompt`), `app/claims/nodes_policy.py` (`make_match_policy` only; coverage comes in Stage 3.2).
3. **Reference:** `code/app/claims/prompts.py:27-34` (`match_prompt`). `code/app/claims/nodes_policy.py:13-23` (`make_match_policy`; validate call at line 20).
4. **Concepts to look up:** `Policy.clauses`, `Clause.model_dump`, `json.dumps(..., ensure_ascii=False)`, set comprehension, `validate_citations`.
5. **Concept questions before coding:**
   - Q: Why is `clause_id` `str | None` in `Finding`? <details><summary>Answer key (tutor only)</summary>So `validate_citations` gives the named error for a missing citation (ADR-004 point 2).</details>
   - Q: Why build `clause_ids` once in the factory? <details><summary>Answer key (tutor only)</summary>The policy is fixed when the graph is built. The node only reads the set, so it is cheap on each call.</details>
   - Q: Why does an empty `findings` list pass? <details><summary>Answer key (tutor only)</summary>"No clause applies" is a valid answer, and the prompt allows it. Coverage then applies the rules (Stage 3.2).</details>
6. **Pseudocode:**
   1. In the factory: build `clause_ids` from `policy.clauses`.
   2. In the node: read `items` from `state["doc"]["items"]`.
   3. `ask_json(llm, match_prompt(policy.clauses, items), MatchReply)`.
   4. Convert each finding with `model_dump()`.
   5. Call `validate_citations(findings, clause_ids, item_ids)`, where `item_ids` comes from the state items.
   6. Return `{"findings": findings}`.
7. **Learner writes:**
   - [ ] `match_prompt`, with the clause list dumped as JSON and the "MUST cite" rule.
   - [ ] `make_match_policy`.
8. **Review checklist (tutor):**
   - The prompt dumps clauses with `model_dump()`, so the model sees real ids.
   - `item_ids` is built from state, not from the reply.
   - `validate_citations` runs before the state is returned.
   - No bad finding is filtered out silently.
   - `DATA_NOTE` is in the prompt.
   - `policy` is the Pydantic model, not a dict.
9. **Common mistakes:**
   - Filtering out bad findings instead of raising. The uncited finding then disappears, and NFR-2 fails.
   - Building `item_ids` from the model reply. Spot it on the set construction.
   - Passing a dict where the code uses `policy.clauses` as attributes. Spot the factory signature.
10. **Verify:** write a throwaway script with `RecordingFakeChat` and load the policy with `load_policy`. A reply with `"clause_id": null` raises `CitationError` ("no citation"). A reply with `"CL-9.9"` raises "unknown id". A cited finding passes.
11. **Known reference issues:** none in the README. Read statically: nothing beyond the Stage 2.1 import note.
12. **Recall questions after the stage:**
    - Which values in a finding come from Python and which from the model? <details><summary>Points a good answer must contain</summary>Item and clause ids are checked against sets built in Python. The finding text is model output.</details>
    - Why must the matcher not decide coverage? <details><summary>Points a good answer must contain</summary>Coverage applies clause effects by rules (ADR-001 claims shape; Stage 3.2).</details>
    - How do "no citation" and "unknown id" differ? <details><summary>Points a good answer must contain</summary>Both are `CitationError`. One means the field is empty; the other means the id is not in the set. Both are retried.</details>
13. **Done when:** the three throwaway cases give the two named errors and one pass.

**Phase 2 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the manual checks), *Read statically* (the gate and the matcher), and *Untested* (the sum-mismatch test and `test_citations.py`, which need later phases).
- **Four senior interview questions:**
  1. The model returns 9000.00 for a line, but the printed total says 9900.00. Walk through what happens. <details><summary>Answer hint</summary>Python sums the items in Decimal and compares them with the printed total. A mismatch raises. The guard retries; a persistent mismatch goes to the queue. The model never computes the payable (DESIGN section 13, Q2).</details>
  2. Why is an uncited finding a retry and not a silent drop? <details><summary>Answer hint</summary>A silent drop loses a decision with no trace. A retry gives the model a second chance; after the limit, the claim is in a queue with the error text (ADR-002).</details>
  3. Where does the LLM's output stop and Python's checks start? <details><summary>Answer hint</summary>The LLM proposes text and ids. Python checks that each id exists and each amount sums. Nothing the LLM writes reaches money without those checks.</details>
  4. How do you prove the citation gate works? <details><summary>Answer hint</summary>A test that feeds an uncited finding and asserts `CitationError`, plus a test that a cited finding passes. Show both results, not the design.</details>

## Phase 3: Coverage, fraud rules, audit and retry (extra)

Delivers: coverage rules, the payable node, `fraud_rules.py` (rules first), the `guarded` retry wrapper (two retries, then escalate), and audit events. Done when (PHASES P3): `test_audit_trail.py` passes (one `node_done` per node, no gaps, cap test); `test_failure_escalation.py` passes (escalates after three attempts; recovers on the second retry). Sequencing gap: both files need `settle` and `escalate`, which are Phase 4. In this phase, check the guard directly (Stage 3.1) and check the events by hand. The full pass comes after Stage 4.3.

### Stage 3.1: Audit events and the retry guard

1. **Goal:** every node run writes audit events, and a failing node retries twice and then routes to escalation through a state update.
2. **Files the learner creates or edits:** `app/core/audit.py`, `app/core/context.py`, `app/core/resilience.py`.
3. **Reference:** `code/app/core/audit.py:9-18` (`audit_event`), `21-23` (`canonical_sha256`). `code/app/core/context.py:6-10` (`actor_from`). `code/app/core/resilience.py:16` (MAX_RETRIES), `20-58` (`guarded`; attempt loop 33-46; escalation 47-56), `61-65` (`route_unless_escalated`).
4. **Concepts to look up:** `datetime.now(timezone.utc).isoformat()`, `hashlib.sha256`, `json.dumps(sort_keys=True, separators=(",",":"), default=str)`, closures, `langchain_core.runnables.RunnableConfig`, `time.sleep`.
5. **Concept questions before coding:**
   - Q: Why is `actor_from` outside the `try` in `guarded`? <details><summary>Answer key (tutor only)</summary>A missing `user_id` is a bug, not a model failure. It must raise at once, not be retried (`resilience.py:28`).</details>
   - Q: Why sort keys and use compact separators in the hash? <details><summary>Answer key (tutor only)</summary>The same content must give the same digest, in every process. The approval hash depends on that.</details>
   - Q: Why return `status: escalated` instead of raising? <details><summary>Answer key (tutor only)</summary>A raised exception ends the run and loses the route to the queue. A state value lets the graph route to the queue (ADR-002 alternatives).</details>
6. **Pseudocode:**
   1. `audit_event(seq, node, kind, run_key, actor, **detail)` returns a dict with the seven keys, `at` in UTC.
   2. `canonical_sha256(obj)`: sorted compact JSON with `default=str`, then SHA-256 hex.
   3. `actor_from(config)`: read `configurable.user_id`; raise `RuntimeError` if missing.
   4. `guarded(name, fn, key_field, max_retries, backoff_s)` returns `run(state, config)`.
   5. In `run`: read the actor first; read `run_key`; `base` is the length of the existing audit list.
   6. For attempts 1 to `max_retries + 1`: call `fn`. On `Exception`, append `attempt_failed` with the error text, sleep if `backoff_s` is set, and continue. On success, append `node_done` and return the update plus events.
   7. After the loop, append `escalated` and return `status: "escalated"` with an `escalation` dict.
   8. `route_unless_escalated(target, on_fail)` returns a router that checks `state["status"]`.
7. **Learner writes:**
   - [ ] `audit_event`, `canonical_sha256`.
   - [ ] `actor_from`.
   - [ ] `MAX_RETRIES = 2`, `guarded`, `route_unless_escalated`.
8. **Review checklist (tutor):**
   - The attempt loop gives three attempts for `max_retries=2` (`range(1, max_retries + 2)`).
   - Sequence numbers continue from `base`, with no gap.
   - The success path returns `{**update, "audit": events}`, and the events include `node_done`.
   - The escalation path does not return the node's partial update.
   - `actor_from` runs before the `try`.
   - `canonical_sha256` uses `sort_keys=True` and `default=str`.
9. **Common mistakes:**
   - `range(max_retries)`, which gives two attempts. The test expects three (`test_failure_escalation.py:22`).
   - `actor_from` inside the `try`, so a missing user id is retried silently.
   - `except BaseException`, which swallows `ScriptOverrun`. Spot the `except` clause.
   - No `continue` after a failure, so a failed attempt returns as success.
10. **Verify:** write a throwaway call to `guarded("x", f, key_field="k")` with `f` failing on its first call. Pass: the result has `node_done` with `attempt: 2` and no `status`. With `f` always failing, the result has `status: "escalated"` and `attempts: 3`. Run the reference test `test_node_recovers_on_second_retry_and_the_claim_completes` after Stage 4.3.
11. **Known reference issues:**
    - Retries repeat deterministic errors (unknown company, sub-paise policy value) with no model cost. Every attempt is audited (`code/README.md:89`).
    - `backoff_s` defaults to 0 (`resilience.py:25`). ADR-002 says the live phase should set it for rate limits (`docs/adr/ADR-002-approval-and-retry-escalate.md:34`).
    - The guard catches `Exception` (`resilience.py:36`), so a `TypeError` in the node's own code is retried too. ADR-002 consequences name this risk.
12. **Recall questions after the stage:**
    - Why three attempts for two retries? <details><summary>Points a good answer must contain</summary>One first try plus two retries; the loop runs `max_retries + 1` times.</details>
    - Which events does a failing node leave in the audit? <details><summary>Points a good answer must contain</summary>One `attempt_failed` per attempt with the error text, then one `escalated`.</details>
    - Why is `canonical_sha256` used for the proposal hash? <details><summary>Points a good answer must contain</summary>A deterministic digest of the exact content, so the approval binds to what the reviewer saw (sort keys, fixed separators).</details>
13. **Done when:** the throwaway guard checks give the expected attempt counts for the flaky and the always-failing function.

### Stage 3.2: Coverage rules and the payable node

1. **Goal:** coverage marks each item covered or not from the clause rules, and the payable node builds the proposal from Decimal maths.
2. **Files the learner creates or edits:** `app/claims/nodes_policy.py` (`_row`, `make_check_coverage`), `app/claims/nodes_money.py` (`make_calculate_payable`).
3. **Reference:** `code/app/claims/nodes_policy.py:26-33` (`_row`), `36-63` (`make_check_coverage`; policy check 41-42; exclusion map 44-48; covering clause 49-52; verdict 55-61). `code/app/claims/nodes_money.py:16-32` (`make_calculate_payable`; eligible 21; remaining 22; proposal 25-29).
4. **Concepts to look up:** `dict.setdefault`, `next(generator, default)`, `sum(1 for ...)`, `max(a - b, Decimal("0"))`, `money_str`, dict comprehension.
5. **Concept questions before coding:**
   - Q: Why build the exclusion map with `setdefault`? <details><summary>Answer key (tutor only)</summary>The first exclusion wins, so each item has one deterministic reason for the reviewer (`nodes_policy.py:47-48`).</details>
   - Q: Why does coverage use clauses and not the model? <details><summary>Answer key (tutor only)</summary>Clause effects (covers, excludes) are rules. The model only cites a clause (ADR-001 claims shape).</details>
   - Q: Why is `eligible` summed from covered items only? <details><summary>Answer key (tutor only)</summary>The payer pays for covered items only. The payable is computed in Python from those rows.</details>
6. **Pseudocode:**
   1. If `claim.policy_id` differs from the policy, raise `ValueError`.
   2. `in_period = start <= incident <= end`.
   3. For each finding whose clause effect is `excludes`, map `item_id` to the clause id with `setdefault`.
   4. `covering_id` is the first clause with effect `covers` and the claim's category.
   5. Build each row with `_row`: outside the period, then excluded, then no covering clause, then covered.
   6. Verdict: all covered gives `covered`; none gives `not_covered`; otherwise `partially_covered`.
   7. Payable node: eligible is `sum_amounts` over covered items; remaining is `max(deductible - met, 0)`; `compute_payable`; outcome is `reject` for `not_covered`, else `approve`; proposal has `outcome`, `amount` (`money_str`) and `reasons`.
7. **Learner writes:**
   - [ ] `_row`, `make_check_coverage`.
   - [ ] `make_calculate_payable`.
8. **Review checklist (tutor):**
   - `_row` checks in the order: period, exclusion, covering clause, covered.
   - The exclusion lookup uses `item_id`.
   - `covering_id` filters on `effect == "covers"` and the category.
   - The verdict has three outcomes, with `partially_covered` in the middle.
   - `remaining` is clamped at zero.
   - `amount` in the proposal is a string from `money_str`.
9. **Common mistakes:**
   - No `effect == "covers"` filter, so an exclusion with category `any` counts as cover.
   - Summing all items into `eligible`. C-1001 then gives 12000 instead of 9000 (`test_audit_trail.py:22` expects 8100.00).
   - Skipping the `policy_id` check, so a claim on another policy is silently processed.
   - Returning the verdict as a boolean.
10. **Verify:** with a throwaway script, load the policy, use the fixture rows for C-1001 and C-1002 with their scripted findings, and call both factories directly. Pass: C-1001 gives `partially_covered` and amount `8100.00`; C-1002 gives `not_covered` and outcome `reject`.
11. **Known reference issues:**
    - `code/app/claims/nodes_policy.py:46` indexes `clauses[finding["clause_id"]]` without a check. It is safe only because `match_policy` validates first (Stage 2.3). A future path that skips the gate raises `KeyError`. Read statically.
12. **Recall questions after the stage:**
    - Trace C-1002 through coverage (`claims.json:14-23`). <details><summary>Points a good answer must contain</summary>L1 is excluded by CL-7.2; verdict `not_covered`; outcome `reject`; amount `0.00`.</details>
    - Why clamp the remaining deductible with `max(..., 0)`? <details><summary>Points a good answer must contain</summary>A deductible already met beyond the policy value would otherwise give a negative remaining amount.</details>
    - Why is a partial cover an `approve`? <details><summary>Points a good answer must contain</summary>The covered share is payable. Only a fully uncovered claim is a reject.</details>
13. **Done when:** C-1001 gives `partially_covered` with amount `8100.00`, and C-1002 gives outcome `reject`.

### Stage 3.3: Fraud rules, the LLM second opinion, and a partial graph

1. **Goal:** rules run first; the LLM is asked only for a claim that would be paid; the proposal gets its hash; the graph runs nodes 1 to 6.
2. **Files the learner creates or edits:** `app/claims/fraud_rules.py`, `app/claims/prompts.py` (`fraud_prompt`), `app/claims/nodes_money.py` (`make_flag_fraud`), `app/claims/graph.py` (nodes 1 to 6, with `flag_fraud` going to `END` for now).
3. **Reference:** `code/app/claims/fraud_rules.py:8-10` (constants), `13-16` (RuleHit), `19-28` (`fraud_rule_hits`; early 22-23; frequent 24-25; high 26-28). `code/app/claims/prompts.py:37-43` (`fraud_prompt`). `code/app/claims/nodes_money.py:35-59` (`make_flag_fraud`; LLM gate 43-44; codes 45-50; hash 51; fraud dict 52-56). Full builder for comparison: `code/app/claims/graph.py:48-87` (the Phase 12 version; the Phase 3 stage does not have the `enforce_writes` wrapper or the gates argument).
4. **Concepts to look up:** `@dataclass(frozen=True)`, `date - date` giving a `timedelta` with `.days`, `Decimal` multiplication, `dict(...)` copy, `langgraph.graph.StateGraph`, `add_node`, `add_edge`, `add_conditional_edges`, `compile`, `langgraph.graph.END`.
5. **Concept questions before coding:**
   - Q: Why run the rules before the LLM, and what can the LLM add? <details><summary>Answer key (tutor only)</summary>Rules are cheap and explainable. The LLM can add a referral (`LLM_SUSPICIOUS`) but cannot clear a rule hit (ADR-003 point 5).</details>
   - Q: Why copy `state["proposal"]` before editing it? <details><summary>Answer key (tutor only)</summary>Node updates are returned, not mutated in place. The copy makes the new proposal explicit.</details>
   - Q: Why compute the hash after the outcome change? <details><summary>Answer key (tutor only)</summary>The approval must echo the hash of the proposal the reviewer sees. A hash taken before the referral would be stale.</details>
6. **Pseudocode:**
   1. Constants: `EARLY_DAYS = 30`, `FREQUENT_CLAIMS = 3`, `HIGH_MULTIPLIER = Decimal("3")`.
   2. `fraud_rule_hits`: early if `0 <= days < 30`; frequent if `prior_claims_12m >= 3`; high if billed is above 3x the typical amount for the category.
   3. `flag_fraud`: billed is the sum of item amounts; get the rule hits.
   4. If there are no hits and the outcome is `approve`, ask the LLM for `FraudOpinion`.
   5. `codes` is the rule codes, plus `LLM_SUSPICIOUS` if the opinion is suspicious.
   6. If `codes` is not empty, set outcome to `reject` and append `FRAUD:<code>` to the reasons.
   7. `proposal["hash"] = canonical_sha256(proposal)`.
   8. Return the fraud summary and the proposal.
   9. Graph: wrap nodes 1 to 6 with `guarded`; add `START -> intake`; the chain edges use `route_unless_escalated`; `flag_fraud -> END` is temporary.
7. **Learner writes:**
   - [ ] `RuleHit`, `fraud_rule_hits`, constants.
   - [ ] `fraud_prompt`.
   - [ ] `make_flag_fraud`.
   - [ ] `build_claims_graph` with nodes 1 to 6 and the temporary END edge.
8. **Review checklist (tutor):**
   - `EARLY_CLAIM` uses `0 <= days < EARLY_DAYS`, so a claim dated before the policy start is not flagged as early.
   - The LLM is called only when `not hits and outcome == "approve"`.
   - Each reason is `FRAUD:<code>`.
   - The hash is computed after the outcome change and stored in `proposal["hash"]`.
   - Only a rule code or a suspicious LLM opinion sets `reject`. The LLM can never set `approve`.
   - `fraud_prompt` wraps the description with `DATA_NOTE`.
9. **Common mistakes:**
   - Calling the LLM for every claim. Spot it by checking the `if` before the `ask_json` call.
   - Computing the hash before the referral. Spot the line order.
   - Comparing billed against one item's amount instead of the total.
   - Using `>=` for the 3x test. The reference uses `>`.
10. **Verify:** a throwaway run of C-1003 (`claims.json:24-33`, early by 11 days) should make 3 model calls and end in `reject` with reason `FRAUD:EARLY_CLAIM`. A run of C-1001 should make 4 calls. Run `pytest tests/test_audit_trail.py -q` after Stage 4.3.
11. **Known reference issues:**
    - The fraud thresholds (30 days, 3 claims, 3x typical) are not tuned, and they are not evidence of fraud (ADR-003 consequences).
    - The reference graph (`code/app/claims/graph.py:48-87`) wires every node at once. This stage needs the temporary `flag_fraud -> END` edge, which the reference does not show.

12. **Recall questions after the stage:**
    - Why does C-1003 never reach the LLM? <details><summary>Points a good answer must contain</summary>EARLY_CLAIM hits (11 days after the 1 January start), so the `not hits` gate blocks the call.</details>
    - Can the LLM clear a claim that a rule flagged? <details><summary>Points a good answer must contain</summary>No. A flag adds a code; the rules set `reject`; the LLM cannot set `approve`.</details>
    - What does the reviewer see for a referral? <details><summary>Points a good answer must contain</summary>The reasons with `FRAUD:<code>`, and the proposal hash that the approval must echo (Phase 4).</details>
13. **Done when:** the C-1003 run shows three calls and `FRAUD:EARLY_CLAIM`, and the C-1001 run shows four calls.

**Phase 3 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the guard checks, the hand checks), *Read statically* (the fraud rules and the coverage code), and *Untested* (the audit-trail and escalation tests, which need Phase 4).
- **Four senior interview questions:**
  1. Why is retry-then-escalate a graph route and not an exception? <details><summary>Answer hint</summary>An exception ends the run with no queue entry. A state value routes the claim to a write-once queue record, so nothing is dropped (ADR-002 alternatives).</details>
  2. Why are the fraud thresholds not evidence of fraud? <details><summary>Answer hint</summary>They were chosen as a start, not from data. A rule hit is a referral for a human, and the thresholds must be measured against real referrals (ADR-003 consequences).</details>
  3. What does the proposal hash protect against? <details><summary>Answer hint</summary>A reviewer approving a proposal that changed after review. The resume must echo the hash of the exact proposal (DESIGN section 13, Q3).</details>
  4. Why does the approval node sit outside the guard? <details><summary>Answer hint</summary>`interrupt()` is a pause. The guard would treat a pause as a failure and retry it. Nothing above the pause may write money (ADR-002 point 5).</details>

## Phase 4: Approval interrupt, ledger and queue (extra)

Delivers: the `human_approval` interrupt with the hash check, `settle` (write-once ledger), `escalate` (write-once queue), and `store.py`. Done when (PHASES P4): `test_approval.py` passes: rejection pauses; wrong hash escalates; overturn pays the computed amount; double settle writes one record; unsafe id is refused.

### Stage 4.1: Write-once store

1. **Goal:** a file named by claim id is created once; a second write returns the first record; an unsafe id raises.
2. **Files the learner creates or edits:** `app/claims/store.py`.
3. **Reference:** `code/app/claims/store.py:14` (SAFE_ID), `17-20` (`_safe`), `23-24` (`_path`), `27-35` (`write_once`), `42-51` (`Ledger`), `54-64` (`HumanQueue`). (Line numbers re-read after the 27 Nov owner-folder change.)
4. **Concepts to look up:** `re.compile`, `re.Pattern.fullmatch`, `Path.open(mode="x")`, `FileExistsError`, `Path.mkdir(parents=True, exist_ok=True)`, `json.dumps(indent=2, sort_keys=True, ensure_ascii=False)`.
5. **Concept questions before coding:**
   - Q: Why does mode `"x"` make a double settle harmless? <details><summary>Answer key (tutor only)</summary>The second open fails with `FileExistsError`. The code returns the saved record and does not overwrite it.</details>
   - Q: Why validate the id before building the path? <details><summary>Answer key (tutor only)</summary>An id such as `../escape` would write outside the store (`test_approval.py:74-76`).</details>
   - Q: Why is this not an atomic rename? <details><summary>Answer key (tutor only)</summary>Known gap. A crash mid-write leaves a partial file (DESIGN section 12, Q4).</details>
6. **Pseudocode:**
   1. Compile `SAFE_ID` for `^[A-Za-z0-9_-]{1,40}$`.
   2. `_path(root, claim_id)`: use `fullmatch` or raise `ValueError` with `repr(claim_id)`; return `root / f"{claim_id}.json"`.
   3. `write_once(path, record)`: create parents; serialise the record; open with `"x"`; write; return the record.
   4. On `FileExistsError`: read the file and return its JSON.
   5. `Ledger.settle` and `HumanQueue.enqueue` both go through `_path` and `write_once`.
7. **Learner writes:**
   - [ ] `SAFE_ID`, `_path`, `write_once`.
   - [ ] `Ledger` with `settle`.
   - [ ] `HumanQueue` with `enqueue`, which returns the path.
8. **Review checklist (tutor):**
   - The regex uses `fullmatch`, not `search`.
   - The mode is `"x"`, not `"w"`.
   - The `FileExistsError` branch returns the stored JSON, not the new record.
   - `encoding="utf-8"` and `ensure_ascii=False` are set.
   - `_path` is used by both `Ledger` and `HumanQueue`.
9. **Common mistakes:**
   - Mode `"w"`, so a double click overwrites the first record. Spot it on the `open` call; `test_approval.py:69-71` checks this.
   - An `exists()` check before writing. Two requests can race between the check and the write. `"x"` is atomic.
   - `re.match` with `$`, which accepts a trailing newline. Use `fullmatch`.
   - Returning the new `record` in the `FileExistsError` branch.
10. **Verify:** from the learner folder, in a temporary directory: the first `Ledger(...).settle("C-1", {"a": 1})` returns `{'a': 1}`; a second call with `{"a": 2}` returns `{'a': 1}`; and `settle("../x", {})` raises `ValueError`. Exactly one file is in the folder.
11. **Known reference issues:**
    - A crash mid-write leaves a partial JSON file (`code/app/claims/store.py:6`; README open issue, `code/README.md:92`). Read statically: a later `write_once` on that file raises `JSONDecodeError`, not `FileExistsError`. The guard then retries the settle and escalates, so the claim can never settle without manual repair. This consequence is not in the README.
12. **Recall questions after the stage:**
    - What is the failure if the store uses mode `"w"`? <details><summary>Points a good answer must contain</summary>A double click or a retry overwrites the first record, so the approved record can change after settlement.</details>
    - Why does `_path` run before any file is opened? <details><summary>Points a good answer must contain</summary>The validated id is the only input to the path, so no unsafe id reaches the file system.</details>
    - What does a second settle return? <details><summary>Points a good answer must contain</summary>The first record, unchanged, with no new file.</details>
13. **Done when:** the verify checks give one file, the first record returned on a second call, and `ValueError` for `../x`.

### Stage 4.2: Human approval interrupt and hash check

1. **Goal:** a rejection pauses at `human_approval`; the resume must echo the proposal hash; a mismatch escalates instead of settling.
2. **Files the learner creates or edits:** `app/claims/nodes_final.py` (`make_human_approval`), `app/claims/graph.py` (`route_after_fraud`, `route_after_review`, `claim_config`, `start_claim`). The reference names the router `make_route_after_fraud(gates)`; build the Phase 3 version as a plain function and wrap it in Stage 12.2.
3. **Reference:** `code/app/claims/nodes_final.py:15-48` (`make_human_approval`; interrupt 21-26; bound check 31-33; mismatch 34-41; approval 42-46). `code/app/claims/graph.py:22-34` (routes), `37-45` (`claim_config`, `start_claim`).
4. **Concepts to look up:** `langgraph.types.interrupt`, `langgraph.types.Command(resume=...)`, `hmac.compare_digest`, `StateGraph.get_state`, `configurable.thread_id`, `snapshot.next`.
5. **Concept questions before coding:**
   - Q: Why must nothing above `interrupt()` write? <details><summary>Answer key (tutor only)</summary>On resume the node runs again from its top. Any write above the pause happens twice. This node only reads, then pauses.</details>
   - Q: Why `hmac.compare_digest` instead of `==`? <details><summary>Answer key (tutor only)</summary>It compares in constant time, so the timing does not reveal how many leading characters matched. The reference encodes both values to bytes first.</details>
   - Q: Why does the reviewer identity come from config? <details><summary>Answer key (tutor only)</summary>The config holds the authenticated user id. The resume body is client input and must not name the reviewer (ADR-002 point 3).</details>
6. **Pseudocode:**
   1. Read the actor with `actor_from(config)`. Read the proposal from state.
   2. Call `interrupt({"kind": "rejection_review", "claim_id": ..., "proposal": ..., "allowed_actions": ["uphold","overturn"]})`.
   3. Treat the resume value as a dict; use an empty dict if it is not one.
   4. Read `action` and `payload_hash` as strings.
   5. `bound` is true if the action is allowed and `hmac.compare_digest` of the two hashes (as bytes) matches.
   6. If not bound, return `status: "escalated"`, an `escalation` dict, and an `escalated` audit event.
   7. Else return `approval` (action, reviewer from the actor, note cut to 500 characters) and a `node_done` event.
   8. Routes: after fraud, go to `escalate` if escalated, `human_approval` if reject, else `settle`; after review, go to `escalate` if escalated, else `settle`.
   9. `start_claim` invokes the graph with `thread_id` set to the claim id.
7. **Learner writes:**
   - [ ] `make_human_approval`.
   - [ ] `route_after_fraud`, `route_after_review`.
   - [ ] `claim_config`, `start_claim`.
8. **Review checklist (tutor):**
   - The node is not wrapped in `guarded`.
   - The interrupt payload has the proposal and `allowed_actions`.
   - The reviewer comes from the actor, never from `resume`.
   - The hash comparison uses `hmac.compare_digest` on encoded bytes.
   - The mismatch branch writes no outcome and no ledger record.
   - The note is cut to 500 characters.
9. **Common mistakes:**
   - An audit or ledger write above the interrupt. It runs twice on resume.
   - Using `resume.get("reviewer")`. That is client-supplied identity.
   - Passing `str` to `compare_digest` with non-ASCII input, which raises `TypeError`. Encode first.
   - Forgetting the escalation return for a wrong action, so an invalid action settles.
10. **Verify:** after Stage 4.3, `pytest tests/test_approval.py -q -k "pauses or wrong_payload"`. Before that, check by hand in the throwaway style: `start_claim` on C-1002 leaves `get_state(config).next == ('human_approval',)`.
11. **Known reference issues:**
    - Pauses live in memory. A restart loses a waiting rejection (`code/README.md:75`; ADR-002 consequences). Phase 8 fixes this.
    - `interrupt` needs langgraph 0.2.57 or later; `requirements.txt` asks for 0.2.60 (`code/README.md:70`).

12. **Recall questions after the stage:**
    - Why is `human_approval` not guarded? <details><summary>Points a good answer must contain</summary>An interrupt is a pause, not a failure. The guard would treat it as an error and retry it (ADR-002 point 5).</details>
    - What does the reviewer see at the pause? <details><summary>Points a good answer must contain</summary>The kind, the claim id, the proposal with its hash, and the allowed actions (DESIGN section 6).</details>
    - What happens if the resume echoes a different hash? <details><summary>Points a good answer must contain</summary>The claim escalates to the queue. Nothing settles.</details>
13. **Done when:** a manual check shows a rejection paused at `human_approval` with no outcome. The full wrong-hash check is done in Stage 4.3.

### Stage 4.3: Settle, escalate, and the full claims graph

1. **Goal:** an approved claim settles once; a rejection settles only after a valid resume; every route is wired; the graph has a checkpointer.
2. **Files the learner creates or edits:** `app/claims/nodes_final.py` (`make_settle`, `make_escalate`), `app/claims/graph.py` (`build_claims_graph`, replacing the temporary END edge from Stage 3.3).
3. **Reference:** `code/app/claims/nodes_final.py:52-80` (`make_settle`; compliance check 57-61, Phase 12; rejected branch 62-66; amount 67; record 68-77; return 78). `code/app/claims/nodes_final.py:83-95` (`make_escalate`). `code/app/claims/graph.py:48-87` (`build_claims_graph`; `enforce_writes` wrapper 56-57, Phase 12; chain 71-79; fraud edges 80-83; review 84; settle 85; checkpointer 87).
4. **Concepts to look up:** `langgraph.checkpoint.memory.InMemorySaver`, `langgraph.checkpoint.base.BaseCheckpointSaver`, `langgraph.graph.START`, `langgraph.graph.END`, `add_conditional_edges`, `route_unless_escalated`.
5. **Concept questions before coding:**
   - Q: Why raise in `settle` when a rejection arrives without an approval? <details><summary>Answer key (tutor only)</summary>A second line of defence. The graph should never route there. If it does, the guard retries, then escalates, and no money moves.</details>
   - Q: Why does `settle` take the amount from the proposal and not recompute it? <details><summary>Answer key (tutor only)</summary>The proposal is the object whose hash the reviewer approved. It is the only amount bound to the approval.</details>
   - Q: Why is `escalate` a write-once file? <details><summary>Answer key (tutor only)</summary>A double escalation then does no harm, and the reviewer finds the claim by id (DESIGN section 8).</details>
6. **Pseudocode:**
   1. `make_settle`: read actor, claim, proposal and approval.
   2. If the outcome is `reject`: raise `RuntimeError` if there is no approval; decision is `approved_on_review` for `overturn`, else `rejected_upheld`.
   3. Else decision is `approved`.
   4. Amount is `"0.00"` for `rejected_upheld`, else the proposal amount.
   5. Build the record with claim id, policy id, decision, amount, reasons, proposal hash, approval and `settled_by`.
   6. Return the result of `ledger.settle` and `status: "settled"`.
   7. `make_escalate`: enqueue the claim id with the escalation and proposal; return a `queued` audit event with the path.
   8. Graph: nodes 1 to 6 guarded; `human_approval` unguarded; `settle` guarded; `escalate` plain. Edges follow the chain; `settle` goes to `END`; `escalate` goes to `END`. Compile with `checkpointer` or `InMemorySaver()`.
7. **Learner writes:**
   - [ ] `make_settle`.
   - [ ] `make_escalate`.
   - [ ] The complete `build_claims_graph`, with the Stage 3.3 END edge replaced.
8. **Review checklist (tutor):**
   - The rejection branch raises when `approval` is `None`.
   - The three decision names are exactly `approved`, `approved_on_review`, `rejected_upheld`.
   - Amount is `"0.00"` for `rejected_upheld`.
   - `settle` is wrapped in `guarded`.
   - `escalate` is not wrapped and returns an audit event.
   - No edge from a node above `human_approval` reaches `settle` for a rejection.
9. **Common mistakes:**
   - Settling the payable instead of the proposal amount. The amounts diverge after a referral.
   - No `RuntimeError` branch, so a rejection with no approval hits a `KeyError`.
   - A missing checkpointer, so `interrupt` has nothing to save the pause in.
   - A route dict that lacks a key the router returns, which fails at compile time. Check every value that `route_*` can return.
10. **Verify:** copy `test_approval.py`, `test_audit_trail.py` and `test_failure_escalation.py` into `tests/`, then run `pytest tests/test_approval.py tests/test_audit_trail.py tests/test_failure_escalation.py -q`. Pass: all tests in those three files pass.
11. **Known reference issues:**
    - `code/app/claims/graph.py:7` imports `InMemorySaver` from `langgraph.checkpoint.memory`. The reference README says to verify this path on first install (`code/README.md:69`).
    - Ledger and queue are keyed by claim id, not user id. No per-user read exists in v1 (`code/README.md:90`).
    - JSON writes are not atomic (`code/README.md:92`).
    - `code/app/claims/nodes_final.py:63` raises `RuntimeError` inside the guarded settle. The guard retries a bug twice before escalating (ADR-002 consequences). The reference settle also runs the Phase 12 compliance check (lines 57-61); skip those lines until Stage 12.1.
12. **Recall questions after the stage:**
    - Trace an overturn of C-1003 to the ledger. <details><summary>Points a good answer must contain</summary>The reviewer resumes with `overturn` and the same hash; the decision is `approved_on_review`; the amount is the proposal amount `18000.00`; settle writes once.</details>
    - Why must the amount come from the proposal? <details><summary>Points a good answer must contain</summary>The proposal is hashed and approved. Recomputing it could give a number the reviewer never saw.</details>
    - What is the state after a queued claim? <details><summary>Points a good answer must contain</summary>`status` is `escalated`; no `outcome` key; a queue file exists under the queue root.</details>
13. **Done when:** `test_approval.py`, `test_audit_trail.py` and `test_failure_escalation.py` all pass.

**Phase 4 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the three test files, if they pass), *Read statically* (the route tables and the store), and *Untested* (restart, live model, atomic writes).
- **Four senior interview questions:**
  1. A reviewer approves a rejection, but the proposal changed before the resume arrives. What happens? <details><summary>Answer hint</summary>The resume must echo the proposal hash. `hmac.compare_digest` fails, the run escalates, and nothing settles. The in-memory checkpointer loses the pause on restart, which is a known gap (DESIGN section 13, Q3).</details>
  2. Why does a double click on approve not write two ledger records? <details><summary>Answer hint</summary>The ledger file is created with mode `"x"`, named by claim id. The second write fails and returns the first record (ADR-002 evidence).</details>
  3. Who is allowed to approve a rejection, and where is that enforced? <details><summary>Answer hint</summary>The reviewer id comes from the run config, set by the caller. The resume body cannot name the reviewer. Real authentication is not in v1 (DESIGN section 8).</details>
  4. What must never happen above the interrupt? <details><summary>Answer hint</summary>Any write to money, the ledger or the audit. The node re-runs on resume, so each write above the pause would repeat (ADR-002 point 5).</details>

## Phase 5: Investment committee (extra)

Delivers: `debate.py` (bull and bear, round counter), `risk.py` (Python limits), `chair.py` (LLM decides, risk override), `record.py` (JSON record), and `graph.py`. Done when (PHASES P5): `test_debate.py` passes: 2 rounds and 5 calls; a risk breach turns BUY into PASS; an uncited argument ends in a `no_decision` record; risk-limit checks pass.

### Stage 5.1: Risk limits and the risk gate

1. **Goal:** the risk officer returns a `RiskReport` from Python comparisons, and one function is the only place a BUY becomes a PASS.
2. **Files the learner creates or edits:** `app/committee/risk.py`. Confirm `app/committee/schemas.py` and `app/committee/state.py` from Stage 0.2 are in place.
3. **Reference:** `code/app/committee/risk.py:10-17` (`RiskLimits`, `DEFAULT_LIMITS`), `20-28` (`assess_risk`), `31-34` (`apply_risk_gate`), `37-43` (`make_risk_officer`).
4. **Concepts to look up:** `@dataclass(frozen=True)`, `decimal.Decimal` comparison, `RiskReport.model_dump()`, `Company.model_validate`.
5. **Concept questions before coding:**
   - Q: Why are the limits constants and not prompt text? <details><summary>Answer key (tutor only)</summary>No model output can argue a limit away. FR-4 requires the check in Python.</details>
   - Q: Why does `apply_risk_gate` return the override flag too? <details><summary>Answer key (tutor only)</summary>The record must show `overridden_by_risk`, so an auditor sees that the chair's BUY was overturned (`test_debate.py:55`).</details>
   - Q: Why do the breach strings contain the limit value? <details><summary>Answer key (tutor only)</summary>The reviewer reads the limit in force at the time of the run. The tests match the prefix with `startswith`.</details>
6. **Pseudocode:**
   1. `RiskLimits` dataclass with three Decimal fields; `DEFAULT_LIMITS = RiskLimits()`.
   2. `assess_risk(company, position_pct, limits)`: collect breaches for position above max, volatility above max, and average daily value below min; `passed` is true if there are no breaches.
   3. `apply_risk_gate(decision, passed)`: overridden only if the decision is BUY and not passed; return the final decision and the flag.
   4. `make_risk_officer(limits)` returns a node: validate `Company` from state; build `Decimal(str(position_pct))`; return `{"risk": report.model_dump()}`.
7. **Learner writes:**
   - [ ] `RiskLimits`, `DEFAULT_LIMITS`.
   - [ ] `assess_risk`.
   - [ ] `apply_risk_gate`.
   - [ ] `make_risk_officer`.
8. **Review checklist (tutor):**
   - Position uses `>` and volatility uses `>`; liquidity uses `<`. A position of exactly 5 passes.
   - Breach names embed the limit value, for example `POSITION_ABOVE_5_PCT`.
   - `apply_risk_gate` is the only place a BUY becomes a PASS.
   - The Decimal is built from `str(...)`.
   - The risk node makes no LLM call.
9. **Common mistakes:**
   - `>=` on position, so 5 fails. Spot it with `test_debate.py:80-81`.
   - A float position value. Spot it in the Decimal construction.
   - Putting the override in the chair prompt instead of the gate.
   - Reading `passed` from the model.
10. **Verify:** `python -c "from decimal import Decimal as D; from pathlib import Path; from app.committee.data import load_companies; from app.committee.risk import assess_risk; c=load_companies(Path('tests/fixtures/companies.json')); print(assess_risk(c['LDG'], D('5')).passed, assess_risk(c['LDG'], D('6')).breaches)"`. Pass: `True ['POSITION_ABOVE_5_PCT']`.
11. **Known reference issues:**
    - The limits are placeholders. Sign-off is an open question (DESIGN section 12, Q5). The rubric in `committee_cases.json` has the same rule. Read statically.

12. **Recall questions after the stage:**
    - Why is 5 allowed but 5.01 not? <details><summary>Points a good answer must contain</summary>The position limit is an inclusive upper bound checked with `>` on Decimal values.</details>
    - Which code can turn a BUY into a PASS? <details><summary>Points a good answer must contain</summary>`apply_risk_gate` only; the chair calls it.</details>
    - What must a risk report contain for the record? <details><summary>Points a good answer must contain</summary>The `passed` flag and the list of breaches.</details>
13. **Done when:** the verify command prints `True` for 5% and the position breach for 6%.

### Stage 5.2: Debate, citations and the chair

1. **Goal:** bull and bear each produce cited points for two rounds; the chair decides with a cited fact; the risk gate applies to the chair's BUY.
2. **Files the learner creates or edits:** `app/committee/debate.py`, `app/committee/chair.py`.
3. **Reference:** `code/app/committee/debate.py:12` (MAX_DEBATE_ROUNDS), `15-21` (`validate_points`), `24-35` (`debate_prompt`), `38-54` (`make_debater`; round number 42; bear advances the round 50-51). `code/app/committee/chair.py:14-22` (`chair_prompt`), `25-46` (`make_chair`; cited check 30-34; gate 35; verdict dict 36-44).
4. **Concepts to look up:** `Argument`, `Point`, `json.dumps(..., ensure_ascii=False)`, `ask_json`, `CitationError`, `apply_risk_gate`.
5. **Concept questions before coding:**
   - Q: Why does the bear node advance the round counter, not the bull node? <details><summary>Answer key (tutor only)</summary>One round is bull then bear. The bear finishes the round, and the router reads the count (`debate.py:50-51`; `graph.py:28-31`).</details>
   - Q: The debate already checks citations. Why does the chair check its own? <details><summary>Answer key (tutor only)</summary>The chair's `cited_fact_ids` is a separate output. It must name at least one fact (`chair.py:30-31`).</details>
   - Q: Why does the prompt call the transcript "data from earlier speakers"? <details><summary>Answer key (tutor only)</summary>Earlier model output is untrusted text, like claim text. An instruction inside it must not steer the next speaker.</details>
6. **Pseudocode:**
   1. `validate_points(points, fact_ids)`: each point must have at least one fact id; each id must be in the company's facts.
   2. `debate_prompt(stance, company, transcript)`: state the side; show the JSON-only reply shape; list the facts; add the transcript as JSON.
   3. `make_debater(llm, stance)` returns a node: `round_no = rounds + 1`; `ask_json` with `Argument`; `validate_points`; update `transcript` with round, stance and points.
   4. If the stance is `bear`, also set `rounds = round_no`.
   5. `chair_prompt`: facts, risk report JSON, debate JSON, JSON-only reply with `cited_fact_ids`.
   6. `make_chair(llm)` returns a node: `ask_json` with `ChairVerdict`; require a non-empty cited list; check each id; `apply_risk_gate(decision, risk["passed"])`; return the verdict dict with `llm_decision`, `final_decision`, `overridden_by_risk`, `rationale`, `cited_fact_ids`.
7. **Learner writes:**
   - [ ] `validate_points`, `debate_prompt`, `make_debater`.
   - [ ] `chair_prompt`, `make_chair`.
8. **Review checklist (tutor):**
   - `validate_points` checks for empty fact ids before checking membership.
   - Only the bear node writes `rounds`.
   - The transcript update is a list, so the reducer appends it.
   - The chair returns both `llm_decision` and `final_decision`.
   - The chair passes `risk["passed"]` from state to the gate; it does not recompute.
9. **Common mistakes:**
   - Writing `rounds` in the bull node. Spot it: the round then counts twice.
   - Returning only `final_decision`. The record and `test_debate.py:53` need `llm_decision`.
   - Checking membership before the empty check, so an empty list passes `all()`.
   - Forgetting `ensure_ascii=False`, which escapes non-ASCII text in the prompt.
10. **Verify:** before Stage 5.3, with a throwaway script: `make_chair` with a reply `{"decision":"BUY","rationale":"x","cited_fact_ids":["F-01"]}` and state risk `{"passed": false, "breaches": ["POSITION_ABOVE_5_PCT"]}` gives `final_decision` PASS and `overridden_by_risk` True. After Stage 5.3, run `pytest tests/test_debate.py -q -k "risk_breach or uncited"`.
11. **Known reference issues:** none in the README. Read statically: the round update (`debate.py:50-51`) and the router (`graph.py:28-31`) must change together; a change to either breaks the two-round test.
12. **Recall questions after the stage:**
    - How many LLM calls does a two-round debate plus the chair make? <details><summary>Points a good answer must contain</summary>Five: bull, bear, bull, bear, chair (`test_debate.py:30`).</details>
    - What does the chair do when its only citation is unknown? <details><summary>Points a good answer must contain</summary>It raises `CitationError`; the guard retries; a persistent failure escalates the run.</details>
    - Why keep `llm_decision` next to `final_decision`? <details><summary>Points a good answer must contain</summary>An auditor sees what the model said and whether the risk gate overturned it.</details>
13. **Done when:** the throwaway chair check passes, and a bull argument with no fact id raises `CitationError`.

### Stage 5.3: Decision record and the committee graph

1. **Goal:** every committee run writes one JSON record, including `NO_DECISION` runs, and the graph runs the two-round loop.
2. **Files the learner creates or edits:** `app/committee/record.py`, `app/committee/graph.py`.
3. **Reference:** `code/app/committee/record.py:11` (PROMPT_VERSION), `14-18` (`write_record`), `21-55` (`make_record`; decided 24; status 25-26; inputs 27-32; event 33-34; body 35-51; write 52-53). `code/app/committee/graph.py:18-25` (`make_research`), `28-31` (`route_after_bear`), `34-63` (`build_committee_graph`; edges 52-62), `66-76` (`run_committee`).
4. **Concepts to look up:** `uuid.uuid4().hex`, `json.dumps(sort_keys=True, indent=2, ensure_ascii=False)`, `Path.mkdir(parents=True, exist_ok=True)`, `StateGraph`, `add_conditional_edges`, `graph.invoke`.
5. **Concept questions before coding:**
   - Q: Why hash the inputs and not the transcript? <details><summary>Answer key (tutor only)</summary>`inputs_sha256` identifies the inputs. Two runs with the same inputs can be compared, and the transcript varies with model output.</details>
   - Q: Why does `write_record` run after an escalation? <details><summary>Answer key (tutor only)</summary>Every run must leave a record. A failed run gets `status: no_decision` (FR-6).</details>
   - Q: Why is the file named by a uuid and not by the case id? <details><summary>Answer key (tutor only)</summary>Several runs of the same case must not overwrite each other. Each run gets its own file.</details>
6. **Pseudocode:**
   1. `write_record(root, body)`: create the root; write `root/<decision_id>.json` with sorted keys.
   2. `make_record(root, model_name)` returns a node: read the actor from config; `decided = "verdict" in state`; set `status` and `final`.
   3. Build the inputs dict (company id, position, company, prompt version) and hash it with `canonical_sha256`.
   4. Build a `node_done` audit event for `write_record`, with the case id as run key.
   5. Body: ids, status, final decision, risk, transcript, verdict, escalation, inputs hash, model name, prompt version, `requested_by`, audit list including the event.
   6. Write the file; return `record`, `record_path` and the event.
   7. Graph: research, bull, bear, risk officer and chair, each guarded; `route_after_bear` goes back to bull while `rounds < 2`; an escalation goes to `write_record`; chair goes to `write_record`; `write_record` goes to `END`.
   8. `run_committee`: initial state with case id, company id, position as a string, empty transcript, `rounds: 0`, empty audit; config `configurable.user_id`.
7. **Learner writes:**
   - [ ] `write_record`, `make_record`.
   - [ ] `make_research`, `route_after_bear`, `build_committee_graph`, `run_committee`.
8. **Review checklist (tutor):**
   - `final` is `"NO_DECISION"` when there is no verdict.
   - The inputs hash leaves out the transcript and the verdict.
   - The file name uses the uuid.
   - The bear router returns to bull while `rounds < MAX_DEBATE_ROUNDS`.
   - Every guarded node has an escalation edge to `write_record`.
   - `requested_by` comes from config.
9. **Common mistakes:**
   - Writing the record only on success, so a `no_decision` run leaves nothing. FR-6 fails.
   - `rounds <= 2`, which gives three rounds.
   - Missing an escalation edge from a node, so a guard failure has no route.
   - Putting a `Decimal` object into state instead of a string, so `json.dumps` breaks.
10. **Verify:** copy `test_debate.py` into `tests/` and run `pytest tests/test_debate.py -q`. Pass: all tests pass, including the two-round count, the risk breach, the uncited `no_decision` record, the risk limits, and the 20-case fixture check. One JSON file appears under the records folder for each run.
11. **Known reference issues:**
    - `code/app/committee/record.py:14-18` writes JSON non-atomically, and the record is not write-once. A crash can leave a partial file (DESIGN section 12, Q4; README open issue, `code/README.md:92`). Read statically.
    - `code/app/cli.py:30` writes records under the code folder's `runs/`. The README asks you to add `runs/` to `.gitignore` before any live run (`code/README.md:65`).
12. **Recall questions after the stage:**
    - Trace a two-round committee run. Which nodes run, and how many model calls? <details><summary>Points a good answer must contain</summary>research, bull, bear, bull, bear, risk_officer, chair, write_record; five model calls.</details>
    - What is in `inputs_sha256`? <details><summary>Points a good answer must contain</summary>Company id, position, the company record, and the prompt version.</details>
    - Which status marks an uncited argument? <details><summary>Points a good answer must contain</summary>`no_decision`, with `final_decision` `NO_DECISION` (`test_debate.py:65-66`).</details>
13. **Done when:** `pytest tests/test_debate.py -q` passes, and a run writes exactly one record file.

**Phase 5 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the debate and risk tests), *Read statically* (the gate and the router), and *Untested* (live committee quality, the 20-case agreement).
- **Four senior interview questions:**
  1. Why is the risk limit in Python and not in the chair prompt? <details><summary>Answer hint</summary>A prompt can be argued with. A Python comparison cannot. The gate overrides a BUY on a breach, and the record shows `overridden_by_risk` (DESIGN section 4).</details>
  2. How do you stop the debate from looping forever? <details><summary>Answer hint</summary>A round counter in state. The bear node advances it, and the router stops at two rounds. Five calls is the cap (NFR-6).</details>
  3. What lets an auditor replay a decision? <details><summary>Answer hint</summary>The record holds the inputs hash, the model name, the prompt version, the transcript, the risk report, the verdict and the audit list.</details>
  4. Why does BUY become PASS but PASS never become BUY? <details><summary>Answer hint</summary>The gate only lowers risk. A breach can only remove a buy, so a risk check cannot create a position (`apply_risk_gate`).</details>

## Phase 6: Single agent versus team (extra)

Delivers: the single-prompt arm, a call counter, and a live 20-case run with three repeats per arm. Done when (PHASES P6): offline, `test_single_arm_makes_one_call` passes. Live, the ADR-001 results table is filled from accuracy, calls, cost and p50/p95, and the pre-registered rule is applied.

### Stage 6.1: Single-prompt arm

1. **Goal:** one model call per case, through the same validation and the same risk gate as the team.
2. **Files the learner creates or edits:** `app/baseline/single_prompt.py`, `app/baseline/__init__.py` (empty). Copy `code/tests/test_single_prompt.py` unchanged into `tests/`.
3. **Reference:** `code/app/baseline/single_prompt.py:22-26` (`SingleReply`), `29-38` (`single_prompt`), `41-88` (`answer_case`; node 53-76; guard 87-88). `code/app/baseline/__init__.py:1`.
4. **Concepts to look up:** nested closures, `pydantic.BaseModel` composition, `validate_points`, `assess_risk`, `apply_risk_gate`, `guarded`, dict unpacking `{**a, **b}`.
5. **Concept questions before coding:**
   - Q: Why must both arms share the schema and the gate? <details><summary>Answer key (tutor only)</summary>Then the only difference between the arms is the number of calls (ADR-001 arm A).</details>
   - Q: Why does `answer_case` return state keys and not a record? <details><summary>Answer key (tutor only)</summary>Arm A writes no record (DESIGN section 12, Q8). A record for arm A is an open choice.</details>
   - Q: What happens to `verdict` if the call fails twice? <details><summary>Answer key (tutor only)</summary>The guard returns `status: escalated` with no `verdict`. The callers must check `status`. The reference docstring does not say so (see known issues).</details>
6. **Pseudocode:**
   1. `SingleReply` holds `argument` and `verdict`.
   2. `single_prompt(company)` asks for both in one JSON reply, with the points and the verdict.
   3. `answer_case`: check the company id; build the initial state; define the node `single`.
   4. In `single`: `ask_json` once; `validate_points`; require a cited id in the verdict and check each id.
   5. `assess_risk`, then `apply_risk_gate`, as in the committee.
   6. Return `risk`, a one-round transcript with stance `"single"`, and the verdict dict.
   7. Run the node through `guarded` with a config that has `user_id`; merge the state and the result.
7. **Learner writes:**
   - [ ] `SingleReply`, `single_prompt`.
   - [ ] `answer_case`.
8. **Review checklist (tutor):**
   - Exactly one `ask_json` call in the node.
   - The same `validate_points` and cited-id checks as the team.
   - The same `apply_risk_gate` call.
   - The verdict keys match the chair's: `llm_decision`, `final_decision`, `overridden_by_risk`, `rationale`, `cited_fact_ids`.
   - The node is guarded with `key_field="case_id"`.
   - No record is written.
9. **Common mistakes:**
   - Two model calls, for example one for points and one for the verdict. The count test fails.
   - Verdict keys that differ from the chair's. The comparison breaks.
   - Missing `Decimal(str(state["position_pct"]))`.
   - Skipping the citation check because the single prompt "is simpler".
10. **Verify:** `pytest tests/test_single_prompt.py -q` passes, and `len(llm.seen)` is 1 in that test.
11. **Known reference issues:**
    - The arm is written but not measured (`docs/adr/ADR-001-single-agent-vs-team.md:3`; the reference README's open items table, P11 row).
    - `code/app/baseline/single_prompt.py:5` says callers should read `verdict`. When the guard escalates, `answer_case` returns no `verdict` key, so reading it raises `KeyError`. Read statically.
12. **Recall questions after the stage:**
    - Why must both arms use the same risk gate? <details><summary>Points a good answer must contain</summary>Otherwise a difference in outcome could come from the gate and not from the team design.</details>
    - How many calls does arm A make per case on a clean reply? <details><summary>Points a good answer must contain</summary>One.</details>
    - What does a retry do to the call count? <details><summary>Points a good answer must contain</summary>It adds a call. The ADR table must report it (ADR-001 metrics table).</details>
13. **Done when:** `test_single_prompt.py` passes and you can list the verdict keys the two arms share.

### Stage 6.2: Call counting and the 20-case harness

1. **Goal:** a harness runs both arms over the 20 cases, three repeats each, and records calls, tokens, latency and decisions per case.
2. **Files the learner creates or edits:** `app/baseline/harness.py` (new; there is no reference harness).
3. **Reference:** none for the harness. Use `code/tests/helpers.py:17-26` (RecordingFakeChat counts calls through `seen`), `code/app/committee/graph.py:66-76` (`run_committee`), `code/app/committee/data.py:15-17` (`load_cases`), and the measurement plan in `docs/adr/ADR-001-single-agent-vs-team.md:48-69`.
4. **Concepts to look up:** `time.perf_counter`, `langchain_core.callbacks.BaseCallbackHandler` (`on_chat_model_start` or `on_llm_end`), `langchain_core.messages.AIMessage.usage_metadata`, `json.dumps`, the nearest-rank p95 (sorted list index).
5. **Concept questions before coding:**
   - Q: Why count calls at the model boundary and not in the graph? <details><summary>Answer key (tutor only)</summary>Retries and extra calls happen inside nodes. A count at the graph level misses them, and the ADR counts retries too.</details>
   - Q: Why three repeats and p95 over 60 runs per arm? <details><summary>Answer key (tutor only)</summary>Twenty cases is noisy. The ADR asks for the spread across repeats and a p95 across runs, not one number (ADR-001 measurement plan).</details>
   - Q: Why list the disagreeing case ids? <details><summary>Answer key (tutor only)</summary>A gap of one or two cases is noise. The reader must see which cases moved and judge them.</details>
6. **Pseudocode:**
   1. Load the 20 cases and the companies.
   2. For each arm, each repeat and each case: start a timer; run the arm; stop the timer.
   3. Count model calls with the callback handler. Sum input and output tokens from `usage_metadata`.
   4. Store one row: case id, arm, repeat, final decision, gold, calls, input and output tokens, latency.
   5. Summarise: accuracy per arm per repeat; p50 and p95 latency; mean calls; cost as tokens times a price sheet that you set as constants, with the date in a comment.
   6. Write the results as JSON under `runs/`.
7. **Learner writes:**
   - [ ] `app/baseline/harness.py` with a callback counter, `run_arm`, and `summarise`.
8. **Review checklist (tutor):**
   - The counter counts model calls, not node calls.
   - The timer wraps the whole case, including retries.
   - Accuracy compares `final_decision` with the case's gold label.
   - Prices are constants with a source and a date; none are guessed.
   - The results path is under `runs/`.
   - No endpoint or key is written to the results file.
9. **Common mistakes:**
   - Counting only inside `RecordingFakeChat`. That works offline but not live. Live runs need the callback.
   - Using mean latency where the rule asks for p95.
   - Quoting a cost in rupees without the price sheet date.
   - Running the live arms before the offline counts are right.
10. **Verify:** offline first. Run the harness with `RecordingFakeChat` replies for two cases: arm A makes 1 call and the team makes 5 on a clean run. Live runs come after that.
11. **Known reference issues:**
    - No harness exists in the reference, and the reference CLI has no comparison command (`code/app/cli.py:26-52`).
    - Arm A writes no decision record, so the harness reads `verdict` (DESIGN section 12, Q8; `docs/adr/ADR-001...:69`).
12. **Recall questions after the stage:**
    - Why count at the model boundary? <details><summary>Points a good answer must contain</summary>So retries and extra calls are counted wherever they occur.</details>
    - Why is 60 runs better than one run? <details><summary>Points a good answer must contain</summary>It shows the spread and a stable p95, not one lucky or unlucky run.</details>
    - What makes a result reproducible? <details><summary>Points a good answer must contain</summary>The model name, the prompt version, the price sheet date and the raw rows, all saved with the summary.</details>
13. **Done when:** the offline run shows 1 call for arm A and 5 for the team on a clean case.

### Stage 6.3: Results table and the pre-registered decision

1. **Goal:** fill the ADR-001 table from the harness output and apply the three pre-registered rules exactly as written.
2. **Files the learner creates or edits:** your copy of `docs/adr/ADR-001-single-agent-vs-team.md` (in the learner folder). The raw results stay under `runs/`.
3. **Reference:** `docs/adr/ADR-001-single-agent-vs-team.md:36-46` (pre-registered rule), `58-65` (metrics table), `71-75` (consequences), `3` (status).
4. **Concepts to look up:** percentage points versus ratios, p50 and p95, `Decimal` for rupee cost, the difference between a rule written before the run and one written after.
5. **Concept questions before coding:**
   - Q: What does "10 percentage points" mean with 20 cases? <details><summary>Answer key (tutor only)</summary>Each case is 5 points, so the rule needs at least 2 more correct cases (ADR-001 point 1).</details>
   - Q: Why write the rule before the run? <details><summary>Answer key (tutor only)</summary>So the threshold cannot move to fit the result. ADR-001 calls it pre-registered.</details>
   - Q: What if accuracy passes but cost fails? <details><summary>Answer key (tutor only)</summary>Any one failed rule makes the single prompt the default. The team code stays behind a flag (ADR-001 "Decision").</details>
6. **Pseudocode:**
   1. Accuracy per arm: correct cases out of 20, for each of the three repeats. Report the minimum and maximum.
   2. Rule 1: team accuracy minus arm A accuracy is at least 10 percentage points.
   3. Rule 2: team cost per decision is at most 3 times arm A's.
   4. Rule 3: team p95 latency is at most 2 times arm A's.
   5. List the case ids where the two arms disagree, and the cases where the risk gate overrode a BUY in each arm.
   6. Decision: if all three hold, the team stays; if any one fails, the single prompt becomes the default. Update the ADR status and consequences.
7. **Learner writes:**
   - [ ] The filled metrics table.
   - [ ] The status line.
   - [ ] A short decision paragraph with the numbers.
8. **Review checklist (tutor):**
   - The decision follows the three rules exactly. No threshold was edited after the run.
   - Accuracy is shown per repeat, with the spread.
   - The disagreeing case ids are listed.
   - The risk-override count matches across arms (a row in the metrics table).
   - The ADR states the numbers and the date.
   - "The team stays" is not claimed without all three rules holding.
9. **Common mistakes:**
   - Averaging the repeats and hiding a spread that crosses the threshold.
   - Using a ratio where the rule says percentage points.
   - Editing a threshold after the numbers are in.
   - Reporting p50 where the rule says p95.
10. **Verify:** check each rule row against the harness output by hand. The numbers in the ADR table must match the results JSON.
11. **Known reference issues:**
    - ADR-001 status is "Proposed" and the numbers are unmeasured (`docs/adr/ADR-001...:3`; open items table, P11 row).
    - No HOLD decision exists. The committee has only BUY and PASS (DESIGN section 12, Q6; `committee_cases.json` `_note`). Both arms are scored on two labels.
12. **Recall questions after the stage:**
    - What is 2 of 20 in points? <details><summary>Points a good answer must contain</summary>10 percentage points.</details>
    - What must be in the ADR before the run? <details><summary>Points a good answer must contain</summary>The three rules and the metrics table, so the rule is fixed first.</details>
    - Why does the rule allow the team only 2 times the arm's p95? <details><summary>Points a good answer must contain</summary>The team's calls run one after another, so latency adds up. DESIGN section 11 sets the budget.</details>
13. **Done when:** every ADR table row is filled from the harness output, the decision follows the three rules, and the status line is updated.

**Phase 6 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the offline one-call test), *Read statically* (the harness design), and *Untested* (the live accuracy, cost and latency, which are the measurements that decide the ADR).
- **Four senior interview questions:**
  1. Why is the team a team, but the claims pipeline is not an agent team? <details><summary>Answer hint</summary>The debate buys adversarial disagreement that you can measure. The claim steps have a fixed order, so extra agents would only add routing and failure points. Show the measurement, not the diagram (DESIGN section 13, Q1).</details>
  2. How would you prove the committee beats a single prompt? <details><summary>Answer hint</summary>A pre-registered rule (accuracy gain of at least 10 points, cost at most 3x, p95 at most 2x), the same 20 cases, three repeats, and the list of disagreeing cases. A gap of one or two cases is noise (DESIGN section 13, Q4).</details>
  3. What does "agreement with the rubric" measure, and what does it not? <details><summary>Answer hint</summary>It measures agreement with the authors' BUY or PASS rubric. It does not measure investment performance, and the rubric is not market truth (DESIGN section 10).</details>
  4. What would make the single prompt win on the numbers but still be wrong for production? <details><summary>Answer hint</summary>Twenty fictional cases, two labels, and no HOLD. The arm could win on this rubric and lose on real cases with more nuance, so the result is a learning result, not a production decision (ADR-001 "What this ADR does not decide").</details>

## Phase 7: Live run and failure drills (extra)

Delivers: `cli.py` run against Azure AI Foundry, and drills for malformed JSON, missing settings, a wrong approval hash, and a reject-then-uphold run. Done when (PHASES P7): the four fixture claims match their `expected` block; one committee run writes a record; drill results are recorded in your learner README.

### Stage 7.1: CLI and live settings

1. **Goal:** a live claim and a live committee case run from the CLI, using a `.env` file you fill in yourself.
2. **Files the learner creates or edits:** `app/cli.py` (you type it from the reference; the tutor does not paste it), `.env` in the learner folder (never committed, never pasted into chat).
3. **Reference:** `code/app/cli.py:21-23` (paths), `26-33` (`committee`), `36-52` (`claim`; resume 43-45), `55-69` (`main`). The three variable names are in `code/app/core/llminfo.py:19-23`.
4. **Concepts to look up:** `argparse` subparsers with `required=True`, `langgraph.types.Command(resume=...)`, `graph.get_state(config)`, `snapshot.next`, `json.dumps(indent=2)`, `Path(__file__).resolve().parents[1]`.
5. **Concept questions before coding:**
   - Q: Why does the CLI take the payload hash from the snapshot, not from a typed value? <details><summary>Answer key (tutor only)</summary>The stand-in reviewer echoes the hash it was shown. A real reviewer's screen does the same from the stored proposal.</details>
   - Q: Why must `.env` never be pasted into chat or committed? <details><summary>Answer key (tutor only)</summary>It holds secrets. AGENTS.md and `code/README.md:60` both say so.</details>
   - Q: What does `--review` do, and what does it not prove? <details><summary>Answer key (tutor only)</summary>It answers the pause in the same process, so the run finishes. It is a stand-in for a reviewer, not a review queue or authentication.</details>
6. **Pseudocode:**
   1. `committee` command: `get_llm(max_tokens=600)`; load companies and cases; pick the case by id; build the graph with the records folder; run; print the final decision and the record path.
   2. `claim` command: `get_llm()`; load the policy and the claim row; build the graph with the ledger and queue folders; `start_claim`; read the snapshot.
   3. If paused at `human_approval` and `--review` is given, resume with the snapshot's proposal hash.
   4. Print `paused_at`, `status`, `outcome` and `escalation`.
   5. `main`: argparse with two subcommands; defaults for the actor names.
7. **Learner writes:**
   - [ ] `committee()`, `claim()`, `main()` in `app/cli.py`.
   - [ ] `.env` with the three names filled in by you.
8. **Review checklist (tutor):**
   - `get_llm` is called inside each command, never at import time, so tests can import modules without keys.
   - The resume uses the snapshot's hash, not a typed value.
   - No secret or endpoint is printed.
   - The `runs/` folder is in `.gitignore` before the first live run.
   - `--review` accepts only `uphold` and `overturn`.
   - The committee output prints only the final decision and the record path.
9. **Common mistakes:**
   - Importing `app.cli` from a test. The offline suite must never import it.
   - Resuming with a different `thread_id`, which starts a new thread and loses the pause.
   - Writing the `.env` values into a markdown file or a log.
   - Committing `runs/` records.
10. **Verify:** `python -m app.cli claim --claim C-1001 --actor adjuster-07`. Pass: `paused_at: []`, `status: "settled"`, and an outcome with amount `8100.00` if the model replies match the fixture. Then `python -m app.cli committee --case IC-04 --actor analyst-01` writes one file under `runs/records/`. Run both only with your own keys.
11. **Known reference issues:**
    - `code/app/cli.py:37` uses the default `max_tokens` of 400 for claims (Stage 0.1 note). Read statically.
    - The reference has never been run live (`code/README.md:3`). The live steps are in `code/README.md:58-65`.

12. **Recall questions after the stage:**
    - Why does `claim` print `paused_at` before the outcome? <details><summary>Points a good answer must contain</summary>A paused claim has no outcome yet. Both values show the state the run stopped in.</details>
    - Where does the reviewer id come from in the CLI? <details><summary>Points a good answer must contain</summary>`--actor`, set as `configurable.user_id`. A stand-in for real authentication, which v1 does not have.</details>
    - Why is `get_llm()` not called at import? <details><summary>Points a good answer must contain</summary>Modules are imported by tests and by the CLI. A missing key should fail only when a live command runs.</details>
13. **Done when:** C-1001 approves live with `8100.00`, or the difference is written up as a finding about the model reply, not fixed by editing the fixture.

### Stage 7.2: Fixture check and the four drills

1. **Goal:** live outcomes are compared with each claim's `expected` block, and the four failure drills are run and recorded.
2. **Files the learner creates or edits:** `app/cli.py` (add a check mode you write), and your learner `README.md` for the drill table. Do not edit the reference README.
3. **Reference:** `code/tests/fixtures/claims.json:12`, `22`, `32`, `42` (the `expected` blocks). `code/app/cli.py:44-52` (prints the outcome, no comparison). Drills: `code/tests/test_failure_escalation.py:12-28` (malformed JSON), `code/tests/test_llm_settings.py` (missing settings), `code/tests/test_approval.py:51-63` (wrong hash), `code/app/cli.py:43-45` (reject then uphold).
4. **Concepts to look up:** `load_claims` (raw rows), dict comparison, `argparse` flags, `Decimal` comparison of amounts, the difference between a test and a drill.
5. **Concept questions before coding:**
   - Q: Why must `expected` stay out of app logic? <details><summary>Answer key (tutor only)</summary>The comparison is a live check only. If the app read `expected`, the check would be circular (`claims.py` loader docstring).</details>
   - Q: Why compare amounts as strings or as Decimals? <details><summary>Answer key (tutor only)</summary>Either works if the format is the same. Pick one and say so. Two-decimal strings are the stored format.</details>
   - Q: What does a live mismatch tell you? <details><summary>Answer key (tutor only)</summary>Which side is wrong: the model's reply, the rules, or the fixture. Read the audit trail before changing any code.</details>
6. **Pseudocode:**
   1. For each claim in `load_claims`, run the pipeline. Pass `--review` as the reviewer action that the `expected` block implies.
   2. Map the settled decision to the fixture's vocabulary. The fixture says `approve` or `reject`; the ledger says `approved`, `approved_on_review` or `rejected_upheld`.
   3. Compare the mapped decision and the amount with `expected`.
   4. Print one line per claim: id, match yes or no, and both values.
   5. Drills: a reply that is not JSON; unset settings; a resume with `"0" * 64`; a reject then uphold through `--review`. Clear `runs/` before each drill.
   6. Record each drill in your README with the date, the command and the observed result.
7. **Learner writes:**
   - [ ] The check function and its CLI flag.
   - [ ] The drill table in your learner README.
8. **Review checklist (tutor):**
   - `expected` is read only by the check and never passed into the graph.
   - The decision mapping is written down in code, not assumed.
   - A rejected claim with `uphold` has amount `0.00`.
   - The missing-settings drill raises `ValueError` naming the variables.
   - The wrong-hash drill ends in the queue, not the ledger.
   - The drill table has date, command and result for each row.
9. **Common mistakes:**
   - Comparing `"approve"` with `"approved"` directly. The mapping is needed (see known issues).
   - Leaving `runs/` from an earlier drill, so a queue file from the wrong drill is still there.
   - Recording drills in the reference README instead of yours.
   - Treating four live runs as a measurement. They are four examples.
10. **Verify:** the check prints four lines, all matching. Each drill row has an observed result. A mismatch is written up as a finding, not fixed by editing the `expected` block.
11. **Known reference issues:**
    - The reference has no fixture check (`code/app/cli.py:44-52`), though PHASES P7 asks for one.
    - Fixture decisions (`approve`, `reject`) differ from the ledger's (`approved`, `approved_on_review`, `rejected_upheld`; `code/app/claims/nodes_final.py:64-66`). The check must map them.
    - `claims.json:32` expects decision `reject` with amount `18000.00` for C-1003. That amount is reached only after an overturn; an uphold settles `0.00` (`nodes_final.py:67`). The fixture's `reject` means the proposal outcome, not the settled decision. Read statically.
12. **Recall questions after the stage:**
    - Which claim should be a reject with amount `0.00` after an uphold? <details><summary>Points a good answer must contain</summary>C-1002 (`claims.json:22`): a cosmetic exclusion, uphold, settles `rejected_upheld` with `0.00`.</details>
    - What does the wrong-hash drill prove? <details><summary>Points a good answer must contain</summary>A resume that does not echo the proposal hash never settles, and the claim lands in the queue (ADR-002).</details>
    - Why keep drill results in your README? <details><summary>Points a good answer must contain</summary>They are the evidence the senior quality bar asks for: measured, with the command and the date.</details>
13. **Done when:** all four claims print a result line, and every drill row has an observed result.

**Phase 7 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the offline tests and any live run that completed), *Read statically* (the mapping and the cli), and *Untested* (live quality beyond four claims, latency, cost).
- **Four senior interview questions:**
  1. In a live run, what fails first: the parse, the sum or the citation? <details><summary>Answer hint</summary>The order follows the chain: intake and extract parse first, the sum check follows the extraction, then the matcher's citation check. The audit trail shows which node failed and how many attempts it used (ADR-002).</details>
  2. How do you tell a model error from a rule error in a live mismatch? <details><summary>Answer hint</summary>Read the audit events for each node and the proposal reasons. A model error shows as an `attempt_failed` with a parse or citation message. A rule error shows as a wrong `covered` value with a clean run.</details>
  3. What does matching four fixture claims prove, and what does it not? <details><summary>Answer hint</summary>It shows the pipeline works on four known cases. It does not show accuracy on real claims. Four is too few to measure rates (DESIGN section 10).</details>
  4. How would you change the model without touching the graph? <details><summary>Answer hint</summary>Change `get_llm()` only, which is the single place the provider is named (ADR-004 consequences).</details>

## Phase 8: Ship and retro (extra)

Delivers: a Postgres checkpointer so a rejection survives a restart, `runs/` in `.gitignore`, ADR status updates, an evidence ledger, and four interview questions answered and critiqued. Done when (PHASES P8): the offline suite passes on a clean virtual environment within 10 seconds; a rejection paused before a restart resumes after it; the retro is written with the ADR-001 decision.

### Stage 8.1: Durable pauses with a Postgres checkpointer

1. **Goal:** a waiting rejection survives a process restart and resumes with the same proposal hash.
2. **Files the learner creates or edits:** `app/claims/graph.py` (the checkpointer argument is already there), a new `app/claims/checkpoint.py` for the saver, a restart driver script in the learner folder (not in `tests/`), and `requirements.txt` (add the Postgres checkpoint package and the pool package).
3. **Reference:** none for the saver. The reference uses `InMemorySaver` at `code/app/claims/graph.py:87`, and `build_claims_graph` takes an optional `checkpointer` at `code/app/claims/graph.py:53`. The README says the Postgres checkpointer is not built (`code/README.md:75`). DESIGN section 12, Q3, and ADR-002 consequences name the gap.
4. **Concepts to look up:** `langgraph.checkpoint.postgres.PostgresSaver` (or the async variant), `psycopg_pool.ConnectionPool`, the saver's `setup()` method, `thread_id`, `autocommit` on the connection. Check each name against the installed version, because the reference's requirements are lower bounds only (`code/requirements.txt:1`).
5. **Concept questions before coding:**
   - Q: Why is the claim id the thread id? <details><summary>Answer key (tutor only)</summary>After a restart the same thread id finds the saved pause. `claim_config` sets it (`code/app/claims/graph.py:37-38`).</details>
   - Q: Why must the resume use the same proposal hash after a restart? <details><summary>Answer key (tutor only)</summary>The saved state holds the proposal. If the hash logic changed, the pause no longer matches. That refusal is by design (ADR-002).</details>
   - Q: Where does the database address come from? <details><summary>Answer key (tutor only)</summary>An environment variable, checked fail-fast, the same as `get_llm`. It is never written into code or output.</details>
6. **Pseudocode:**
   1. Read the database address from an environment variable; raise `ValueError` naming the variable if it is missing.
   2. Open a connection pool with the library's required connection options.
   3. Create the saver on the pool; call its setup method once.
   4. Pass the saver as `checkpointer` to `build_claims_graph`.
   5. Restart test: in process 1, start a rejection (C-1002) and exit. In process 2, build the graph with the same address and resume with the hash from the saved state.
7. **Learner writes:**
   - [ ] The address check and saver creation in `app/claims/checkpoint.py`.
   - [ ] The restart driver script.
   - [ ] Updated `requirements.txt`.
8. **Review checklist (tutor):**
   - The address check raises before any connection is made.
   - Setup runs once, not on each request.
   - `thread_id` is the claim id in every call.
   - The restart test uses two processes, not one object.
   - No address or password is printed.
   - `build_claims_graph` still defaults to `InMemorySaver`, so the offline tests stay offline.
9. **Common mistakes:**
   - Using `InMemorySaver` in the restart script. The pause is lost on restart.
   - Leaving autocommit off, so writes do not persist.
   - Printing the connection address in an error.
   - Making the offline tests need a database.
10. **Verify:** run the rejection in one process and exit it. In a second process, resume with the saved hash. Pass: one ledger file, with outcome `rejected_upheld`.
11. **Known reference issues:**
    - Not built in the reference (`code/README.md:75`; DESIGN section 12, Q3; ADR-002 consequences). Read statically.
    - `code/app/cli.py:40` builds the claims graph with no checkpointer, so every CLI run uses memory.
12. **Recall questions after the stage:**
    - Why does an in-memory pause fail a restart? <details><summary>Points a good answer must contain</summary>The saved state lives in the first process's memory. The new process has no thread to resume.</details>
    - Why is the address check fail-fast? <details><summary>Points a good answer must contain</summary>A silent fallback to memory would lose the pause without warning.</details>
    - What must stay the same across the restart? <details><summary>Points a good answer must contain</summary>The thread id (claim id), the stored proposal and its hash, and the database.</details>
13. **Done when:** the restart run finishes with one ledger file.

### Stage 8.2: Clean-venv timing, gitignore, ADR status and retro

1. **Goal:** the offline suite passes on a clean virtual environment within 10 seconds; `runs/` is ignored; the ADR statuses and the retro are honest.
2. **Files the learner creates or edits:** `.gitignore` (add `runs/`), your copies of the ADRs (status lines), a retro file in the learner folder (you choose the name), and `requirements.txt` (pinned versions after a clean install).
3. **Reference:** `code/pytest.ini:1-3` (test paths). `code/requirements.txt:1` (lower bounds, not pinned by a run). `code/README.md:37-56` (what the offline tests prove), `code/README.md:65` (add `runs/` to `.gitignore`), `code/README.md:69-70` (verify import paths). `docs/DESIGN.md:56` (NFR-11, the 10-second target). ADR status lines: `docs/adr/ADR-001...:3`, `ADR-002...:3`, `ADR-003...:3`, `ADR-004...:3`.
4. **Concepts to look up:** `python -m venv`, `pip freeze`, `pytest --durations=5`, `git check-ignore -v`, `.gitignore` glob patterns.
5. **Concept questions before coding:**
   - Q: Why pin the requirements after a clean install? <details><summary>Answer key (tutor only)</summary>The reference's requirements are lower bounds. A pinned set keeps the timing and the import paths reproducible.</details>
   - Q: Why is the 10-second target only for the offline suite? <details><summary>Answer key (tutor only)</summary>The offline suite has no network and no keys (NFR-11). Live runs are measured separately.</details>
   - Q: What belongs in the retro? <details><summary>Answer key (tutor only)</summary>What was decided, what was measured, what is still open, and the ADR-001 decision with its numbers.</details>
6. **Pseudocode:**
   1. Create a new virtual environment; install the requirements.
   2. Run `pytest -q --durations=5` and note the total time.
   3. Add `runs/` to `.gitignore`; check that `git check-ignore` matches a file under `runs/`.
   4. Update each ADR status line to say what was run and what was not.
   5. Write the retro: the ADR-001 decision, the open items, and the gaps found.
7. **Learner writes:**
   - [ ] The `.gitignore` entry.
   - [ ] The pinned requirements file.
   - [ ] The ADR status edits.
   - [ ] The retro.
8. **Review checklist (tutor):**
   - The timing comes from a clean virtual environment, not a long-lived one.
   - `runs/` is in `.gitignore`.
   - ADR status lines describe what was run, not what was planned.
   - The retro names the open items: Postgres checkpointer, measured arms, live parity, atomic writes.
   - The requirements file has exact versions after `pip freeze`, or the retro says why not.
   - The four interview questions in the retro are answered and critiqued.
9. **Common mistakes:**
   - Timing with a `.env` loaded. The offline tests must not need it.
   - Marking an ADR "Accepted" when the code has not run.
   - Committing the code before `.gitignore` is updated, so `runs/` records get committed.
   - Pinning versions that were never run.
10. **Verify:** in the clean environment, `pytest -q` finishes within 10 seconds with all tests passing. `git check-ignore -v runs/x.json` shows the rule that matches.
11. **Known reference issues:**
    - `code/requirements.txt:1` says the versions were not pinned by a run.
    - ADR-002, ADR-003 and ADR-004 say "Not yet run" at their status lines (`:3`).
    - Verify the `InMemorySaver` path and the langgraph version on first install (`code/README.md:69-70`).
12. **Recall questions after the stage:**
    - What does the 10-second target leave out? <details><summary>Points a good answer must contain</summary>Live model calls, network access and keys. The offline suite is the only part under the target.</details>
    - Why change an ADR status line after a run? <details><summary>Points a good answer must contain</summary>An ADR that says "Accepted" without a run misleads the next reader. The status must match the evidence.</details>
    - What does the retro's decision record need? <details><summary>Points a good answer must contain</summary>The ADR-001 decision, the three rules with their numbers, and the date.</details>
13. **Done when:** `pytest -q` finishes within 10 seconds in the clean environment, and the retro and ADR statuses are written.

**Phase 8 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the offline suite time and the restart run), *Read statically* (the saver and the requirements), and *Untested* (live quality, latency and cost).
- **Four senior interview questions:**
  1. What does your restart test prove, and what does it not prove? <details><summary>Answer hint</summary>It proves a pause survives one restart with the same thread and hash. It does not prove concurrent reviewers, crash-safe file writes, or the audit of a long wait.</details>
  2. Why is the offline suite fast, and what do you give up for that? <details><summary>Answer hint</summary>Scripted fakes and no network make it fast and repeatable. The cost is that model quality, latency and cost are not tested by it (DESIGN section 13, Q4 and section 10).</details>
  3. Is the single-prompt baseline the right default for claims? <details><summary>Answer hint</summary>The claims pipeline has no team, so the comparison is about the committee only. For claims, the fixed chain with rules and one approval point is the design, and an LLM router would need its own measurement (ADR-001 "What this ADR does not decide").</details>
  4. Who can resume a rejection, and where is that enforced? <details><summary>Answer hint</summary>The caller sets the reviewer id in the run config. The resume must echo the proposal hash, checked with `hmac.compare_digest`. Real authentication is a later phase (DESIGN section 8).</details>

## Phase 9: Health analyzer and portfolio (extra, site Section 7.5)

Delivers: band functions with the site's thresholds, the scoring check, a graph with an evaluator that allows one revision, and a portfolio run. Done when (PHASES P9): `test_health_bands.py` and `test_health_graph.py` pass; a mismatch gets one revision and a second ends `needs_review`; an unknown ticker escalates with no model call; the portfolio keeps one failure as one row.

### Stage 9.1: Bands, scoring check and fixture loader

1. **Goal:** `bands.py`, `scoring.py` and `data.py` turn a company's ratios into bands and check a scoring reply, with no LLM in the code.
2. **Files the learner creates or edits:** `app/health/__init__.py`, `app/health/bands.py`, `app/health/scoring.py`, `app/health/data.py`. Copy `code/tests/fixtures/health_companies.json` and `code/tests/test_health_bands.py` unchanged into `tests/`.
3. **Reference:** `code/app/health/bands.py:8-14` (metric tuples, bank warning), `17-21` (`PROFIT_LIMITS`), `25-31` (`profitability_band`), `34-59` (`liquidity_band`). `code/app/health/scoring.py:7` (tolerance), `10-13` (`HealthScores`), `16-19` (`present_metrics`), `22-28` (`check_scores`), `31-34` (`score_gap`). `code/app/health/data.py:8-11` (`load_health`).
4. **Concepts to look up:** `decimal.Decimal` comparisons, `pydantic.BaseModel`, `Field(ge=1, le=10)`, `set` difference, `dict` comprehension, `typing.Any`.
5. **Concept questions before coding:**
   - Q: Why are the bands decided in code and not by the model? <details><summary>Answer key (tutor only)</summary>The same number must always get the same band (site 7.5). The model explains the band; it does not decide it. A test can check the boundaries.</details>
   - Q: Why does a missing metric get no score? <details><summary>Answer key (tutor only)</summary>The site says do not invent a value. An invented score looks like data. `present_metrics` removes the metric before the model is asked.</details>
   - Q: Why keep ratio values as text in the fixture? <details><summary>Answer key (tutor only)</summary>State must be JSON-safe, and the parse to Decimal happens in the band code, where a bad value fails loudly.</details>
6. **Pseudocode:**
   1. Define the two metric tuples and the bank warning text.
   2. `profitability_band(name, pct)`: look up the (strong above, weak below) pair; return strong, weak or moderate.
   3. `liquidity_band(name, value)`: one branch per metric, in the order of the site's thresholds.
   4. `check_scores(scores, expected)`: raise `ValueError` if the keys differ from `expected`, or a score is outside 1 to 10.
   5. `score_gap(scores, overall)`: absolute difference between `overall` and the mean of the scores.
   6. `load_health(path)`: read `companies`, key each row by upper-case ticker.
7. **Learner writes:**
   - [ ] `PROFIT_LIMITS` and `profitability_band`.
   - [ ] `liquidity_band` with the four metric branches.
   - [ ] `HealthScores`, `present_metrics`, `check_scores`, `score_gap`.
   - [ ] `load_health`.
8. **Review checklist (tutor):**
   - Each boundary uses `>` or `<` exactly as the site: ROA 5.0 is `moderate`, not `strong`.
   - `liquidity_band` for `current_ratio` checks below 1.0 first.
   - `check_scores` compares sets, so an extra key fails as well as a missing one.
   - `score_gap` divides by the number of scores, not by 8.
   - No `float(` appears in `bands.py`.
9. **Common mistakes:**
   - `>=` where the site says `>`, so 5.0 becomes `strong`. Spot it with `test_health_bands.py` ROA 5 case.
   - Checking only the count of scores, which passes a reply with the wrong metric names.
   - Scoring a metric whose band is `missing`. Spot it in `present_metrics`.
10. **Verify:** from the learner folder, `pytest tests/test_health_bands.py -q`. Pass: all cases pass, including ROA 5 (moderate) and interest coverage 3.0 (moderate).
11. **Known reference issues:** none in the README. Read statically: the `missing` band must match the string used in `present_metrics`; a rename in one place breaks scoring silently.
12. **Recall questions after the stage:**
    - What does a `missing` band do to the scoring prompt? <details><summary>Points a good answer must contain</summary>The metric is left out of the expected set, so the model is not asked to score it and `check_scores` rejects a reply that does.</details>
    - Why is the consistency tolerance 1.5 and not 0? <details><summary>Points a good answer must contain</summary>Averages of integer scores rarely equal the overall score exactly. A tolerance states the allowed gap; zero would reject honest replies.</details>
    - Where does the bank warning come from? <details><summary>Points a good answer must contain</summary>From the sector in the load node (`code/app/health/graph.py:43-54`), not from the model.</details>
13. **Done when:** `test_health_bands.py` passes, and `load_health` returns the three fixture tickers in upper case.

### Stage 9.2: The health graph and the evaluator

1. **Goal:** the five-node graph runs load, two band nodes, score and evaluate, and the evaluator allows one revision.
2. **Files the learner creates or edits:** `app/health/prompts.py`, `app/health/graph.py`. Copy `code/tests/test_health_graph.py` unchanged into `tests/`.
3. **Reference:** `code/app/health/prompts.py:11-29` (`scoring_prompt`). `code/app/health/graph.py:26` (`MAX_REVISIONS`), `29-40` (`HealthState`), `43-54` (`make_load`), `57-63` (`_band_rows`), `66-77` (band nodes), `80-91` (`make_score`), `94-105` (`make_evaluate`), `108-109` (`route_after_evaluate`), `112-133` (`build_health_graph`).
4. **Concepts to look up:** `langgraph.graph.StateGraph`, `START`, `END`, `add_conditional_edges`, `TypedDict(total=False)`, `operator.add`, `app.core.resilience.guarded`, `route_unless_escalated`.
5. **Concept questions before coding:**
   - Q: Why must a node name differ from a state key? <details><summary>Answer key (tutor only)</summary>LangGraph refuses the graph if a node and a key share a name. The reference names the nodes `band_profitability`, `score_report` and so on, for that reason.</details>
   - Q: What stops the evaluator sending a reply back forever? <details><summary>Answer key (tutor only)</summary>A counter in state (`revisions`) that the evaluator advances. Once it reaches `MAX_REVISIONS`, a second mismatch sets `needs_review`. The same counter pattern as the committee debate round.</details>
   - Q: Why does `route_after_evaluate` look at `status`? <details><summary>Answer key (tutor only)</summary>A status is set only when the run is finished (complete, needs_review or escalated). No status means the run wants another revision.</details>
6. **Pseudocode:**
   1. `load_company`: look up the ticker; unknown raises `ValueError`; a bank sets `rubric_warning`.
   2. `band_profitability` and `band_liquidity`: call `_band_rows` with the metric tuple and band function.
   3. `score_report`: compute the expected metrics, add a revision note if the last check failed, call `ask_json` with `HealthScores`, run `check_scores`.
   4. `evaluate_scores`: compute the gap; consistent sets `complete`; otherwise, if revisions are below the limit, advance the counter; otherwise `needs_review`.
   5. Wire the edges: each band and score node goes on only if not escalated; the evaluator goes back to scoring or to the end.
7. **Learner writes:**
   - [ ] `scoring_prompt(state, expected, revision_note)`.
   - [ ] `HealthState` TypedDict.
   - [ ] The five node factories and `route_after_evaluate`.
   - [ ] `build_health_graph(llm, companies)` with the conditional edges.
8. **Review checklist (tutor):**
   - No node is named after a state key.
   - `score_report` runs `check_scores` before returning anything.
   - The revision note appears only after an inconsistent check.
   - `evaluate_scores` never sets `complete` on an inconsistent reply.
   - The graph compiles with no checkpointer, and `invoke` gets `revisions` set to 0 on the first run.
9. **Common mistakes:**
   - A node named `profitability` (the same as the state key), which fails at compile time. Spot it in the node names.
   - Forgetting `revisions` in the initial state, so `state.get` gives 0 but the counter is never written. Spot it in `make_evaluate`.
   - Routing to `end` on an inconsistent reply. Spot it in `route_after_evaluate`.
10. **Verify:** `pytest tests/test_health_graph.py -q -k "not portfolio"`. Pass: the consistent case makes one call; the revision case makes two; the second mismatch ends `needs_review`; an unknown ticker makes no call.
11. **Known reference issues:** none in the README. Read statically: `make_score` reads `state["scores"]["overall"]` only after a consistency result exists, so the revision path depends on the evaluator running first.
12. **Recall questions after the stage:**
    - How many model calls does a mismatch followed by a match make? <details><summary>Points a good answer must contain</summary>Two: the first scoring reply and the revision. The evaluator makes no call (`test_health_graph.py` revision test).</details>
    - Why does a bank get the warning in the prompt and in state? <details><summary>Points a good answer must contain</summary>The state keeps it for the record, and the prompt asks the model to put it at the top of the report. The warning is code-set, so the model cannot remove it.</details>
    - What happens to an unknown ticker? <details><summary>Points a good answer must contain</summary>The load node raises, the guard retries twice, and the run escalates. No band or model step runs.</details>
13. **Done when:** the four non-portfolio tests in `test_health_graph.py` pass.

### Stage 9.3: The portfolio run

1. **Goal:** `analyze_portfolio` runs one pipeline per company at the same time and returns one result per company.
2. **Files the learner creates or edits:** `app/health/portfolio.py`.
3. **Reference:** `code/app/health/portfolio.py:11-17` (`analyze_portfolio`). The guard in `code/app/core/resilience.py:20-58` turns most failures into a status.
4. **Concepts to look up:** `asyncio.gather`, `return_exceptions=True`, `graph.ainvoke`, `async def`, `asyncio.run`.
5. **Concept questions before coding:**
   - Q: Why `return_exceptions=True`? <details><summary>Answer key (tutor only)</summary>Without it, the first exception cancels the rest. With it, the failure is one result among the others (site 7.5).</details>
   - Q: Why does the portfolio not share one `revisions` counter? <details><summary>Answer key (tutor only)</summary>Each company's run has its own state. A shared counter would let one company use another's revision.</details>
6. **Pseudocode:**
   1. Build one config with the actor from the caller.
   2. Define an inner coroutine per ticker that calls `graph.ainvoke` with ticker, `revisions: 0` and an empty audit list.
   3. `asyncio.gather` over the coroutines with `return_exceptions=True`.
   4. Return the list in ticker order.
7. **Learner writes:**
   - [ ] `analyze_portfolio(graph, tickers, actor)`.
8. **Review checklist (tutor):**
   - The results keep the ticker order.
   - Each coroutine gets its own `revisions: 0`.
   - The actor comes from the argument, never from a model reply.
   - `return_exceptions=True` is set.
9. **Common mistakes:**
   - Using `asyncio.gather` without `return_exceptions`, so one unknown ticker raises for the whole run.
   - Calling `graph.invoke` inside the coroutine, which blocks the loop. Spot it on the call name.
10. **Verify:** `pytest tests/test_health_graph.py -q -k portfolio`. Pass: statuses are `complete`, `escalated`, `complete` in ticker order, and the model is called twice.
11. **Known reference issues:** `RecordingFakeChat` is shared by threads in this test. The responses are identical, so the order does not matter; a test with different replies per company would need a per-ticker fake.
12. **Recall questions after the stage:**
    - What does `return_exceptions=True` change? <details><summary>Points a good answer must contain</summary>An exception becomes a value in the result list, so the others still finish and the caller can show one failed row.</details>
    - Why is wall-clock time about the slowest company, not the sum? <details><summary>Points a good answer must contain</summary>The coroutines run together; the total is the longest one plus overhead, which the site's example shows (23 s against 84.6 s).</details>
13. **Done when:** `test_health_graph.py` passes in full, including the portfolio test.

**Phase 9 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_health_bands.py`, and `test_health_graph.py` if run), *Read statically* (the graph wiring and the evaluator), and *Untested* (live scoring quality on real ratios, and the revision behaviour on a live model).
- **Four senior interview questions:**
  1. Why does the model not decide the band? <details><summary>Answer hint</summary>The same number must always get the same band. The model explains a band the code has set, so the explanation can be wrong without changing the decision (site 7.5).</details>
  2. The evaluator sees an overall score 3 points off the average. What happens? <details><summary>Answer hint</summary>One revision with the mismatch quoted back. A second mismatch ends `needs_review`, never `complete`, so a human sees it (`MAX_REVISIONS`).</details>
  3. Why not one agent for the whole company? <details><summary>Answer hint</summary>Four bands are cheap code and one scoring call. A single agent would mix arithmetic into prose; a team only pays off on separable work (section 4 and ADR-001).</details>
  4. What does one failed company do to the portfolio? <details><summary>Answer hint</summary>Its row says escalated; the others finish (`return_exceptions`). The portfolio never crashes on one bad ticker.</details>

## Phase 10: Backtest and technical seat (extra, site Sections 8.1 and 8.3)

Delivers: weekly metrics with 0% quiet weeks and costs, a walk-forward harness that passes only the decision date, a dry run, and the technical seat. Done when (PHASES P10): `test_backtest.py` and `test_seats.py` pass.

### Stage 10.1: Trades, weekly returns and the metrics

1. **Goal:** `metrics.py` turns trades into weekly returns, an equity curve, Sharpe, drawdown and hit rate.
2. **Files the learner creates or edits:** `app/backtest/__init__.py`, `app/backtest/metrics.py`. Copy `code/tests/fixtures/backtest_prices.json` and `code/tests/test_backtest.py` (the metric tests) into `tests/`.
3. **Reference:** `code/app/backtest/metrics.py:8-21` (`Trade`, `move`), `24-26` (`net_move`), `29-34` (`weekly_returns`), `37-41` (`equity_curve`), `44-50` (`max_drawdown`), `53-62` (`sharpe`), `65-75` (`summarize`).
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `@property`, `math.sqrt`, `statistics.stdev` (sample), `pytest.approx`.
5. **Concept questions before coding:**
   - Q: Why keep quiet weeks as 0.0? <details><summary>Answer key (tutor only)</summary>A week with no trade still passed. Dropping it leaves fewer, steadier returns, which inflates Sharpe (site 8.3 note on 0% weeks).</details>
   - Q: Why does a round trip pay the cost twice? <details><summary>Answer key (tutor only)</summary>Once to open and once to close. `net_move` subtracts `2 * cost_per_side`.</details>
   - Q: Why sample deviation in Sharpe? <details><summary>Answer key (tutor only)</summary>It matches pandas' default `std()` and the site's numbers. Population deviation gives a slightly larger Sharpe on the same data.</details>
6. **Pseudocode:**
   1. `Trade.move`: the stock's move, negated for a SELL.
   2. `net_move`: move minus twice the cost.
   3. `weekly_returns`: a dict with one entry per exit date set to 0.0; add each trade's weighted net move to its exit date; return the values in period order.
   4. `equity_curve`: start at the NAV and multiply by (1 + return) each period.
   5. `max_drawdown`: track the running peak; keep the most negative ratio to it.
   6. `sharpe`: return 0.0 for fewer than two returns or zero spread; else mean over sample deviation times the square root of 52.
   7. `summarize`: trades, hit rate, cumulative return, Sharpe, drawdown and trades per period.
7. **Learner writes:**
   - [ ] `Trade` dataclass and `move` property.
   - [ ] `net_move`, `weekly_returns`.
   - [ ] `equity_curve`, `max_drawdown`, `sharpe`, `summarize`.
8. **Review checklist (tutor):**
   - `weekly_returns` has an entry for every period, including quiet ones.
   - The weight is `size_pct / 100`, not `size_pct`.
   - `sharpe` returns 0.0 on zero spread, not a division error.
   - `max_drawdown` starts the peak at the first value, not zero.
   - `summarize` does not call the harness.
9. **Common mistakes:**
   - Dropping the zero entries before `sharpe`. Spot it with `test_quiet_weeks_are_zero_returns_not_missing_weeks`.
   - Forgetting the sign for a SELL. Spot it with `test_a_sell_gains_when_the_price_falls`.
   - Using `statistics.pstdev`. Spot it with `test_sharpe_is_mean_over_sample_deviation`.
10. **Verify:** `pytest tests/test_backtest.py -q -k "weekly or sell or buy or cost or drawdown or sharpe or summary"`. Pass: all these tests pass.
11. **Known reference issues:** the information ratio (site 8.3) is not built; it needs a benchmark series that the fixtures do not contain. Open.
12. **Recall questions after the stage:**
    - Why does a quiet week matter for Sharpe? <details><summary>Points a good answer must contain</summary>It adds a zero return that lowers the mean and the spread. Dropping it changes both, usually making the strategy look better (site 8.3).</details>
    - What does a max drawdown of -0.25 mean? <details><summary>Points a good answer must contain</summary>The curve fell 25% from its highest point before the test ended. It is measured from a peak, not from the start.</details>
    - Why use `Decimal` for money but `float` here? <details><summary>Points a good answer must contain</summary>These are research returns, not payouts, and the metrics need square roots. The payable path stays in Decimal (ADR-003).</details>
13. **Done when:** the metric tests in `test_backtest.py` pass.

### Stage 10.2: The walk-forward harness and the dry run

1. **Goal:** `harness.py` runs decisions date by date, passes only the decision date to `decide`, and maps a committee result to the harness shape.
2. **Files the learner creates or edits:** `app/backtest/harness.py`.
3. **Reference:** `code/app/backtest/harness.py:16-23` (`price_on_or_before`), `26-39` (`walk_forward`), `42-46` (`run_backtest`), `49-54` (`random_decide`), `57-64` (`from_committee_result`).
4. **Concepts to look up:** `zip(periods, periods[1:])`, `random.Random(seed_string)`, callable type hints, the committee state keys `status`, `verdict`, `overridden_by_risk`.
5. **Concept questions before coding:**
   - Q: Why does `walk_forward` pass only `as_of` to `decide`? <details><summary>Answer key (tutor only)</summary>The decision must use only the past. Passing the whole price list would let a careless decide read the exit price (look-ahead bias, site 8.3).</details>
   - Q: Why is a vetoed decision a skip, not a smaller trade? <details><summary>Answer key (tutor only)</summary>The risk officer always wins (site 8.3 and the committee rule). A veto opens nothing.</details>
6. **Pseudocode:**
   1. `price_on_or_before`: walk the sorted series; keep the last close whose date is not after `when`.
   2. `walk_forward`: for each (start, end) pair and each ticker, call `decide(ticker, start)`; skip HOLD, vetoed or zero-size decisions; look up entry at start and exit at end; append a `Trade`.
   3. `run_backtest`: walk forward, compute weekly returns on the exit dates, summarize.
   4. `random_decide`: seed a `random.Random` with the ticker and date text; pick BUY or HOLD, a size, and a 10% veto.
   5. `from_committee_result`: escalated means a vetoed HOLD; otherwise BUY uses the position size; an override means `vetoed`.
7. **Learner writes:**
   - [ ] `price_on_or_before`, `walk_forward`, `run_backtest`.
   - [ ] `random_decide` and `from_committee_result`.
8. **Review checklist (tutor):**
   - `decide` is called with `start`, never `end`.
   - The skip condition checks HOLD, vetoed and size together.
   - `exit` uses `end`, the next period's date.
   - `random_decide` is seeded per ticker and date, so reruns match.
   - An escalated committee result is a vetoed HOLD, never a BUY.
9. **Common mistakes:**
   - Looking up the exit at `start`, which gives zero moves. Spot it in `walk_forward`.
   - Using `random.Random()` with no seed, so reruns differ. Spot it on the constructor.
   - Treating a PASS with `overridden_by_risk` as a trade. Spot it in `from_committee_result`.
10. **Verify:** `pytest tests/test_backtest.py -q -k "veto or only_see or entry or holiday or dry or committee"`. Pass: the dry run is repeatable and makes trades; no decision sees a date at or after the exit.
11. **Known reference issues:** the live committee is not point-in-time. The reference does not pass `as_of` into the committee's fetchers, so a live run with live data is look-ahead biased. Open (ADR-006).
12. **Recall questions after the stage:**
    - Why does the dry run exist? <details><summary>Points a good answer must contain</summary>It tests the plumbing for free: dates, costs, vetoes and metrics. Only then should the paid committee run (site 8.3, dry run first).</details>
    - How is an escalated committee run counted? <details><summary>Points a good answer must contain</summary>As a vetoed HOLD, so no position opens. A failed decision is never treated as a buy.</details>
13. **Done when:** every test in `test_backtest.py` passes.

### Stage 10.3: The technical seat

1. **Goal:** `committee/seats.py` computes SMA, RSI-14, annualised volatility and a BULLISH, BEARISH or NEUTRAL tilt from a list of closes.
2. **Files the learner creates or edits:** `app/committee/seats.py`. Copy `code/tests/test_seats.py` unchanged into `tests/`.
3. **Reference:** `code/app/committee/seats.py:9-12` (`sma`), `15-25` (`rsi`), `28-36` (`annual_volatility`), `39-47` (`technical_tilt`).
4. **Concepts to look up:** list slicing with negative indices, `zip` over shifted windows, `math.sqrt`, sample variance (`n - 1`), a tuple of booleans added as integers.
5. **Concept questions before coding:**
   - Q: Why return `None` for a short history? <details><summary>Answer key (tutor only)</summary>A moving average over fewer points than its window is not the indicator. Returning a number would look like data (site 8.1 on the indicators).</details>
   - Q: Why is the tilt a rule and not a model call? <details><summary>Answer key (tutor only)</summary>The indicators are numbers and the rule is fixed. The site says to compute them in plain Python, so the same prices always give the same tilt.</details>
6. **Pseudocode:**
   1. `sma`: None if too short; else the mean of the last `window` closes.
   2. `rsi`: take the last `window` daily changes; average the gains and the losses over `window`; flat prices give 50; no losses give 100; else 100 minus 100 over (1 plus gain over loss).
   3. `annual_volatility`: the last `window` daily returns; sample standard deviation times the square root of 252.
   4. `technical_tilt`: count how many of (price above SMA50) and (SMA50 above SMA200) hold; 2 is BULLISH, 0 is BEARISH, else NEUTRAL; None averages give NEUTRAL.
7. **Learner writes:**
   - [ ] `sma` and `rsi`.
   - [ ] `annual_volatility`.
   - [ ] `technical_tilt` with the three outcomes.
8. **Review checklist (tutor):**
   - `rsi` returns None when there are fewer than `window + 1` closes.
   - The loss average uses the absolute value of the down-moves.
   - `annual_volatility` divides by `window - 1`.
   - `technical_tilt` returns NEUTRAL when either average is None.
9. **Common mistakes:**
   - Dividing the RSI loss by zero when the prices are flat. Spot it: the flat branch must come first.
   - Using the population variance. Spot it with `test_volatility_matches_the_sample_formula_annualised`.
   - Forgetting the `* sqrt(252)` annualisation. Spot it on the return line.
10. **Verify:** `pytest tests/test_seats.py -q`. Pass: all seven tests pass, including RSI 100 on a straight rise and 50 on a flat line.
11. **Known reference issues:** the seat is not wired into the committee graph. The research node does not call it yet. Open.
12. **Recall questions after the stage:**
    - What does RSI 100 mean here? <details><summary>Points a good answer must contain</summary>There were no down-moves in the window, so the loss average is zero. It is an extreme reading, not a forecast.</details>
    - Why is 252 the annualising factor? <details><summary>Points a good answer must contain</summary>There are about 252 trading days in a year, so a daily standard deviation scales by the square root of 252.</details>
13. **Done when:** `test_seats.py` passes and a hand check of `sma([1..5], 3)` gives 4.0.

**Phase 10 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_backtest.py` and `test_seats.py`), *Read statically* (the harness and the committee mapping), and *Untested* (the live committee on point-in-time data, which is not built).
- **Four senior interview questions:**
  1. How would you evaluate a multi-agent trading system honestly? <details><summary>Answer hint</summary>Walk-forward on point-in-time data starting after every model's cutoff; costs included; several runs for the spread; compare with buy-and-hold on Sharpe, drawdown and hit rate (site 8.4 interview answer).</details>
  2. Why count a quiet week as a zero return? <details><summary>Answer hint</summary>Dropping it makes returns look steadier and inflates Sharpe. The zero is the honest result of a week with no trade.</details>
  3. What does the dry run prove, and what does it not prove? <details><summary>Answer hint</summary>It proves the plumbing: dates, costs, vetoes and metrics. It says nothing about the committee's quality; 24 trades over three months is not evidence.</details>
  4. Why does the harness pass only the decision date? <details><summary>Answer hint</summary>So a decision cannot read a future price. Look-ahead bias is the most common backtest error, and the harness removes it by signature.</details>

## Phase 11: Fraud as a debate (extra, site Section 9.4)

Delivers: a redacted case file, two advocates that argue one after the other, a decision node that returns one of four referral labels, and code that routes the label. Done when (PHASES P11): `test_fraud_debate.py` passes: three calls on the happy path; no prompt holds the name or policy number; a wrong side or a label outside the list escalates.

### Stage 11.1: Redaction and the argument models

1. **Goal:** `redact` and `build_case_text` produce a case file with no name or policy number; `FraudArgument` and `Referral` are the schemas.
2. **Files the learner creates or edits:** `app/claims/fraud_debate.py` (the top half: constants, models, `redact`, `build_case_text`, prompts). Copy `code/tests/test_fraud_debate.py` into `tests/`.
3. **Reference:** `code/app/claims/fraud_debate.py:16-23` (`REDACTED`, `DATA_NOTE`, `ROUTING`), `26-31` (`FraudArgument`), `34-37` (`Referral`), `51-56` (`redact`), `59-67` (`build_case_text`), `70-83` (`advocate_prompt`), `86-95` (`decision_prompt`).
4. **Concepts to look up:** `re.sub` with `re.escape` and `re.IGNORECASE`, `pydantic.Field(min_length=1)`, `Literal`, `json.dumps(..., ensure_ascii=False)`.
5. **Concept questions before coding:**
   - Q: Why redact before building the prompt rather than after? <details><summary>Answer key (tutor only)</summary>A prompt is sent to a provider; once sent, it cannot be taken back. The only safe point is before the text exists in a prompt (site 9.3 privacy trap).</details>
   - Q: Why does each argument name the holes in its own case? <details><summary>Answer key (tutor only)</summary>It makes arguments more honest and gives the decision the places where each side is thin (site 9.4).</details>
   - Q: Why a `Literal` for the referral? <details><summary>Answer key (tutor only)</summary>Pydantic rejects any other label when the reply is parsed. The routing still checks the label too (see Stage 11.2), because a type hint describes and does not enforce at a call.</details>
6. **Pseudocode:**
   1. `redact(text, secrets)`: for each non-empty secret, replace every case-insensitive match with the token.
   2. `build_case_text(claim)`: format the claim facts (no name, no policy number), then redact the name and policy number from the whole text.
   3. `advocate_prompt(stance, case_text)`: say the goal, the JSON shape with the right position, that evidence comes from the file only, and the data note.
   4. `decision_prompt`: the four labels, that the verdict is a referral only, the case file and both arguments.
7. **Learner writes:**
   - [ ] `ROUTING` dictionary with the four labels.
   - [ ] `FraudArgument` and `Referral` models.
   - [ ] `redact` and `build_case_text`.
   - [ ] `advocate_prompt` and `decision_prompt`.
8. **Review checklist (tutor):**
   - `redact` skips empty secrets.
   - `build_case_text` passes the name and policy number to `redact`, not to the format string.
   - The advocate prompt names the position the advocate must take.
   - `Referral.referral` is a `Literal` of exactly four labels.
   - No prompt string says "fraud" as a verdict.
9. **Common mistakes:**
   - Redacting after the prompt is built. Spot it in the order of calls.
   - Case-sensitive redaction, which misses `SARAH CHEN`. Spot it with `test_redaction_ignores_case`.
   - A referral label that is not in `ROUTING`. Spot it against the four labels in the `Literal`.
10. **Verify:** `pytest tests/test_fraud_debate.py -q -k "redact"`. Pass: both redaction tests pass.
11. **Known reference issues:** none in the README. Read statically: the name is redacted from the case text only; the model's own argument can still echo a name it was not given, so check outputs in review.
12. **Recall questions after the stage:**
    - Where is the name removed, and why there? <details><summary>Points a good answer must contain</summary>In `build_case_text`, before any prompt is formatted, so no provider call carries it.</details>
    - What do the four labels mean? <details><summary>Points a good answer must contain</summary>Strong indicators (refer to SIU), likely fraud (senior review), inconclusive (proceed with care), likely legitimate (clear). None is a finding of fraud.</details>
13. **Done when:** the two redaction tests pass.

### Stage 11.2: The debate graph and the routing

1. **Goal:** three guarded nodes run in order: fraud advocate, legitimacy advocate, decision; code maps the label to the next step.
2. **Files the learner creates or edits:** `app/claims/fraud_debate.py` (the bottom half: `make_advocate`, `make_decision`, `build_fraud_debate`, `investigate`).
3. **Reference:** `code/app/claims/fraud_debate.py:98-107` (`make_advocate`), `110-121` (`make_decision`), `124-138` (`build_fraud_debate`), `141-` (`investigate`).
4. **Concepts to look up:** `StateGraph`, `TypedDict` with `Annotated[..., operator.add]`, `guarded`, `route_unless_escalated`, `graph.invoke` with `configurable.user_id`.
5. **Concept questions before coding:**
   - Q: Why does the decision node refuse to run without both arguments? <details><summary>Answer key (tutor only)</summary>The site's rule: hear both sides before a referral. The check is in code, so a graph edit cannot skip it.</details>
   - Q: Who decides the next step after a referral? <details><summary>Answer key (tutor only)</summary>Code. `ROUTING[label]` gives the next step. The LLM only picks the label.</details>
6. **Pseudocode:**
   1. `make_advocate(llm, stance)`: ask for a `FraudArgument`; raise `ValueError` if the position is the other side; return the argument under its own key.
   2. `make_decision(llm)`: raise if either argument is missing; ask for a `Referral`; return it with `next_step` from `ROUTING`.
   3. `build_fraud_debate`: add the three nodes, each guarded with key `claim_id`; start at fraud; each advocate goes on only if not escalated; decide ends the graph.
   4. `investigate(llm, claim, actor)`: build the initial state with the redacted case text and an empty audit list; invoke with the actor in `configurable`.
7. **Learner writes:**
   - [ ] `make_advocate` and `make_decision`.
   - [ ] `build_fraud_debate` with conditional edges.
   - [ ] `investigate`.
8. **Review checklist (tutor):**
   - Node names (`fraud`, `legitimacy`, `decide`) differ from the state keys (`fraud_argument`, and so on).
   - The advocate checks its position before returning.
   - `investigate` sets the actor in config, not in state.
   - The routing uses `route_unless_escalated`, so an escalated advocate ends the run.
9. **Common mistakes:**
   - Naming a node `fraud_argument`, which clashes with the state key. Spot it in `add_node`.
   - Passing the actor through the case text. Spot it in `investigate`.
   - Returning the referral without `next_step`. Spot it in `make_decision`.
10. **Verify:** `pytest tests/test_fraud_debate.py -q`. Pass: all five tests pass, including three calls on the happy path, and five calls when the referral label is refused.
11. **Known reference issues:** the debate is standalone; it is not in the claims graph. A flagged claim does not pause for it today (DESIGN section 12, item 13). Open.
12. **Recall questions after the stage:**
    - How many model calls does a clean debate make, and why? <details><summary>Points a good answer must contain</summary>Three: fraud, legitimacy, decision. Each node is one call, with its own guard.</details>
    - What stops the decision from declaring fraud? <details><summary>Points a good answer must contain</summary>The labels in `ROUTING` and the prompt rule "you never declare fraud". No label means a finding of fraud.</details>
13. **Done when:** `test_fraud_debate.py` passes in full.

**Phase 11 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_fraud_debate.py`), *Read statically* (the redaction and the routing table), and *Untested* (live advocate quality, and whether the referral is sensible on real files).
- **Four senior interview questions:**
  1. Why is the output a referral and not a verdict? <details><summary>Answer hint</summary>Fraud is a legal conclusion with a high bar of proof. A wrongful accusation carries bad-faith risk, so the strongest automated output is a referral that a person acts on (site 9.4).</details>
  2. How do you keep a name out of the model? <details><summary>Answer hint</summary>Redact before any prompt is built, and test that no captured prompt holds the name. Redaction after the prompt is too late (site 9.3 privacy trap).</details>
  3. Why is the debate sequential? <details><summary>Answer hint</summary>The defence must answer the prosecution's argument, which only exists after the prosecution has spoken (site 9.4). Parallel debaters would talk past each other.</details>
  4. What happens when the model returns a label that is not in the list? <details><summary>Answer hint</summary>Pydantic rejects it, the guard retries, and after the limit the run escalates. The type hint describes the label; the parse enforces it.</details>

## Phase 12: Claims controls (extra, site Sections 9.2, 9.3 and 9.5)

Delivers: least privilege enforced on writes, a compliance check before settle, config-driven gates, a deadline check, parallel underwriting checks with timeouts, and the auto worked example. Done when (PHASES P12): `test_access.py`, `test_compliance_and_gates.py`, `test_enrichment.py` and `test_auto_example.py` pass.

### Stage 12.1: Write ownership and the compliance check

1. **Goal:** every node may write only its own keys (enforced by the graph wrapper), and settle refuses to record money when the compliance check fails.
2. **Files the learner creates or edits:** `app/claims/access.py`, `app/claims/compliance.py`, `app/claims/nodes_final.py` (`make_settle`), `app/claims/graph.py` (the `agent` wrapper). Copy `code/tests/test_access.py` unchanged into `tests/`. Copy the compliance tests from `code/tests/test_compliance_and_gates.py` (the first eight tests).
3. **Reference:** `code/app/claims/access.py:11` (`SHARED_KEYS`), `14-25` (`DATA_ACCESS`), `26-36` (`OWNED_FIELDS`), `38-41` (`scoped_view`), `44-49` (`write_update`), `52-58` (`enforce_writes`). `code/app/claims/compliance.py:6` (`REQUIRED_NODES`), `9-33` (`validate_record`). `code/app/claims/nodes_final.py:57-61` (the compliance check in settle). `code/app/claims/graph.py:56-57` (the wrapper).
4. **Concepts to look up:** `frozenset`, set difference `-`, `PermissionError`, `dict.setdefault`, `Decimal(str(...))`, `decimal.InvalidOperation`, the `else` branch of `try`.
5. **Concept questions before coding:**
   - Q: Why check writes at the graph and not in each node? <details><summary>Answer key (tutor only)</summary>One wrapper covers every node, so a new node cannot forget the check. The rule lives in one table (site 9.2 least-privilege table).</details>
   - Q: Why does compliance read the audit trail? <details><summary>Answer key (tutor only)</summary>The audit trail is the record of what ran. A stage that did not run is a stage the approval did not check, whatever the model said (site 9.3).</details>
   - Q: Why is an approval with `overturn` refused? <details><summary>Answer key (tutor only)</summary>`overturn` means the reviewer reverses a rejection. On an approved claim it has no defined outcome, so the safe answer is an escalation.</details>
6. **Pseudocode:**
   1. `SHARED_KEYS`: audit, status, escalation.
   2. `DATA_ACCESS` and `OWNED_FIELDS`: one entry per node name.
   3. `write_update(node, update)`: illegal = keys minus the node's owned keys minus shared keys; raise `PermissionError` if any.
   4. `enforce_writes(name, fn)`: return a wrapper that runs `fn` and passes its update through `write_update`.
   5. `validate_record(state)`: collect issues: missing audit stages; no reasons; for an approval, a fraud flag, an overturn, or an amount outside 0 to the payer share.
   6. In `make_settle`, return the escalation before any ledger write when issues exist.
7. **Learner writes:**
   - [ ] `SHARED_KEYS`, `DATA_ACCESS`, `OWNED_FIELDS`.
   - [ ] `scoped_view`, `write_update`, `enforce_writes`.
   - [ ] `REQUIRED_NODES` and `validate_record`.
   - [ ] The compliance block in `make_settle` and the wrapper in `build_claims_graph`.
8. **Review checklist (tutor):**
   - `proposal` is the only key with two writers, and the test asserts it.
   - Settle returns status and escalation, never an outcome, when issues exist.
   - `validate_record` does not call the model.
   - The amount check uses `Decimal`, and a bad string becomes an issue, not an exception.
   - The wrapper does not change the update, only checks it.
9. **Common mistakes:**
   - Adding `outcome` to shared keys, which lets any node write a settlement. Spot it in `SHARED_KEYS`.
   - Checking the amount with floats. Spot it with `Decimal(str(...))`.
   - Raising `ValueError` on a compliance failure inside the guard, which would retry instead of escalating. Spot it in `make_settle`.
10. **Verify:** `pytest tests/test_access.py tests/test_compliance_and_gates.py -q -k "not gated and not deadline and not default and not fixture and not partial and not rejections"`. Pass: write-ownership and compliance tests pass; `test_only_proposal_has_two_writers` passes.
11. **Known reference issues:** reads are not filtered; the graph still gives each node the full state. Open (`code/README.md`). The compliance check does not check a policy cap; the reference's `per_claim_cap` appears in the payable step only.
12. **Recall questions after the stage:**
    - What happens when settle finds an issue? <details><summary>Points a good answer must contain</summary>It returns status escalated and an escalation record; the route sends the claim to the human queue; no ledger record is written.</details>
    - Why is `proposal` allowed two writers? <details><summary>Points a good answer must contain</summary>The payable step sets the amount and reasons, and the fraud step adds flags and the hash. Both edit the same proposal, which is why it is the one shared key.</details>
13. **Done when:** the write-ownership tests and the compliance tests in `test_compliance_and_gates.py` pass.

### Stage 12.2: Config-driven gates, routing and deadlines

1. **Goal:** approvals can be held for a person by config (high value, partial coverage, regulated category), and deadlines are checked by code.
2. **Files the learner creates or edits:** `app/claims/gates.py`, `app/claims/graph.py` (`make_route_after_fraud`, `build_claims_graph` argument). Copy `code/tests/fixtures/gates.json` unchanged into `tests/fixtures/`.
3. **Reference:** `code/app/claims/gates.py:12-13` (ACK and RESOLVE days), `16-20` (`Gates`), `23-29` (`load_gates`), `32-44` (`gate_reasons`), `47-56` (`deadline_status`). `code/app/claims/graph.py:22-30` (`make_route_after_fraud`), `53-54` (the `gates` argument).
4. **Concepts to look up:** `@dataclass(frozen=True)`, `tuple` default values, `json.loads`, closures (a function returned by a function), `LangGraph add_conditional_edges`.
5. **Concept questions before coding:**
   - Q: Why put the gate thresholds in JSON? <details><summary>Answer key (tutor only)</summary>The business owns the numbers (ADR-007). A change should be a config edit, reviewed on its own, not a code change.</details>
   - Q: Why do gates apply to approvals only? <details><summary>Answer key (tutor only)</summary>Rejections already pause for a person, so a gate on a rejection would add nothing (`gate_reasons` returns no reasons for a reject).</details>
6. **Pseudocode:**
   1. `Gates`: three fields with the defaults (200000.00, true, empty tuple).
   2. `load_gates(path)`: parse the JSON into `Gates`, using `parse_amount` for the amount.
   3. `gate_reasons(state, gates)`: return nothing unless the proposal is an approval; add HIGH_VALUE, PARTIAL_COVERAGE and REGULATED_CATEGORY as they apply.
   4. `make_route_after_fraud(gates)`: escalate on status; go to human approval on a rejection or any gate reason; else settle.
   5. `deadline_status(received, today, acknowledged, resolved)`: closed; ack overdue after 15 days unacknowledged; resolve overdue after 45 days; else ok.
7. **Learner writes:**
   - [ ] `Gates`, `load_gates`.
   - [ ] `gate_reasons`.
   - [ ] `make_route_after_fraud` and the `gates` argument on `build_claims_graph`.
   - [ ] `deadline_status`.
8. **Review checklist (tutor):**
   - `gate_reasons` returns early for a rejection.
   - The high-value check uses `>` (strictly above).
   - The router reads gates through the closure, not a global.
   - `load_gates` rejects a bad amount through `parse_amount`.
   - `deadline_status` checks resolved before anything else.
9. **Common mistakes:**
   - Hard-coding 100000 in the router instead of reading `gates.high_value`. Spot it in `gate_reasons`.
   - Using `>=`, which pauses an approval at exactly the limit. Spot it on the comparison.
   - Gating a rejection a second time. Spot it on the first `if`.
10. **Verify:** `pytest tests/test_compliance_and_gates.py -q -k "gated or default or fixture or partial or rejections or deadlines"`. Pass: the 150000 approval pauses under the fixture gates, settles after uphold, and the four-call count holds.
11. **Known reference issues:** a gated approval uses the rejection interrupt; its payload still says `rejection_review` (ADR-007). An `overturn` on a gated approval is refused by the compliance check (Stage 12.1). Renaming the payload kind is open.
12. **Recall questions after the stage:**
    - Why is a 150000 approval not paused by default but paused by the fixture? <details><summary>Points a good answer must contain</summary>The default high-value gate is 200000; the fixture sets 100000. The threshold is config, so the same claim routes differently by config (ADR-007).</details>
    - Why does a gate add a pause and not a model call? <details><summary>Points a good answer must contain</summary>The gate is a Python comparison in the router. A pause is the human interrupt, which resumes on the same thread with the hash check.</details>
13. **Done when:** the gate and deadline tests pass, and the default-gates test still settles the fixture claim without a pause.

### Stage 12.3: Underwriting checks in parallel and the auto worked example

1. **Goal:** `enrich_application` runs checks together with timeouts and a per-state credit rule; `auto_example.py` reproduces the site's payout and fraud score.
2. **Files the learner creates or edits:** `app/claims/enrichment.py`, `app/claims/auto_example.py`. Copy `code/tests/test_enrichment.py`, `code/tests/test_auto_example.py` and `code/tests/fixtures/auto_claim.json` unchanged.
3. **Reference:** `code/app/claims/enrichment.py:11` (`TIMEOUT_S`), `14` (`CREDIT_CHECK_ALLOWED`), `19-24` (`_guarded`), `27-41` (`enrich_application`). `code/app/claims/auto_example.py:9-10` (thresholds), `13-14` (`days_between`), `17-33` (`auto_fraud_score`), `36-39` (`auto_payout`).
4. **Concepts to look up:** `asyncio.gather`, `asyncio.wait_for`, `asyncio.run`, `zip` to pair names with results, `compute_payable` (Phase 1), `date.fromisoformat`.
5. **Concept questions before coding:**
   - Q: Why does a timeout become a note and not an error? <details><summary>Answer key (tutor only)</summary>One slow bureau should not stall the application. The note tells a person to review manually, which is the site's graceful degradation (9.5).</details>
   - Q: Why is the credit rule a config and not a prompt? <details><summary>Answer key (tutor only)</summary>A credit-based score is restricted by law in some states, and the rule must be exact and auditable. A prompt cannot guarantee it.</details>
   - Q: Why reuse `compute_payable` for the auto payout? <details><summary>Answer key (tutor only)</summary>The deductible, zero co-pay and cap are the same money rules as the health path. One Decimal function keeps the two products consistent.</details>
6. **Pseudocode:**
   1. `_guarded(check, timeout)`: await with `wait_for`; any exception becomes a dict with a manual-review status and the exception name.
   2. `enrich_application`: drop `credit` if the state rule forbids it; run the rest with `gather`; pair names with results; add the skipped note for credit.
   3. `auto_fraud_score`: add 25, 20 and 15 for the three flags; recommend investigate above 40.
   4. `auto_payout`: sum the costs as Decimal; call `compute_payable` with a zero co-pay; return the amount.
7. **Learner writes:**
   - [ ] `_guarded` and `enrich_application`.
   - [ ] `days_between`, `auto_fraud_score`.
   - [ ] `auto_payout`.
8. **Review checklist (tutor):**
   - The timeout exception is caught and named, not re-raised.
   - Credit is not called in a forbidden state.
   - The results keep the order of the providers.
   - `auto_payout` uses Decimal from the strings in the fixture.
   - The fraud score is the sum of the three flags, with no extra weights.
9. **Common mistakes:**
   - Catching only `TimeoutError`, so a provider crash stops the gather. Spot it in `_guarded`.
   - Using `float` for the sum of repair costs. Spot it in `auto_payout`.
   - Computing days with the wrong sign. Spot it in `days_between` (later minus earlier).
10. **Verify:** `pytest tests/test_enrichment.py tests/test_auto_example.py -q`. Pass: payout 3800.00, the suspicious variant scores 60, and the slow-provider test returns a manual-review note.
11. **Known reference issues:** the enrichment checks are stand-ins. The live credit, driving-record and valuation adapters are not written (code README, reference code not written). Open.
12. **Recall questions after the stage:**
    - What does the worked example prove, and what does it not prove? <details><summary>Points a good answer must contain</summary>It proves the money and fraud arithmetic on the site's numbers. It does not prove coverage rules, document checks or a full auto decision, which are open.</details>
    - Why run the checks together? <details><summary>Points a good answer must contain</summary>They do not depend on each other, so the wall-clock time is the slowest check, not the sum (site 9.5).</details>
13. **Done when:** the enrichment and auto tests pass.

**Phase 12 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_access.py`, `test_compliance_and_gates.py`, `test_enrichment.py`, `test_auto_example.py`), *Read statically* (the write table and the gate routes), and *Untested* (live bureau calls, a real auto file, and the retention purge, which is not built).
- **Four senior interview questions:**
  1. How do you make an agent pipeline regulator-ready? <details><summary>Answer hint</summary>Rules for money and blocking decisions, least-privilege writes, an append-only redacted log, a compliance gate with veto, configurable human gates, deadline tracking, invariant tests, and referrals not verdicts (site 9.5 interview answer).</details>
  2. Why does a timeout on one credit check become a note? <details><summary>Answer hint</summary>One slow provider must not stall the application. The note sends the case to a person, which is safer than a guessed score (site 9.5).</details>
  3. Where do the gate thresholds live, and who changes them? <details><summary>Answer hint</summary>In `gates.json`, owned by the business (ADR-007). A change is a config edit that can be reviewed alone.</details>
  4. Why does compliance read the audit trail rather than the model's text? <details><summary>Answer hint</summary>The audit trail records what ran. The model's text can say anything. A missing stage is a fact the check can test (site 9.3).</details>

## Phase 13: Tracing, budgets and limits (extra, site Section 7.4)

Delivers: a token bucket for mechanical rate limits, a circuit breaker, a correlation id with a call budget that stops the model, and exact cost arithmetic. Done when (PHASES P13): `test_limits_and_trace.py` passes, including the budget test in the claims graph.

### Stage 13.1: Token bucket and circuit breaker

1. **Goal:** `limits.py` allows a rate of calls with bursts, and stops calling a provider after repeated failures until a cooldown passes.
2. **Files the learner creates or edits:** `app/core/limits.py`. Copy the first three tests of `code/tests/test_limits_and_trace.py` (the bucket and breaker tests) into `tests/`.
3. **Reference:** `code/app/core/limits.py:13-30` (`TokenBucket`), `33-34` (`CircuitOpen`), `37-45` (`CircuitBreaker.__init__`), `48-60` (`call`).
4. **Concepts to look up:** `time.monotonic`, injected clock parameter, `typing.TypeVar`, `Callable[[], T]`, `try`/`except` with re-raise.
5. **Concept questions before coding:**
   - Q: Why inject the clock? <details><summary>Answer key (tutor only)</summary>Tests move time forward with a fake clock. No test sleeps, so the suite stays fast and repeatable.</details>
   - Q: Why does a failed trial call reopen the circuit at once? <details><summary>Answer key (tutor only)</summary>The trial is the proof that the provider is back. If it fails, the breaker must not allow more calls until the cooldown ends again.</details>
6. **Pseudocode:**
   1. `TokenBucket.allow(cost)`: refill by elapsed time times rate, capped at capacity; if tokens cover the cost, spend it and return True; else False.
   2. `CircuitBreaker.call(fn)`: if open and within the cooldown, raise `CircuitOpen`; run `fn`; on failure count it, and open when the count reaches the threshold or when this was a trial; on success reset.
7. **Learner writes:**
   - [ ] `TokenBucket` with `allow`.
   - [ ] `CircuitOpen` and `CircuitBreaker` with `call`.
8. **Review checklist (tutor):**
   - Refill uses elapsed time, not a call count.
   - `allow` returns a bool, never raises.
   - `call` re-raises the original exception after counting it.
   - A success resets both the count and the open time.
9. **Common mistakes:**
   - Calling `time.monotonic()` inside the methods instead of the injected clock. Spot it by grepping `time.`.
   - Forgetting to reset `failures` on success. Spot it at the end of `call`.
   - Swallowing the provider exception. Spot it in the `except` block.
10. **Verify:** `pytest tests/test_limits_and_trace.py -q -k "bucket or circuit"`. Pass: the bucket allows a burst of two and refills after one second; the breaker opens after three failures; a failed trial reopens.
11. **Known reference issues:** neither class is wired into a graph. The site's mechanical rate-limit example is covered by the class only. Open.
12. **Recall questions after the stage:**
    - When does the breaker let a call through after opening? <details><summary>Points a good answer must contain</summary>After the cooldown has passed, one trial call. Success closes it; failure reopens it at once.</details>
    - What does a token bucket allow that a fixed window does not? <details><summary>Points a good answer must contain</summary>A short burst up to the capacity, then a steady rate. A fixed window allows a double burst across a window edge.</details>
13. **Done when:** the bucket and breaker tests pass with the fake clock.

### Stage 13.2: The call budget and the trace

1. **Goal:** `CallTrace` counts model calls per run under one correlation id, raises `BudgetExceeded` before the call that goes over, and sums token usage.
2. **Files the learner creates or edits:** `app/core/trace.py`. Copy `code/tests/test_limits_and_trace.py` (the cost and budget tests) into `tests/`.
3. **Reference:** `code/app/core/trace.py:15-16` (`BudgetExceeded`), `19-28` (`CallTrace.__init__`), `30-34` (`_start`), `36-40` (chat and plain start hooks), `42-51` (`on_llm_end`), `53-55` (`summary`), `58-61` (`estimate_cost`), `64-66` (`dump_events`).
4. **Concepts to look up:** `langchain_core.callbacks.BaseCallbackHandler`, `raise_error`, `uuid.uuid4`, `Decimal.quantize`, `json.dumps(sort_keys=True)`, `usage_metadata`.
5. **Concept questions before coding:**
   - Q: Why is the budget checked before the call is counted and sent? <details><summary>Answer key (tutor only)</summary>A call over the budget must never reach the provider. The check is the gate, and the count follows only if the gate is open.</details>
   - Q: Why `raise_error = True`? <details><summary>Answer key (tutor only)</summary>By default LangChain logs and ignores a callback error. The budget must stop the run, so the error has to reach the node.</details>
   - Q: Why keep prices as arguments to `estimate_cost`? <details><summary>Answer key (tutor only)</summary>Prices change by model and date. The code does not guess a price; the learner takes it from the provider's page on the day (DESIGN section 11).</details>
6. **Pseudocode:**
   1. `CallTrace.__init__`: correlation id (given or generated), budget, zero counts, an empty event list.
   2. `_start(run_id)`: if calls are at the budget, raise `BudgetExceeded`; else count, and append a start event with the id.
   3. `on_chat_model_start` and `on_llm_start`: call `_start`.
   4. `on_llm_end(response)`: read usage from the first message if present; add tokens; append an end event. A plain completion has no usage, so zeros.
   5. `estimate_cost`: tokens times price per million, summed in Decimal, divided by a million, quantized to four places.
   6. `dump_events`: one sorted JSON object per line.
7. **Learner writes:**
   - [ ] `BudgetExceeded` and `CallTrace` with `raise_error`.
   - [ ] `_start`, the two start hooks and `on_llm_end`.
   - [ ] `estimate_cost` and `dump_events`.
8. **Review checklist (tutor):**
   - The budget check is before `calls += 1`.
   - `raise_error = True` is a class attribute.
   - `on_llm_end` never raises on a plain completion.
   - `estimate_cost` takes prices as arguments.
   - Every event carries the correlation id.
9. **Common mistakes:**
   - Counting before the check, so a refused call is counted. Spot it in `_start`.
   - Missing `raise_error`, so the budget is logged and ignored. Spot it on the class.
   - A float in `estimate_cost`. Spot it with `Decimal(input_tokens)`.
10. **Verify:** `pytest tests/test_limits_and_trace.py -q -k "budget or cost"`. Pass: the budget test shows two model calls and the escalation names the budget; the cost test gives 0.3000. Live check (not run): the callback reaches calls made inside a node (ADR-005).
11. **Known reference issues:** whether LangChain passes run callbacks into a model call made inside a node is assumed, not checked. The budget test is the first check; if it fails, pass the callbacks explicitly in the node. Open (`code/README.md`). The OpenTelemetry and Langfuse export is not written (live collector). Open.
12. **Recall questions after the stage:**
    - Why does a budget stop the model and not only the log? <details><summary>Points a good answer must contain</summary>The error is raised before the provider is called, and `raise_error` lets it reach the guard, which escalates. Nothing is sent over the budget.</details>
    - What does the correlation id buy you? <details><summary>Points a good answer must contain</summary>Every event of one run carries the same id, so a regulator or an engineer can rebuild the chain from scattered logs (site 7.4).</details>
13. **Done when:** the budget and cost tests pass, and the first event of each run carries the correlation id.

**Phase 13 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_limits_and_trace.py`), *Read statically* (the budget check order and the callback hooks), and *Untested* (whether callbacks reach nested model calls on the live provider, and the OpenTelemetry export, which is not built).
- **Four senior interview questions:**
  1. How do you stop a runaway agent from running up the bill? <details><summary>Answer hint</summary>A per-run call budget checked before each call, a token budget per agent, and an escalation when it is used up. The budget is a gate, so a retry cannot exceed it (site 7.4).</details>
  2. Why a circuit breaker as well as retries? <details><summary>Answer hint</summary>Retries help a blip; a breaker stops the calls when the provider is down, so the run fails fast and alerts ops instead of queuing failures (site 7.4).</details>
  3. What does a correlation id give an auditor that per-agent logs do not? <details><summary>Answer hint</summary>One chain for the whole request across agents, tools and retries. Scattered logs cannot be joined without it.</details>
  4. Why keep prices out of the code? <details><summary>Answer hint</summary>Prices change by model and date. The cost is a function of tokens and a price the learner takes on the day, so the code never gives a stale number (DESIGN section 11).</details>



## Phase 14: 27 Nov open-items pass (extra, security first)

Delivers: per-user reads on claims and committee records (pauses, ledger, queue, decision record), the fraud debate wired behind a flag, and offline versions of contract-net, negotiation, the devil and judge, PM sizing, retention, and the OTel export hook. Done when (PHASES P14): `test_user_scoping.py` passes and fails on the pre-27 Nov code; `test_fraud_wiring.py`, `test_devil_judge.py`, `test_negotiation.py`, `test_sizing_and_contract_net.py` and `test_retention_and_otel.py` pass.

**Banner for older stages:** Stages 4.1 to 4.3, 8.1, 12.1 and 12.2 cite line numbers from before 27 Nov. `store.py`, `graph.py`, `nodes_final.py` and `record.py` have moved, and `Ledger.settle`, `HumanQueue.enqueue` and `claim_config` now take an owner or a user. Use the line numbers in this phase, and re-check the older ones on your first read.

### Stage 14.1: Per-user reads and the namespaced pause

1. **Goal:** every per-user read filters on `user_id`. One user cannot see, resume or overwrite another user's pause, ledger row, queue item or decision record, even for the same `claim_id`.
2. **Files the learner creates or edits:** `app/claims/store.py` (owner folders and `get`), `app/claims/graph.py` (`claim_config`, `resume_claim`), `app/claims/nodes_final.py` (pass `actor`), `app/committee/record.py` (`read_record`). Copy `code/tests/test_user_scoping.py` unchanged into `tests/`.
3. **Reference:** `code/app/claims/store.py:14` (`SAFE_ID`), `17-20` (`_safe`), `23-24` (`_path` with owner), `27-35` (`write_once`), `38-39` (`read_one`), `42-51` (`Ledger.settle` and `get`), `54-64` (`HumanQueue.enqueue` and `get`). `code/app/claims/graph.py:51-53` (`claim_config`, namespaced thread), `56-62` (`resume_claim`). `code/app/committee/record.py:22-30` (`read_record`).
4. **Concepts to look up:** `Path.exists`, `Path.parent.mkdir(parents=True)`, `re.fullmatch`, `LangGraph` thread id, `graph.get_state(config).next`, `LookupError`, `dict.get` on a missing key.
5. **Concept questions before coding:**
   - Q: Why is the owner a folder and not a field in the file name? <details><summary>Answer key (tutor only)</summary>A folder means `_path` cannot reach another user's file, even if the claim id is the same. The validator still refuses `..` in either part.</details>
   - Q: Why put the user in the thread id? <details><summary>Answer key (tutor only)</summary>The checkpointer keys a pause by thread id. With only the claim id, user B reads and resumes user A's pause. The namespaced thread makes B's `get_state` empty.</details>
   - Q: Why return `None` from `read_record` instead of raising? <details><summary>Answer key (tutor only)</summary>A missing row and another user's row must look the same, so the caller cannot probe which claim ids exist.</details>
6. **Pseudocode:**
   1. `_path(root, owner, claim_id)`: validate both with `SAFE_ID`; return `root / owner / f"{claim_id}.json"`.
   2. `Ledger.settle(owner, claim_id, record)`: `write_once` on that path. `get(owner, claim_id)`: `read_one` on that path.
   3. `HumanQueue.enqueue(owner, claim_id, item)` and `get` the same way.
   4. `claim_config`: thread id `f"{actor}:{claim_id}"`.
   5. `resume_claim`: if `get_state(config).next` is not `("human_approval",)`, raise `LookupError`; else invoke `Command(resume=...)`.
   6. `read_record`: check the id is 32 hex characters; load the file; return it only if `requested_by` equals the user.
7. **Learner writes:**
   - [ ] `_safe`, `_path` with the owner argument.
   - [ ] `Ledger.get` and `HumanQueue.get`.
   - [ ] `claim_config` with the namespaced thread, and `resume_claim`.
   - [ ] `read_record` and its id check.
8. **Review checklist (tutor):**
   - No function reads a path built from an unvalidated string.
   - `settle` and `enqueue` in `nodes_final.py` pass the actor, not a claim field.
   - The CLI resumes through `resume_claim`, not a direct `invoke`.
   - `read_record` returns `None` for a missing file and for another user's file.
9. **Common mistakes:**
   - Keeping `claim_id` as the thread id. Spot it in `claim_config`: the thread has no user part.
   - Validating only `claim_id`. Spot it in `_path`: the owner is also a path part.
   - Raising on another user's row. That tells the caller the row exists. Spot it in `read_record`.
10. **Verify (not run):** `pytest tests/test_user_scoping.py tests/test_approval.py tests/test_failure_escalation.py -q`. Pass: the five cross-user tests pass; the approval and escalation paths still find their files under the owner folder.
11. **Known reference issues:** the graph still gives every node the full state. `scoped_view` documents the reads but nothing enforces them (open, `code/README.md`). A reviewer who is not the requester cannot see the pause; there are no roles in v1.
12. **Recall questions after the stage:**
    - What would user B see on `get_state` for user A's claim? <details><summary>Points a good answer must contain</summary>An empty snapshot: `next` is empty and `values` is empty, because the thread id differs.</details>
    - Why is `resume_claim` a function and not a graph method? <details><summary>Points a good answer must contain</summary>It holds the owner check in one place, so the CLI and any API route cannot skip it.</details>
13. **Done when:** the cross-user tests pass, and the existing approval and escalation tests pass with the new file paths.

### Stage 14.2: The fraud debate, the committee extras and the export hook

1. **Goal:** a flagged claim runs the fraud debate before a person reviews it, when a debate model is passed in; the committee gets a devil and judge, a contract-net award, negotiation, PM sizing, a retention purge and an OTel-shaped export. Every module is offline.
2. **Files the learner creates or edits:** `app/claims/fraud_wiring.py`, `app/claims/graph.py` (`make_route_debate_or_decide`, the `debate_llm` branch), `app/claims/access.py` (`fraud_debate` entries), `app/committee/devil_judge.py`, `app/committee/negotiation.py`, `app/committee/sizing.py`, `app/committee/contract_net.py`, `app/core/retention.py`, `app/core/otel_hook.py`. Copy the matching tests from `code/tests/` unchanged.
3. **Reference:** `code/app/claims/fraud_wiring.py:15-27` (`debate_case`), `30-47` (`make_fraud_debate`). `code/app/claims/graph.py:35-44` (`make_route_debate_or_decide`), `107-115` (the branch). `code/app/committee/devil_judge.py:55-73` (`review_debate`). `code/app/committee/negotiation.py:11-25` (`negotiate`). `code/app/committee/sizing.py:14-24` (`size_position`). `code/app/committee/contract_net.py:22-27` (`award`), `30-38` (`run_contract_net`). `code/app/core/retention.py:14-23` (`files_due`), `26-31` (`purge`). `code/app/core/otel_hook.py:14-23` (`event_to_span`), `26-30` (`export_events`).
4. **Concepts to look up:** `Protocol` (a structural interface), `sorted` with a tuple key for stable ties, `Decimal.quantize(ROUND_DOWN)`, `os.utime`, `Path.glob`, `datetime.timestamp`, `pydantic` `model_dump_json`.
5. **Concept questions before coding:**
   - Q: Why can the judge's BUY not beat a failed risk gate? <details><summary>Answer key (tutor only)</summary>The risk officer's limits are Python comparisons (site 8.x). A model reply must not undo them; the code keeps PASS.</details>
   - Q: Why does the debate never change the proposal? <details><summary>Answer key (tutor only)</summary>The flagger's rule: an LLM can add a referral, never clear a rule hit. The debate writes only `fraud["debate"]`, and `access.py` gives it no other key.</details>
   - Q: Why is retention dry-run by default? <details><summary>Answer key (tutor only)</summary>A purge deletes evidence. The keep window is a policy decision (DESIGN section 12, item 10), so a person runs the real purge.</details>
6. **Pseudocode:**
   1. `make_route_debate_or_decide`: if not escalated and `fraud.flagged`, return `fraud_debate`; else the normal fraud route.
   2. `make_fraud_debate`: call `investigate` with the case facts; on escalation return `escalated`; else write `fraud["debate"]` and a `node_done` event with the referral.
   3. `review_debate`: devil names the weakest bull claim with fact ids; check each id; judge returns BUY, HOLD or SELL with fact ids; map HOLD and SELL to PASS; a failed risk gate turns BUY into PASS.
   4. `negotiate`: each round the PM concedes half the gap to the risk number; agreement within the tolerance returns the capped size; no agreement returns the risk number and `needs_review`.
   5. `size_position`: requested times conviction; halve above the volatility limit; cap; round down to 0.1.
   6. `award`: keep bids within budget and range; sort by confidence (high first), cost (low first), seat name; take the first.
   7. `files_due`: the owner's `*.json` files older than the window; `purge` deletes them only when `dry_run` is false.
   8. `event_to_span`: name `node.kind`; attributes are ids and sequence numbers, never the detail.
7. **Learner writes:**
   - [ ] `debate_case` and `make_fraud_debate`.
   - [ ] `make_route_debate_or_decide` and the `debate_llm` branch in `build_claims_graph`.
   - [ ] `review_debate`, with the risk override.
   - [ ] `negotiate`, `size_position`, `award` and `run_contract_net`.
   - [ ] `files_due`, `purge`, `event_to_span` and `export_events`.
8. **Review checklist (tutor):**
   - `fraud_debate` is in `DATA_ACCESS` and `OWNED_FIELDS` of `access.py`, and `fraud` has two writers in the test.
   - `review_debate` never returns a key named `decision`; only `final_decision`.
   - `purge` default is `dry_run=True`.
   - The export attributes contain no `detail` key.
9. **Common mistakes:**
   - Letting `fraud_debate` write `proposal`. The write check refuses it; spot it in `OWNED_FIELDS`.
   - Using `float` for sizes. Spot it in `size_position`: use `Decimal`.
   - Scanning every user's folder in `files_due`. Spot it in the `folder = root / owner` line.
10. **Verify (not run):** `pytest tests/test_fraud_wiring.py tests/test_devil_judge.py tests/test_negotiation.py tests/test_sizing_and_contract_net.py tests/test_retention_and_otel.py tests/test_access.py -q`. Pass: the debate runs three calls for C-1003 and the proposal stays rejected; the risk override holds; retention dry run deletes nothing.
11. **Known reference issues:** the debate's callbacks inside a nested graph are unverified (`code/README.md`). The devil and judge, the contract-net and the sizing were not wired into the graph until 28 Nov (Stage 14.3, behind flags). The OTel hook has no live exporter.
12. **Recall questions after the stage:**
    - What does the debate add for the reviewer if the proposal stays rejected? <details><summary>Points a good answer must contain</summary>The referral and both arguments under `fraud["debate"]`, plus a `fraud_debate` audit event. The decision is still the human's.</details>
    - Why is negotiation kept to discretionary sizing? <details><summary>Points a good answer must contain</summary>Hard limits go in code (site 9.x). Negotiation is for calls where reasonable agents disagree, and the cap still holds in code.</details>
13. **Done when:** the five new test files and `test_access.py` pass, and the claims graph without a debate model gives the same results as before.

**Phase 14 end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (nothing yet: this pass ran no tests), *Read statically* (the owner paths, the thread id, the debate branch and the risk override), and *Untested* (all of Phase 14, the callback propagation, live seats, the OTel exporter, and the retention policy).
- **Four senior interview questions:**
  1. How do you stop one user reading another user's pending decision when both use the same claim id? <details><summary>Answer hint</summary>Namespace the checkpointer thread and every store path by the authenticated user id, filter every read on it, and return the same answer for missing and foreign rows.</details>
  2. Where does an LLM judge get to change an outcome, and where must it not? <details><summary>Answer hint</summary>It may add a referral or lower conviction; it may not clear a rule hit or pass a failed risk gate. Code enforces the second.</details>
  3. Why is a retention purge a dry run first? <details><summary>Answer hint</summary>Deletion is irreversible and the window is a legal decision. List what is due, get sign-off, then delete.</details>
  4. What must an export span never carry? <details><summary>Answer hint</summary>Claim content and free text. Ids, sequence numbers and timestamps are enough to join the trace to the audit trail.</details>

## Phase 14 build pass (28 Nov): committee flags, scoping and PM caps

### Stage 14.3: Flags, field-level scoping and the PM caps

1. **Goal:** each optional committee module runs in the graph only when its flag is on; each node reads only the state fields it needs; the PM caps are 3% single-name, 60% volatility and 60% total exposure; decision records sit in the requester's folder.
2. **Files the learner creates or edits:** `app/committee/flags.py` (new), `app/committee/nodes_extra.py` (new), `app/committee/graph.py` (`READS`, `scope`, the flag branches), `app/committee/risk.py` (`RiskLimits`, `assess_risk`), `app/committee/sizing.py` (`cap_for`), `app/committee/record.py` (per-user folder), `app/committee/state.py`.
3. **Reference:** `code/app/committee/graph.py:25-39` (`READS`), `41-50` (`scoped_view`, `scope`), `72-133` (`build_committee_graph`, the flag branches at lines 94, 98, 102, 115, 122 and 125). `code/app/committee/flags.py:13-28`. `code/app/committee/nodes_extra.py:27-45` (`make_size`), `58-66` (`make_allocate`), `68-80` (`make_review`, the downgrade-only rule at line 75). `code/app/committee/risk.py:14-36`. `code/app/committee/sizing.py:15-18` (`cap_for`). `code/app/committee/record.py:17-26`.
4. **Concepts to look up:** `dataclass(frozen=True)` with `__post_init__`, `StateGraph.add_conditional_edges`, `TypedDict(total=False)`, `Decimal.quantize`, `min` with a `Decimal` default, `model_copy(update=...)` in pydantic.
5. **Concept questions before coding:**
   - Q: Why must a flag default to off? <details><summary>Answer key (tutor only)</summary>The default graph is the one the tests and the 27 Nov results describe. A new module must not change a run until someone turns it on on purpose.</details>
   - Q: Why does the risk officer check the sized position and not the request? <details><summary>Answer key (tutor only)</summary>Sizing is the step that makes the position legal. If the risk officer checked the request, a 6% request could be refused even when the sized 3% is allowed.</details>
   - Q: Why can the judge only downgrade? <details><summary>Answer key (tutor only)</summary>An upgrade from PASS to BUY would let a second opinion override the chair. The chair decides; the judge can only stop a BUY.</details>
6. **Pseudocode:**
   1. `CommitteeFlags.__post_init__`: refuse `negotiation` without `sizing`; refuse a negative `retention_days`.
   2. `build_committee_graph`: pick the node after research, after debate and after chair from the flags; add each optional node and its edges; chain retention and export after the record.
   3. `scope(name, fn)`: pass the node only the keys in `READS[name]` that are present in state; `guarded` still sees the full state for audit counts.
   4. `make_size`: if negotiation is off, `size_position` with the exposure; if on, `negotiate` between the PM number and the cap, and keep the result in state.
   5. `make_review`: call `review_debate`; keep the chair's PASS as PASS; set `changed` against the chair's decision.
   6. `write_record`: write under `records/<requested_by>/`, after checking the name with `SAFE_OWNER`.
7. **Learner writes:**
   - [ ] `CommitteeFlags` and its checks.
   - [ ] `READS` and `scope`, with a test that a node cannot see `transcript` from `risk_officer`.
   - [ ] The sizing node with and without negotiation.
   - [ ] The review node with the downgrade-only rule.
   - [ ] The total-exposure breach in `assess_risk`.
8. **Review checklist (tutor):**
   - Every new state key is declared in `CommitteeState` (`state.py`), or LangGraph refuses the write.
   - No node returns a `Decimal`; values become strings first (`make_allocate` line 62).
   - `make_review` never returns `final_decision` set to BUY when the chair said PASS.
   - The default flags add no node: `test_default_flags_add_no_nodes`.
9. **Common mistakes:**
   - Adding a node to the graph but not to `READS`, so it reads nothing. Spot it: the node sees an empty dict and fails. Fix: add its fields.
   - Scoping the `guarded` wrapper the wrong way round, which loses the case id. Spot it: audit events with an empty `run_key`. Fix: `guard` wraps `scope`, not the reverse.
   - Forgetting that the existing tests hardcode 5% and 45%. Spot it: `test_debate` and `test_sizing_and_contract_net` fail. Fix: update the expected values and say so.
10. **Verify:** `cd code && python -m pytest tests/test_committee_wiring.py tests/test_pm_caps.py tests/test_debate.py tests/test_sizing_and_contract_net.py -q`. Pass: 16 new tests plus the updated ones pass, and the full suite is green.
11. **Known reference issues:** the offline seats in `committee_seats` are rules, not LLM bids; a live seat would need an LLM call and its own test. The total-exposure cap assumes the caller passes the true book exposure; nothing reads a portfolio yet.
12. **Recall questions after the stage:**
    - What does `READS` protect, and what does it not protect? <details><summary>Points a good answer must contain</summary>It stops a node reading state it does not need. It does not replace `user_id` filtering: the actor comes from the run config, which the scope does not touch.</details>
    - Why is the PM cap in Python and not in the sizing prompt? <details><summary>Points a good answer must contain</summary>A prompt can be argued with; a Python comparison cannot. The PM is also not told the cap, so its sizes do not cluster under it.</details>
13. **Done when:** `pytest` in `code/` passes (185 tests at the 28 Nov build), with the flags, the scoping and the caps each covered by a test.

**Phase 14 build pass end.**
- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the full P11 suite, with the count), *Read statically* (the flag branches and `READS`), and *Untested* (live seats, a live total-exposure feed, the LLM cost of the devil and judge).
- **Four senior interview questions:**
  1. How do you add an optional agent to a graph without changing the results of runs that do not use it? <details><summary>Answer hint</summary>A flag per node, default off, with a test that the default graph has the same nodes and the same calls.</details>
  2. Why does a per-node read scope matter when the state already holds only JSON values? <details><summary>Answer hint</summary>It limits what a prompt or a model can be shown and what a bug can read. Least privilege applies to state, not just to tools.</details>
  3. Why should a second opinion be able to lower a decision but not raise it? <details><summary>Answer hint</summary>The first decision carries the accountability and the risk gate. A reviewer that can only stop a trade cannot create exposure.</details>
  4. A cap changed from 5% to 3%. What else must change? <details><summary>Answer hint</summary>Every test that hardcodes the number, the prompt text that states it, the docs, and the ADR. The owner's decision must be recorded, not just coded.</details>

