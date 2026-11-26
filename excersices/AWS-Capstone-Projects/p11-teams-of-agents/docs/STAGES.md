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

Delivers: fail-fast `get_llm`, `LLMOutputError` parsing, Pydantic contracts, fixtures loaded into models, and the scripted fake LLM. Done when (PHASES P0): `test_missing_llm_settings_fail_fast` passes; every fixture loads into its model; `test_committee_fixture_has_20_cases_for_known_companies` passes. Two of these tests cannot be collected until later phases. Stage 0.1 and Stage 0.2 say how to check them now.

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
    Pass: `ValueError: LLM settings missing: ...` naming the three variables and no values. The reference test `test_missing_llm_settings_fail_fast` is in `tests/test_failure_escalation.py`, which cannot be collected until Phase 4 (see known issues below).
11. **Known reference issues:**
    - `code/app/core/llminfo.py:9` runs `load_dotenv(override=True)` at import, so a `.env` file overrides variables already exported in the shell. Read statically; not in the README. Ask the learner whether that override is wanted.
    - `code/app/core/llminfo.py:16` sets `max_tokens=400` by default, and the claims CLI uses that default (`code/app/cli.py:37`). A long invoice's extraction JSON can truncate and fail to parse. Read statically; untested.
    - `code/tests/test_failure_escalation.py:5-8` imports the claims graph at module top, so `test_missing_llm_settings_fail_fast` (lines 61-65) cannot run until the graph exists. Use the one-line check above until then.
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
    Pass: `4`, then `5 20 True`. The 20-case count is also asserted in `test_debate.py`, which cannot be collected until Phase 5.
11. **Known reference issues:**
    - `code/tests/test_debate.py:7-13` imports the committee graph at module top. `test_committee_fixture_has_20_cases_for_known_companies`, named in PHASES P0 as a Phase 0 test, cannot be collected until Phase 5. Check the count by hand here.
    - `code/app/claims/schemas.py:32` and `code/app/claims/store.py:12` repeat the same id regex. Two copies can drift apart. Read statically.
12. **Recall questions after the stage:**
    - Where is a text amount parsed, and by which function? <details><summary>Points a good answer must contain</summary>Parsed in Python by `parse_amount` in the extractor node (`nodes_intake.py:26-27`), not in the schema.</details>
    - What does `Field(min_length=1)` on `Company.facts` protect against? <details><summary>Points a good answer must contain</summary>A company with no facts gives the debate nothing to cite, so every argument would fail the citation check.</details>
    - Why do the claims loaders return raw dicts? <details><summary>Points a good answer must contain</summary>The `expected` block is for the live check only and must not reach app logic (`claims.py` loader docstring).</details>
13. **Done when:** the verify command prints `4`, then `5 20 True`, and a deliberately bad gold label (`"HOLD"`) fails validation.

### Stage 0.3: Scripted fake LLM and conftest

1. **Goal:** a strict fake chat model that counts calls and fails loudly on an overrun, plus pytest fixtures for the loaded data.
2. **Files the learner creates or edits:** `tests/helpers.py`, `tests/conftest.py`. Copy `code/pytest.ini` unchanged to the learner folder root.
3. **Reference:** `code/tests/helpers.py:13-14` (ScriptOverrun), `17-26` (RecordingFakeChat), `29-55` (reply builders), `59-92` (`script_c1001` to `script_c1004`). `code/tests/conftest.py:10-22` (fixtures). `code/pytest.ini:1-3`.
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
11. **Known reference issues:** none in the README. Read statically: none that change results. The import-order note in Stage 0.2 applies to the test files.
12. **Recall questions after the stage:**
    - Why must `ScriptOverrun` escape the node guard? <details><summary>Points a good answer must contain</summary>The guard catches `Exception` only. A `BaseException` passes through, so the test fails instead of retrying or escalating.</details>
    - How does a test assert the number of model calls? <details><summary>Points a good answer must contain</summary>`len(llm.seen)`. Failed attempts count too, because each retry is a call (NFR-7).</details>
    - Why must the scripted replies be in order? <details><summary>Points a good answer must contain</summary>The graph calls the model in a fixed order. A reply in the wrong place shows up as a wrong category or an extra-call failure.</details>
13. **Done when:** the verify command prints `4` and raises `ScriptOverrun` on the fifth call, and all four `script_c100x` functions exist.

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

## Phase 2: Citations and policy matcher (extra)

Delivers: the shared citation gate, the intake and extractor with the sum check, and the policy matcher. Done when (PHASES P2): `test_citations.py` passes; an uncited finding is rejected; an extractor sum mismatch raises (`test_failure_escalation.py`). The first and last checks need committee modules and the graph, so Stage 2.1 and Stage 2.2 say how to check them now.

### Stage 2.1: Citation gate

1. **Goal:** a finding or committee point with a missing or unknown id raises `CitationError`.
2. **Files the learner creates or edits:** `app/core/citations.py`, `app/claims/citations.py`. Copy `code/tests/test_citations.py` unchanged into `tests/` once Phase 5 exists.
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
11. **Known reference issues:** `code/tests/test_citations.py:6-7` imports `app.committee.debate` and `app.committee.schemas` at module top. The file cannot be collected until Phase 5, so run the check by hand until then.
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
    - `code/tests/test_failure_escalation.py:48-58` (the sum-mismatch test) needs the graph, so it passes only after Phase 4.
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
   - `range(max_retries)`, which gives two attempts. The test expects three (`test_failure_escalation.py:25`).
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
3. **Reference:** `code/app/claims/fraud_rules.py:8-10` (constants), `13-16` (RuleHit), `19-28` (`fraud_rule_hits`; early 22-23; frequent 24-25; high 26-28). `code/app/claims/prompts.py:37-43` (`fraud_prompt`). `code/app/claims/nodes_money.py:35-59` (`make_flag_fraud`; LLM gate 43-44; codes 45-50; hash 51; fraud dict 52-56). Full builder for comparison: `code/app/claims/graph.py:41-79`.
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
    - The reference graph (`code/app/claims/graph.py:41-79`) wires every node at once. This stage needs the temporary `flag_fraud -> END` edge, which the reference does not show.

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
3. **Reference:** `code/app/claims/store.py:12` (SAFE_ID), `15-18` (`_path`), `21-29` (`write_once`), `32-37` (`Ledger`), `40-47` (`HumanQueue`).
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
    - A crash mid-write leaves a partial JSON file (`code/app/claims/store.py:4`; README open issue, `code/README.md:92`). Read statically: a later `write_once` on that file raises `JSONDecodeError`, not `FileExistsError`. The guard then retries the settle and escalates, so the claim can never settle without manual repair. This consequence is not in the README.
12. **Recall questions after the stage:**
    - What is the failure if the store uses mode `"w"`? <details><summary>Points a good answer must contain</summary>A double click or a retry overwrites the first record, so the approved record can change after settlement.</details>
    - Why does `_path` run before any file is opened? <details><summary>Points a good answer must contain</summary>The validated id is the only input to the path, so no unsafe id reaches the file system.</details>
    - What does a second settle return? <details><summary>Points a good answer must contain</summary>The first record, unchanged, with no new file.</details>
13. **Done when:** the verify checks give one file, the first record returned on a second call, and `ValueError` for `../x`.

### Stage 4.2: Human approval interrupt and hash check

1. **Goal:** a rejection pauses at `human_approval`; the resume must echo the proposal hash; a mismatch escalates instead of settling.
2. **Files the learner creates or edits:** `app/claims/nodes_final.py` (`make_human_approval`), `app/claims/graph.py` (`route_after_fraud`, `route_after_review`, `claim_config`, `start_claim`).
3. **Reference:** `code/app/claims/nodes_final.py:14-47` (`make_human_approval`; interrupt 20-25; bound check 30-32; mismatch 33-40; approval 41-45). `code/app/claims/graph.py:20-27` (routes), `30-38` (`claim_config`, `start_claim`).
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
3. **Reference:** `code/app/claims/nodes_final.py:50-75` (`make_settle`; rejected branch 56-61; amount 62; record 63-72; return 73). `code/app/claims/nodes_final.py:78-90` (`make_escalate`). `code/app/claims/graph.py:41-79` (`build_claims_graph`; chain 63-71; fraud edges 72-75; review 76; settle 77; checkpointer 79).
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
    - `code/app/claims/nodes_final.py:56-58` raises `RuntimeError` inside the guarded settle. The guard retries a bug twice before escalating (ADR-002 consequences).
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
   - Q: Why does `apply_risk_gate` return the override flag too? <details><summary>Answer key (tutor only)</summary>The record must show `overridden_by_risk`, so an auditor sees that the chair's BUY was overturned (`test_debate.py:56`).</details>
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
   - `>=` on position, so 5 fails. Spot it with `test_debate.py:81-82`.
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
   - Returning only `final_decision`. The record and `test_debate.py:54` need `llm_decision`.
   - Checking membership before the empty check, so an empty list passes `all()`.
   - Forgetting `ensure_ascii=False`, which escapes non-ASCII text in the prompt.
10. **Verify:** before Stage 5.3, with a throwaway script: `make_chair` with a reply `{"decision":"BUY","rationale":"x","cited_fact_ids":["F-01"]}` and state risk `{"passed": false, "breaches": ["POSITION_ABOVE_5_PCT"]}` gives `final_decision` PASS and `overridden_by_risk` True. After Stage 5.3, run `pytest tests/test_debate.py -q -k "risk_breach or uncited"`.
11. **Known reference issues:** none in the README. Read statically: the round update (`debate.py:50-51`) and the router (`graph.py:28-31`) must change together; a change to either breaks the two-round test.
12. **Recall questions after the stage:**
    - How many LLM calls does a two-round debate plus the chair make? <details><summary>Points a good answer must contain</summary>Five: bull, bear, bull, bear, chair (`test_debate.py:31`).</details>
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
    - Which status marks an uncited argument? <details><summary>Points a good answer must contain</summary>`no_decision`, with `final_decision` `NO_DECISION` (`test_debate.py:66-67`).</details>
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
3. **Reference:** `code/tests/fixtures/claims.json:12`, `22`, `32`, `42` (the `expected` blocks). `code/app/cli.py:44-52` (prints the outcome, no comparison). Drills: `code/tests/test_failure_escalation.py:15-31` (malformed JSON), `61-65` (missing settings), `code/tests/test_approval.py:51-63` (wrong hash), `code/app/cli.py:43-45` (reject then uphold).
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
    - Fixture decisions (`approve`, `reject`) differ from the ledger's (`approved`, `approved_on_review`, `rejected_upheld`; `code/app/claims/nodes_final.py:59-61`). The check must map them.
    - `claims.json:32` expects decision `reject` with amount `18000.00` for C-1003. That amount is reached only after an overturn; an uphold settles `0.00` (`nodes_final.py:62`). The fixture's `reject` means the proposal outcome, not the settled decision. Read statically.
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
3. **Reference:** none for the saver. The reference uses `InMemorySaver` at `code/app/claims/graph.py:79`, and `build_claims_graph` takes an optional `checkpointer` at `code/app/claims/graph.py:46`. The README says the Postgres checkpointer is not built (`code/README.md:75`). DESIGN section 12, Q3, and ADR-002 consequences name the gap.
4. **Concepts to look up:** `langgraph.checkpoint.postgres.PostgresSaver` (or the async variant), `psycopg_pool.ConnectionPool`, the saver's `setup()` method, `thread_id`, `autocommit` on the connection. Check each name against the installed version, because the reference's requirements are lower bounds only (`code/requirements.txt:1`).
5. **Concept questions before coding:**
   - Q: Why is the claim id the thread id? <details><summary>Answer key (tutor only)</summary>After a restart the same thread id finds the saved pause. `claim_config` sets it (`code/app/claims/graph.py:30-31`).</details>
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
