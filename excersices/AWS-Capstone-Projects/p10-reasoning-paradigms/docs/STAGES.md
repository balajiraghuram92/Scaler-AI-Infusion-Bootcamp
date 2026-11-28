# P10 Reasoning paradigms: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p10-reasoning-paradigms/` (it does not exist yet; the learner creates it in Stage 1.1). Reference: `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/code/`.
Paths in the "Files" items are relative to the learner folder, so `app/core/schemas.py` means `excersices/Capstone-Practice/p10-reasoning-paradigms/app/core/schemas.py`.
Reference line numbers were read from the real files on 26 Nov 2026 and were not run. Treat the reference as an answer key that may be wrong.

Tutor rules for this project:
- Keep answer keys hidden until the learner has answered the concept questions.
- The fixture numbers are hand-checked: surprise % is 8.00, 5.00, -2.00, -2.00, -8.00 for QBRX, ZHLF, TQNL, MRDK, KSTQ. Use them when the learner's output disagrees.
- The whole project is offline. Every stage runs with `python -m pytest ... -q` from the learner folder. No stage needs a `.env` file until Phase 12.

## Module warm-up (once, before Phase 1)

Ask these four questions first. Let the learner answer before you move on.

1. Why does `Task` have no answer-key field, and which test enforces it?
<details><summary>Answer key (tutor only)</summary>

`Task` (reference `code/app/core/schemas.py:35-40`) holds only `question`, `policy` and `companies`. The only place the key is read is the scorer, through `Fixture.answer_key`. The test is `test_task_type_has_no_answer_key` in `code/tests/test_fixture.py:23-24`, which checks `"answer_key" not in Task.model_fields`. A leak would inflate scores without any error (benchmark contamination).
</details>

2. Why use `Decimal` for EPS and surprise %, and not `float`?
<details><summary>Answer key (tutor only)</summary>

`float` cannot hold 0.1 or 1.26 exactly, so a surprise at the +5.00 boundary can come out as 4.9999. The call rule `surprise % >= +5.0` would then flip. The reference uses `Decimal` with `quantize(..., ROUND_HALF_UP)` in `code/app/tools/desk_tools.py:19-24`. The learner should say that `Decimal("1.26")` keeps the exact value.
</details>

3. A paradigm's reply cannot be parsed. What does the paradigm return, and what does the harness do if a paradigm raises?
<details><summary>Answer key (tutor only)</summary>

The paradigm returns `Result` with `answer=None` (see `code/app/core/schemas.py:55-62`). `score_answer(None, ...)` gives total 0 with the note "no valid answer" (`code/app/core/scoring.py:41-43`). If a paradigm raises, the harness catches it with `except Exception` in `code/app/harness.py:35-36` and writes an error row, so the other six still run.
</details>

4. ReAct on the fixture makes 11 LLM calls. Where does each number come from?
<details><summary>Answer key (tutor only)</summary>

Five companies, each needs one `lookup_company` turn and one `surprise_pct` turn (10 calls), then one turn with `final` (1 call). The scripted version is `react_script` in `code/tests/fakes.py:70-85`. The cap is 12 steps (`code/app/paradigms/react.py:15`), so one spare turn is allowed.
</details>

---

## Phase 1: Scaffold, fixture and scoring

Delivers: the folder, the fixture, the typed contracts, the scorer, and the fail-fast config. Done when (PHASES.md): `pytest tests/test_fixture.py tests/test_scoring.py tests/test_config.py tests/test_llminfo.py` passes, a perfect answer scores 1.0, a key tie accepts either order, and a missing key id is refused.

### Stage 1.1: Folder, contracts, fixture loader

**Goal:** the folder exists, `app/core/schemas.py` and `app/core/fixture.py` load the fixture, and the key is split away from `Task`.

**Files the learner creates or edits:** `requirements.txt`, `pytest.ini`, `.env.example` (variable names only), `tests/fixtures/earnings_week.json`, `app/__init__.py`, `app/core/__init__.py`, `app/core/schemas.py`, `app/core/fixture.py`, `tests/__init__.py`, `tests/conftest.py`, `tests/test_fixture.py`.

**Reference:**
- `code/app/core/schemas.py:8-69` (Call and Guidance at 8-9, Company 12-18, AnswerKey 21-23, Fixture 26-32, Task 35-40, DeskAnswer 43-52, Result 55-62, Score 65-69)
- `code/app/core/fixture.py:9-38` (`load_fixture` 9-18, `to_task` 21-23, `answer_key` 26-27, `_check_consistency` 30-38)
- `code/tests/fixtures/earnings_week.json:1-58` (the five companies and the answer key at lines 48-57)
- `code/requirements.txt:1-5`, `code/pytest.ini:1-4`, `code/.env.example` (names only; do not copy values)
- `code/tests/conftest.py:14-26`

**Concepts to look up:** `pydantic.BaseModel`, `pydantic.Field`, `typing.Literal`, `Decimal` (string constructor), `Fixture.model_validate`, `pydantic.ValidationError`, `json.JSONDecodeError`, `pytest.fixture(scope="session")`.

**Concept questions before coding:**
1. Why is the `Call` type a `Literal` and not a plain `str`? What does a `Literal` stop?
<details><summary>Answer key (tutor only)</summary>A `Literal` limits the field to a fixed set of values, so a typo fails validation instead of passing as free text. Pydantic checks it when the model is built, so a bad call word never reaches the scorer.</details>
2. `_check_consistency` checks two things about the key. What are they, and why does a key that misses one company break scoring?
<details><summary>Answer key (tutor only)</summary>The key must list every company id exactly once, and the calls dict must cover every id (pseudocode step 7 also rejects duplicate ids). A key that misses a company would score that company's pairs or calls wrongly with no error, so the check runs at load (common mistake 2).</details>
3. Why does `load_fixture` turn a missing file into `ValueError` and not let `FileNotFoundError` escape?
<details><summary>Answer key (tutor only)</summary>Callers then handle one error type for bad input. Pseudocode step 4 maps read and parse errors to `ValueError`, so the message names the file problem in one place.</details>

**Pseudocode:**
1. Create the folder layout from `code/README.md` the Layout section of `code/README.md`, without the `app/paradigms` and `app/tools` contents yet.
2. Write `schemas.py`: one class per model in `docs/DESIGN.md` section 6. Money fields are `Decimal`. `AnswerKey` has tie groups (`list[list[str]]`). `Task` has no key field.
3. Write the fixture JSON with five companies. Keep one tie in the key (MRDK and TQNL share a group), and one boundary (ZHLF is exactly +5.00 with raised guidance).
4. Write `load_fixture(path)`: read the file, turn read and parse errors into `ValueError`, validate with `Fixture.model_validate`, then run the consistency check.
5. Write `to_task(fixture)` that builds a `Task` from question, policy and companies only.
6. Write `answer_key(fixture)` that returns `fixture.answer_key`.
7. Write `_check_consistency(fixture)`: no duplicate ids; the key lists every id exactly once; the calls dict covers every id. Raise `ValueError` with a clear message.

**Learner writes:**
- [ ] `excersices/Capstone-Practice/p10-reasoning-paradigms/` folder and the files above.
- [ ] `schemas.py` with `Company`, `AnswerKey`, `Fixture`, `Task`, `DeskAnswer` (with the call normaliser), `Result`, `Score`.
- [ ] `earnings_week.json`: five companies, the question, the policy, the key with the MRDK/TQNL tie.
- [ ] `fixture.py` with `load_fixture`, `to_task`, `answer_key`, `_check_consistency`.
- [ ] `tests/test_fixture.py` with at least the key-coverage test and the no-key-in-Task test.

**Review checklist (tutor):**
1. Every money field is `Decimal`, and the JSON stores them as strings such as `"2.16"`, not floats.
2. `Task` has exactly `question`, `policy`, `companies`. No `answer_key`, and no `Fixture` reference.
3. `_check_consistency` runs inside `load_fixture`, not only in a test.
4. The fixture policy text includes the three call rules in order, and the ZHLF boundary (+5.0 and raised) is present.
5. The `ValueError` messages name the problem (for example "answer key calls must cover every company_id") and never print a secret.
6. `.env.example` lists names only, with no values.

**Common mistakes:**
- Using `float(...)` in `schemas.py`. Spot it by a `float` annotation on an EPS field. The fix is `Decimal`.
- Forgetting the consistency check, so a broken key loads silently. Spot it by deleting a key id in a scratch copy and seeing no error.
- Building `Task` with `Fixture.model_dump()`, which carries the key along. Spot it by `hasattr(task, "answer_key")` returning True.

**Verify:** `python -m pytest tests/test_fixture.py -q` from the learner folder. A pass shows 4 or more tests passed. Check by hand that `load_fixture` returns five companies.

**Known reference issues:** The reference does not refuse a zero consensus at load. It only fails later, inside the tool or the reflexion check (`code/README.md:154`). Keep the fixture consensus values non-zero. Check `.env.example` on first install only for names (`code/README.md`, Layout line 31).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why keep the answer key out of `Task`? Good answer: a leak inflates scores silently; `Task` is what the paradigms see; a test enforces it.
2. What does `_check_consistency` catch? Good answer: duplicate ids; a key missing or repeating a company; calls missing a company.
3. Why `Decimal` in the fixture? Good answer: exact arithmetic at the call boundary; `float` can flip a +5.00 result.
</details>

**Done when:** `test_fixture.py` passes, `load_fixture` returns five companies, and `to_task` has no key attribute.

### Stage 1.2: Scoring

**Goal:** `app/core/scoring.py` scores any `DeskAnswer` against the key, with ties and missing companies handled.

**Files the learner creates or edits:** `app/core/scoring.py`, `tests/test_scoring.py`.

**Reference:**
- `code/app/core/scoring.py:13-58` (weights 13-14, `ranking_score` 17-31, `call_score` 34-38, `score_answer` 41-58)
- `code/tests/test_scoring.py:14-64`
- ADR: `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/docs/adr/ADR-002-scoring-and-ties.md` (the rule and the alternatives)

**Concepts to look up:** `itertools.combinations`, `pytest.approx`, `dict.get`, the pairwise accuracy idea (pairs tied in the key are excluded), `round(x, 4)`.

**Concept questions before coding:**
1. With the fixture key, how many strictly ordered pairs are there?
<details><summary>Hint (tutor only)</summary>5 companies give 10 pairs. One pair is tied, so 9 are strict.</details>
2. What should `ranking_score` return for a ranking that lists QBRX twice and drops KSTQ?
<details><summary>Answer key (tutor only)</summary>0.0. The sorted ranking does not equal the sorted key ids (QBRX twice, KSTQ missing), so the permutation check in pseudocode step 1 returns 0.0 before any pair logic.</details>
3. Why exclude tied pairs instead of scoring them as wrong?
<details><summary>Answer key (tutor only)</summary>A pair tied in the key has no right order, so either order is correct. Scoring it as wrong would punish a correct answer (the either-order test covers this).</details>

**Pseudocode:**
1. Flatten the key into a list of ids. If the answer ranking is not a permutation of those ids (compare sorted lists), return 0.0.
2. Build a `tier` map: company id to its group index in the key. Build a `position` map from the answer ranking.
3. Build the list of pairs whose tiers differ. If it is empty, return 1.0.
4. For each pair, the better company is the one with the lower tier index. Count the pair as correct if the better company has the smaller position.
5. Return correct divided by total pairs.
6. `call_score`: if the key has no calls, return 1.0. Otherwise count matches over the key's ids and divide.
7. `score_answer`: if the answer is None, return a `Score` of zeros with the note "no valid answer". Otherwise add notes for a non-permutation ranking and for call keys that do not match, then combine with the two weights.

**Learner writes:**
- [ ] `RANKING_WEIGHT` and `CALL_WEIGHT` constants, both 0.5.
- [ ] `ranking_score(ranking, key_groups) -> float`.
- [ ] `call_score(calls, key_calls) -> float`.
- [ ] `score_answer(answer, key) -> Score`.
- [ ] `tests/test_scoring.py` covering: perfect answer 1.0; either order inside the tie 1.0; one swap 8/9; missing company 0; repeated company 0; all-tied key 1.0; one wrong call 0.8; `None` answer 0.

**Review checklist (tutor):**
1. The permutation check uses `sorted(...)` on both sides before any position logic.
2. Pairs with equal tier are excluded, not counted as correct.
3. The "better" company is the lower tier index, and the pair counts when `position[better] < position[worse]`.
4. An all-tied key returns 1.0 and does not divide by zero.
5. `score_answer(None, ...)` returns zeros, and the note text matches the test ("no valid answer").
6. Totals are weighted by the two constants, not hard-coded 0.5.

**Common mistakes:**
- Counting tied pairs as wrong. Spot it: the either-order tie test fails with 0.9 instead of 1.0.
- Dividing by all pairs, not strict pairs. Spot it: the perfect answer scores below 1.0 on the fixture.
- Checking permutation after scoring. Spot it: a duplicate id still gets a partial pair score.

**Verify:** `python -m pytest tests/test_scoring.py -q` from the learner folder. A pass shows all scoring tests green. Check by hand that a one-swap answer gives 8/9 = 0.8889.

**Known reference issues:** None for this stage in `code/README.md`. The equal weights are a judgement (ADR-002, Consequences). Quote the weights whenever you quote a total.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is a one-swap error worth one pair (1/9) and not zero? Good answer: pairwise accuracy gives partial credit; exact match scores a neighbour swap as zero.
2. What does an all-tied key score? Good answer: 1.0, because there are no strict pairs, and the code returns 1.0 explicitly.
3. What happens when the answer lists a company twice? Good answer: the permutation check fails, so the ranking score is 0.0 before any pair logic.
</details>

**Done when:** `test_scoring.py` passes and the one-swap test gives 8/9.

### Stage 1.3: Config, prices, the LLM helper and sampling knobs

**Goal:** `app/config.py` loads prices and computes cost in `Decimal`; `app/core/llminfo.py` returns a chat model, fails fast when config is missing, and takes `top_p` and `top_k` next to `temperature` (range-checked, with `top_p` refused alongside `temperature`). The sampling knobs are the site's sampling lab (6.3) without the interactive part.

**Files the learner creates or edits:** `app/config.py`, `config/prices.json`, `app/core/llminfo.py`, `tests/test_config.py`, `tests/test_llminfo.py`.

**Reference:**
- `code/app/config.py:11-43` (paths 11-13, `Prices` 19-23, `load_prices` 26-36, `estimate_cost` 39-43)
- `code/app/core/llminfo.py:8-39` (`DEFAULT_MAX_TOKENS` 8, `DEFAULT_TEMPERATURE` 9, `_env` 12-13, `get_llm` 16-39, temperature range check 20-21, env check 26-30, `settings` dict 31-38, `ChatAnthropic` 39)
- `code/app/core/llminfo.py:16-24` (the signature with `top_p` and `top_k`, and the docstring on the one-knob rule), `:25-34` (the range checks and the not-both rule), `:51-55` (the knobs added to `settings` only when set), `:56` (`ChatAnthropic`)
- `code/config/prices.json:1-6` (labelled as reference assumptions)
- `code/tests/test_config.py:11-37`, `code/tests/test_llminfo.py:8-32` (the fail-fast and max-tokens tests, then the temperature range and pass-through tests), and the three knob tests at the end of `code/tests/test_llminfo.py` (`_configure` helper first)

**Concepts to look up:** `pathlib.Path(__file__).resolve().parent`, `json.loads`, `pydantic.Field(ge=0)`, `Decimal(int) / Decimal(1000)`, `Decimal.quantize`, `dotenv.load_dotenv`, `os.getenv`, `str.removesuffix`, `langchain_anthropic.ChatAnthropic`, `pytest.raises(..., match=...)`, `monkeypatch.setenv`, nucleus sampling (top-p), top-k, keyword arguments with `None` defaults, the ChatAnthropic fields `top_p` and `top_k`.

**Concept questions before coding:**
1. Why is `estimate_cost` in `Decimal` when the token counts are estimates anyway?
<details><summary>Answer key (tutor only)</summary>Money maths stays exact in `Decimal`, the same rule as the surprise maths. Estimated token counts still multiply by a price, and a float would let the cost drift in the last digit (pseudocode step 4).</details>
2. `get_llm` makes no network call. Why is that the property the offline tests depend on?
<details><summary>Answer key (tutor only)</summary>The offline suite must run without a `.env` or a network. `get_llm` only builds the `ChatAnthropic` object, so the tests can check config errors without a call (pseudocode step 7).</details>
3. What must `get_llm` do when `AZURE_API_KEY` is empty, and why not return a canned answer?
<details><summary>Answer key (tutor only)</summary>It must raise `ValueError` before any call, naming the variables. A canned answer looks like a real model reply, and a run would print six rows of fake results (recall 3 in this stage).</details>
4. What does `top_k=3` do to the next-word distribution?
<details><summary>Answer key (tutor only)</summary>It keeps only the three most likely words, rescales their probabilities to sum to 1, and drops the rest. Nothing else changes.</details>
5. Why does `get_llm(top_p=0.9)` fail with the default temperature?
<details><summary>Answer key (tutor only)</summary>The default temperature is 0.0, which is set. The provider advises changing one of temperature and top_p, so the code makes the caller pass `temperature=None` with `top_p`. The error names that choice.</details>

**Pseudocode:**
1. `config.py`: set `CODE_DIR` as the parent of `app/`. Set `PRICES_PATH` and `FIXTURE_PATH` from it.
2. `Prices`: a Pydantic model with `label`, `currency`, and two `Decimal` prices that cannot be negative.
3. `load_prices(path)`: read JSON, turn missing file and bad JSON into `ValueError`, then validate. Turn validation errors into `ValueError` with "invalid".
4. `estimate_cost(input_tokens, output_tokens, prices)`: convert each side to `Decimal`, divide by 1000, multiply by the price, add, and quantize to six places.
5. `llminfo.py`: `load_dotenv()`, then read three variables with `os.getenv(name) or ""` and `.strip()`.
6. Strip any trailing `/v1/messages` from the endpoint. If endpoint, model name or key is empty, raise `ValueError` that names the three variables and never prints their values.
7. Return `ChatAnthropic(...)` with model, key, base URL, max tokens and temperature 0.0. Reject `max_tokens <= 0` before anything else.
8. Add `top_p: float | None = None` and `top_k: int | None = None` after `temperature`.
9. Refuse `top_p` outside (0, 1]; refuse `top_k` below 1; refuse `top_p` when `temperature` is not None. Each check runs before `load_dotenv` and before `ChatAnthropic`.
10. Put each knob into the `settings` dict only when it is not None, next to the temperature.
11. Tests: a pass-through test reads `.top_p` and `.top_k` from the built object; the refusal tests match the words `top_p`, `top_k` and `not both`.

**Learner writes:**
- [ ] `config/prices.json` with the label "Decided 28 Nov: reference default ... reference assumptions ...", currency, and two prices as strings.
- [ ] `config.py` with paths, `Prices`, `load_prices`, `estimate_cost`.
- [ ] `llminfo.py` with `get_llm(max_tokens, temperature)` that fails fast, and refuses a temperature outside 0 to 1 (`None` leaves the setting out), plus the `top_p` and `top_k` parameters, their three checks and the two settings lines.
- [ ] `tests/test_config.py`: shipped label is a reference assumption; missing file refused; negative price refused; cost of 1000 in and 2000 out equals `Decimal("0.011")`.
- [ ] `tests/test_llminfo.py`: empty env raises with `AZURE_HAIKU_ENDPOINT` in the message; `max_tokens=0` raises; the three knob tests and the `_configure` helper.

**Review checklist (tutor):**
1. `estimate_cost` converts ints with `Decimal(...)` before dividing. No float appears in the maths.
2. `load_prices` maps `FileNotFoundError` and `JSONDecodeError` to `ValueError`, and `ValidationError` to `ValueError` with "invalid".
3. The `get_llm` error message names the variables but does not print their values.
4. `get_llm` does not call the model or the network. It only constructs `ChatAnthropic`.
5. The price label contains "reference assumptions" and the shipped file keeps it.
6. `max_tokens` is checked before the env is read, so the test for it needs no env.
7. Each `top_p` and `top_k` check runs before `load_dotenv` and before `ChatAnthropic`, so a bad value fails before any call.
8. The not-both check sees the value after the default is applied: `get_llm(top_p=0.9)` must fail.
9. `top_k=0` is refused with a message that says `top_k`.
10. The settings dict gains a key only when the knob is set.
11. Nothing reads `.env` in the tests; they set the three variables with `monkeypatch`.

**Common mistakes:**
- Dividing with `/ 1000` on an `int`, then mixing in `Decimal`. Spot it: a `TypeError` on the price multiply, or a float result.
- Printing the endpoint in the error message. Spot it by reading the `ValueError` text; it must name variables only.
- Returning a fake model when config is missing. Spot it: `get_llm()` with empty env does not raise.
- Passing `top_p` into `ChatAnthropic` while `temperature` stays at 0.0, so the provider rejects the call. Check the not-both rule.
- Writing `top_p` as a percent (90). The range is 0 to 1.
- Forgetting `temperature is not None` in the not-both check, which refuses `temperature=None` with `top_p`.

**Verify:** `python -m pytest tests/test_config.py tests/test_llminfo.py -q` from the learner folder. A pass shows the reference assumption check and the fail-fast tests green, and `test_llminfo.py` gives `7 passed` (the three knob tests included). Check by hand that `estimate_cost(1000, 2000, prices)` returns `Decimal("0.011")` for the test prices.

**Known reference issues:**
- `code/README.md:144` (Verify on first install): check that `ChatAnthropic` accepts `model`, `api_key`, `base_url`, `max_tokens` in your installed `langchain-anthropic`. These names were written from memory.
- `code/app/core/llminfo.py:22`: the comment says it reads `code/.env`. `load_dotenv()` with no path searches upward from the calling file's folder, so it can also find a `.env` higher in the repo. Note this for the learner; it is not a test failure.
- Prices are reference assumptions, so every cost figure is an estimate (open-items table, `excersices/AWS-Capstone-Projects/README.md:66`).
- The field names `top_p` and `top_k` on `ChatAnthropic` are checked on the first install (`code/README.md`, "Verify on first install"). The interactive sampling lab stays out of scope (DESIGN row 13).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why `Decimal` for cost? Good answer: exact money maths; the same rule as the surprise maths; reference assumptions still need correct arithmetic.
2. Why is the no-network property important? Good answer: the offline suite must run without a `.env` or a network; `get_llm` only builds the object.
3. What should happen with no key? Good answer: `ValueError` before any call, so a run never prints six rows of zeros.
4. Why refuse top_p with temperature instead of sending both? Points: the provider advises one knob; the caller must choose, and the refusal happens before any call.
5. Why is top_k a whole number? Points: it counts the words kept; 2.5 has no meaning.
6. What does a `None` knob mean in `get_llm`? Points: the setting is left out of the request, so the provider's default applies.
</details>

**Done when:** `test_config.py` and `test_llminfo.py` pass, `test_llminfo.py` gives `7 passed`, and the empty-env test raises with the endpoint variable named.

**Phase 1 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the four Phase 1 test files, with the command), what was only read (the `get_llm` env names and the price reference assumption rule), and what is untested (a live Foundry call, which Phase 12 covers).
- **Senior interview questions (answer hints in the dropdown):**
  1. Why is `Decimal` used for EPS and surprise %, and what breaks with `float` at the +5.0 boundary?
  <details><summary>Answer key (tutor only)</summary>`float` cannot hold 1.26 or 0.1 exactly, so a surprise of exactly +5.00 can come out as 4.9999 and the Overweight rule flips. `Decimal("1.26")` keeps the exact value, and `quantize` with `ROUND_HALF_UP` fixes the display.</details>
  2. The scorer excludes key ties. Why not score a tied pair as wrong?
  <details><summary>Answer key (tutor only)</summary>A tie in the key means the facts are equal, so either order is correct. Scoring it as wrong would punish a legitimate answer and make the score depend on an accident of order.</details>
  3. `get_llm` makes no network call and fails fast. Why is that the right split?
  <details><summary>Answer key (tutor only)</summary>Config errors show up before the first paid call, and tests can check the failure without a network. A constructor that calls the API would make every test and every import slow and costly.</details>
  4. The model name lives in `.env`. What must never be printed, and where does the code enforce it?
  <details><summary>Answer key (tutor only)</summary>Values of the key and endpoint. `get_llm` raises a message that names the variables only (`code/app/core/llminfo.py:26-30`), and `tests/test_llminfo.py` checks the name, not a value.</details>

---

## Phase 2: Direct answer and chain of thought

Delivers: the shared meter, parser and prompt helpers, and two one-call paradigms. Done when (PHASES.md): the direct and chain-of-thought cases in `test_paradigms.py` reach 1.0 with one call each, an unparseable reply scores 0, and a decoy JSON before `FINAL:` is ignored.

### Stage 2.1: Meter, parser and prompts

**Goal:** the shared helpers exist: a `Meter` that counts calls and estimates tokens, `find_json_object` and `parse_answer`, and `ANSWER_FORMAT` with `render_task`.

**Files the learner creates or edits:** `app/core/meter.py`, `app/core/parsing.py`, `app/core/prompts.py`, `tests/fakes.py`, `tests/test_parsing.py`.

**Reference:**
- `code/app/core/meter.py:10-60` (`CHARS_PER_TOKEN` 10, `estimate_tokens` 13-15, `reply_text` 18-30, `Meter` 33-60, `ask` 42-48, `finish` 50-60)
- `code/app/core/parsing.py:11-33` (`find_json_object` 11-23, the `RecursionError` catch on line 19, `parse_answer` 26-33)
- `code/app/core/prompts.py:7-21` (`ANSWER_FORMAT` 7-12, `render_task` 15-21)
- `code/tests/fakes.py:1-50` (`ACCEPT` 14, `REVISE` 15, `scripted` 49-50; `EXPECTED_CALLS` 17-27 now lists nine paradigms); `code/tests/test_parsing.py:7-39`

**Concepts to look up:** `langchain_core.messages.HumanMessage`, `BaseChatModel.invoke`, `time.perf_counter`, `-(-n // 4)` (ceiling division), `json.JSONDecoder.raw_decode(text, idx)`, `json.JSONDecodeError`, `RecursionError`, `pydantic.ValidationError`, `langchain_core.language_models.fake_chat_models.GenericFakeChatModel`, `AIMessage`.

**Concept questions before coding:**
1. Why does `estimate_tokens` use the same rule for prompts and replies, and for every paradigm?
<details><summary>Answer key (tutor only)</summary>So every paradigm is counted the same way and the comparison is fair. The fakes report no provider usage (ADR-003), so the estimate is the one yardstick the paradigms share.</details>
2. `find_json_object` scans for `{` and calls `raw_decode` at each one. Why not `json.loads(text)` on the whole reply?
<details><summary>Answer key (tutor only)</summary>A reply often holds prose and more than one JSON object. `json.loads` on the whole text fails on the prose, so the parser must find the object inside it (pseudocode step 5).</details>
3. A model reply can nest JSON very deeply. What exception is caught, and why is that better than letting the run crash?
<details><summary>Answer key (tutor only)</summary>`RecursionError`. It is caught so the object is skipped and the paradigm continues; a crash would stop the run for one bad reply (common mistake 1 names the two exceptions).</details>

**Pseudocode:**
1. `meter.py`: `estimate_tokens(text)` returns zero for empty text and otherwise the ceiling of length divided by four.
2. `Meter.__init__` stores the model, paradigm name, a start time from `perf_counter`, and three counters at zero.
3. `Meter.ask(prompt)`: call the model with one `HumanMessage`, take `str(reply.content)`, add one to calls, add estimates for prompt and reply, return the text.
4. `Meter.finish(answer, steps)`: compute elapsed milliseconds, round to three places, return a `Result` with all counters.
5. `parsing.py`: `find_json_object(text, required)` loops over every `{`, calls `raw_decode`, skips `JSONDecodeError` and `RecursionError`, and returns the first dict that has all required keys.
6. `parse_answer(text)`: find an object with `ranking` and `calls`, then validate with `DeskAnswer.model_validate`. Return `None` on `ValidationError`.
7. `prompts.py`: `ANSWER_FORMAT` is one string that states the JSON shape and the call words. `render_task(task)` joins question, policy and the companies' facts (dumped as JSON with indent 2).

**Learner writes:**
- [ ] `meter.py` with `estimate_tokens` and `Meter` (`ask`, `finish`).
- [ ] `parsing.py` with `find_json_object` and `parse_answer`.
- [ ] `prompts.py` with `ANSWER_FORMAT` and `render_task`.
- [ ] `tests/fakes.py` with `scripted(replies)` built on `GenericFakeChatModel`, and `perfect_answer(key)`.
- [ ] `tests/test_parsing.py`: fenced JSON parses; bad shape is None; unknown call word is None; `"overweight"` normalises to `"Overweight"`; a deep-nesting input returns None.

**Review checklist (tutor):**
1. `estimate_tokens("")` returns 0, and the ceiling is computed with integers (`-(-n // 4)`), not `math.ceil` on a float.
2. `Meter.ask` increments `llm_calls` once per model call, and counts prompt and reply tokens.
3. `find_json_object` catches `json.JSONDecodeError` and `RecursionError`, and nothing wider.
4. `parse_answer` returns `None` on `ValidationError`; it never raises for a bad model reply.
5. `ANSWER_FORMAT` is defined once in `prompts.py`, not copied into each paradigm.
6. `render_task` puts the policy text in the prompt and never a key field.

**Common mistakes:**
- Catching `Exception` in `find_json_object`, which hides real bugs. Spot it by the catch clause: it must name the two exceptions.
- Counting calls inside the paradigm instead of in `Meter`. Spot it: a paradigm with a retry path reports the wrong `llm_calls`.
- Using `len(text) / 4` and a float. Spot it by a fractional token count in the `Result`.

**Verify:** `python -m pytest tests/test_parsing.py -q` from the learner folder. A pass shows all parsing tests green, and the deep-nesting test returns None without a crash.

**Known reference issues:**
- `code/README.md:151-155` (open issues): "An error row reports `llm_calls = 0`, because the `Meter` lives inside each paradigm." The `Meter` cannot be read after a crash. This is a known gap, not a bug to fix now.
- `code/README.md:118` (Review pass): `find_json_object` skips a reply nested past the recursion limit (`RecursionError`). Keep it.
- Fix pass (27 Nov): `Meter.ask` now joins a list-of-blocks reply as text (`reply_text`, `code/app/core/meter.py:18-30`). Before the fix, `str(content)` printed the Python list. `code/tests/test_meter.py` covers it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why one token rule for every paradigm? Good answer: the comparison must be fair; provider usage is absent from fakes (ADR-003).
2. Why `raw_decode` at each brace? Good answer: the reply can hold prose and several JSON objects; the first valid object with the required keys wins.
3. What does a deep-nesting reply produce? Good answer: a `RecursionError` that is caught, so the object is skipped and the paradigm does not crash.
</details>

**Done when:** `test_parsing.py` passes and `Meter.ask` counts one call per invoke.

### Stage 2.2: Direct and chain of thought

**Goal:** `direct` makes one call and returns a parsed answer; `chain_of_thought` makes one call and reads only the text after the last `FINAL:`.

**Files the learner creates or edits:** `app/paradigms/direct.py`, `app/paradigms/chain_of_thought.py`, and the two tests in `tests/test_paradigms.py`.

**Reference:**
- `code/app/paradigms/direct.py:13-20` (`run`)
- `code/app/paradigms/chain_of_thought.py:11-16` (`INSTRUCTION`), `19-28` (`run`), line 23 (the `rsplit` on `FINAL:`)
- `code/tests/test_paradigms.py:40-51` (direct unparseable; CoT decoy)

**Concepts to look up:** `str.rsplit("FINAL:", 1)`, `str.__contains__`, the `NAME` module constant, the paradigm signature `run(task, model) -> Result`.

**Concept questions before coding:**
1. Why does chain of thought ask for a `FINAL:` line instead of a plain JSON reply?
<details><summary>Answer key (tutor only)</summary>The model can reason in free text first. The `FINAL:` marker tells the parser where the answer starts, so working notes are never parsed as the answer.</details>
2. If the reply has no `FINAL:`, what should the paradigm parse? Why?
<details><summary>Answer key (tutor only)</summary>The whole reply (pseudocode step 5). The model may skip the marker and still give valid JSON, so parsing the whole reply keeps that answer.</details>
3. Why does the paradigm need `NAME`?
<details><summary>Answer key (tutor only)</summary>`NAME` is the key in `PARADIGMS` and the `result.paradigm` value the harness prints, so the registry and the table agree (recall 3 in this stage).</details>

**Pseudocode:**
1. `direct.run(task, model)`: make a `Meter` with `NAME`. Ask once with `render_task(task)` followed by `ANSWER_FORMAT`.
2. Parse the reply with `parse_answer`. Add a step "asked once for the answer".
3. If the answer is None, add a step that starts with "error:". Return `meter.finish(answer, steps)`.
4. `chain_of_thought.run`: ask once with `render_task(task)` and `INSTRUCTION`.
5. If `FINAL:` is in the reply, keep only the text after the last `FINAL:`. Otherwise keep the whole reply.
6. Parse the tail with `parse_answer`. Add a step, and an error step if the answer is None. Return `meter.finish`.

**Learner writes:**
- [ ] `NAME = "direct"` and `run` in `direct.py`.
- [ ] `NAME = "chain_of_thought"`, `INSTRUCTION` and `run` in `chain_of_thought.py`.
- [ ] Two tests in `tests/test_paradigms.py`: direct with an unparseable reply (1 call, score 0); chain of thought with a decoy JSON before `FINAL:` (score 1.0).

**Review checklist (tutor):**
1. Each paradigm makes exactly one `meter.ask` call.
2. Chain of thought parses only the tail after the last `FINAL:`, not the whole reply.
3. Each `run` returns `meter.finish(...)`, and never builds a `Result` by hand.
4. `NAME` matches the registry key that Phase 7 will use ("direct", "chain_of_thought").
5. Neither paradigm imports the answer key, and neither reads a field that could hold one.
6. An error step starts with "error:", because the harness looks for that prefix.

**Common mistakes:**
- Parsing the whole CoT reply, so a decoy JSON wins. Spot it: the decoy test returns the wrong ranking.
- Calling the model twice (for example to "check" the answer). Spot it: `llm_calls` is 2, not 1.
- A `NAME` that does not match the test's key. Spot it: `result.paradigm` differs from the name the harness uses.

**Verify:** `python -m pytest tests/test_paradigms.py -q -k "direct or chain_of_thought"` from the learner folder. A pass shows both paradigms reach 1.0 with `llm_calls == 1`.

**Known reference issues:** None listed for these two files in `code/README.md`. The CoT `FINAL:` split is simple. If the model writes `FINAL:` twice, the last one wins, which is what the design wants.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why parse only after `FINAL:`? Good answer: working notes can contain JSON-like text; the answer must be the last line.
2. Why does direct still count as one LLM call even when the reply is unreadable? Good answer: the call happened; the score is 0 and the call count is still 1 (test `test_direct_unparseable_reply_scores_zero`).
3. What does `NAME` buy the harness? Good answer: a stable key in `PARADIGMS` and a stable `result.paradigm` for the table.
</details>

**Done when:** the direct and CoT tests pass, each with one LLM call.

---

**Phase 2 end**

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_paradigms.py` direct and CoT cases, `test_parsing.py`, `test_meter.py`), *Read statically* (the `reply_text` join and the `FINAL:` split), and *Untested* (live parsing of real replies).
- **Senior interview questions (answer hints in the dropdown):**
  1. A reply can hold a decoy JSON before `FINAL:`. Why read only the text after the last `FINAL:`?
  <details><summary>Answer key (tutor only)</summary>The working notes are not the answer. Reading the last marker means a draft or a quoted example cannot win. The test `test_chain_of_thought_reads_only_the_final_line` pins this.</details>
  2. Why count calls in one place (`Meter.ask`) and not in each paradigm?
  <details><summary>Answer key (tutor only)</summary>One counter means the call budget (N2, N5) is measured the same way for every method. A count written in each paradigm would drift from the real calls.</details>
  3. Why does `reply_text` skip non-text blocks and never `str()` the list?
  <details><summary>Answer key (tutor only)</summary>A `str()` of a list prints the Python structure, so the parser sees quote characters and keys that the model never wrote. Joining only the text blocks gives the reply the model actually gave.</details>
  4. Token counts are `ceil(chars / 4)`. What does that estimate get wrong, and why keep it?
  <details><summary>Answer key (tutor only)</summary>It is wrong for JSON with many digits, which tokenises differently from prose. It is kept because the same rule runs for every paradigm and for the fakes, so the ordering is fair even if the absolute numbers are not (ADR-003).</details>

---

## Phase 3: Self-refine

Delivers: a paradigm that drafts, critiques itself, and revises at most twice. Done when (PHASES.md): the accept-first path is 2 calls, the revise-then-accept path is 4 calls, and the two-round cap is 5 calls.

### Stage 3.1: Draft and critique (accept-first path)

**Goal:** `self_refine.run` makes a draft, asks for a critique, and stops at once if the critic accepts. That is 2 calls.

**Files the learner creates or edits:** `app/paradigms/self_refine.py` (the draft, the critique helper and the first loop iteration).

**Reference:**
- `code/app/paradigms/self_refine.py:10-11` (`NAME`, `MAX_ROUNDS`), `14-23` (draft and the first critique), `32-43` (`_critique`)
- `code/tests/test_paradigms.py:54-58` (revise then accept, 4 calls), `code/tests/fakes.py:14-15` (`ACCEPT`, `REVISE`), `code/tests/fakes.py:118-119` (`script_for` for self_refine)

**Concepts to look up:** `find_json_object(reply, ("verdict",))`, `str.strip().lower()`, `dict.get(key, default)`, a `for round_no in range(1, MAX_ROUNDS + 1)` loop, the critique reply shape `{"verdict", "problems"}`.

**Concept questions before coding:**
1. What does the critic return, and what does a critic reply that is not JSON count as?
<details><summary>Answer key (tutor only)</summary>A verdict of `accept` or `revise` with a problems text, in JSON. A reply that is not JSON counts as `revise`, so the loop refines rather than accepting a draft that was never checked.</details>
2. Why does the first critique happen before any revision?
<details><summary>Answer key (tutor only)</summary>The critic checks the draft first. If it accepts, the loop stops before any refine call, which keeps the accept-first path at 2 calls.</details>
3. Why is a draft and a critique 2 calls, not 1?
<details><summary>Answer key (tutor only)</summary>The draft is one call and the critique is a second call that judges it. `_critique` makes one call and the loop adds none (review checklist item 1).</details>

**Pseudocode:**
1. Make a `Meter` and an empty `steps` list. Ask for the draft with `render_task` and `ANSWER_FORMAT`. Add a step "draft".
2. Loop `round_no` from 1 to `MAX_ROUNDS`. Call `_critique(meter, task, draft)` and get a verdict and problems.
3. Add a step "critique {round_no}: {verdict}".
4. If the verdict is "accept", break out of the loop.
5. `_critique`: ask the model to check the draft against the policy and reply with `{"verdict": "accept" or "revise", "problems": "..."}`.
6. In `_critique`, find that object. If none, return "revise" with a fixed problem text. Otherwise compare the lowercased, stripped verdict to "accept".

**Learner writes:**
- [ ] `NAME = "self_refine"` and `MAX_ROUNDS = 2`.
- [ ] `run` with the draft and the first loop iteration (stop at accept).
- [ ] `_critique(meter, task, draft) -> tuple[str, str]`.
- [ ] A test: accept-first path with `script_for` returns `llm_calls == 2` and score 1.0.

**Review checklist (tutor):**
1. Accept-first uses exactly 2 calls: draft and one critique.
2. `_critique` returns "revise" for an unreadable reply, and the step text reads "critique 1: revise".
3. The verdict comparison is case-insensitive and whitespace-tolerant.
4. The critic prompt names the three rules: surprise %, sort order, call rules.
5. `MAX_ROUNDS` is a module constant, not a literal inside the loop.
6. The loop's `break` happens before any refine call.

**Common mistakes:**
- Treating an unreadable critic reply as "accept". Spot it: the test `test_self_refine_unreadable_critic_counts_as_revise` fails.
- Comparing the verdict without `.strip().lower()`. Spot it: "Accept" from the model is treated as revise.
- Making the critique a second call inside `_critique` in addition to the loop. Spot it: `llm_calls` jumps to 3.

**Verify:** `python -m pytest tests/test_paradigms.py -q -k "self_refine and accept or unreadable"` from the learner folder. A pass shows the accept path with 2 calls, and the unreadable critic test green.

**Known reference issues:** None listed in `code/README.md` for this file. The critic has no check of the call words, only of the verdict, which matches the design.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. What does an unreadable critic reply count as? Good answer: "revise", so the loop refines instead of accepting a possibly wrong draft.
2. How many calls does accept-first take? Good answer: 2, draft plus one critique.
3. Why keep `MAX_ROUNDS` a constant? Good answer: the call budget (max 5) and the tests depend on it, so one place controls it.
</details>

**Done when:** the accept-first test shows 2 calls and the unreadable-critic test shows "critique 1: revise".

### Stage 3.2: Revise path and the two-round cap

**Goal:** a revise verdict triggers one refine call, and the loop stops after two critique rounds. The last draft is returned even if it is still wrong. That gives 4 calls for revise-then-accept and 5 for the cap.

**Files the learner creates or edits:** `app/paradigms/self_refine.py` (the refine branch in `run` and `_refine_prompt`), and the two tests in `tests/test_paradigms.py`.

**Reference:**
- `code/app/paradigms/self_refine.py:19-29` (the loop, the refine call, the final parse), `46-50` (`_refine_prompt`)
- `code/tests/test_paradigms.py:54-58` (revise then accept), `61-65` (stops after two rounds, 5 calls)
- `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/docs/DESIGN.md` section 9 (the "Critic never accepts" row)

**Concepts to look up:** `for`-loop with `range(1, MAX_ROUNDS + 1)`, a string concatenation for the refine prompt, the final `parse_answer(draft)`, the last-draft rule.

**Concept questions before coding:**
1. After the second critique says revise, does the loop critique again? Why not?
<details><summary>Answer key (tutor only)</summary>No. The loop runs at most `MAX_ROUNDS` times, so the second critique is the last one. A third critique would exceed the 5-call budget.</details>
2. Why is the final refine not critiqued, and what does that cost in quality?
<details><summary>Answer key (tutor only)</summary>The loop stops after the refine, which keeps the cap at 5 calls. The cost is that a bad last draft is returned unchecked, a trade-off the Known reference issues note names.</details>
3. What is returned when the final draft is still wrong?
<details><summary>Answer key (tutor only)</summary>The last draft, parsed with `parse_answer`. If it does not parse, the answer is `None` and the error step is added (pseudocode step 3).</details>

**Pseudocode:**
1. Inside the loop, after a revise verdict, call `meter.ask` with `_refine_prompt(task, draft, problems)`. Replace `draft` with the reply.
2. Add a step "refine {round_no}".
3. After the loop, parse `draft` with `parse_answer`. If None, add the error step "final draft was not a valid answer".
4. Return `meter.finish(answer, steps)`.
5. `_refine_prompt`: include the task, the previous draft, the problems text, and `ANSWER_FORMAT` in one prompt string.

**Learner writes:**
- [ ] The refine branch inside the loop in `run`, after the revise verdict.
- [ ] `_refine_prompt(task, draft, problems) -> str`.
- [ ] The final parse and the error step after the loop.
- [ ] Two tests: revise then accept (4 calls) and two-round cap (5 calls, score 1.0 on the last draft).

**Review checklist (tutor):**
1. The refine call happens only on a revise verdict, never on accept.
2. The loop runs at most `MAX_ROUNDS` times, so the cap gives exactly 5 calls on the worst path.
3. The final answer is parsed from the last `draft`, which is the last refine output.
4. The refine prompt includes the problems text, so the model sees the critic's reason.
5. No extra critique runs after the last refine.
6. Steps are in order: draft, critique 1, refine 1, critique 2, refine 2.

**Common mistakes:**
- Critiquing after the last refine, which makes 6 calls. Spot it: `llm_calls == 6` in the cap test.
- Returning `None` when the last draft is wrong, instead of parsing it. Spot it: the answer is None, and the design says "return the last draft".
- Forgetting to update `draft` after the refine call. Spot it: the same wrong draft is critiqued twice and the test fails.

**Verify:** `python -m pytest tests/test_paradigms.py -q -k self_refine` from the learner folder. A pass shows 4 calls for revise-then-accept and 5 for the cap, both at score 1.0.

**Known reference issues:** Design section 9 says "return the last draft" when the critic never accepts. The reference does return the last draft, but the final draft is not critiqued (by design). Tell the learner this is a trade-off, not a bug.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why stop at two rounds? Good answer: the cap bounds the call budget (max 5) and the latency target (N4).
2. What is the risk of the un-critiqued last refine? Good answer: a bad last draft is returned unchecked; the score shows it.
3. Why keep the critic's "problems" text in the refine prompt? Good answer: it tells the model what to fix; without it the refine is a blind retry.
</details>

**Done when:** the revise-then-accept test shows 4 calls and the cap test shows 5 calls, both green.

**Phase 3 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the self-refine tests, with the command), what was only read (the design's cap rule), and what is untested (live critic behaviour, latency under 15 s from N4).
- **Senior interview questions (answer hints in the dropdown):**
  1. Why does the self-refine cap cost quality, and how would you measure the trade-off?
  <details><summary>Answer key (tutor only)</summary>Score accept-first versus cap runs on the same fixture, per call and per second. The last draft is not critiqued, so measure how often the final draft is wrong.</details>
  2. A critic is an LLM judging an LLM. What can go wrong, and what would you check first?
  <details><summary>Answer key (tutor only)</summary>The critic can accept a wrong draft or revise a right one. Check the critic against a few drafts with known answers before you trust its verdicts.</details>
  3. Why does an unreadable critic reply count as revise, not accept?
  <details><summary>Answer key (tutor only)</summary>Fail toward more work, not a silent accept. A refine costs one call; accepting a bad draft costs the whole answer.</details>
  4. Where does the call budget of five come from, and what would change it?
  <details><summary>Answer key (tutor only)</summary>Two rounds of critique plus refine plus the draft: 1 + 2 + 2 = 5. Changing `MAX_ROUNDS` changes the budget and N5, so update the design and the tests together.</details>

---

## Phase 4: ReAct with two tools

Delivers: two plain-Python tools over the fixture and a text-protocol ReAct loop. Done when (PHASES.md): the scripted ReAct makes 11 calls and reaches 1.0, an unknown tool is an observation, the 12-step cap returns `None`, and `surprise_pct` matches the fixture.

### Stage 4.1: The two tools

**Goal:** `app/tools/desk_tools.py` has `find_company`, `surprise_decimal`, `surprise_pct`, `lookup_company` and a closed `TOOLS` dict.

**Files the learner creates or edits:** `app/tools/__init__.py`, `app/tools/desk_tools.py`, `tests/test_tools.py`.

**Reference:**
- `code/app/tools/desk_tools.py:11-45` (`find_company` 11-16, `surprise_decimal` 19-24, `surprise_pct` 27-28, `lookup_company` 31-42, `TOOLS` 45)
- `code/tests/test_tools.py:10-42` (`EXPECTED_SURPRISE` at 10-16, zero consensus at 29-32, lookup at 35-38, registry at 41-42)
- `code/app/tools/__init__.py:1` (docstring only)

**Concepts to look up:** `decimal.ROUND_HALF_UP`, `Decimal.quantize(Decimal("0.01"), rounding=...)`, `json.dumps`, `ValueError` raised with an f-string listing known ids, the closed dict pattern.

**Concept questions before coding:**
1. Why is the surprise maths in Python and not in the model? (Design D4.)
<details><summary>Answer key (tutor only)</summary>Money maths is computed in code with `Decimal` (design D4), so the number is exact. The model only chooses which tool to call and with which company id.</details>
2. What should `find_company` do with an id that is not in the list, and why is the error text useful?
<details><summary>Answer key (tutor only)</summary>Raise `ValueError` that lists the known ids (pseudocode step 1). The ReAct loop turns the error into an observation, so the model can correct the id on its next turn.</details>
3. Why is `TOOLS` a dict and not a function that looks up any name?
<details><summary>Answer key (tutor only)</summary>A closed dict limits callable names to the keys listed, and any other name becomes an error observation (design section 8, as in recall 2 of this stage).</details>

**Pseudocode:**
1. `find_company(company_id, companies)`: loop over companies; return the match. If none, raise `ValueError` that lists the known ids.
2. `surprise_decimal(company)`: if consensus is zero, raise `ValueError` that says the surprise is undefined. Otherwise compute `(actual - consensus) / abs(consensus) * 100`, then quantize to two places with half-up rounding.
3. `surprise_pct(company_id, companies)`: find the company and return the surprise as a string.
4. `lookup_company(company_id, companies)`: find the company and return a JSON string of id, name, actual, consensus, guidance and note. Send Decimals as strings.
5. `TOOLS`: a dict from the two tool names to their functions. Nothing else.

**Learner writes:**
- [ ] `find_company`, `surprise_decimal`, `surprise_pct`, `lookup_company` in `desk_tools.py`.
- [ ] `TOOLS = {"lookup_company": ..., "surprise_pct": ...}`.
- [ ] `tests/test_tools.py` with the five expected surprises, the unknown-company refusal, the zero-consensus refusal, the lookup JSON, and the registry check.

**Review checklist (tutor):**
1. `surprise_decimal` uses `Decimal` throughout and quantizes with `ROUND_HALF_UP`.
2. The zero-consensus check happens before any division.
3. `surprise_pct` returns `str(...)`, so the observation text is "8.00", "-2.00" and so on.
4. `lookup_company` sends money as strings, not floats.
5. `TOOLS` has exactly two keys, and nothing else is reachable through it.
6. The `ValueError` message from `find_company` lists the known ids, and it does not print any secret.

**Common mistakes:**
- Computing the surprise with floats, which can give `4.99...` at the +5.00 boundary. Spot it: `surprise_pct("ZHLF", ...)` returns "4.99" or similar, not "5.00".
- Dividing by consensus without the abs. Spot it: a negative consensus gives a sign flip.
- Adding a third tool to `TOOLS` for convenience. Spot it: `test_tool_registry_has_the_two_tools` fails.

**Verify:** `python -m pytest tests/test_tools.py -q` from the learner folder. A pass shows the five expected surprises ("8.00", "5.00", "-2.00", "-2.00", "-8.00") and the zero-consensus refusal.

**Known reference issues:** `code/README.md:154` (open issues): the zero consensus is not refused at fixture load. It raises here, inside the tool or the reflexion check. The ReAct loop turns the `ValueError` into an observation (see Stage 4.2).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is the surprise computed in Python? Good answer: money maths must not come from model output (AGENTS.md; design D4); the score then shows the model's own arithmetic cost.
2. Why a closed `TOOLS` dict? Good answer: the tool name the model sends must be a key of the dict; anything else is an error observation (design section 8).
3. Why `Decimal` for the surprise and `str()` for the output? Good answer: exact at the boundary; the observation text is stable and readable.
</details>

**Done when:** `test_tools.py` passes, and `surprise_pct` gives the five expected strings.

### Stage 4.2: The ReAct loop

**Goal:** `app/paradigms/react.py` runs Thought, Action, Observation turns over the text JSON protocol (ADR-001), with a 12-step cap and failed steps that do not crash.

**Files the learner creates or edits:** `app/paradigms/react.py`, and the ReAct tests in `tests/test_paradigms.py` (unknown tool, unreadable reply, invalid final, step limit).

**Reference:**
- `code/app/paradigms/react.py:14-22` (`NAME`, `MAX_STEPS`, `HEADER`), `25-55` (`run`), `58-64` (`_prompt`), `67-71` (`_as_answer`), `74-82` (`_call_tool`)
- `code/tests/test_paradigms.py:76-109` (unknown tool, unreadable, invalid final, step limit)
- `code/tests/fakes.py:70-85` (`react_script`)
- ADR: `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/docs/adr/ADR-001-text-protocol-for-react.md`

**Concepts to look up:** `find_json_object(reply, ("thought",))`, `for step_no in range(1, MAX_STEPS + 1)`, `continue` in a loop, `json.dumps(action_input)`, `dict.get`, `isinstance(x, dict)`, `pydantic.ValidationError`.

**Concept questions before coding:**
1. Why does the scratchpad grow each turn, and what does that do to the input token count?
<details><summary>Answer key (tutor only)</summary>Each turn appends Thought, Action and Observation, and every prompt repeats the whole scratchpad, so input tokens grow with the turn count (ADR-001 consequences).</details>
2. An unknown tool name arrives. Why return an observation and not raise?
<details><summary>Answer key (tutor only)</summary>The loop must survive bad model output, and the model can correct itself from the observation. Raising would stop the run on one wrong name (design section 9).</details>
3. What should happen when the model never sends `final`?
<details><summary>Answer key (tutor only)</summary>The loop ends after `MAX_STEPS` (12) turns with `answer = None` and the error step 'no valid final answer' (pseudocode step 7).</details>

**Pseudocode:**
1. Set `NAME = "react"` and `MAX_STEPS = 12`. Write a `HEADER` that states the two reply shapes and the two tools.
2. `run`: make a `Meter`, an empty `steps` list, an empty `scratchpad`, and `answer = None`.
3. Loop `step_no` from 1 to `MAX_STEPS`. Ask the model with `_prompt(task, scratchpad)`.
4. Find the object with `thought`. If none, append an observation asking for a retry, add the step "unreadable reply", and `continue`.
5. If the object has `final`, validate it with `_as_answer`. If valid, set `answer`, add "final", and break. If invalid, append an observation, add "invalid final", and `continue`.
6. Otherwise read `action` and `action_input`. Call `_call_tool(action, action_input, task)` to get an observation. Append thought, action and observation to the scratchpad. Add the step "action name".
7. After the loop, if `answer` is None, add the error step "no valid final answer". Return `meter.finish`.
8. `_call_tool`: look up the name in `TOOLS`. If missing, return an error string. Pull `company_id` out of a dict input (empty string otherwise). Call the tool and catch `ValueError` as an error string.

**Learner writes:**
- [ ] `NAME`, `MAX_STEPS`, `HEADER` in `react.py`.
- [ ] `run` with the five branches in order: unreadable, final, invalid final, tool action, and the end-of-loop error.
- [ ] `_prompt`, `_as_answer`, `_call_tool`.
- [ ] Four tests: unknown tool is step "1: bogus_tool" with 12 calls and 1.0; unreadable reply is step "1: unreadable reply"; invalid final is "1: invalid final"; step limit gives `answer is None` and a last step starting with "error".

**Review checklist (tutor):**
1. Every model turn is one `meter.ask` call, and the step count and call count match (11 on the scripted path).
2. An unreadable reply and an invalid final both `continue`, so the loop does not crash.
3. `_call_tool` catches `ValueError` only, and the tool errors become observation text.
4. The scratchpad is appended in one place per turn, so the prompt grows by one turn each time.
5. After the loop, the error step is added only when `answer` is None.
6. `DeskAnswer` validation happens through `_as_answer`, not by trusting the `final` dict.

**Common mistakes:**
- Raising on an unknown tool name. Spot it: `test_react_unknown_tool_is_an_observation_not_a_crash` errors instead of passing.
- Forgetting `continue` after an unreadable reply, so the same step is counted twice. Spot it: the step numbers skip.
- Using `obj["action_input"]["company_id"]` directly. Spot it: a missing key or a string input raises `KeyError` or `TypeError`.

**Verify:** `python -m pytest tests/test_paradigms.py -q -k react` from the learner folder. A pass shows the scripted ReAct at 11 calls and 1.0, and the four failure-mode tests green. Count by hand: 5 lookups, 5 surprise calls, 1 final.

**Known reference issues:**
- `code/README.md:155` (open issues): native tool calling for ReAct is not tested (ADR-001). The text protocol is the only path.
- `code/README.md:119` (Review pass): an invalid `final` is now a failed step, not a crash. Keep it that way.
- The 12-step cap has a fixed budget (`MAX_STEPS`), so the 11-call scripted run uses one spare turn only if the model needs it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is an unknown tool an observation? Good answer: the loop must survive bad model output; the model gets a chance to correct itself (design section 9).
2. What drives input-token growth in ReAct? Good answer: the scratchpad is repeated in every prompt, so input grows each turn (ADR-001 consequences).
3. What does the step-limit test prove? Good answer: a looping model cannot run forever; the answer is `None` and the call count is 12.
</details>

**Done when:** the four ReAct failure tests pass, and the scripted run gives 11 calls at 1.0.

**Phase 4 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the tool and ReAct tests, with commands), what was only read (the scratchpad token growth), and what is untested (native `bind_tools`, which ADR-001 leaves open).
- **Senior interview questions (answer hints in the dropdown):**
  1. ReAct's input cost grows each turn. What would you change first if it were too high, and what would you measure before changing it?
  <details><summary>Answer key (tutor only)</summary>Measure input tokens per turn in a live run first, because the estimate is not enough (ADR-003). Then consider a shorter scratchpad or native tool calling, which ADR-001 leaves open. Change one thing and re-measure.</details>
  2. Why does the text protocol exist, and what do you give up by not using native tool calling?
  <details><summary>Answer key (tutor only)</summary>One code path runs offline with the fake and live with any text provider. You lose schema enforcement on the wire, so bad JSON costs a step. ADR-001 names the revisit trigger.</details>
  3. Why are the money tools closed to the model, and what does the model still control?
  <details><summary>Answer key (tutor only)</summary>The model picks the tool name and the company id, which are checked against a closed set. It never sets a surprise value. Money maths stays in `Decimal` (design section 8).</details>
  4. What would a senior engineer check before raising `MAX_STEPS` from 12?
  <details><summary>Answer key (tutor only)</summary>The call budget (N5), the latency target (N4, 30 s), and whether the extra steps fix real failures. Measure in phase 8 before changing it.</details>

---

## Phase 5: Reflexion

Delivers: an actor that retries with lessons, a deterministic checker, and a memory window of 2. Done when (PHASES.md): fail-then-pass makes 3 calls and reaches 1.0, three failures make 5 calls and score 0.5 for the reversed ranking, and a reflection appears in `steps`.

### Stage 5.1: The deterministic checker

**Goal:** `check_answer(answer, task)` returns a problem string or `None`. It checks the ranking's shape and its surprise order, and it counts call keys without judging call words.

**Files the learner creates or edits:** `app/paradigms/reflexion.py` (the `NAME`, `MAX_ATTEMPTS`, `MEMORY_SIZE` constants and `check_answer` only for now).

**Reference:**
- `code/app/paradigms/reflexion.py:11-13` (constants), `40-51` (`check_answer`)
- `code/app/tools/desk_tools.py:19-24` (`surprise_decimal`, used by the checker)
- `code/tests/test_paradigms.py:112-125` (the reflexion tests that rely on the checker)
- DESIGN D5 in `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/docs/DESIGN.md` section 4

**Concepts to look up:** `zip(answer.ranking, answer.ranking[1:])` (adjacent pairs), `sorted` for a set check, `dict` comprehension, `Decimal` comparison, the return-`None`-on-pass convention.

**Concept questions before coding:**
1. What must the checker never read, and why?
<details><summary>Hint (tutor only)</summary>The answer key. Reading it would turn the check into a grader and leak the answers.</details>
2. The checker compares adjacent pairs of the ranking. What does it catch, and what does it miss?
<details><summary>Answer key (tutor only)</summary>It catches a bad shape and any neighbour pair that is out of surprise order. It cannot check the call words, because the checker never reads them (review checklist item 3).</details>
3. Why does the checker return a string and not a boolean?
<details><summary>Answer key (tutor only)</summary>The string says what is wrong, and the attempt loop writes it into the step text and the reflection prompt (Stage 5.2, pseudocode step 5). A boolean would lose the reason.</details>

**Pseudocode:**
1. Get the company ids from `task.companies`. Compare `sorted(answer.ranking)` with `sorted(ids)`. On mismatch, return "ranking must list every company_id exactly once".
2. Compare `sorted(answer.calls)` with `sorted(ids)`. On mismatch, return "calls must have exactly one entry per company_id". Do not look at the call words.
3. Build a map from company id to `surprise_decimal(company)` for every company.
4. Walk adjacent pairs of the ranking. If the higher-ranked company has a lower surprise than the next one, return a message that names both.
5. Return `None` when every check passes.

**Learner writes:**
- [ ] `NAME = "reflexion"`, `MAX_ATTEMPTS = 3`, `MEMORY_SIZE = 2` in `reflexion.py`.
- [ ] `check_answer(answer, task) -> str | None`.
- [ ] Three checker tests (in the learner's own `tests/test_reflexion.py` or in `test_paradigms.py`): a valid order returns None; a duplicated company returns the shape message; a wrong adjacent order returns a message that names the pair.

**Review checklist (tutor):**
1. The checker reads only `task.companies` and the answer. It never reads an `AnswerKey` or `answer_key`.
2. Shape checks run before the surprise order check.
3. The call check counts keys only. There is no comparison of "Overweight" or any call word.
4. A tie in surprise (equal values) is allowed, so `<` is strict.
5. The function returns a string on failure and `None` on pass.
6. Surprise values come from `surprise_decimal`, not from floats.

**Common mistakes:**
- Importing the key into `reflexion.py` to "make the check stronger". Spot it by any `answer_key` import in the file. That is a leak (design section 8).
- Using `>` instead of `<` for the adjacent check, which rejects ties. Spot it: a tie in the fixture (MRDK, TQNL) fails the check.
- Checking only adjacent pairs and claiming the whole order is verified. The adjacent check is enough for a sorted list, but say so in a comment.

**Verify:** the learner's checker tests, from the learner folder, `python -m pytest tests -q -k check`. A pass shows the three checker cases green. Read by hand that `check_answer` contains no `answer_key` name.

**Known reference issues:**
- `code/README.md:154` (open issues): a zero consensus is not refused at load. `surprise_decimal` raises `ValueError` inside this checker. Reflexion does not catch it, so the harness shows an error row. Tell the learner this is known, and do not add a catch here without a decision.
- `code/README.md:122` (Review pass): the docstring was corrected to say the check counts call keys and never reads the key.
- The reference gives the ranking rule away to reflexion (DESIGN D5). This makes reflexion's signal easier than the other six. Say so when comparing scores.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why keep the key out of the checker? Good answer: it would be a leak; the checker is the paradigm's own signal, not the scorer.
2. What does the adjacent-pair check miss? Good answer: it checks the order of the given ranking only; it cannot check the calls against the policy (open question 2 in DESIGN section 12).
3. What is the trade-off of a deterministic check over an LLM judge? Good answer: no judge noise and no extra calls; but the check gives away part of the rule.
</details>

**Done when:** the three checker cases pass and `reflexion.py` has no reference to the key.

### Stage 5.2: The attempt loop and the memory window

**Goal:** `reflexion.run` makes an actor attempt, checks it, writes one lesson on failure, keeps the last two lessons, and stops after three attempts.

**Files the learner creates or edits:** `app/paradigms/reflexion.py` (`run`, `_actor_prompt`, `_reflect_prompt`).

**Reference:**
- `code/app/paradigms/reflexion.py:16-37` (`run`), `54-59` (`_actor_prompt`), `62-67` (`_reflect_prompt`)
- `code/tests/test_paradigms.py:112-125` (fail-then-pass 3 calls; three failures 5 calls at 0.5)
- DESIGN section 7 (memory window of 2) and section 11 (1 to 5 calls)

**Concepts to look up:** `memory = (memory + [lesson])[-MEMORY_SIZE:]` (window), `str.strip()`, `lesson[:80]`, `"\n".join(...)`, the `or` fallback for an empty list, a `break` after pass.

**Concept questions before coding:**
1. Why stop after the third attempt and not write a fourth lesson?
<details><summary>Answer key (tutor only)</summary>The budget is three attempts (`MAX_ATTEMPTS = 3`). A lesson after the last attempt has no attempt to help, and it would add a call (review checklist item 2).</details>
2. What does the memory window buy, and what does it cost?
<details><summary>Answer key (tutor only)</summary>It keeps the prompt small by holding only the last two lessons (`[-MEMORY_SIZE:]`). The cost is that a lesson dropped from the window can no longer guide an attempt.</details>
3. Why is no reflection written after the last failed attempt?
<details><summary>Answer key (tutor only)</summary>There is no next attempt for it to help, so that reflection call would be paid for and never used. Three failures is 5 calls in total (recall 1 in this stage).</details>

**Pseudocode:**
1. Make a `Meter`, empty `steps`, empty `memory`, and `answer = None`.
2. Loop `attempt` from 1 to `MAX_ATTEMPTS`. Ask the actor with `_actor_prompt(task, memory)`. Parse the reply into `answer`.
3. Set `problem` to "reply was not a valid answer" if parsing failed; otherwise call `check_answer`.
4. If `problem` is None, add "attempt N: pass" and break.
5. Otherwise add "attempt N: fail: {problem}". If this is the last attempt, break without reflecting.
6. Ask the model for a lesson with `_reflect_prompt(task, reply, problem)`. Strip it. Keep only the last `MEMORY_SIZE` lessons. Add a step "reflection N: first 80 characters".
7. Return `meter.finish(answer, steps)`.
8. `_actor_prompt`: render the task, list the lessons (or "- none yet"), and add `ANSWER_FORMAT`.
9. `_reflect_prompt`: render the task, show the last attempt, name the failed check, and ask for one plain-text lesson of at most 25 words.

**Learner writes:**
- [ ] `run` with the attempt loop, the checker call, the reflection step and the window.
- [ ] `_actor_prompt` and `_reflect_prompt`.
- [ ] Two tests: fail-then-pass (3 calls, 1.0, a reflection step); three failures (5 calls, 0.5 for the reversed ranking).

**Review checklist (tutor):**
1. An attempt that passes breaks the loop before any reflection call.
2. The last attempt never triggers a reflection call, so three failures are 5 calls, not 6.
3. The memory keeps only the last `MEMORY_SIZE` lessons (slice `[-MEMORY_SIZE:]`).
4. The reflection step text is truncated to 80 characters, so the table stays readable.
5. The final answer is the last attempt's parse, even if that attempt failed.
6. The reversed-ranking case scores 0.5 (ranking 0.0, calls 1.0) and the test expects exactly that.

**Common mistakes:**
- Reflecting after the last failed attempt. Spot it: three failures give 6 calls, not 5.
- Keeping all lessons, not a window. Spot it: the prompt grows with each attempt; the window is 2 by design (F4).
- Returning the first attempt's answer when the last attempt failed to parse. Spot it: `answer` is not reset to the last parse. The reference uses the last attempt, which may be `None`. Discuss this with the learner.

**Verify:** `python -m pytest tests/test_paradigms.py -q -k reflexion` from the learner folder. A pass shows fail-then-pass at 3 calls and the three-failure case at 5 calls and 0.5.

**Known reference issues:**
- `code/app/paradigms/reflexion.py:23` and `:37`: if the last attempt's reply is unreadable, `answer` is `None` even when an earlier attempt was readable. The design says "return the last answer". Decide with the learner which rule to keep, and note it in the ADR if it changes.
- No test in the reference covers an unreadable actor reply in reflexion. This is untested.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is the call budget 5 for three failures? Good answer: 3 actor calls and 2 reflection calls; no reflection after the last failure.
2. Why a window of 2 lessons? Good answer: bounds the prompt growth; F4 and DESIGN section 7.
3. What does a reflection that is wrong cost? Good answer: it writes a wrong lesson into memory and the next attempt repeats the mistake; the checker is the defence.
</details>

**Done when:** the fail-then-pass and three-failure tests pass with 3 and 5 calls.

**Phase 5 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the reflexion tests, with the command), what was only read (the window and the memory rule), and what is untested (unreadable actor reply; zero consensus inside the checker).
- **Senior interview questions (answer hints in the dropdown):**
  1. Reflexion only helps when the feedback is informative. What breaks if the verifier is an LLM judge that is sometimes wrong?
  <details><summary>Answer key (tutor only)</summary>A wrong verdict writes a wrong lesson into memory, and the judge adds calls and noise. Prefer deterministic checks where they exist, and say what they cannot check (DESIGN section 13, question 3).</details>
  2. The checker shares the ranking rule with the policy. What is the risk of that, and how would you measure it?
  <details><summary>Answer key (tutor only)</summary>Reflexion gets an easier signal than the other six. Measure by running reflexion with the checker turned off, then compare totals (DESIGN section 12, question 2).</details>
  3. Why is the lesson limited to 25 words, and what happens when the model ignores that?
  <details><summary>Answer key (tutor only)</summary>A short lesson keeps the prompt small and the memory useful. The reference does not enforce the limit; the step text cuts it to 80 characters. Discuss what a senior would do: validate length or accept it.</details>
  4. Three failed attempts cost five calls. How would you decide whether the third attempt is worth its latency?
  <details><summary>Answer key (tutor only)</summary>Measure how often attempt 3 passes after attempts 1 and 2 failed, and its latency (N4 target under 20 s). If it rarely passes, lower `MAX_ATTEMPTS`.</details>

---

## Phase 6: Tree of thoughts

Delivers: a breadth-first beam search with beam width 2, three first-pass thoughts, and a model scorer. Done when (PHASES.md): the scripted run makes 5 calls and picks the perfect leaf, `top_k` keeps the original order on ties, and a wrong-length score list falls back to order.

### Stage 6.1: Propose, score and top-k

**Goal:** `top_k` ranks items by score with ties in original order. `_propose_thoughts` and `_score` read the model's JSON and fall back safely.

**Files the learner creates or edits:** `app/paradigms/tree_of_thoughts.py` (`NAME`, `BEAM_WIDTH`, `BRANCH`, `top_k`, `_propose_thoughts`, `_score`).

**Reference:**
- `code/app/paradigms/tree_of_thoughts.py:10-12` (constants), `32-35` (`top_k`), `38-50` (`_propose_thoughts`), `53-67` (`_score`)
- `code/tests/test_paradigms.py:128-146` (bad scores fall back; ties; score order)

**Concepts to look up:** `sorted(range(n), key=lambda i: (-scores[i], i))`, `list[:BRANCH]`, `float(value)`, `isinstance(raw, list)`, the wrong-length fallback to zeros.

**Concept questions before coding:**
1. Why does `top_k` sort by `(-score, index)` and not by score alone?
<details><summary>Answer key (tutor only)</summary>The index breaks ties, so the same scores always give the same order. Python's sort is stable, but the explicit index makes the tie rule visible in the code (common mistake 1).</details>
2. What happens when the scorer returns a list of the wrong length?
<details><summary>Answer key (tutor only)</summary>Every option gets 0, so the original order decides (pseudocode step 5 and recall 2 in this stage).</details>
3. Why does `_propose_thoughts` fall back to the raw reply as one thought?
<details><summary>Answer key (tutor only)</summary>The run still produces a candidate. The fallback is written into `steps`, so the table shows it (review checklist item 4). With one thought the run makes 4 calls, not 5.</details>

**Pseudocode:**
1. `top_k(items, scores, k)`: build an index order that sorts by negative score, then by original index. Return the first `k` items in that order.
2. `_propose_thoughts(meter, task, steps)`: ask for `BRANCH` different analyses as `{"thoughts": [...]}`. Find that object. If it is missing or not a non-empty list, add a step about the fallback and return the stripped raw reply as one thought.
3. Otherwise return the first `BRANCH` items as strings.
4. `_score(meter, task, options)`: number the options, ask for `{"scores": [...]}` with one number per option, and find that object.
5. If the object or the list is missing, or the length differs from the options, return zeros of the same length.
6. Convert each value with `float(...)`. On `TypeError` or `ValueError`, return zeros.

**Learner writes:**
- [ ] `NAME`, `BEAM_WIDTH = 2`, `BRANCH = 3`.
- [ ] `top_k(items, scores, k) -> list[str]`.
- [ ] `_propose_thoughts(meter, task, steps) -> list[str]`.
- [ ] `_score(meter, task, options) -> list[float]`.
- [ ] Tests: `top_k` ties keep the first two (`["a", "b"]` for equal scores); `top_k` orders by score (`["b", "c"]` for `[1, 9, 9]`).

**Review checklist (tutor):**
1. `top_k` breaks ties by original index, so the same input always gives the same output.
2. `_score` returns zeros of the right length on any bad reply, never a shorter list.
3. `_propose_thoughts` never returns an empty list.
4. The fallback steps are written into `steps`, so the table can show them.
5. `float(...)` conversion is in a `try` block that catches only `TypeError` and `ValueError`.
6. `BRANCH` caps the thoughts with `[:BRANCH]`.

**Common mistakes:**
- Sorting by score only, so ties come out in an arbitrary order. Spot it: `top_k(["a","b","c"], [5,5,5], 2)` does not give `["a","b"]`.
- Returning a short score list when the model gives too few numbers. Spot it: `zip` silently drops options.
- Letting a non-list `thoughts` value through. Spot it: a string is iterated character by character.

**Verify:** `python -m pytest tests/test_paradigms.py -q -k "top_k or tot"` from the learner folder. A pass shows the tie and order tests green.

**Known reference issues:** None listed for this file. Note for the learner: the fallback in `_propose_thoughts` makes the tree a single thought, which then gives 4 calls, not 5 (DESIGN section 11).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is `top_k` deterministic? Good answer: the tie key includes the index, so two runs on the same scores return the same beam.
2. What does a wrong-length score list mean? Good answer: the model did not score every option; all options get 0 and the original order decides (design section 9).
3. Why keep a fallback thought instead of failing? Good answer: the run still produces an answer and the call count and steps show that the fallback happened.
</details>

**Done when:** the three `top_k` and bad-score tests pass.

### Stage 6.2: The depth-two run

**Goal:** `tree_of_thoughts.run` proposes, scores, keeps the beam, expands each kept thought, scores the leaves, and returns the best leaf. That is 5 calls on the scripted path.

**Files the learner creates or edits:** `app/paradigms/tree_of_thoughts.py` (`run`, `_expand_prompt`).

**Reference:**
- `code/app/paradigms/tree_of_thoughts.py:15-29` (`run`), `70-74` (`_expand_prompt`)
- `code/tests/fakes.py:87-95` (`tot_script`, the scripted five replies)
- `code/tests/test_paradigms.py:128-138` (bad scores fall back to order, 5 calls)

**Concepts to look up:** list comprehension for leaves, `top_k(leaves, scores, 1)[0]`, `parse_answer`, the step strings "depth 1" and "depth 2".

**Concept questions before coding:**
1. Count the calls: which four are model calls on the scripted path, and which is the fifth?
<details><summary>Answer key (tutor only)</summary>Five: propose, score the thoughts, expand the first kept thought, expand the second, and score the leaves. The last is the fifth call (review checklist item 1).</details>
2. Why does the beam keep two thoughts and not one?
<details><summary>Answer key (tutor only)</summary>Two thoughts give the leaf scorer a choice between two lines of reasoning, and width 2 keeps the run at five calls (interview question 2 in this phase).</details>
3. What if `thoughts` returns only one item? How many calls now?
<details><summary>Answer key (tutor only)</summary>The beam has one thought, so there is one expansion and the run makes 4 calls (Known reference issues in Stage 6.1 and recall 3 in this stage).</details>

**Pseudocode:**
1. `run`: make a `Meter` and empty `steps`. Propose thoughts with `_propose_thoughts`.
2. Score the thoughts with `_score`, then keep the beam with `top_k(thoughts, scores, BEAM_WIDTH)`. Add a step with the kept count and the total count.
3. For each beam thought, ask the model with `_expand_prompt(task, thought)`. Collect the replies as leaves. Add a step with the number expanded.
4. Score the leaves with `_score`. Keep the best one with `top_k(leaves, scores, 1)[0]`.
5. Parse the best leaf with `parse_answer`. On None, add the error step. Return `meter.finish`.
6. `_expand_prompt`: render the task, give the first-pass analysis, and ask for the full answer under the policy with `ANSWER_FORMAT`.

**Learner writes:**
- [ ] `run` with the two depths and the steps.
- [ ] `_expand_prompt(task, thought) -> str`.
- [ ] A test: the scripted five replies from `tot_script` give 5 calls and 1.0. Write the script in the learner's `fakes.py` or in the test, following the order in the reference `fakes.py:83-90`.

**Review checklist (tutor):**
1. The total model calls are 1 (propose) + 1 (score) + `len(beam)` (expand) + 1 (score leaves) = 5 when the beam has two.
2. The beam is the top two thoughts, and the leaves are the expansions of those two, in beam order.
3. The best leaf is chosen by `top_k(..., 1)`, not by the first leaf.
4. The error step is added only when the best leaf does not parse.
5. The steps list records depth 1 and depth 2, so the table shows the shape.
6. `_expand_prompt` contains no key field.

**Common mistakes:**
- Expanding all thoughts, not just the beam. Spot it: `llm_calls` is 6 with three thoughts.
- Scoring the leaves with the thoughts' scores. Spot it: the leaf choice ignores the second scoring call.
- Choosing `leaves[0]` as the answer. Spot it: the scripted test picks the wrong leaf (the first one is the wrong answer in `tot_script`).

**Verify:** `python -m pytest tests/test_paradigms.py -q -k tree` from the learner folder. A pass shows 5 calls and a score of 1.0 on the scripted run.

**Known reference issues:** None listed. Note: the leaf scorer sees full answers, so its scores are on answers, not thoughts. That is a design choice; mention it if the learner asks about cost.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. What are the five calls in order? Good answer: propose, score thoughts, expand beam[0], expand beam[1], score leaves.
2. Why score the leaves a second time? Good answer: the value function must pick the best complete answer; the first scoring only chose the beam.
3. What does one thought cost? Good answer: 4 calls, because the expansion of a single thought still happens, but there is one fewer expansion (DESIGN section 11).
</details>

**Done when:** the scripted tree run gives 5 calls and a score of 1.0.

**Phase 6 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the tree tests), what was only read (the value function's quality), and what is untested (whether a live model's scores rank thoughts usefully).
- **Senior interview questions (answer hints in the dropdown):**
  1. The scorer is the model. What evidence would show that its scores track correctness?
  <details><summary>Answer key (tutor only)</summary>Score a set of answers with known correctness, and check the correlation between the model's score and the true score. Without that, the value function is a guess.</details>
  2. Why is beam width 2 and depth 2 a reasonable first setting, and what does a wider beam cost?
  <details><summary>Answer key (tutor only)</summary>Cost grows with the beam: each kept thought needs an expansion call. Width 2 keeps the five-call budget (N5). Wider beams raise calls and latency roughly in step with the width.</details>
  3. Why do ties keep the original order instead of random order?
  <details><summary>Answer key (tutor only)</summary>Determinism. A test can then assert the output, and two runs of the same input match. Random tie-breaking would make scores noisy without any real difference.</details>
  4. When the scorer returns the wrong number of scores, the design sets every score to zero. What is the downside, and what is the alternative?
  <details><summary>Answer key (tutor only)</summary>Zeros make the original order decide, which may keep a bad thought. The alternative is to retry the scorer, which costs a call. Discuss the call budget before choosing.</details>

---

## Phase 7: Plan-and-execute and the harness

Delivers: a plan-and-execute paradigm with a cleaned plan, the seven-paradigm registry, and a harness that isolates errors and prints the table. Done when (PHASES.md): plan-execute with a bad plan makes 7 calls and reaches 1.0, a plain-text plan falls back to company order, and the harness gives the perfect fake 1.0 on all seven and labels the table REFERENCE ASSUMPTION.

### Stage 7.1: Plan parsing and cleaning

**Goal:** the plan is read from JSON and cleaned: unknown and duplicate steps are dropped, and missing companies are added. The plan always has one step per company.

**Files the learner creates or edits:** `app/paradigms/plan_execute.py` (`PlanStep`, `Plan`, `_make_plan`, `_parse_plan`, `_clean_plan`).

**Reference:**
- `code/app/paradigms/plan_execute.py:14-20` (`PlanStep`, `Plan`), `41-50` (`_make_plan`), `53-60` (`_parse_plan`), `63-78` (`_clean_plan`)
- `code/tests/test_paradigms.py:149-172` (bad plan with unknown and duplicate; unreadable plan)

**Concepts to look up:** `pydantic.BaseModel` for a nested step, `Plan.model_validate(obj).steps`, `any(...)` in a generator, a default field value (`goal: str = "..."`), the rule "clean, then fill".

**Concept questions before coding:**
1. A plan can name a company that does not exist. What should happen to that step, and what should the step note say?
<details><summary>Answer key (tutor only)</summary>Drop the step, and add a note with the word 'unknown' (review checklist item 2).</details>
2. A plan can skip a company. What should the cleaned plan contain?
<details><summary>Answer key (tutor only)</summary>One step for each company: the kept steps in plan order, then the missing companies in company order with the default goal, each with a note 'plan missed X; added it' (pseudocode steps 5 and 6).</details>
3. Why clean the plan in code and not ask the model to fix it?
<details><summary>Answer key (tutor only)</summary>The plan is untrusted model output, and another model call costs budget and can add its own errors. A code rule is deterministic and covered by a test (recall 1 in this stage).</details>

**Pseudocode:**
1. `PlanStep`: `company_id` (required) and `goal` with a default text. `Plan`: a list of `PlanStep`.
2. `_parse_plan(reply)`: find the object with `steps`. If missing, return None. Validate with `Plan.model_validate`. On `ValidationError`, return None.
3. `_make_plan(meter, task, steps)`: ask for `{"steps": [...]}` with one step per company. Parse. If None, add a step "plan unreadable; using company order" and use an empty list.
4. `_clean_plan(proposed, companies, steps)`: keep a step only if the id is known and not yet kept. Add a step note for each unknown or duplicate.
5. For each company not in the kept list, append a `PlanStep` with the default goal, and add a note "plan missed X; added it".
6. Return the kept list.

**Learner writes:**
- [ ] `PlanStep` and `Plan` classes.
- [ ] `_make_plan`, `_parse_plan`, `_clean_plan`.
- [ ] Two tests: a bad plan (unknown id, duplicate, one missing) gives 7 calls and the notes "unknown" and "duplicate"; an unreadable plan gives the "plan unreadable" note and company order.

**Review checklist (tutor):**
1. `_clean_plan` keeps the first occurrence of a duplicate and drops later ones.
2. Unknown ids are dropped with a note that contains the word "unknown".
3. Missing companies are added at the end, in company order, with the default goal.
4. An unreadable plan falls back to an empty list before cleaning, so every company is added in company order.
5. `_parse_plan` returns None on `ValidationError`, not an exception.
6. The cleaned plan has exactly one step per company id.

**Common mistakes:**
- Trusting the model's step list and looping over it directly. Spot it: an unknown id causes a `KeyError` in `run`.
- Keeping a duplicate because it "has a different goal". Spot it: the executor runs the same company twice and the call count grows.
- Adding missing companies before cleaning, so an unknown id can slip in. Spot it: the cleaned length is wrong.

**Verify:** `python -m pytest tests/test_paradigms.py -q -k plan_execute` from the learner folder. A pass shows the bad-plan and unreadable-plan tests green. Read the notes: they must contain "unknown", "duplicate" and "plan missed".

**Known reference issues:** None listed. Note: the executor step does not parse the reply; the synthesis reads the notes as text (DESIGN D7).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why clean in code? Good answer: the plan is untrusted model output; the rules (one step per company) are deterministic and testable.
2. What does a duplicate step cost if not dropped? Good answer: an extra executor call and a company judged twice; the call count breaks the 7-call budget.
3. What is the fallback for an unreadable plan? Good answer: company order, so the run still finishes with 7 calls.
</details>

**Done when:** the two plan tests pass and the cleaned plan always has one step per company.

### Stage 7.2: The plan-execute run and the registry

**Goal:** `plan_execute.run` makes the plan call, one executor call per step, and one synthesis call (7 total). `app/paradigms/__init__.py` maps the seven names to their `run` functions.

**Files the learner creates or edits:** `app/paradigms/plan_execute.py` (`run`, `_step_prompt`, `_synth_prompt`), `app/paradigms/__init__.py`, `app/paradigms/direct.py` to `tree_of_thoughts.py` (check each has `NAME` and `run`).

**Reference:**
- `code/app/paradigms/plan_execute.py:23-38` (`run`), `81-87` (`_step_prompt`), `90-95` (`_synth_prompt`)
- `code/app/paradigms/__init__.py:1-32` (`RunFn` 20, `PARADIGMS` 22-32; this file now holds nine entries after Phases 8 and 9, so the seven-name check below is the Phase 7 state)
- `code/tests/test_harness.py:10-14` (the registry order check)

**Concepts to look up:** `pydantic.BaseModel.model_dump_json()`, `dict` built from a list, `Callable[[Task, BaseChatModel], Result]` type alias, the registry as a dict from `NAME` to `run`.

**Concept questions before coding:**
1. Count the calls for plan-execute with five companies: which calls are they?
<details><summary>Answer key (tutor only)</summary>Seven: one plan call, one executor call per step (five), and one synthesis call (Stage 7.2 review checklist item 1).</details>
2. Why does the step prompt include only one company's facts?
<details><summary>Answer key (tutor only)</summary>The executor only needs its own company's facts, so each step prompt stays short. Passing all five companies makes every step prompt longer than it needs to be (common mistake 3).</details>
3. Why is the registry a dict keyed by `NAME` and not a list of functions?
<details><summary>Answer key (tutor only)</summary>The harness reads `NAME` for each row and the table follows the registry order. A dict keeps each name next to its function (recall 2 in this stage).</details>

**Pseudocode:**
1. `run`: make a `Meter`, empty `steps`. Call `_make_plan` to get the cleaned plan.
2. Build a dict from company id to `Company` from `task.companies`.
3. For each plan step, look up the company and ask with `_step_prompt(task, company, goal)`. Append the stripped reply as a note. Add a step "executed {id}".
4. Ask for the synthesis with `_synth_prompt(task, notes)` and parse it with `parse_answer`. Add the "synthesis" step, and an error step if None.
5. `_step_prompt`: give the question, the policy, the one company's JSON, and the step goal. Ask for `{"company_id", "surprise_pct", "call"}`.
6. `_synth_prompt`: render the task, the notes, and `ANSWER_FORMAT`.
7. `__init__.py`: import the seven modules. Build `PARADIGMS` from each module's `NAME` and `run`, in the order: direct, chain_of_thought, self_refine, react, reflexion, tree_of_thoughts, plan_execute.

**Learner writes:**
- [ ] `run` in `plan_execute.py` with the plan, the step loop and the synthesis.
- [ ] `_step_prompt` and `_synth_prompt`.
- [ ] `app/paradigms/__init__.py` with `RunFn` and `PARADIGMS`.
- [ ] A test: a plan with a bad step and a perfect synthesis reaches 1.0 and 7 calls (the Stage 7.1 test already covers this; confirm the count here).

**Review checklist (tutor):**
1. Plan-execute makes exactly 7 calls on the five-company fixture: plan, five steps, synthesis.
2. The step loop uses the cleaned plan, not the raw model output.
3. `by_id[step.company_id]` cannot raise, because `_clean_plan` only keeps known ids. Check that the learner understands why.
4. `PARADIGMS` has seven entries, in the order listed in the design, and each key is the module's `NAME`.
5. The `RunFn` alias matches the signature `run(task, model) -> Result`.
6. Each module exports `run` at module level, so the registry can reference it.

**Common mistakes:**
- Calling the executor for a company the plan did not name. Spot it: the call count is more than 7.
- A `NAME` in `__init__.py` that does not match the module's `NAME`. Spot it: the harness test that checks the list of names fails.
- Passing the whole fixture company list into `_step_prompt`. Spot it: the step prompt is much longer than one company's facts.

**Verify:** `python -m pytest tests/test_paradigms.py tests/test_harness.py -q -k "plan or registry or perfect"` from the learner folder. A pass shows plan-execute at 7 calls and the registry with seven names.

**Known reference issues:** None listed. The reference `PARADIGMS` is an ordered dict, so the harness row order is the registry order. The harness test relies on this.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why one executor call per company? Good answer: a fixed call count (7) and a simple executor (DESIGN D7).
2. Why a registry keyed by name? Good answer: the harness iterates the names, and the table order follows the registry; new paradigms need one line.
3. Why does the synthesis get the notes as text? Good answer: the notes are the executor's output; the synthesis decides the final ranking, which the scorer then checks.
</details>

**Done when:** plan-execute gives 7 calls at 1.0 and `PARADIGMS` lists seven names in order.

### Stage 7.3: The harness, error isolation and cost

**Goal:** `app/harness.py` runs all seven paradigms on one task, scores each, computes cost with `Decimal`, prints a table with the reference-price note, and isolates one paradigm's failure from the rest.

**Files the learner creates or edits:** `app/harness.py`, `tests/test_harness.py`.

**Reference:**
- `code/app/harness.py:19-21` (`ModelFactory`, `LIVE_MAX_TOKENS = 800`, `SAMPLING_TEMPERATURE`), `24-27` (`Row`), `30-41` (`run_all`; model built at line 32, catch at 35-36), `44-64` (`format_table`; footer at 58-59, error lines at 60-63), `67-70` (`_live_model`, which picks 0.8 for self-consistency), `73-78` (`main`)
- `code/tests/test_harness.py:10-48` (perfect fake, broken paradigm, missing config, table labels)
- `code/config/prices.json:1-6` (the reference-price label the table prints)

**Concepts to look up:** `Callable` type alias, `pydantic.BaseModel` for a row, `Decimal` in a table, `str.startswith("error")`, `f"{x:>7.3f}"` formatting, `try`/`except Exception`, `pytest.raises(ValueError, match=...)`.

**Concept questions before coding:**
1. Why build the model outside the `try` block in `run_all`?
<details><summary>Answer key (tutor only)</summary>A missing config must stop the run before any call. Inside the `try` it would become seven zero rows that look like results (review checklist item 1 and recall 1 in this stage).</details>
2. What does the table show for a paradigm that crashed, and why is that a problem?
<details><summary>Answer key (tutor only)</summary>The row shows zero calls and the first error line (Known reference issues). It is a problem because a zero looks like a real result, so the error has to stay visible in the table.</details>
3. Why print the reference-price note and the estimate note under the table?
<details><summary>Answer key (tutor only)</summary>The cost is a formula on reference prices, and the token counts are estimates (ADR-003). The labels stop a reader quoting either as a real figure (recall 3 in this stage).</details>

**Pseudocode:**
1. `Row`: holds a `Result`, a `Score`, and a `Decimal` cost.
2. `run_all(task, key, model_for, prices)`: for each paradigm name and run function in `PARADIGMS`, build the model with `model_for(name)` **before** the `try`. Inside the `try`, call `run(task, model)`. On any `Exception`, make a `Result` with `answer=None` and one step starting with "error: ExceptionName: message".
3. Score with `score_answer(result.answer, key)`. Cost with `estimate_cost(in, out, prices)`. Append a `Row`.
4. `format_table(rows, prices)`: a header with fixed column widths (paradigm, total, rank, call, llm, in_est, out_est, ms, cost). One line per row. Then a line with the currency and the label, a line that says the token counts are estimates, and one line per failed row with its first error.
5. `_live_model(_name)`: return `get_llm(max_tokens=LIVE_MAX_TOKENS)`.
6. `main()`: load the fixture and the prices, build the task and key, run all rows with `_live_model`, print the table, return 0.

**Learner writes:**
- [ ] `Row`, `run_all`, `format_table`, `_live_model`, `main`, and the `if __name__ == "__main__"` guard in `app/harness.py`.
- [ ] `tests/test_harness.py` with four tests: perfect fake gives 1.0 on all seven and the call counts match; one broken paradigm does not hide the rest; missing config stops the run; the table has the seven names, "REFERENCE PRICES" and "in_est" with "ESTIMATES".

**Review checklist (tutor):**
1. `model_for(name)` is called before the `try`, so a config error is not caught.
2. The `except` catches `Exception` and records an error row. It does not catch `BaseException`.
3. The error row's result has `llm_calls` of 0 (the known gap). The learner should be able to say why.
4. Cost is `Decimal` from `estimate_cost`, never a float.
5. The footer prints the reference-price label and the "ESTIMATES" line.
6. The table's first error line is the first step that starts with "error", for each failed row.

**Common mistakes:**
- Moving `model_for` inside the `try`. Spot it: missing config prints seven zero rows, and the missing-config test fails.
- Catching only `RuntimeError`. Spot it: a `ValueError` from a tool crashes the whole run.
- Forgetting the footer, so the reference-price note is missing. Spot it: the table test fails on "REFERENCE PRICES".

**Verify:** `python -m pytest tests/test_harness.py -q` from the learner folder. A pass shows four tests green. Read the output of the perfect-fake test by hand: all seven totals are 1.000.

**Known reference issues:**
- `code/README.md:151-153` (open issues): an error row reports `llm_calls = 0`, because the meter is inside each paradigm and cannot be read after a crash (DESIGN section 9, known gap). The table will show 0 calls for a failed row.
- `code/README.md:154`: a zero consensus raises inside reflexion's checker, and the harness shows an error row for it.
- `code/README.md:122`: the review changed the table's column names to `in_est` and `out_est`, and added the footer.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why build the model outside the `try`? Good answer: a missing config must stop the run before any call; otherwise the table shows zero rows that look like results.
2. Why does a failed row show zero calls, and how would you fix it? Good answer: the meter is inside the paradigm and lost on a crash; fix by passing the meter in from the harness or by storing the count on the exception.
3. Why keep the cost in the table with the reference-price label? Good answer: the number is a formula with reference prices; the label stops it being quoted as real.
</details>

**Done when:** the four harness tests pass and the table prints all seven rows with the reference assumption footer.

**Phase 7 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the plan and harness tests, with commands), what was only read (the error-row call count), and what is untested (live provider errors and timeouts).
- **Senior interview questions (answer hints in the dropdown):**
  1. A harness that catches every exception can hide a broken paradigm. How do you make sure it does not?
  <details><summary>Answer key (tutor only)</summary>The error row is visible in the table and in a footer line. The test checks that one broken paradigm leaves six real rows. Measure the error rate per paradigm over live runs.</details>
  2. Why is the planner's plan cleaned in code rather than repaired by another model call?
  <details><summary>Answer key (tutor only)</summary>Another call costs budget and adds its own errors. The clean rules are deterministic and test-covered, and the plan always has one step per company.</details>
  3. Cost is a reference assumption. What must change before you quote a cost per run, and what would you check?
  <details><summary>Answer key (tutor only)</summary>Replace the prices in `config/prices.json` with the current rate card, keep the label accurate, and compare the estimate with provider usage on a few live runs (ADR-003).</details>
  4. Why does the harness build a fresh model per paradigm instead of sharing one?
  <details><summary>Answer key (tutor only)</summary>Isolation: one model object's state cannot leak between paradigms, and each run starts clean. The cost is a little construction time, which is small next to network calls. Discuss whether the reference's choice is worth it.</details>

---

## Phase 8: Self-consistency (extra, site 6.3)

Delivers: a majority vote helper and a five-sample paradigm that votes on the ranking and on each company's call, with a review flag below 0.8 agreement. Done when (PHASES.md): five scripted paths make 5 calls and reach 1.0, a 3-2 ranking split is flagged `review:` and the majority wins, an unreadable path is dropped, and five unreadable paths give no answer.

### Stage 8.1: The vote helper

**Goal:** `app/core/voting.py` has `majority(labels)` that returns a `Vote` with the winner, the counts, the agreement and `needs_human_review`.

**Files the learner creates or edits:** `app/core/voting.py`, `tests/test_voting.py`.

**Reference:**
- `code/app/core/voting.py:6` (`REVIEW_THRESHOLD = 0.8`), `9-14` (`Vote` dataclass, `@dataclass(frozen=True)` at line 9), `17-29` (`majority`)
- `code/tests/test_voting.py:1-41` (5-0, 4-1, 3-2, tie, empty, threshold)

**Concepts to look up:** `collections.Counter`, `Counter.most_common(1)`, `@dataclass(frozen=True)`, `round(x, 4)`, `pytest.approx`, `pytest.raises(ValueError, match=...)`.

**Concept questions before coding:**
1. Why is agreement the winner's count divided by the number of valid votes, and not by five?
<details><summary>Answer key (tutor only)</summary>Unreadable paths are dropped before voting. Dividing by five would count a dropped path as a dissent, which mixes "no answer" with "a different answer".</details>
2. A 2-2 split with one unreadable path. What does `majority` return?
<details><summary>Answer key (tutor only)</summary>Agreement is 0.5 on the valid votes, so `needs_human_review` is True. The winner is the first label seen, which is arbitrary, so the flag matters more than the winner.</details>
3. Why is the threshold 0.8 and not 0.5?
<details><summary>Answer key (tutor only)</summary>The site calls 4-1 a clear majority and 3-2 ambiguous. 0.8 is the line between them. Any value between 0.61 and 0.8 gives the same flags on five paths.</details>

**Pseudocode:**
1. If the label list is empty, raise `ValueError` with "no valid votes".
2. Count the labels with `Counter`.
3. Take the most common label and its count.
4. Agreement is the count divided by the list length, rounded to four places.
5. Return a `Vote`; set `needs_human_review` when agreement is below `REVIEW_THRESHOLD`.

**Learner writes:**
- [ ] `voting.py` with `REVIEW_THRESHOLD`, `Vote`, `majority`.
- [ ] `tests/test_voting.py` with the five cases: 5-0, 4-1 (not reviewed), 3-2 (reviewed, agreement 0.6), a tie (reviewed), and the empty list.

**Review checklist (tutor):**
- `majority` raises `ValueError` on an empty list, and the message says "no valid votes".
- The agreement is divided by `len(labels)`, not by a constant five.
- The comparison is strictly less than 0.8, so 4-1 (agreement 0.8) is not reviewed.
- `Vote` is frozen, so a caller cannot change a result after the vote.
- The module has no import from `app.paradigms` or `app.lats`.

**Common mistakes:**
- Using `most_common()` with no argument and then indexing the wrong element. Spot it: the winner is not the first pair.
- Comparing with `<=` at the threshold. Spot it: 4-1 gets flagged, and the 4-1 test fails.

**Verify:** `python -m pytest tests/test_voting.py -q` from the learner folder. A pass shows six tests green. By hand: 3 of 5 gives agreement 0.6 and a review.

**Known reference issues:** None listed. The tie rule depends on `Counter` insertion order. That is deterministic for one input and is covered by the review flag.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is a tie always reviewed? Good answer: a tie has no majority, so the answer is not reliable enough to act on without a human.
2. What does the 0.8 threshold trade off? Good answer: lower values flag fewer splits and let more fragile answers through; higher values send more answers to a human.
3. Why keep the vote logic out of the paradigm? Good answer: the same helper can be tested with plain strings, and the paradigm stays a loop.
</details>

**Done when:** `test_voting.py` passes with six green tests and 3-2 gives a review.

### Stage 8.2: The five-sample paradigm and the registry

**Goal:** `app/paradigms/self_consistency.py` samples five times, votes on the ranking and each call, and is added to the registry. The harness uses temperature 0.8 for this paradigm only.

**Files the learner creates or edits:** `app/paradigms/self_consistency.py`, `app/paradigms/__init__.py` (one new import and one new entry), `app/harness.py` (`_live_model`), `tests/test_self_consistency.py`.

**Reference:**
- `code/app/paradigms/self_consistency.py:13-14` (`NAME`, `N_PATHS = 5`), `15-18` (`REASON`), `21` (`run`)
- `code/app/paradigms/__init__.py:8-18` (the import list), `22-32` (`PARADIGMS`, self-consistency entry at line 26)
- `code/app/harness.py:21` (`SAMPLING_TEMPERATURE = 0.8`), `67-70` (`_live_model`)
- `code/tests/test_self_consistency.py:1-54`

**Concepts to look up:** `json.dumps` for a hashable vote label, `json.loads`, `Meter.ask`, `parse_answer`, `DeskAnswer(ranking=..., calls=...)`, `ChatAnthropic` `temperature`.

**Concept questions before coding:**
1. Five calls with the same prompt and temperature 0 give five identical answers. What does the vote then prove?
<details><summary>Answer key (tutor only)</summary>Nothing. The vote only measures disagreement that the sampling produces. At temperature 0 the five paths are one path, and the agreement is always 1.0. That is why `_live_model` sets 0.8.</details>
2. Why vote on the ranking as a whole, but on each call one company at a time?
<details><summary>Answer key (tutor only)</summary>The ranking is one object, so its vote label is the whole list (serialised). A call is one label per company, so five separate votes give the most detail for the least complexity.</details>
3. Why does `run` skip a company only in the answer, and not in the vote?
<details><summary>Answer key (tutor only)</summary>It does not skip: a company with no label in any path returns an error step and no answer. A missing call is not a vote, and inventing one would hide a parse failure.</details>

**Pseudocode:**
1. Build one prompt from `render_task`, `REASON` and `ANSWER_FORMAT`.
2. Call `meter.ask` five times, parse each reply with `parse_answer`, and keep the readable ones. Record `path n: valid` or `unreadable`.
3. If none is readable, add an error step and finish with no answer.
4. Vote the ranking: serialise each ranking with `json.dumps`, call `majority`, and record counts and any review.
5. For each company in `task.companies`, collect its calls from the readable paths, vote with `majority`, and record counts and any review. If a company has no labels, add an error step and finish with no answer.
6. Build `DeskAnswer` from the winning ranking (`json.loads`) and the winning calls, then `meter.finish`.

**Learner writes:**
- [ ] `self_consistency.py` with `NAME`, `N_PATHS`, `REASON`, `run`.
- [ ] Add the import and the `PARADIGMS` entry in `__init__.py`.
- [ ] Add the temperature branch in `harness._live_model`.
- [ ] `tests/test_self_consistency.py` with five tests: five agreeing paths; a 3-2 ranking split; an unreadable path dropped; a 4-1 call split without review; no readable path.

**Review checklist (tutor):**
- The loop runs exactly `N_PATHS` times, and `llm_calls` is 5 in every test.
- The ranking vote uses `json.dumps`, and the winner is turned back with `json.loads`, not split on a separator.
- An unreadable path is recorded in `steps` and not counted in any vote.
- `_live_model` passes the temperature only for `self_consistency`; other paradigms still get 0.0.
- `run` never reads `task` beyond `companies`, `question` and `policy` (no key).

**Common mistakes:**
- Calling `meter.ask` once and copying the reply five times. Spot it: the test "five agreeing paths" still passes, but `llm_calls` is 1. Check the count.
- Splitting the serialised ranking on a comma. Spot it: company ids with commas break it. Use `json.loads`.

**Verify:** `python -m pytest tests/test_self_consistency.py tests/test_paradigms.py -q -k "self_consistency"` from the learner folder. A pass shows five calls and 1.0 for the scripted run.

**Known reference issues:** None listed. Note: the temperature sets sampling only on a live model. The offline run is deterministic by script, so it cannot show the spread (phase 12 checks that).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why does the vote count five calls even when one path is unreadable? Good answer: the budget is paid when the call is made. The unreadable reply still cost a call, and the steps show it.
2. What does the review flag change in the answer? Good answer: nothing in the score. It is a signal to a human, and the answer is still the majority.
3. Why is temperature a live-only setting here? Good answer: the offline fakes return fixed text, so sampling has no effect in a test. The spread is measured live in phase 12.
</details>

**Done when:** the self-consistency tests pass with five calls each, and the registry lists `self_consistency` after `self_refine`.

**Phase 8 end**

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_voting.py`, `test_self_consistency.py`), *Read statically* (the registry order and `_live_model`), and *Untested* (the live spread at temperature 0.8).
- **Senior interview questions (answer hints in the dropdown):**
  1. Five samples cost five times one call. When is that worth it, and how would you show it with numbers?
  <details><summary>Answer key (tutor only)</summary>When the decision is closed and the cost of a wrong call is high. Show the flip rate (how often a re-run changes the call) against calls and latency.</details>
  2. A majority vote can be confidently wrong if every path shares a bias. How would you detect that?
  <details><summary>Answer key (tutor only)</summary>Agreement alone cannot show it. Compare the vote with an independent check (a tool or a labelled set). A 5-0 vote that fails the check is the warning sign.</details>
  3. Why serialise the ranking for the vote rather than vote on a position at a time?
  <details><summary>Answer key (tutor only)</summary>A position vote can produce a list with duplicates or a missing company, which is not a permutation. A whole-list vote keeps every candidate a valid ranking.</details>
  4. The vote threshold is 0.8. What would you change it to for a fraud decision, and why?
  <details><summary>Answer key (tutor only)</summary>Raise it, so more splits go to a human. The cost of a wrong automatic decision there is higher than the cost of a review.</details>

---

## Phase 9: CRITIC (extra, site 6.5)

Delivers: a number check in code and a CRITIC paradigm that drafts claims, checks them against the Python source, and corrects only what failed, at most twice. Done when (PHASES.md): the site's Coca-Cola numbers give three issues at 0.05 percent and no price issue at 0.5 percent; a clean draft makes 1 call; one wrong number is fixed with 2 calls; at most 3 calls; a ranking out of surprise order is caught in code.

### Stage 9.1: The number check

**Goal:** `app/core/numbers_check.py` has `verify_numbers(claims, sources, tolerance)` that returns one issue string per missing or out-of-tolerance field, using `Decimal` and a relative tolerance.

**Files the learner creates or edits:** `app/core/numbers_check.py`, `tests/test_numbers_check.py`, and reads `tests/fixtures/site_worked_examples.json`.

**Reference:**
- `code/app/core/numbers_check.py:5` (`DEFAULT_TOLERANCE`), `8-21` (`verify_numbers`)
- `code/tests/test_numbers_check.py:1-51` (site numbers at two tolerances; missing claim; relative tolerance)
- `code/tests/fixtures/site_worked_examples.json` (`critic_briefing`, labelled illustrative)

**Concepts to look up:** `decimal.Decimal`, `Decimal(str)`, `abs()` on `Decimal`, `dict.get` for a missing claim, relative tolerance, `json.loads` of a fixture.

**Concept questions before coding:**
1. Why is the tolerance relative to the source value and not a fixed number like 0.10?
<details><summary>Answer key (tutor only)</summary>A fixed gap is too strict on a large price and too loose on a small one. 0.08 is 0.10 percent of 78.37 (fine) but 4 percent of 2.00 (not fine). A relative tolerance scales with the value.</details>
2. A draft has no claim for a field the source has. Issue or pass?
<details><summary>Answer key (tutor only)</summary>Issue. A missing claim is reported as "missing from the draft", because a silent pass would let an omitted number through.</details>
3. Why `Decimal` here when the site uses `float`?
<details><summary>Answer key (tutor only)</summary>The message must print the source as written ("1.80"), and the comparison must not drift. `float` gives 1.8 and changes the text. The tolerance check is the same arithmetic in both cases, but the exact output matters for the test.</details>

**Pseudocode:**
1. For each `field, source_value` in `sources`, get `claimed = claims.get(field)`.
2. If `claimed` is None, append "field: missing from the draft (source says X)".
3. Otherwise, if `abs(claimed - source_value) > tolerance * abs(source_value)`, append "field: draft says A, source says B".
4. Return the list. An empty list means clean.

**Learner writes:**
- [ ] `numbers_check.py` with `DEFAULT_TOLERANCE` and `verify_numbers`.
- [ ] `tests/test_numbers_check.py` with five tests: three wrong numbers at 0.05 percent (exact strings), a loose tolerance that lets the price through, correct numbers are clean, a missing claim is an issue, and the relative tolerance on 2.00 and 1000.00.

**Review checklist (tutor):**
- The comparison uses `Decimal` arithmetic throughout, with no `float`.
- The missing-claim branch comes before the tolerance branch, so `None` never reaches the subtraction.
- The issue strings print the claimed and source values as they were given.
- The default tolerance is `Decimal("0.0005")`, which is 0.05 percent, and the test passes it explicitly for the loose case.
- The module imports nothing from `app.paradigms`.

**Common mistakes:**
- Subtracting `None`. Spot it: a `TypeError` in the missing-claim test.
- Using `>=` instead of `>`, so an exact match fails. Spot it: the correct-numbers test fails at zero difference only if the source is zero; check the zero case.

**Verify:** `python -m pytest tests/test_numbers_check.py -q` from the learner folder. A pass shows five tests green. By hand: 78.29 against 78.37 is an issue at 0.05 percent and not at 0.5 percent.

**Known reference issues:** None listed. The site's own sketch uses floats and prints 1.8; our `Decimal` output prints 1.80. The test asserts the `Decimal` text.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is 0.5 percent "loose" for a price check? Good answer: 0.5 percent of 78 is 0.39, so a price off by 0.39 passes. That is why a strict setting is the default.
2. Why report a missing claim as an issue? Good answer: a silent pass lets an omitted number through, which is the failure CRITIC exists to catch.
3. Why keep the function pure? Good answer: the tolerance and the sources can be tested with plain dictionaries, with no model and no network.
</details>

**Done when:** `test_numbers_check.py` passes with five green tests, and the three Coca-Cola issues appear in the exact order of the fixture.

### Stage 9.2: The CRITIC loop

**Goal:** `app/paradigms/critic.py` drafts a desk answer with `surprise_pct` claims, checks the claims and the ranking order in code, sends the issue list back for at most two corrections, and returns the last draft with its steps.

**Files the learner creates or edits:** `app/paradigms/critic.py`, `tests/test_critic.py`, and the registry entry in `app/paradigms/__init__.py`.

**Reference:**
- `code/app/paradigms/critic.py:15-17` (`NAME`, `MAX_CORRECTIONS`, `CLAIM_FORMAT`), `22` (`run`), `46` (`_issues`), `56` (`_claims`), `70` (`_correct_prompt`)
- `code/tests/test_critic.py:1-60` (clean first draft, wrong number, order, no JSON, give-up, missing claims)
- `code/tests/fakes.py` (`SURPRISE` at line 29, `claimed_answer` at line 104)

**Concepts to look up:** `find_json_object(reply, ("ranking", "calls"))`, `dict.get` with a default, `Decimal(str(value))`, `decimal.InvalidOperation`, the `while True` loop with a correction cap, `json.dumps` for the issue list.

**Concept questions before coding:**
1. The check runs before any correction. Why is the first check free, and why does the correction cost a call?
<details><summary>Answer key (tutor only)</summary>The check is Python, so it costs nothing. A correction is a model call, so it costs one. The loop only calls the model when the code found a problem.</details>
2. Why does the CRITIC paradigm compute its own sources with `surprise_decimal` and not read the answer key?
<details><summary>Answer key (tutor only)</summary>The key is the grader's. A paradigm that reads it would be grading itself. The facts in the task are enough to compute the surprise %, and that is what a real desk would check against.</details>
3. The loop gives up after two corrections and returns the draft. Why not return `None` instead?
<details><summary>Answer key (tutor only)</summary>The scorer can still give partial credit to the last draft, and the `gave up` step tells the reader it is unchecked. Returning `None` would throw away a mostly right answer and hide the number of issues left.</details>

**Pseudocode:**
1. Compute `sources` as `surprise_decimal` for each company (this raises for a zero consensus, and the harness shows that as an error row).
2. Ask the model for the draft, with `ANSWER_FORMAT` and `CLAIM_FORMAT`.
3. Loop: compute the issues with `_issues`. Record `check N: clean` or `check N: k issue(s)`. If clean, stop. If the correction count is at the cap, record "gave up" and stop.
4. Otherwise add one to the correction count, ask the model with the issue list, and record `correct N`.
5. Parse the last reply with `parse_answer`. If it is None, add the error step. Return `meter.finish`.
6. In `_issues`: run `verify_numbers` on `_claims`. If the draft parses, also check that the ranking's surprise values are sorted highest first.

**Learner writes:**
- [ ] `critic.py` with `NAME`, `MAX_CORRECTIONS = 2`, `CLAIM_FORMAT`, `run`, `_issues`, `_claims`, `_correct_prompt`.
- [ ] The import and the `PARADIGMS` entry in `__init__.py`.
- [ ] `tests/test_critic.py` with six tests (clean first draft, wrong number corrected once, out-of-order ranking, no JSON, gave up after two corrections, missing claims).

**Review checklist (tutor):**
- The first check happens before any correction call.
- `_claims` turns each claim with `Decimal(str(value))` and treats a bad value as `None`, not as an exception.
- The order check uses `sources`, not the key. Search the file for "answer_key" and expect no match.
- The correction cap is checked before the correction call, so three calls is the maximum.
- `verify_numbers` is imported from `app.core.numbers_check` and not re-implemented here.

**Common mistakes:**
- Letting `InvalidOperation` escape from `_claims`. Spot it: a draft with "eight" as a claim crashes the paradigm, and the harness shows an error row for a fixable answer.
- Counting the give-up as a correction. Spot it: the give-up test expects 3 calls, not 4.

**Verify:** `python -m pytest tests/test_critic.py tests/test_paradigms.py -q -k critic` from the learner folder. A pass shows one call for a clean draft and 3 calls for the give-up path.

**Known reference issues:** Fix pass: CRITIC cannot check the calls against the policy, because that would be the answer key's job (ADR-006). The scorer checks the calls. Tell the learner this is a deliberate limit.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why does CRITIC feed the issue list back, not just the word "fix"? Good answer: the correction call is told exactly which field and which source value were wrong, so it changes only those.
2. Which errors can this check never catch? Good answer: a wrong call, a wrong company name, and a right number that is in the wrong place in the ranking if the order check is not there. Say what it cannot check.
3. Compare CRITIC with self-refine. What does each one trust? Good answer: self-refine trusts the model's own critique; CRITIC trusts the source data. That is why CRITIC catches a wrong number that the model is sure of.
</details>

**Done when:** the six CRITIC tests pass, a clean draft is one call, and no reference to the key appears in `critic.py`.

**Phase 9 end**

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_numbers_check.py`, `test_critic.py`), *Read statically* (the source-only rule and the call cap), and *Untested* (the live draft's claim format, which the instruction must get right).
- **Senior interview questions (answer hints in the dropdown):**
  1. A model that writes "8%" instead of "8.00" fails the claim check. Is that a bug in the model or in the check?
  <details><summary>Answer key (tutor only)</summary>Neither: it is a format contract. The fix is to make the format explicit in the prompt, measure how often it happens live, and only then loosen the parser. Loosening first hides the drift.</details>
  2. CRITIC uses code to check numbers. What is the cost of that choice?
  <details><summary>Answer key (tutor only)</summary>The check only covers what code can compute. Judgement, wording and calls are not checked. The benefit is an exact check at no call cost.</details>
  3. How would you test CRITIC's give-up path in production?
  <details><summary>Answer key (tutor only)</summary>Count how often the give-up step appears in live runs, and compare the scores of gave-up drafts with clean ones. A high give-up rate means the draft prompt is weak.</details>
  4. Why is the tolerance a parameter and not a constant?
  <details><summary>Answer key (tutor only)</summary>A desk may need a tighter check for a large position. Making it a parameter lets the test show both settings, which is what the site's simulation does.</details>

---

## Phase 10: LATS on a trim task (extra, site 6.8)

Delivers: a toy trim environment, a UCT tree with selection and backpropagation, and the LATS loop with propose, score and reflect calls. Done when (PHASES.md): the replay makes 12 calls and reproduces the site's tree (root V 0.40, root/c1 V 0.43, root/c2 V 0.37, best leaf root/c1/c1 V 0.50 at 32.2 percent); a child that reaches the target ends the search after 3 calls; unreadable proposals give no best leaf and no crash.

### Stage 10.1: The trim environment and the tree

**Goal:** `app/lats/trim_env.py` applies a trim to a copy of the state with the site's formulas, and `app/lats/tree.py` has `Node`, `uct`, `select` and `backprop` with no model calls.

**Files the learner creates or edits:** `app/lats/__init__.py`, `app/lats/trim_env.py`, `app/lats/tree.py`, `tests/test_trim_env.py`, `tests/test_lats_tree.py`.

**Reference:**
- `code/app/lats/trim_env.py:8-12` (constants), `15-18` (`TrimState`), `21` (`initial_state`), `26` (`apply_trim`), `42` (`reached_target`)
- `code/app/lats/tree.py:8` (`EXPLORATION_WEIGHT = 1.41`), `11` (`Node`), `32` (`uct`), `39` (`select`), `47` (`backprop`), `54` (`all_nodes`), `60` (`name_of`), `66` (`tree_lines`)
- `code/tests/test_trim_env.py:1-25`, `code/tests/test_lats_tree.py:1-69`

**Concepts to look up:** `copy.deepcopy` for a Pydantic model, `Decimal.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)`, `math.sqrt`, `math.log`, `math.inf`, `max(..., key=...)`, `pytest.approx`.

**Concept questions before coding:**
1. Why copy the state for each branch instead of changing it in place?
<details><summary>Answer key (tutor only)</summary>Each branch is a "what if". If one branch changes the shared state, its siblings start from the wrong portfolio. `deepcopy` gives each branch its own copy, which the test `test_the_parent_state_is_never_changed` checks.</details>
2. An unvisited child has UCT infinity. What does that guarantee?
<details><summary>Answer key (tutor only)</summary>Every child is tried at least once before any child is tried twice. Without it, a lucky first score could starve the other branches.</details>
3. The running average uses the count after adding one. Why does the order of the two lines in `update` matter?
<details><summary>Answer key (tutor only)</summary>The visit count must include the new score before dividing, so the average uses N new terms. Dividing by the old count gives a value too large by a factor of N over N minus one.</details>

**Pseudocode:**
1. In `apply_trim`, copy the state, compute slippage as base plus names times 2 plus percent times 1.5, and quantize to one decimal.
2. Compute the new exposure as the old exposure minus percent times names times 0.4, quantized the same way.
3. Return the new state and an observation string that gives the names, the slippage and the new exposure.
4. In `Node.update`, add one to `visits` first, then set `value` to the running average.
5. In `uct`, return infinity for an unvisited child. Otherwise return value plus 1.41 times the square root of log(parent visits) over child visits.
6. In `select`, walk down by the highest UCT while the node is not terminal, not too deep, and already has at least K children. Return the node where you stop.

**Learner writes:**
- [ ] `trim_env.py` with the constants, `TrimState`, `initial_state`, `apply_trim`, `reached_target`.
- [ ] `tree.py` with `EXPLORATION_WEIGHT`, `Node` (with `update`), `uct`, `select`, `backprop`, `all_nodes`, `name_of`.
- [ ] `tests/test_trim_env.py`: the site's example (8 percent on two names gives 33.6 and 21.0 bps), the parent is unchanged, the target test.
- [ ] `tests/test_lats_tree.py`: the running average gives 0.367, unvisited is infinite, the UCT value, select prefers the higher child, select stops at an unexpanded node, backprop reaches every ancestor, the naming convention.

**Review checklist (tutor):**
- `apply_trim` never touches `state`; it works on the deep copy.
- Money-like values are `Decimal`, and the UCT part uses `float` only for the exploration maths.
- `update` increments `visits` before the average.
- `select` checks the children count against `k_expand`, not against `max_depth` alone.
- `name_of` is 1-based (c1 is the first child).

**Common mistakes:**
- Dividing by `visits - 1` in `update`. Spot it: the 0.367 test fails with a different value.
- Using `Decimal(0.1)` with a float literal. Spot it: the quantized exposure shows long digits; use `Decimal("0.1")`.

**Verify:** `python -m pytest tests/test_trim_env.py tests/test_lats_tree.py -q` from the learner folder. A pass shows all green. By hand: 40.0 minus 8 times 2 times 0.4 is 33.6.

**Known reference issues:** `tree_lines` is used since the open-items pass: `LatsRun.tree` carries its lines out of `lats_search` (`code/app/lats/search.py:70`), and `tests/test_lats_replay.py` checks the root line and the first child line (Stage 10.2).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is exploration weight 1.41 and not 1? Good answer: about the square root of two, the usual UCB1 constant for rewards between 0 and 1. A larger weight explores more; a smaller one exploits the first good branch.
2. What does the toy environment prove about a real desk? Good answer: nothing about real execution. Its formulas are chosen so the numbers can be checked by hand, which is the point of the replay.
3. Why is backprop from the leaf to the root, and not from the root down? Good answer: each node's average is a summary of the scores below it, so the update must reach every ancestor of the new leaf.
</details>

**Done when:** the trim and tree tests pass, and the site's 33.6 and 0.367 values are reproduced.

### Stage 10.2: Parsers, prompts and the LATS loop

**Goal:** `app/lats/parse.py`, `app/lats/prompts.py` and `app/lats/search.py` turn model replies into trims, scores and lessons, and run the select, expand, simulate, backpropagate and reflect loop. The replay test passes with 12 calls.

**Files the learner creates or edits:** `app/lats/parse.py`, `app/lats/prompts.py`, `app/lats/search.py`, `tests/test_lats_parse.py`, `tests/test_lats_replay.py`.

**Reference:**
- `code/app/lats/parse.py:7-8` (`SCORE_LINE`, `LESSON_LINE`), `11` (`parse_proposals`), `26` (`_is_trim`), `36` (`parse_score`), `42` (`parse_lesson`)
- `code/app/lats/prompts.py:7-23` (three system prompts), `26` (`propose_prompt`), `34` (`trajectory`)
- `code/app/lats/search.py:14-15` (`NAME`, `MAX_LESSONS`), `19` (`LatsRun`), `27` (`lats_search`), `67` (`_finish`), `71` (`_expand`), `92` (`_reflect_prompt`)
- `code/tests/fixtures/site_worked_examples.json` (`lats_replay`: 12 scripted replies)
- `code/tests/test_lats_replay.py:1-56`, `code/tests/test_lats_parse.py:1-36`

**Concepts to look up:** `re.compile`, `re.findall`, `json.JSONDecoder.raw_decode`, `isinstance(x, bool)` (a bool is an int), `dataclasses.dataclass`, `Decimal(str(float))`, the early-return on target, `max(..., key=lambda pair: pair[1])`.

**Concept questions before coding:**
1. Why does `_is_trim` reject `True` as a percent, even though `True` is an int in Python?
<details><summary>Answer key (tutor only)</summary>`isinstance(True, int)` is true. A model that writes `"percent_each": true` would otherwise trim 1 percent. The explicit `bool` check refuses it.</details>
2. In `search`, a child that reaches the target ends the search. Why skip backprop and reflection?
<details><summary>Answer key (tutor only)</summary>The search has an answer, so there is nothing to learn from a failure. Backprop and reflection would cost calls for a result the caller no longer needs.</details>
3. Why does a missing score count as 1 and not as 0?
<details><summary>Answer key (tutor only)</summary>The site's rule is the lowest score for a reply that cannot be read. It keeps the branch in the tree but at the bottom of the ranking, so a bad reply cannot make a branch look good.</details>

**Pseudocode:**
1. `parse_proposals`: find each `[` in the text, `raw_decode` from there, and keep the first list. Filter items with `_is_trim`.
2. `_is_trim`: a dict with a non-empty list of strings for `positions`, and a number that is not a bool, above 0 and at most 100, for `percent_each`.
3. `parse_score`: take the last `SCORE: n` match, clamp to 1 through 10, return 1 if none.
4. `lats_search`: start with the root (the given start or the 40 percent state). For each round: select a node; if it is at max depth mark it terminal and go on; expand it; if a child is terminal return it through `_finish`; backprop every child's score; reflect on the best child; keep at most five distinct lessons.
5. After the rounds: the best leaf is the leaf with the highest value, ties broken by lower exposure.
6. Each model call goes through `meter.ask`, so the count is the real call count.

**Learner writes:**
- [ ] `parse.py` with the two regexes, `parse_proposals`, `_is_trim`, `parse_score`, `parse_lesson`.
- [ ] `prompts.py` with the three system prompts, `propose_prompt`, `trajectory`.
- [ ] `search.py` with `LatsRun`, `lats_search`, `_finish`, `_expand`, `_reflect_prompt`.
- [ ] `tests/test_lats_parse.py` (bad trims, clamped score, lesson) and `tests/test_lats_replay.py` (the replay, the lessons, early stop, unreadable proposals, the starting state).

**Review checklist (tutor):**
- Every model call goes through `meter.ask`, so `llm_calls` is exact.
- `_is_trim` rejects a bool percent and a string `positions`.
- `_expand` evaluates a child right after creating it, and appends it to the parent's children before the next proposal.
- The early return happens before backprop.
- `lats_search` takes the model as its first argument and reads no environment variable.

**Common mistakes:**
- Calling `backprop` on the parent instead of the child. Spot it: the root visit count is still 6, but the child counts are 0.
- Reading the best leaf from the root's children instead of all leaves. Spot it: the replay returns c1 instead of c1/c1.

**Verify:** `python -m pytest tests/test_lats_parse.py tests/test_lats_replay.py -q` from the learner folder. A pass shows the replay with 12 calls, the root at 6 visits and value 0.40, and the best leaf root/c1/c1 at 32.2 percent.

**Known reference issues:** Fix pass: the LATS environment is a toy (ADR-007). A good replay is a check of the arithmetic, not evidence of a good trading plan.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why does the replay script contain the replies in order? Good answer: `scripted` returns them one per call, so the order is the call order. A wrong order shows up as a wrong score on the wrong node.
2. What does reflection add that the score alone does not? Good answer: a rule the next proposal can use, stored in the lessons. The score says how good a branch was; the lesson says what to do differently.
3. Why cap the lessons at five? Good answer: every proposal prompt carries them, so an unbounded list grows the prompt and the cost each round.
</details>

**Done when:** the replay test passes with 12 calls and the best-leaf value and exposure match the site, and the parser tests pass.

**Phase 10 end**

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (the LATS parse and replay tests, with the command), *Read statically* (the bool check and the early-return order), and *Untested* (a live proposal reply, which must be a fenced array to parse).
- **Senior interview questions (answer hints in the dropdown):**
  1. What would you need before you trusted LATS on a real portfolio?
  <details><summary>Answer key (tutor only)</summary>A real environment with real execution, slippage measured from fills, a limit on the number of rounds, and a human approval before any trade. The toy only checks the search arithmetic.</details>
  2. A branch scores 1 because its reply was unreadable. Is that fair, and what does it do to the search?
  <details><summary>Answer key (tutor only)</summary>It is a safe default: the branch stays in the tree at the bottom, so it is not chosen. The cost is one wasted expansion. Count how often it happens live.</details>
  3. The UCT bonus is large for rarely visited nodes. When does that waste calls?
  <details><summary>Answer key (tutor only)</summary>When the environment is flat and every branch scores the same. Exploration then keeps visiting new children that add nothing. Measure the score per call against a plain beam.</details>
  4. Why reflect on the best child and not the worst?
  <details><summary>Answer key (tutor only)</summary>The best failed child is the closest to working, so its lesson is the most specific. A lesson about the worst child would mostly say "do not do that".</details>

---

## Phase 11: Live market tools for ReAct (extra, site 6.4, design only)

Delivers: the design of three live tools for ReAct, written as contracts in `docs/DESIGN.md` section 6, with the offline fake each one would need. No code is written in this phase. Reference code not written. Done when (PHASES.md): DESIGN section 6 lists the three tools with inputs, outputs and failure rows, and the tests named in DESIGN section 9 are written as cases, not code.

### Stage 11.1: The three tool contracts (no code)

**Goal:** the learner can state the three live tool contracts from DESIGN section 6: inputs, outputs, units, and the return value for a missing field.

**Files the learner creates or edits:** none in code. The learner writes the three contracts in the learner folder's `README.md`.

**Reference:**
- `code/README.md` "Reference code not written" list (the live tools are named there)
- `docs/DESIGN.md` section 0 rows 20 to 22 (the site rows) and section 6 (the contracts to read)
- `docs/PHASES.md` Phase 11 row

**Concepts to look up:** P/E (`price / EPS`), EV/EBITDA, P/B, PEG, debt-to-equity units (Yahoo gives 80.0 for 0.8x), why a missing field needs a stated return value.

**Concept questions before coding:**
1. Yahoo's debt-to-equity is 80.0 and the site divides by 100. Why is that a design risk?
<details><summary>Answer key (tutor only)</summary>A units mismatch gives a ratio 100 times too big, and nothing fails. The contract must state the unit, and a test must pin one known company.</details>
2. What must a contract say when a field is missing from the source?
<details><summary>Answer key (tutor only)</summary>A stated return value, not a crash and not a silent zero. A missing field returned as `None` with a reason is different from a real zero, and the ReAct step needs that difference (common mistake 1).</details>

**Pseudocode:**
1. Write the contract of `get_valuation_ratios(ticker)`: input, output keys, units, and what a missing field returns.
2. Write the contract of `get_sector_median_pe(sector)`: the peer list, the sample size returned, and what an unknown sector returns.
3. Write the contract of `get_balance_sheet(ticker)`: net cash in billions, debt-to-equity in ratio units.

**Learner writes:**
- [ ] A design note in the learner folder's `README.md` with the three contracts.

**Review checklist (tutor):**
- Each contract names its units (percent, times, billions of dollars).
- Each missing field has a stated return value, not a crash.
- No code file was created in this stage.

**Common mistakes:**
- Writing a contract that returns `None` for every missing field without saying so. Spot it: the ReAct step cannot tell "no data" from "zero".
- Forgetting the units of debt-to-equity. Spot it: the design has no unit next to the number.

**Verify:** the learner reads the three contracts aloud to the tutor and states the units. A pass means every contract names its units and every missing field has a return value. No command is run.

**Known reference issues:** Reference code not written.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is a silent unit error the most dangerous failure? Good answer: nothing fails, and the ratio is wrong by a factor.
2. Why does each missing field need a stated return value? Good answer: the ReAct step cannot tell "no data" from zero.
3. Why write the contracts before any code in this phase? Good answer: no code is written in Phase 11, so the contract is the deliverable that the DESIGN section 9 test cases check.
</details>

**Done when:** the learner states the three contracts, their units and their missing-field return values without looking at the design, and no code file exists for them.

### Stage 11.2: Failure rows, offline fakes and the arithmetic (no code)

**Goal:** the learner can name a failure row and an offline fake for each tool, and state the sector median and net-cash arithmetic that the ReAct step would rely on.

**Files the learner creates or edits:** none in code. The learner adds the failure rows and the one-sentence median note to the learner folder's `README.md`.

**Reference:**
- `docs/DESIGN.md` section 2 (the sector median and net-cash arithmetic), section 6 (the failure rows) and section 9 (the test names)
- `docs/PHASES.md` Phase 11 row

**Concepts to look up:** median versus mean, net cash (`cash - debt`), the offline fake (a fixed dictionary of the live shape), why live tools cannot run offline.

**Concept questions before coding:**
1. Why use the median of a sector and not the mean?
<details><summary>Answer key (tutor only)</summary>One high-flyer drags a mean up. Peers at 20, 22, 25, 28 and 105 have a mean of 40 and a median of 25. The median is the usual peer benchmark for that reason.</details>
2. Why can the live tools not be tested offline in the same suite?
<details><summary>Answer key (tutor only)</summary>They call the network, which the offline rule forbids. The fake must be a fixed dictionary of the same shape, and the live call is checked in a separate manual step.</details>
3. What must an offline fake match about its live tool?
<details><summary>Answer key (tutor only)</summary>Its keys. The fake must have the same keys as the live response, so the code under test sees the same shape (pseudocode step 5).</details>

**Pseudocode:**
1. For each tool, write one failure row: a missing field, an unknown name, and a unit error.
2. For each tool, write the offline fake: a dictionary with the same keys as the live response.

**Learner writes:**
- [ ] One failure row per tool, with the test name you would give it (names from DESIGN section 9).
- [ ] One offline fake per tool, written as a dictionary with the same keys as the live response.
- [ ] One sentence on why the median sample size matters.

**Review checklist (tutor):**
- Each tool has one failure row that names a missing field, an unknown name and a unit error.
- The fake has the same keys as the live response.
- The design says where the live call sits, outside the offline suite.

**Common mistakes:**
- Quoting a mean as the sector benchmark. Spot it: the design gives no median and no sample size.
- Writing a fake with a different shape from the live response. Spot it: the keys differ when you compare the two side by side.

**Verify:** the learner reads the failure rows and the three fakes aloud, with their test names. A pass means every fake has the same keys as its live response. No command is run.

**Known reference issues:** The site's sector list (ten peers per sector) is a choice, not a fact; say so in the design.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is a sample size returned with the median? Good answer: a median of three names is weak. The agent can say so, as the site's trace does.
2. What makes a live tool different from a fixture tool for tests? Good answer: its output changes between runs, so the test has to use a fake of the same shape.
3. Why is the median preferred to the mean for a sector benchmark? Good answer: one outlier drags a mean up; the median is the usual peer benchmark.
</details>

**Done when:** the learner states the failure row and the fake for each tool, and the median sample-size sentence, without looking at the design; no code file exists for them.

**Phase 11 end**

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (nothing: no code was written), *Read statically* (DESIGN section 6 and the site rows), and *Untested* (all three live tools).
- **Senior interview questions (answer hints in the dropdown):**
  1. A live data source changes between runs. How do you keep an evaluation stable?
  <details><summary>Answer key (tutor only)</summary>Freeze a snapshot as a fixture for the offline suite, and run the live source in a separate, dated check. Report both, and never mix them in one number.</details>
  2. Which of the three tools would you build first, and why?
  <details><summary>Answer key (tutor only)</summary>The balance sheet: it is one call per name, and the premium-versus-debt question depends on it. The sector median needs ten calls and a sample-size rule.</details>
  3. How would a valuation agent know its benchmark is weak?
  <details><summary>Answer key (tutor only)</summary>The sample size. A median of three peers is reported as weak, and the answer should say so. The site's trace does this.</details>
  4. What is the risk of a unit error in a financial tool?
  <details><summary>Answer key (tutor only)</summary>A ratio off by a factor of 100 looks plausible and passes every type check. A unit in the contract and one pinned test are the only defence.</details>

---

## Phase 12: Live run, ship and retro

Delivers: the live run of the desk harness five times, one LATS run on the trim task, the results recorded, a new ADR if a trade-off changed, and a short retro. Done when (PHASES.md): the offline suite stays green; live, the ReAct mean total is at least 0.90 over 5 runs; each paradigm, self-consistency included, has a mean and a min-max; latency and token numbers are compared with the N4 targets and ADR-003; four interview questions are answered and critiqued.

Live runs cost real calls. Confirm with the learner before the first run, and state the approximate call count (up to 44 for the nine desk paradigms, plus 12 for one LATS run).

### Stage 12.1: Live configuration and five runs

**Goal:** `get_llm` reaches the real Azure AI Foundry Claude deployment, the harness runs five times, and the learner records the numbers.

**Files the learner creates or edits:** `.env` (the learner creates it from `.env.example` and fills in values; the tutor never reads or prints values), and `README.md` in the learner folder (the results table).

**Reference:**
- `code/README.md:60-72` (Live run steps; the printed columns; self-consistency at 0.8)
- `code/app/harness.py:20` (`LIVE_MAX_TOKENS = 800`), `67-78` (`_live_model`, `main`)
- `code/app/core/llminfo.py:16-39` (live config and `ChatAnthropic`)

**Concepts to look up:** `python -m app.harness` (module run from the learner folder), `dotenv.load_dotenv`, `ChatAnthropic` keyword arguments, the printed table columns (total, rank, call, llm, in_est, out_est, ms, cost).

**Concept questions before coding:**
1. Why run five times and not once?
<details><summary>Answer key (tutor only)</summary>One run is one sample. The spread shows how much a score can move without any code change. A single number is not a result.</details>
2. Which run should you trust if one paradigm fails?
<details><summary>Answer key (tutor only)</summary>Count the failure as a result. An error row is a real outcome on the live path, and it must appear in the mean.</details>
3. The self-consistency row uses 0.8 and the others 0.0. What does that do to a comparison?
<details><summary>Answer key (tutor only)</summary>The comparison mixes sampling and greedy decoding. Say so in the results, and treat the self-consistency row as a different kind of measurement.</details>

**Pseudocode:**
1. Create `.env` in the learner folder from `.env.example`, and fill in the three variables. Do not show values.
2. Run `python -m app.harness` from the learner folder. Copy the table.
3. Repeat four more times. Keep each table.
4. Run LATS once from a short script that builds `get_llm(max_tokens=800)` and calls `lats_search(model)`.
5. Record the best leaf, its exposure and the call count.

**Learner writes:**
- [ ] `.env` with the three variable values (filled in by the learner).
- [ ] Five harness tables, pasted into the learner folder's `README.md`.
- [ ] One LATS run: best leaf, exposure, calls.

**Review checklist (tutor):**
- Five tables are recorded and each has all nine paradigm rows.
- No value from `.env` appears in any file or in the chat.
- Self-consistency and the other paradigms are labelled with their temperatures.
- Failed rows are kept, with their first error.
- The LATS call count is 12 for a full run, or fewer after an early stop.

**Common mistakes:**
- Reporting the best of the five runs. Spot it: the table has only one row per paradigm and no min-max.
- Pasting `.env` into a file. Spot it: any value in the notes. Remove it and rotate the key.

**Verify:** the learner runs `python -m app.harness` from the learner folder five times and pastes each table. A pass means five tables are recorded, every paradigm has a mean and min-max, and the ReAct mean is stated against 0.90.

**Known reference issues:** `code/app/core/llminfo.py:22`: `load_dotenv()` may find a `.env` higher in the repo than the learner folder. Check which values the run used (names only, not values). `code/README.md:144`: `ChatAnthropic` keyword arguments, and the temperature `None` case, were written from memory. A first live error is most likely here. Read the error before changing the code.
Prices are reference assumptions, so the cost column is a formula only (open-items table, `excersices/AWS-Capstone-Projects/README.md:66`).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. What does a min-max tell you that a mean does not? Good answer: how far one run can move. A wide range means one run is not enough.
2. Why keep the failed rows? Good answer: a paradigm that fails often is not cheap, even if its successful runs are good.
3. What must be stated next to the self-consistency row? Good answer: its temperature, and that it is a sampling method, not a single greedy answer.
</details>

**Done when:** five harness tables are recorded in the learner README, the mean and min-max for all nine paradigms are written down, and the LATS run is recorded.

### Stage 12.2: Measurements, ADR and retro

**Goal:** the learner compares the live numbers with the N4 latency targets and ADR-003 estimates, writes a new ADR if a trade-off changed (after ADR-007), and writes a short retro of what each method bought.

**Files the learner creates or edits:** the learner folder's `README.md` (the comparison table and the retro), and a new ADR in the learner folder if a trade-off changed.

**Reference:**
- `code/README.md:151` (token counts are estimates until phase 12; ADR-003), `:153` (error row reports zero calls), `:149-155` (open items)
- `docs/DESIGN.md` section 10 (live evals) and section 11 (calls per paradigm)
- `excersices/AWS-Capstone-Projects/README.md:66` (prices are reference assumptions)

**Concepts to look up:** p95 latency (the 95th percentile of run times), mean and min-max, "score per call" and "score per millisecond", the ADR template (context, decision, alternatives, consequences).

**Concept questions before coding:**
1. Score per call or score per millisecond: which one should you quote, and when?
<details><summary>Answer key (tutor only)</summary>Name the constraint first. A call budget favours score per call; a latency target favours score per second. Quote the one that matches the stated constraint, not the one that flatters a method.</details>
2. Latency and calls are not the same cost. What does that change?
<details><summary>Answer key (tutor only)</summary>Sequential calls add latency, parallel ones do not. ReAct is sequential, so its latency grows with each tool turn. Self-consistency's five calls can be parallel in production, which changes its latency but not its bill.</details>
3. The estimate and the provider usage differ. Which one goes in the table?
<details><summary>Answer key (tutor only)</summary>Both, with the estimate labelled. A gap of more than a few tens of percent means the estimate is not fit for cost, and an ADR should say so.</details>

**Pseudocode:**
1. Build a comparison table: for each paradigm, mean total, min-max, calls, mean latency, and whether it is within its N4 target.
2. Compare the estimated tokens with any real usage you can see. Note the gap.
3. Compute score per call (mean total divided by calls) and score per second (mean total divided by mean latency in seconds).
4. Decide whether a trade-off changed. If yes, write a short ADR after ADR-007, with context, decision, alternatives and consequences.
5. Write the retro: what each method bought, one line each, and one thing you would change.

**Learner writes:**
- [ ] The comparison table, with the N4 check and the score per call and per second.
- [ ] The token estimate note against any usage you can see.
- [ ] A new ADR if a trade-off changed, or a sentence saying none did.
- [ ] The five-point retro.

**Review checklist (tutor):**
- Each number traces to a recorded run.
- The ReAct gate (0.90 mean) is stated with its number and whether it passed.
- Score per call and per second use the same constraint the learner named.
- Any paradigm over its latency target is marked, not hidden.
- The retro names one trade-off a senior would change.

**Common mistakes:**
- Quoting score per second for a method that is slow but accurate, to make it look good. Spot it: the constraint named first does not match the metric.
- Treating the reference assumption cost as a real figure. Spot it: a currency value with no rate card source.

**Verify:** the learner checks the comparison table by hand against the five recorded tables. A pass means each number traces to a recorded run, and the ReAct gate (0.90 mean) is stated with its number. Also run the offline suite once more, from the learner folder: `python -m pytest -q`, expecting the full suite to stay green.

**Known reference issues:** `code/README.md:151`: token counts are estimates until phase 12. The phase 12 check is the one this stage asks for. `code/README.md:153`: an error row reports `llm_calls = 0`. If any live row errored, the call column for that row is not a real count. `excersices/AWS-Capstone-Projects/README.md:66`: prices are reference assumptions, so cost figures are estimates.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why must the gate be stated with its number? Good answer: a pass or fail with no number hides the margin. 0.90 with 0.91 is different from 0.90 with 0.95.
2. What does a wide min-max on self-consistency mean for the vote? Good answer: the paths disagree a lot, so the vote is measuring something real. A narrow range at temperature 0.8 suggests the paths are not really sampled.
3. Which N4 target is hardest to meet, and why? Good answer: the ReAct target, because each tool turn is a sequential call.
</details>

**Done when:** the comparison table, the score per call and per second, and the five-point retro are written, and any ADR decision is recorded.

**Phase 12 end**

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (offline suite and five live runs, with the command), *Read statically* (the design's known limits and this file's "Known reference issues"), *Untested* (provider usage, real prices, p95 over many runs, native tool calling, and the LATS live run beyond one run).
- **Senior interview questions (answer hints in the dropdown):**
  1. ReAct makes 11 calls and `direct` makes 1. When is that extra cost justified, and how would you show it with numbers?
  <details><summary>Answer key (tutor only)</summary>Each tool turn is sequential, so latency adds up. The extra calls buy verified facts. Compare score per call and per millisecond, not score alone (DESIGN section 13, question 1).</details>
  2. The ranking score counts correct pairs. Why not exact match, and what does excluding key ties buy you?
  <details><summary>Answer key (tutor only)</summary>Exact match scores a one-swap error as zero. Pairwise accuracy gives partial credit. Excluding key ties avoids punishing a legitimate order (DESIGN section 13, question 2).</details>
  3. Self-consistency and CRITIC both add calls for accuracy. Which one would you ship first for a desk, and why?
  <details><summary>Answer key (tutor only)</summary>CRITIC: its check is exact for numbers and costs at most three calls, while the vote needs five and only measures disagreement. Say which failure each one catches.</details>
  4. How does the design stop the answer key from reaching a paradigm, and why does that matter?
  <details><summary>Answer key (tutor only)</summary>`Task` has no key field, and only the scorer reads the key. A leak inflates scores silently (contamination). A test checks the type, so the rule is enforced in code (DESIGN section 13, question 4).</details>

---

## Phase 13: Hedge tree of thoughts, 13 calls (extra, site 6.7, open-items pass)

Delivers: the hedge task with its contract arithmetic, and the 13-call tree of thoughts with a beam of two. Done when (PHASES.md): the tree makes exactly 13 calls with readable replies; the beam keeps the two best hedges, each with its best sizing; an unreadable score counts as zero; 5,000 shares give 50 contracts and a partial lot is refused. Offline, with scripted replies.

### Stage 13.1: The hedge task and the contract arithmetic

**Goal:** `app/hedge/task.py` holds the hedge task (the site's 5,000-share NVDA position, illustrative) and `contracts_needed`, which turns a share count into option contracts and refuses a partial lot.

**Files the learner creates or edits:** `app/hedge/__init__.py`, `app/hedge/task.py`, `tests/test_hedge.py` (the last case only, at this stage).

**Reference:** `code/app/hedge/task.py:7` (`SHARES_PER_CONTRACT`), `:10-18` (`HedgeTask`, with `position_value` at `:16-18`), `:21-25` (`contracts_needed`), `:28-33` (`NVDA_HEDGE`); `code/tests/test_hedge.py:52-56` (the contracts test).

**Concepts to look up:** `pydantic.BaseModel` with `Field(gt=0)`, `Decimal` multiplication, `@property`, integer floor division `//`, the modulo `%` test for a whole lot, `pytest.raises(..., match=...)`.

**Concept questions before coding:**
1. Why is the price a `Decimal` and not a `float`?
<details><summary>Answer key (tutor only)</summary>A notional of $5M must come out exact. `Decimal("1000") * 5000` is exactly `5000000`. A float can carry a small error into a figure that a desk quotes to the dollar.</details>
2. Why refuse 5,050 shares instead of rounding to 50 contracts?
<details><summary>Answer key (tutor only)</summary>A contract covers 100 shares. Rounding would leave 50 shares unhedged without saying so. The code makes the caller decide how to handle a partial lot.</details>

**Pseudocode:**
1. `HedgeTask`: the portfolio and scenario text, `shares` as a positive integer, `price` as a positive `Decimal`.
2. `position_value`: shares times price.
3. `contracts_needed(shares)`: refuse zero, negative, or a count that is not a multiple of 100 with `ValueError`; otherwise return shares divided by 100.
4. Test: 5,000 shares give 50 contracts and a $5,000,000 position; 5,050 raises with the word `100-share`.

**Learner writes:**
- `app/hedge/task.py` with `HedgeTask`, `contracts_needed` and `NVDA_HEDGE`.
- The contracts test in `tests/test_hedge.py`.

**Review checklist (tutor):**
1. `shares` and `price` both refuse zero.
2. `contracts_needed` checks the lot before dividing.
3. The error message names the 100-share contract, so a learner can read it.
4. `NVDA_HEDGE` is labelled illustrative in the code and in the README.

**Common mistakes:**
- Using `/` instead of `//`, so the result is a float such as `50.0`. Check the return type.
- Checking `shares > 0` after dividing. Check the order.
- Hard-coding 50 in the test instead of testing the function. Use a second count such as 5,050.

**Verify:** `python -m pytest -q tests/test_hedge.py::test_a_desk_position_of_5000_shares_needs_fifty_contracts` gives `1 passed`.

**Known reference issues:** the position price of $1,000 is the site's illustrative figure chosen to make $5M. The desk's real price is not used. The sizing and the option prices are not checked against a market.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): the three questions</summary>

1. Why is a partial lot an error and not a rounding? Points: the hedge would silently cover less than the position; an explicit error forces a decision.
2. What is the notional of the hedge at 50 contracts? Points: 50 contracts times 100 shares times the price; the notional equals the position when the strike is at the money.
3. Why keep `SHARES_PER_CONTRACT` as a named constant? Points: the number is a market rule, and a reader can find and check it.
</details>

**Done when:** the contracts test gives `1 passed`.

### Stage 13.2: The 13-call tree of thoughts

**Goal:** `app/hedge/tot.py` scores each hedge in its own call, keeps the beam of two, and asks for three sizings per kept hedge, scoring each in its own call. Every reply is scripted in the tests, so the call count is exact.

**Files the learner creates or edits:** `app/hedge/tot.py`, `tests/test_hedge.py` (the first three cases).

**Reference:** `code/app/hedge/tot.py:13-16` (`NAME`, `HEDGE_BRANCH`, `SIZING_BRANCH`, `BEAM_WIDTH`), `:19-23` (`HedgeRun`), `:26-37` (`run_hedge_tree`), `:40-43` (`top_k`), `:46-54` (`_propose`), `:57-64` (`_score`), `:67-95` (the prompt builders); `code/tests/test_hedge.py:16-30` (the scripted replies), `:32-49` (the call count, the beam and the zero score).

**Concepts to look up:** breadth-first beam search, `sorted` with a tuple key `(-score, index)`, `dict` unpacking `{**option, "score": ...}`, `find_json_object` from `app/core/parsing.py`, `Meter.llm_calls`, `GenericFakeChatModel` with an iterator of replies.

**Concept questions before coding:**
1. Where do the 13 calls come from?
<details><summary>Answer key (tutor only)</summary>1 proposal of 4 hedges, 4 scores (one per hedge), then for each of the 2 kept hedges 1 proposal of 3 sizings and 3 scores. That is 1 + 4 + 2 x 4 = 13.</details>
2. Why score each candidate in its own call, and not all four in one call?
<details><summary>Answer key (tutor only)</summary>A separate call scores each candidate on its own merits. One call that ranks four options can let the first option set the scale for the rest. The cost is more calls; the site accepts that trade.</details>

**Pseudocode:**
1. `_propose(prompt, key, limit)`: one call; read the JSON list under `key`; keep items that have a `name`; return at most `limit`. An unreadable list returns an empty list and a step note.
2. `_score(prompt, option)`: one call; read `score` as a float; if the reply is unreadable or the value is not a number, score 0 and say so.
3. `top_k(items, k)`: sort by `(-score, position)`; keep the first `k`.
4. `run_hedge_tree`: propose 4 hedges; score each; keep 2; for each kept hedge, propose 3 sizings, score each, and keep the best as `best_sizing`.
5. Tests: exactly 13 calls; the beam keeps the two best; an unreadable score counts as zero and the run goes on.

**Learner writes:**
- `app/hedge/tot.py` with the constants, `HedgeRun`, `run_hedge_tree`, `top_k`, the two helpers and the prompt builders.
- The first three cases in `tests/test_hedge.py`, and the `_script` helper.

**Review checklist (tutor):**
1. The call count is 13 in the test, and it fails if a level makes an extra call.
2. `top_k` breaks ties by position, so a rerun keeps the same beam.
3. An unreadable score becomes 0, not an exception.
4. Every kept hedge gets a `best_sizing`, or `None` when no sizings were read.
5. The prompts ask for JSON only, and the parsers read a JSON object and nothing else.

**Common mistakes:**
- Scoring the four hedges in one call and getting 5 calls. Check that `_score` runs once per option.
- Keeping `kept` as the strings rather than the dictionaries, so `best_sizing` cannot be attached. Check what `top_k` returns.
- Sorting by score only and losing the tie order. Check the tuple key.

**Verify:** `python -m pytest -q tests/test_hedge.py` gives `4 passed`.

**Known reference issues:** the scripted replies in `tests/test_hedge.py` show the shape the model must follow. A real model reply is not measured. A reply that names a candidate the code did not propose is accepted; the score still applies to the option the code passed in.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): the three questions</summary>

1. What does the beam width of two cost, and what does it save? Points: 2 kept hedges means 2 sizing calls and 6 scores; a width of 4 would double the level-2 cost.
2. Why does an unreadable score count as zero? Points: the option is pruned instead of crashing the run, and a pruned option is visible in the steps.
3. Why is the desk ToT still 5 calls? Points: it scores all options in one call (D16); the hedge variant is the site's per-candidate design, and both are tested.
</details>

**Done when:** `test_hedge.py` gives `4 passed`, including the contracts test.

**Phase 13 end**

- **Evidence Ledger prompt:** *Ran & Passed* (`test_hedge.py` 4, and `test_llminfo.py` 7 with the earlier Phase 1 files); *Read statically* (the level-2 loop and the `top_k` tie order); *Untested* (a real model's candidate and score replies, and the cost of 13 calls per run).
- **Senior interview questions (answer hints in the dropdown):**
  1. Why 13 calls for one hedge, when the desk ranking uses 5?
  <details><summary>Answer key (tutor only)</summary>The hedge decision is large and the options interact (instrument and size). Per-candidate scoring gives each option a judgement of its own. The cost is about 2.6 times the desk call count, which is acceptable for a $5M decision and not for a daily ranking.</details>
  2. The model proposes a hedge that does not cover the position. What stops it?
  <details><summary>Answer key (tutor only)</summary>Nothing in the tree checks coverage. The contract arithmetic in code is the check: a sizing that does not cover 5,000 shares in whole contracts is a fact the code can test, and the model should not decide it.</details>
  3. What would make you cut the beam to 1?
  <details><summary>Answer key (tutor only)</summary>A labelled set of hedge decisions in which the second-best hedge would have won, measured against outcomes. Without that evidence, the beam of 2 stays.</details>
  4. Why is an unreadable score 0 and not a retry?
  <details><summary>Answer key (tutor only)</summary>A retry adds calls and can loop. A zero prunes the option, and the steps show that it was pruned, so a reader can see the gap.</details>

---

## Phase 14: AAPL thesis with a code figure check (extra, site 6.2, open-items pass)

Delivers: the AAPL thesis task, self-refine with one addition: every figure the thesis claims is checked against the source by code, and a wrong figure forces a revise even when the critic accepts. Done when (PHASES.md): the figure check forces a revise that the critic had accepted (4 calls); a clean draft takes 2 calls; a figure that never matches stops after two rounds with 5 calls and an error step.

### Stage 14.1: The facts, the draft and the claim parsing

**Goal:** `app/thesis/facts.py` holds `FACTS_TEXT` and `SOURCE` (one `Decimal` per figure), and `_draft`, `_claims` and `_decimal` turn the model's first thesis into `Decimal` claims, with a missing or non-numeric claim as `None`.

**Files the learner creates or edits:** `app/thesis/__init__.py`, `app/thesis/facts.py`, `app/thesis/self_refine.py` (the constants, `ThesisRun`, `_draft`, `_claims`, `_decimal`).

**Reference:** `code/app/thesis/facts.py:5-10` (`FACTS_TEXT`), `:13-21` (`SOURCE`, with net cash at `:20`); `code/app/thesis/self_refine.py:15-18` (`NAME`, `MAX_ROUNDS`, `THESIS_KEYS`, `FIGURE_RULES`), `:22-27` (`ThesisRun`), `:50-56` (`_draft`), `:85-87` (`_claims`), `:90-96` (`_decimal`).

**Concepts to look up:** `Decimal(str(value))` for a JSON number, a `bool` check before a number check (a `bool` is an int in Python), `dict` comprehension, `dataclass` default fields, the `FIGURE_RULES` keys that must come from `SOURCE`.

**Concept questions before coding:**
1. The site's slip writes "net cash $62B". What number does the source give, and why is it not 62?
<details><summary>Answer key (tutor only)</summary>Net cash is $52B: cash of $62B minus debt of $10B. The $62B is cash and equivalents. The source keeps both figures, so the check can tell them apart.</details>
2. Why does `_decimal` refuse a `bool` before it checks for a number?
<details><summary>Answer key (tutor only)</summary>`isinstance(True, int)` is true in Python. A JSON `true` would otherwise become the number 1 and pass as a figure.</details>
3. Why is a missing claim `None` and not `0`?
<details><summary>Answer key (tutor only)</summary>Zero is a real claim. `None` lets `verify_numbers` report the field as missing from the draft, instead of silently comparing it with zero.</details>

**Pseudocode:**
1. Draft: one call; read `thesis` and `claims` from the JSON; claims become `Decimal` values, and a missing or non-numeric claim becomes `None`.

**Learner writes:**
- [ ] `app/thesis/facts.py` with `FACTS_TEXT` and `SOURCE` (one `Decimal` per figure, seven figures).
- [ ] `app/thesis/self_refine.py` with the constants, `ThesisRun`, `_draft`, `_claims` and `_decimal`.
- [ ] `app/thesis/__init__.py` (the package marker).

**Review checklist (tutor):**
1. `SOURCE` has one `Decimal` per figure, and every key in `FIGURE_RULES` comes from `SOURCE`.
2. `_decimal` refuses a `bool` and an unreadable string, and returns `None` for both.
3. An unreadable draft is recorded in the steps and does not crash the run.

**Common mistakes:**
- Comparing `float` claims with `Decimal` sources. Spot it: a figure that matches the source fails the comparison. Check `_decimal` returns `Decimal` for numbers.
- Reading a figure the source does not hold. Spot it: a `FIGURE_RULES` key with no matching `SOURCE` entry.

**Verify:** no pytest test in this stage; the tests come in Stage 14.2. By hand, from the learner folder in a Python shell: `_decimal(True)` and `_decimal("not a number")` both return `None`, and `SOURCE` holds seven `Decimal` figures.

**Known reference issues:** the figures are the site's illustrative FY2023 numbers, not live data, and the thesis is not investment advice.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why does `_decimal` refuse a bool? Good answer: `True` is an int in Python, so a JSON `true` would become 1.
2. Why is a missing claim `None` and not `0`? Good answer: 0 is a real claim; `None` lets `verify_numbers` report the field as missing.
3. Why keep `SOURCE` as one `Decimal` per figure rather than a float dict? Good answer: the same exact-arithmetic rule as Phase 1; the figure printed in an issue must match the source text.
</details>

**Done when:** `SOURCE` holds seven `Decimal` figures, and the two `_decimal` refusals return `None` in the by-hand check.

### Stage 14.2: The code check, the critique loop and the tests

**Goal:** `app/thesis/self_refine.py` (`run_thesis`) runs the code check before each critique, forces a revise when the check fails even if the critic accepts, refines, stops on accept, and runs at most two rounds. The three tests in `tests/test_thesis.py` pass.

**Files the learner creates or edits:** `app/thesis/self_refine.py` (`run_thesis`, `_critique`, `_refine`, `_show`), `tests/test_thesis.py` (the `_reply` helper and three cases).

**Reference:** `code/app/thesis/self_refine.py:30-47` (`run_thesis`), `:59-69` (`_critique`), `:72-82` (`_refine`), `:99-100` (`_show`); `code/app/core/numbers_check.py:8-20` (`verify_numbers`, reused); `code/tests/test_thesis.py:14-17` (`_reply`), `:20-27` (the forced revise), `:30-34` (the clean draft), `:37-42` (the never-matching figure). ADR-006 covers the relative tolerance.

**Concepts to look up:** `verify_numbers` and the relative tolerance from ADR-006, a loop with an early `break`, `Decimal` comparison through `verify_numbers`, `pytest` cases that script replies in order.

**Concept questions before coding:**
1. Why does the code check run before the critique and not after it?
<details><summary>Answer key (tutor only)</summary>The critic can accept a wrong figure. If the check ran after the critic, its result would only be reported and the loop would already have stopped. Running the check first and forcing a revise makes the figure a rule, not an opinion.</details>
2. Why does the refine step get the code's issues in its problem text?
<details><summary>Answer key (tutor only)</summary>The refiner needs to know which figure is wrong and what the source says. A vague instruction to "fix the figures" can repeat the same mistake.</details>
3. How many calls does the forced-revise path take?
<details><summary>Answer key (tutor only)</summary>Four: the draft, a first critique that accepts but is overruled by the code check, a refine, and a second critique that accepts once the figure is corrected. The code check is not a model call, so it adds none.</details>

**Pseudocode:**
1. Each round: run `verify_numbers(claims, SOURCE)` in code; run the critique call; if there are issues, force the verdict to revise and add the issues to the problems.
2. If the verdict is accept, stop. Otherwise, refine: one call, with the previous thesis, the claims and the problems.
3. After the rounds, run the check once more; if issues remain, add the error step.

**Learner writes:**
- [ ] `app/thesis/self_refine.py` with `run_thesis`, `_critique` and `_refine`.
- [ ] `tests/test_thesis.py` with the `_reply` helper and three cases: the forced revise (4 calls, net cash corrected to 52); the clean draft (2 calls); the figure that never matches (5 calls and the error step).

**Review checklist (tutor):**
1. The code check runs before the critique in each round, and its issues force the verdict to revise.
2. The loop breaks on accept and never runs a third round.
3. An unreadable rewrite is recorded in the steps and does not crash the run.
4. The forced-revise test fails if the code check is removed, so the critic cannot overrule the check.

**Common mistakes:**
- Passing the code's issues to the critic and letting it decide. The check must force the revise, so the test can fail when the critic is wrong.
- Counting a final critique after the last refine. The run has 5 calls at most: draft, then critique and refine per round.

**Verify:** `python -m pytest -q tests/test_thesis.py` gives `3 passed`.

**Known reference issues:** the check covers the seven listed figures only; a figure the model does not claim is not checked (a missing claim counts as an issue, but a figure the model never mentions is not). The JSON protocol replaces the site's sentinel string (`NO_FURTHER_FEEDBACK`), as in Phase 3.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): the three questions</summary>

1. Why is the code check a rule and not a prompt? Points: a rule is repeatable and cannot be talked round; a prompt can be overruled by a confident critic (ADR-006).
2. What does the loop do when the critic keeps accepting a wrong figure? Points: the code forces a revise each round, the figure stays wrong after two rounds, and the run ends with the error step instead of a clean memo.
3. Why cap the rounds at two? Points: each round adds two calls, and the site's self-refine stops at a small number of rounds; more rounds rarely fix a figure that the refiner cannot see.
</details>

**Done when:** `test_thesis.py` gives `3 passed`: the forced revise (4 calls, net cash corrected to 52), the clean draft (2 calls) and the never-matching figure (5 calls and the error step).

**Phase 14 end**

- **Evidence Ledger prompt:** *Ran & Passed* (`test_thesis.py` 3, and the Phase 1 to 13 files with the command); *Read statically* (the round loop and the `_decimal` guard); *Untested* (a real model's thesis and critique, and whether a real critic accepts a wrong figure as often as the script does).
- **Senior interview questions (answer hints in the dropdown):**
  1. A critic that accepts everything makes self-refine useless. How would you find out?
  <details><summary>Answer key (tutor only)</summary>Seed known errors into drafts and count how often the critic rejects them. Keep the seeded set separate from the drafts the model wrote. A low rejection rate is the signal, and the code check is the backstop.</details>
  2. Which part of this thesis is judgement, and which is arithmetic?
  <details><summary>Answer key (tutor only)</summary>The valuation view and the risks are judgement, and the model writes them. The figures and their match to the source are arithmetic, and the code decides them. Keep that line visible in the design.</details>
  3. What would you log for a thesis that reached the error step?
  <details><summary>Answer key (tutor only)</summary>The draft, each claimed figure, the source value, each critique verdict and the issue list. That is enough to explain why the memo was not clean and to find which figure the model keeps getting wrong.</details>
  4. Why is the check tolerance relative, and what does 0.05 percent mean for a figure in billions?
  <details><summary>Answer key (tutor only)</summary>A fixed gap would be too strict for $383B and too loose for a small figure. At 0.05 percent, a $52B figure may differ by about $0.026B. A rounding of 52.0 to 52 passes; a $62B claim fails by a wide margin.</details>

---

## Project end (after Phase 12)

- Ask the learner for a final Evidence Ledger: *Ran & Passed* (offline suite, five live runs, one LATS run), *Read statically* (the design's known limits and this file's "Known reference issues"), *Untested* (provider usage, real prices, p95 over many runs, native tool calling).
- Ask the learner to update the learner folder's `README.md` with the results and the known limits, and to note any reference bug they found under a "Review pass" heading in the reference README only if the tutor agrees (AGENTS.md).

