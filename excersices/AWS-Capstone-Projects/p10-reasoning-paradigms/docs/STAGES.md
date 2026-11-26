# P10 Reasoning paradigms: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p10-reasoning-paradigms/` (it does not exist yet; the learner creates it in Stage 1.1). Reference: `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/code/`.
Paths in the "Files" items are relative to the learner folder, so `app/core/schemas.py` means `excersices/Capstone-Practice/p10-reasoning-paradigms/app/core/schemas.py`.
Reference line numbers were read from the real files on 26 Nov 2026 and were not run. Treat the reference as an answer key that may be wrong.

Tutor rules for this project:
- Keep answer keys hidden until the learner has answered the concept questions.
- The fixture numbers are hand-checked: surprise % is 8.00, 5.00, -2.00, -2.00, -8.00 for QBRX, ZHLF, TQNL, MRDK, KSTQ. Use them when the learner's output disagrees.
- The whole project is offline. Every stage runs with `python -m pytest ... -q` from the learner folder. No stage needs a `.env` file until Phase 8.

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

Five companies, each needs one `lookup_company` turn and one `surprise_pct` turn (10 calls), then one turn with `final` (1 call). The scripted version is `react_script` in `code/tests/fakes.py:66-80`. The cap is 12 steps (`code/app/paradigms/react.py:15`), so one spare turn is allowed.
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
2. `_check_consistency` checks two things about the key. What are they, and why does a key that misses one company break scoring?
3. Why does `load_fixture` turn a missing file into `ValueError` and not let `FileNotFoundError` escape?

**Pseudocode:**
1. Create the folder layout from `code/README.md` lines 11-32, without the `app/paradigms` and `app/tools` contents yet.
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

**Known reference issues:** The reference does not refuse a zero consensus at load. It only fails later, inside the tool or the reflexion check (`code/README.md:100`). Keep the fixture consensus values non-zero. Check `.env.example` on first install only for names (`code/README.md`, Layout line 31).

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
1. With the fixture key, how many strictly ordered pairs are there? (Hint: 5 companies give 10 pairs. One pair is tied.)
2. What should `ranking_score` return for a ranking that lists QBRX twice and drops KSTQ?
3. Why exclude tied pairs instead of scoring them as wrong?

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

### Stage 1.3: Config, prices and the LLM helper

**Goal:** `app/config.py` loads prices and computes cost in `Decimal`; `app/core/llminfo.py` returns a chat model and fails fast when config is missing.

**Files the learner creates or edits:** `app/config.py`, `config/prices.json`, `app/core/llminfo.py`, `tests/test_config.py`, `tests/test_llminfo.py`.

**Reference:**
- `code/app/config.py:11-43` (paths 11-13, `Prices` 19-23, `load_prices` 26-36, `estimate_cost` 39-43)
- `code/app/core/llminfo.py:8-34` (`DEFAULT_MAX_TOKENS` 8, `_env` 11-12, `get_llm` 15-34, env check 22-27, `ChatAnthropic` 28-34)
- `code/config/prices.json:1-6` (labelled PLACEHOLDER)
- `code/tests/test_config.py:11-37`, `code/tests/test_llminfo.py:8-17`

**Concepts to look up:** `pathlib.Path(__file__).resolve().parent`, `json.loads`, `pydantic.Field(ge=0)`, `Decimal(int) / Decimal(1000)`, `Decimal.quantize`, `dotenv.load_dotenv`, `os.getenv`, `str.removesuffix`, `langchain_anthropic.ChatAnthropic`, `pytest.raises(..., match=...)`, `monkeypatch.setenv`.

**Concept questions before coding:**
1. Why is `estimate_cost` in `Decimal` when the token counts are estimates anyway?
2. `get_llm` makes no network call. Why is that the property the offline tests depend on?
3. What must `get_llm` do when `AZURE_API_KEY` is empty, and why not return a canned answer?

**Pseudocode:**
1. `config.py`: set `CODE_DIR` as the parent of `app/`. Set `PRICES_PATH` and `FIXTURE_PATH` from it.
2. `Prices`: a Pydantic model with `label`, `currency`, and two `Decimal` prices that cannot be negative.
3. `load_prices(path)`: read JSON, turn missing file and bad JSON into `ValueError`, then validate. Turn validation errors into `ValueError` with "invalid".
4. `estimate_cost(input_tokens, output_tokens, prices)`: convert each side to `Decimal`, divide by 1000, multiply by the price, add, and quantize to six places.
5. `llminfo.py`: `load_dotenv()`, then read three variables with `os.getenv(name) or ""` and `.strip()`.
6. Strip any trailing `/v1/messages` from the endpoint. If endpoint, model name or key is empty, raise `ValueError` that names the three variables and never prints their values.
7. Return `ChatAnthropic(...)` with model, key, base URL, max tokens and temperature 0.0. Reject `max_tokens <= 0` before anything else.

**Learner writes:**
- [ ] `config/prices.json` with the label "PLACEHOLDER ...", currency, and two prices as strings.
- [ ] `config.py` with paths, `Prices`, `load_prices`, `estimate_cost`.
- [ ] `llminfo.py` with `get_llm(max_tokens)` that fails fast.
- [ ] `tests/test_config.py`: shipped label is a placeholder; missing file refused; negative price refused; cost of 1000 in and 2000 out equals `Decimal("0.011")`.
- [ ] `tests/test_llminfo.py`: empty env raises with `AZURE_HAIKU_ENDPOINT` in the message; `max_tokens=0` raises.

**Review checklist (tutor):**
1. `estimate_cost` converts ints with `Decimal(...)` before dividing. No float appears in the maths.
2. `load_prices` maps `FileNotFoundError` and `JSONDecodeError` to `ValueError`, and `ValidationError` to `ValueError` with "invalid".
3. The `get_llm` error message names the variables but does not print their values.
4. `get_llm` does not call the model or the network. It only constructs `ChatAnthropic`.
5. The price label contains "PLACEHOLDER" and the shipped file keeps it.
6. `max_tokens` is checked before the env is read, so the test for it needs no env.

**Common mistakes:**
- Dividing with `/ 1000` on an `int`, then mixing in `Decimal`. Spot it: a `TypeError` on the price multiply, or a float result.
- Printing the endpoint in the error message. Spot it by reading the `ValueError` text; it must name variables only.
- Returning a fake model when config is missing. Spot it: `get_llm()` with empty env does not raise.

**Verify:** `python -m pytest tests/test_config.py tests/test_llminfo.py -q` from the learner folder. A pass shows the placeholder check and the fail-fast tests green. Check by hand that `estimate_cost(1000, 2000, prices)` returns `Decimal("0.011")` for the test prices.

**Known reference issues:**
- `code/README.md:105` (Verify on first install): check that `ChatAnthropic` accepts `model`, `api_key`, `base_url`, `max_tokens` in your installed `langchain-anthropic`. These names were written from memory.
- `code/app/core/llminfo.py:19`: the comment says it reads `code/.env`. `load_dotenv()` with no path searches upward from the calling file's folder, so it can also find a `.env` higher in the repo. Note this for the learner; it is not a test failure.
- Prices are placeholders, so every cost figure is an estimate (open-items table, `excersices/AWS-Capstone-Projects/README.md:66`).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why `Decimal` for cost? Good answer: exact money maths; the same rule as the surprise maths; placeholders still need correct arithmetic.
2. Why is the no-network property important? Good answer: the offline suite must run without a `.env` or a network; `get_llm` only builds the object.
3. What should happen with no key? Good answer: `ValueError` before any call, so a run never prints six rows of zeros.
</details>

**Done when:** `test_config.py` and `test_llminfo.py` pass, and the empty-env test raises with the endpoint variable named.

---

## Phase 2: Direct answer and chain of thought

Delivers: the shared meter, parser and prompt helpers, and two one-call paradigms. Done when (PHASES.md): the direct and chain-of-thought cases in `test_paradigms.py` reach 1.0 with one call each, an unparseable reply scores 0, and a decoy JSON before `FINAL:` is ignored.

### Stage 2.1: Meter, parser and prompts

**Goal:** the shared helpers exist: a `Meter` that counts calls and estimates tokens, `find_json_object` and `parse_answer`, and `ANSWER_FORMAT` with `render_task`.

**Files the learner creates or edits:** `app/core/meter.py`, `app/core/parsing.py`, `app/core/prompts.py`, `tests/fakes.py`, `tests/test_parsing.py`.

**Reference:**
- `code/app/core/meter.py:10-45` (`CHARS_PER_TOKEN` 10, `estimate_tokens` 13-15, `Meter` 18-45, `ask` 27-33, `finish` 35-45)
- `code/app/core/parsing.py:11-33` (`find_json_object` 11-23, the `RecursionError` catch on line 19, `parse_answer` 26-33)
- `code/app/core/prompts.py:7-21` (`ANSWER_FORMAT` 7-12, `render_task` 15-21)
- `code/tests/fakes.py:1-46` (`ACCEPT`, `REVISE`, `scripted`); `code/tests/test_parsing.py:7-39`

**Concepts to look up:** `langchain_core.messages.HumanMessage`, `BaseChatModel.invoke`, `time.perf_counter`, `-(-n // 4)` (ceiling division), `json.JSONDecoder.raw_decode(text, idx)`, `json.JSONDecodeError`, `RecursionError`, `pydantic.ValidationError`, `langchain_core.language_models.fake_chat_models.GenericFakeChatModel`, `AIMessage`.

**Concept questions before coding:**
1. Why does `estimate_tokens` use the same rule for prompts and replies, and for every paradigm?
2. `find_json_object` scans for `{` and calls `raw_decode` at each one. Why not `json.loads(text)` on the whole reply?
3. A model reply can nest JSON very deeply. What exception is caught, and why is that better than letting the run crash?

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
- `code/README.md:97-101` (open issues): "An error row reports `llm_calls = 0`, because the `Meter` lives inside each paradigm." The `Meter` cannot be read after a crash. This is a known gap, not a bug to fix now.
- `code/README.md:88` (Review pass): `RecursionError` was added to `find_json_object` in the review. Keep it.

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
2. If the reply has no `FINAL:`, what should the paradigm parse? Why?
3. Why does the paradigm need `NAME`?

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

## Phase 3: Self-refine

Delivers: a paradigm that drafts, critiques itself, and revises at most twice. Done when (PHASES.md): the accept-first path is 2 calls, the revise-then-accept path is 4 calls, and the two-round cap is 5 calls.

### Stage 3.1: Draft and critique (accept-first path)

**Goal:** `self_refine.run` makes a draft, asks for a critique, and stops at once if the critic accepts. That is 2 calls.

**Files the learner creates or edits:** `app/paradigms/self_refine.py` (the draft, the critique helper and the first loop iteration).

**Reference:**
- `code/app/paradigms/self_refine.py:10-11` (`NAME`, `MAX_ROUNDS`), `14-23` (draft and the first critique), `32-43` (`_critique`)
- `code/tests/test_paradigms.py:54-58` (revise then accept, 4 calls), `code/tests/fakes.py:14-15` (`ACCEPT`, `REVISE`), `code/tests/fakes.py:107-108` (`script_for` for self_refine)

**Concepts to look up:** `find_json_object(reply, ("verdict",))`, `str.strip().lower()`, `dict.get(key, default)`, a `for round_no in range(1, MAX_ROUNDS + 1)` loop, the critique reply shape `{"verdict", "problems"}`.

**Concept questions before coding:**
1. What does the critic return, and what does a critic reply that is not JSON count as?
2. Why does the first critique happen before any revision?
3. Why is a draft and a critique 2 calls, not 1?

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
2. Why is the final refine not critiqued, and what does that cost in quality?
3. What is returned when the final draft is still wrong?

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
2. What should `find_company` do with an id that is not in the list, and why is the error text useful?
3. Why is `TOOLS` a dict and not a function that looks up any name?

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

**Known reference issues:** `code/README.md:100` (open issues): the zero consensus is not refused at fixture load. It raises here, inside the tool or the reflexion check. The ReAct loop turns the `ValueError` into an observation (see Stage 4.2).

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
- `code/tests/fakes.py:66-80` (`react_script`)
- ADR: `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/docs/adr/ADR-001-text-protocol-for-react.md`

**Concepts to look up:** `find_json_object(reply, ("thought",))`, `for step_no in range(1, MAX_STEPS + 1)`, `continue` in a loop, `json.dumps(action_input)`, `dict.get`, `isinstance(x, dict)`, `pydantic.ValidationError`.

**Concept questions before coding:**
1. Why does the scratchpad grow each turn, and what does that do to the input token count?
2. An unknown tool name arrives. Why return an observation and not raise?
3. What should happen when the model never sends `final`?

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
- `code/README.md:101` (open issues): native tool calling for ReAct is not tested (ADR-001). The text protocol is the only path.
- `code/README.md:89` (Review pass): an invalid `final` is now a failed step, not a crash. Keep it that way.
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
  1. ReAct makes 11 LLM calls here and `direct` makes 1. When is that extra cost justified, and how would you show it with numbers?
  <details><summary>Answer key (tutor only)</summary>Each tool turn is sequential, so latency adds up. The extra calls buy verified facts. Compare score per call and per millisecond, not score alone (DESIGN section 13, question 1).</details>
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
1. What must the checker never read, and why? (Hint: the key.)
2. The checker compares adjacent pairs of the ranking. What does it catch, and what does it miss?
3. Why does the checker return a string and not a boolean?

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
- `code/README.md:100` (open issues): a zero consensus is not refused at load. `surprise_decimal` raises `ValueError` inside this checker. Reflexion does not catch it, so the harness shows an error row. Tell the learner this is known, and do not add a catch here without a decision.
- `code/README.md:92` (Review pass): the docstring was corrected to say the check counts call keys and never reads the key.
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
2. What does the memory window buy, and what does it cost?
3. Why is no reflection written after the last failed attempt?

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
2. What happens when the scorer returns a list of the wrong length?
3. Why does `_propose_thoughts` fall back to the raw reply as one thought?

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
- `code/tests/fakes.py:83-90` (`tot_script`, the scripted five replies)
- `code/tests/test_paradigms.py:128-138` (bad scores fall back to order, 5 calls)

**Concepts to look up:** list comprehension for leaves, `top_k(leaves, scores, 1)[0]`, `parse_answer`, the step strings "depth 1" and "depth 2".

**Concept questions before coding:**
1. Count the calls: which four are model calls on the scripted path, and which is the fifth?
2. Why does the beam keep two thoughts and not one?
3. What if `thoughts` returns only one item? How many calls now?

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

Delivers: a plan-and-execute paradigm with a cleaned plan, the seven-paradigm registry, and a harness that isolates errors and prints the table. Done when (PHASES.md): plan-execute with a bad plan makes 7 calls and reaches 1.0, a plain-text plan falls back to company order, and the harness gives the perfect fake 1.0 on all seven and labels the table PLACEHOLDER.

### Stage 7.1: Plan parsing and cleaning

**Goal:** the plan is read from JSON and cleaned: unknown and duplicate steps are dropped, and missing companies are added. The plan always has one step per company.

**Files the learner creates or edits:** `app/paradigms/plan_execute.py` (`PlanStep`, `Plan`, `_make_plan`, `_parse_plan`, `_clean_plan`).

**Reference:**
- `code/app/paradigms/plan_execute.py:14-20` (`PlanStep`, `Plan`), `41-50` (`_make_plan`), `53-60` (`_parse_plan`), `63-78` (`_clean_plan`)
- `code/tests/test_paradigms.py:149-172` (bad plan with unknown and duplicate; unreadable plan)

**Concepts to look up:** `pydantic.BaseModel` for a nested step, `Plan.model_validate(obj).steps`, `any(...)` in a generator, a default field value (`goal: str = "..."`), the rule "clean, then fill".

**Concept questions before coding:**
1. A plan can name a company that does not exist. What should happen to that step, and what should the step note say?
2. A plan can skip a company. What should the cleaned plan contain?
3. Why clean the plan in code and not ask the model to fix it?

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
- `code/app/paradigms/__init__.py:1-28` (`RunFn` 18, `PARADIGMS` 20-28)
- `code/tests/test_harness.py:10-14` (the registry order check)

**Concepts to look up:** `pydantic.BaseModel.model_dump_json()`, `dict` built from a list, `Callable[[Task, BaseChatModel], Result]` type alias, the registry as a dict from `NAME` to `run`.

**Concept questions before coding:**
1. Count the calls for plan-execute with five companies: which calls are they?
2. Why does the step prompt include only one company's facts?
3. Why is the registry a dict keyed by `NAME` and not a list of functions?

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

**Goal:** `app/harness.py` runs all seven paradigms on one task, scores each, computes cost with `Decimal`, prints a table with the PLACEHOLDER note, and isolates one paradigm's failure from the rest.

**Files the learner creates or edits:** `app/harness.py`, `tests/test_harness.py`.

**Reference:**
- `code/app/harness.py:19-20` (`ModelFactory`, `LIVE_MAX_TOKENS = 800`), `23-26` (`Row`), `29-40` (`run_all`; model built at line 32, catch at 35-36), `43-63` (`format_table`; footer at 57-58, error lines at 59-62), `66-67` (`_live_model`), `70-75` (`main`)
- `code/tests/test_harness.py:10-48` (perfect fake, broken paradigm, missing config, table labels)
- `code/config/prices.json:1-6` (the placeholder label the table prints)

**Concepts to look up:** `Callable` type alias, `pydantic.BaseModel` for a row, `Decimal` in a table, `str.startswith("error")`, `f"{x:>7.3f}"` formatting, `try`/`except Exception`, `pytest.raises(ValueError, match=...)`.

**Concept questions before coding:**
1. Why build the model outside the `try` block in `run_all`?
2. What does the table show for a paradigm that crashed, and why is that a problem?
3. Why print the placeholder note and the estimate note under the table?

**Pseudocode:**
1. `Row`: holds a `Result`, a `Score`, and a `Decimal` cost.
2. `run_all(task, key, model_for, prices)`: for each paradigm name and run function in `PARADIGMS`, build the model with `model_for(name)` **before** the `try`. Inside the `try`, call `run(task, model)`. On any `Exception`, make a `Result` with `answer=None` and one step starting with "error: ExceptionName: message".
3. Score with `score_answer(result.answer, key)`. Cost with `estimate_cost(in, out, prices)`. Append a `Row`.
4. `format_table(rows, prices)`: a header with fixed column widths (paradigm, total, rank, call, llm, in_est, out_est, ms, cost). One line per row. Then a line with the currency and the label, a line that says the token counts are estimates, and one line per failed row with its first error.
5. `_live_model(_name)`: return `get_llm(max_tokens=LIVE_MAX_TOKENS)`.
6. `main()`: load the fixture and the prices, build the task and key, run all rows with `_live_model`, print the table, return 0.

**Learner writes:**
- [ ] `Row`, `run_all`, `format_table`, `_live_model`, `main`, and the `if __name__ == "__main__"` guard in `app/harness.py`.
- [ ] `tests/test_harness.py` with four tests: perfect fake gives 1.0 on all seven and the call counts match; one broken paradigm does not hide the rest; missing config stops the run; the table has the seven names, "PLACEHOLDERS" and "in_est" with "ESTIMATES".

**Review checklist (tutor):**
1. `model_for(name)` is called before the `try`, so a config error is not caught.
2. The `except` catches `Exception` and records an error row. It does not catch `BaseException`.
3. The error row's result has `llm_calls` of 0 (the known gap). The learner should be able to say why.
4. Cost is `Decimal` from `estimate_cost`, never a float.
5. The footer prints the placeholder label and the "ESTIMATES" line.
6. The table's first error line is the first step that starts with "error", for each failed row.

**Common mistakes:**
- Moving `model_for` inside the `try`. Spot it: missing config prints seven zero rows, and the missing-config test fails.
- Catching only `RuntimeError`. Spot it: a `ValueError` from a tool crashes the whole run.
- Forgetting the footer, so the placeholder note is missing. Spot it: the table test fails on "PLACEHOLDERS".

**Verify:** `python -m pytest tests/test_harness.py -q` from the learner folder. A pass shows four tests green. Read the output of the perfect-fake test by hand: all seven totals are 1.000.

**Known reference issues:**
- `code/README.md:97-99` (open issues): an error row reports `llm_calls = 0`, because the meter is inside each paradigm and cannot be read after a crash (DESIGN section 9, known gap). The table will show 0 calls for a failed row.
- `code/README.md:100`: a zero consensus raises inside reflexion's checker, and the harness shows an error row for it.
- `code/README.md:92`: the review changed the table's column names to `in_est` and `out_est`, and added the footer.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why build the model outside the `try`? Good answer: a missing config must stop the run before any call; otherwise the table shows zero rows that look like results.
2. Why does a failed row show zero calls, and how would you fix it? Good answer: the meter is inside the paradigm and lost on a crash; fix by passing the meter in from the harness or by storing the count on the exception.
3. Why keep the cost in the table with the placeholder label? Good answer: the number is a formula with placeholder prices; the label stops it being quoted as real.
</details>

**Done when:** the four harness tests pass and the table prints all seven rows with the placeholder footer.

**Phase 7 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the plan and harness tests, with commands), what was only read (the error-row call count), and what is untested (live provider errors and timeouts).
- **Senior interview questions (answer hints in the dropdown):**
  1. A harness that catches every exception can hide a broken paradigm. How do you make sure it does not?
  <details><summary>Answer key (tutor only)</summary>The error row is visible in the table and in a footer line. The test checks that one broken paradigm leaves six real rows. Measure the error rate per paradigm over live runs.</details>
  2. Why is the planner's plan cleaned in code rather than repaired by another model call?
  <details><summary>Answer key (tutor only)</summary>Another call costs budget and adds its own errors. The clean rules are deterministic and test-covered, and the plan always has one step per company.</details>
  3. Cost is a placeholder. What must change before you quote a cost per run, and what would you check?
  <details><summary>Answer key (tutor only)</summary>Replace the prices in `config/prices.json` with the current rate card, keep the label accurate, and compare the estimate with provider usage on a few live runs (ADR-003).</details>
  4. Why does the harness build a fresh model per paradigm instead of sharing one?
  <details><summary>Answer key (tutor only)</summary>Isolation: one model object's state cannot leak between paradigms, and each run starts clean. The cost is a little construction time, which is small next to network calls. Discuss whether the reference's choice is worth it.</details>

---

## Phase 8: Live run, ship and retro

Delivers: five live runs of the harness, the results recorded, an ADR if a trade-off changed, and a short retro. Done when (PHASES.md): the offline suite stays green; live, the ReAct mean total is at least 0.90 over 5 runs; each paradigm has a mean and a min-max; latency and token numbers are compared with the N4 targets and ADR-003; four interview questions are answered and critiqued.

Live runs cost real calls. Confirm with the learner before the first run, and state the approximate call count (up to 36 per harness run, DESIGN N5).

### Stage 8.1: Live configuration and five runs

**Goal:** `get_llm` reaches the real Azure AI Foundry Claude deployment, the harness runs five times, and the learner records the numbers.

**Files the learner creates or edits:** `.env` (the learner creates it from `.env.example` and fills in values; the tutor never reads or prints values), and `README.md` in the learner folder (the results table).

**Reference:**
- `code/README.md:55-64` (Live run steps; the printed columns)
- `code/app/harness.py:20` (`LIVE_MAX_TOKENS = 800`), `66-75` (`_live_model`, `main`)
- `code/app/core/llminfo.py:15-34` (live config and `ChatAnthropic`)
- `code/.env.example` (names only)

**Concepts to look up:** `python -m app.harness` (module run from the learner folder), `dotenv.load_dotenv`, `ChatAnthropic` keyword arguments, the printed table columns (total, rank, call, llm, in_est, out_est, ms, cost).

**Concept questions before coding:**
1. Why does the live run need `max_tokens` (800 in the harness) and the offline tests do not?
2. Before the first live run, what should you check with `get_llm` alone, and why not run the full harness first?
3. What is the call count for one full harness run, and what does it cost in the placeholder currency?

**Pseudocode:**
1. Confirm the learner has created `.env` from `.env.example` and filled the three names, without the tutor reading the values.
2. Run one cheap check: build the model with `get_llm()` and make one `direct` call (the learner writes this check in a scratch file, or uses `python -m app.harness` and reads the first row only).
3. If the first call fails, read the error text and fix config. Do not repeat the full run until one call works.
4. Run `python -m app.harness` five times. After each run, copy the table into the learner README with the run number.
5. After five runs, compute the mean and min-max of total for each paradigm, by hand or in a short script in a scratch file.

**Learner writes:**
- [ ] `.env` in the learner folder (names filled in; never committed).
- [ ] One successful `get_llm` call (a check, not the harness).
- [ ] Five harness runs, each pasted into the learner README under a "Live runs" heading.
- [ ] A results table with mean and min-max of total for all seven paradigms, and the ReAct mean.

**Review checklist (tutor):**
1. `.env` is listed in `.gitignore` before any commit. Check the names only.
2. The learner's results table has five rows per paradigm, not one.
3. Each run's table keeps the PLACEHOLDER and ESTIMATES footer, so no one reads cost as real.
4. ReAct's mean total is checked against the N3 gate of 0.90 (say pass or fail with the number).
5. Any paradigm with an error row has its first error recorded, and that error is named as a provider or code problem.
6. Token estimates are not compared with real usage yet, because usage is not recorded in the reference (ADR-003).

**Common mistakes:**
- Running the full harness with a bad key and five times, which spends calls on errors. Spot it: every row is an error with llm 0 and the runs are wasted. Fix: do the one-call check first.
- Committing `.env`. Spot it: `git status` shows it staged. Fix: `.gitignore` first.
- Reading the first run only and calling the gate met. Spot it: the results table has one row per paradigm.

**Verify:** the learner runs `python -m app.harness` from the learner folder five times and pastes each table. A pass means five tables are recorded, every paradigm has a mean and min-max, and the ReAct mean is stated against 0.90.

**Known reference issues:**
- `code/README.md:105` (Verify on first install): `ChatAnthropic` keyword arguments were written from memory. A first live error is most likely here. Read the error before changing the code.
- `code/app/core/llminfo.py:19`: `load_dotenv()` may find a `.env` higher in the repo than the learner folder. Check which values the run used (names only, not values).
- Prices are placeholders, so the cost column is a formula only (open-items table, `excersices/AWS-Capstone-Projects/README.md:66`).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why run one call before the full harness? Good answer: the full run spends up to 36 calls; a config error should cost one call, not 36.
2. What does a min-max range tell you that a mean does not? Good answer: the spread shows whether one run is typical; five runs of one fixture are still a smoke test, not a benchmark.
3. Why keep the placeholder footer in the recorded results? Good answer: the cost is a formula until the rate card is confirmed; quoting it as real would be wrong.
</details>

**Done when:** five harness tables are recorded in the learner README, and the mean and min-max for all seven paradigms are written down.

### Stage 8.2: Measurements, ADR and retro

**Goal:** the learner compares the live numbers with N4 latency targets and ADR-003 estimates, writes ADR-004 if a trade-off changed, and writes a short retro of what each method bought.

**Files the learner creates or edits:** `docs/adr/ADR-004-<short-title>.md` in the learner folder (only if a trade-off changed), and the learner README's results section.

**Reference:**
- `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/docs/DESIGN.md` section 2 (N3, N4, N5), section 10 (evaluation plan), section 11 (cost and latency budget), section 12 (open questions 1 to 6)
- `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/docs/adr/ADR-003-estimated-tokens-and-placeholder-prices.md` (phase 8 check)
- `excersices/AWS-Capstone-Projects/p10-reasoning-paradigms/code/README.md:70-74` (known limits), `:96-101` (open issues)

**Concepts to look up:** p95 latency (the 95th percentile of run times), mean and min-max, "score per call" and "score per millisecond", the ADR template (context, decision, alternatives, consequences).

**Concept questions before coding:**
1. Which N4 target does ReAct need to meet, and what is the p95 of five runs? (Note: five runs are not enough for a true p95. Say so.)
2. Compare the estimated and the real input tokens for one run. What does a large gap mean for ADR-003?
3. Which paradigm bought the most score per call, and which bought the most per millisecond?

**Pseudocode:**
1. From the five recorded tables, list the latency (ms) and the token estimates for each paradigm.
2. For each paradigm, compare the worst run with its N4 target (direct 4 s, chain of thought 8 s, self-refine 15 s, ReAct 30 s, reflexion 20 s, tree of thoughts 25 s, plan-and-execute 30 s). Say which hit and which missed, and name the sample size.
3. Compute score per call: mean total divided by mean LLM calls. Compute score per second: mean total divided by mean latency in seconds.
4. If the token estimate gap is large (for example more than 20 percent from a provider reading, if the learner has one), write ADR-004 with the context, the new rule, the alternatives and the consequences. Otherwise write nothing.
5. Write the retro as five short points: what each method bought, its cost in calls and time, and one surprise.

**Learner writes:**
- [ ] A comparison table: each paradigm's mean total, mean calls, mean latency, worst latency against the N4 target.
- [ ] Score per call and score per second for each paradigm.
- [ ] ADR-004 if a trade-off changed (or a note in the README that none did).
- [ ] A five-point retro in the learner README.
- [ ] Four answers to the interview questions below, critiqued by the tutor.

**Review checklist (tutor):**
1. The comparison names the sample size (five runs) next to every p95 or worst-case claim.
2. Score per call and score per second are both computed, and both are labelled.
3. Any latency claim is compared with the N4 target, not with a remembered number.
4. The cost column is still labelled as a placeholder in the write-up.
5. If ADR-004 exists, it names the trade-off and links to the ADR it replaces (ADR-003 or ADR-001).
6. The retro says what the offline suite proves and what only the live runs show.

**Common mistakes:**
- Calling five runs a p95. Spot it: the write-up says p95 with no sample size. Fix: say "worst of five".
- Comparing score alone and calling one method best. Spot it: no per-call or per-second column.
- Quoting the cost as money. Spot it: a currency figure with no placeholder note.

**Verify:** the learner checks the comparison table by hand against the five recorded tables. A pass means each number traces to a recorded run, and the ReAct gate (0.90 mean) is stated with its number. Also run the offline suite once more, from the learner folder: `python -m pytest -q`, expecting the full suite to stay green.

**Known reference issues:**
- `code/README.md:97-98`: token counts are estimates until phase 8 (ADR-003). The phase 8 check is the one this stage asks for.
- `code/README.md:99`: an error row reports `llm_calls = 0`. If any live row errored, the call column for that row is not a real count.
- `excersices/AWS-Capstone-Projects/README.md:66`: prices are placeholders, so cost figures are estimates.
- DESIGN section 12, question 4 asks when to switch from estimates to provider usage. The answer is this phase, but the reference does not record provider usage, so the learner has to add it to measure.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only)</summary>

1. Why is five runs not a p95? Good answer: a p95 needs many samples; five runs give the worst of five at best; say so.
2. What would make you change the token estimate rule? Good answer: a large gap to provider usage on the same prompts, so the estimate misleads the comparison (ADR-003).
3. Which method would you ship for this task, and why? Good answer: the one that meets the gate at an acceptable call count and latency; the answer depends on the numbers, so the learner must cite them.
</details>

**Done when:** the comparison table, the score per call and per second, and the five-point retro are written, and any ADR decision is recorded.

**Phase 8 end**

- **Evidence Ledger prompt:** ask the learner to list what ran and passed (the offline suite and the five live runs, with the commands), what was only read (the N4 comparison, which is a check against recorded numbers), and what is untested (provider usage, the real rate card, and any p95 claim).
- **Senior interview questions (answer hints in the dropdown):**
  1. You have five runs and ReAct's mean is 0.92 with a min of 0.85. What do you tell the team, and what would you run next?
  <details><summary>Answer key (tutor only)</summary>Say it passes the 0.90 mean gate on five runs, and that the spread is wide. Run more samples on the same fixture, then a second fixture week (DESIGN section 12, question 3) before calling the result stable.</details>
  2. Score per call and score per second can rank the paradigms differently. Which one do you use to choose a method, and why?
  <details><summary>Answer key (tutor only)</summary>It depends on the constraint. A call budget favours score per call; a latency target favours score per second. Name the constraint first (N4, N5), then pick the metric. Do not pick the metric that flatters a method.</details>
  3. The cost column uses placeholder prices. What would you change before the number reaches a stakeholder?
  <details><summary>Answer key (tutor only)</summary>Replace the rate card with the deployed model's current price, add a dated source, keep the estimate label, and compare estimated against real token usage on several runs (ADR-003).</details>
  4. The reflexion checker gives away part of the ranking rule. How would you show that this inflates reflexion's score?
  <details><summary>Answer key (tutor only)</summary>Run reflexion with the checker reduced to call-key checks only (no order check) and compare its total with the current run on the same five live runs. A drop means the checker was doing the work (DESIGN section 12, question 2).</details>

---

## Project end (after Phase 8)

- Ask the learner for a final Evidence Ledger: *Ran & Passed* (offline suite, five live runs), *Read statically* (the design's known limits and this file's "Known reference issues"), *Untested* (provider usage, real prices, p95 over many runs, native tool calling).
- Ask the learner to update the learner folder's `README.md` with the results and the known limits, and to note any reference bug they found under a "Review pass" heading in the reference README only if the tutor agrees (AGENTS.md).
