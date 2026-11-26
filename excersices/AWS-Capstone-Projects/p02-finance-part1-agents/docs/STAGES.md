# p02 Finance Part 1: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p02-finance-part1-agents/`. The package lives in `code/` inside it, the same layout as the reference, so every verify command runs from `excersices/Capstone-Practice/p02-finance-part1-agents/code/`.
Reference: `excersices/AWS-Capstone-Projects/p02-finance-part1-agents/`. Paths in the stage blocks are relative to that folder (for example `code/app/core/llminfo.py:8-18`).
Reference fixtures (`code/tests/fixtures/`) are data, not code. The learner may copy them verbatim. Every other file is written by the learner.
Live LLM calls are not part of any offline stage. Do not run `python -m app.cli` until Stage 7.2.

## Module warm-up (once, before Phase 1)

Ask these four, let the learner answer, then reveal the key.

1. Why does `get_llm` raise `ValueError` when a setting is missing, instead of returning a fake or default model?
2. Why use `Decimal` and not `float` for the ratios?
3. Why does the Buy / Hold / Sell stance come from Python and not from the model?
4. Why is `user_id` read from the config and never from the state or from model output?

<details><summary>Answer key (tutor only)</summary>

1. Fail fast. A missing setting is a configuration error, and a silent fallback would hide it. The message names the missing variables and never prints values (AGENTS.md, "Coding & architecture rules").
2. `Decimal` keeps the exact decimal digits, so tests can compare exact values such as `0.1167`. `float` stores binary approximations (`0.1` is not exact), and money maths must be exact.
3. The same ratios must give the same call every time, and a review must be able to audit the rule. A model can give different answers on different runs (ADR-003).
4. Isolation. The model must not choose which user's memory it reads. The store is always called with the `user_id` from the authenticated caller (AGENTS.md, "Architecture invariants").

</details>

---

## Phase 0: Scaffold

Delivers: the package layout, the config and LLM factory, and pytest config. Done when: `pytest` collects, and `test_llminfo.py` proves that missing settings raise `ValueError` and that configured settings build a chat model.

### Stage 0.1: Config and LLM factory

1. **Goal:** `get_llm(max_tokens)` returns a `ChatAnthropic` when three settings are present, and raises `ValueError` naming the missing settings when any is absent.
2. **Files the learner creates or edits:** `code/app/core/config.py`, `code/app/core/llminfo.py`, `code/tests/test_llminfo.py`.
3. **Reference:** `code/app/core/config.py:1-12`, `code/app/core/llminfo.py:1-18`, `code/tests/test_llminfo.py:1-20`.
4. **Concepts to look up:** `os.getenv`, `str.strip`, `dotenv.load_dotenv` (python-dotenv), `str.removesuffix`, `langchain_anthropic.ChatAnthropic`, `pytest.raises`, `monkeypatch.setenv`.
5. **Concept questions before coding:**
   - Why does `env()` return `""` instead of `None` when a variable is unset?
   - Why does the endpoint need `rstrip("/")` and `removesuffix("/v1/messages")`?
   - Why must the error message name the variables but never their values?

   <details><summary>Answer key (tutor only)</summary>
   An empty string makes the "is it set" check one simple test, and `strip()` makes whitespace-only values count as unset. People paste full endpoint URLs, so the factory normalises them to the root. Secrets are never printed, so the message names the variable only.
   </details>

6. **Pseudocode:**
   1. In `config.py`, call `load_dotenv()` once at import. Define `env(name)` that returns the stripped value or `""`.
   2. In `llminfo.py`, define `get_llm(max_tokens=400)`. Read three names with `env()`: the endpoint, the API key, the model name.
   3. Normalise the endpoint: strip the trailing slash, then remove a trailing `/v1/messages` suffix.
   4. If any of the three is empty, `raise ValueError` with a message that lists the variable names and says to set them in `.env`.
   5. Otherwise return `ChatAnthropic` with `model`, `api_key`, `base_url` and `max_tokens`.
   6. In `test_llminfo.py`, write one test that blanks the three names with `monkeypatch.setenv(name, "")` and expects `ValueError` matching the API-key name. Write one test that sets all three and asserts the result is a `ChatAnthropic`.

7. **Learner writes:**
   - `code/app/core/config.py` with `env(name)` and one `load_dotenv()` call.
   - `code/app/core/llminfo.py` with `get_llm(max_tokens=400)` that follows the pseudocode.
   - `code/tests/test_llminfo.py` with the two tests from step 6.
   - A `.env.example` in `code/` that lists the three variable names and no values (names: see `code/README.md:79-81`).

8. **Review checklist (tutor):**
   - The `ValueError` message names `AZURE_API_KEY` and the other two names, and contains no value from the environment.
   - `env()` strips whitespace, so a value of `"   "` counts as missing.
   - The endpoint suffix is removed with `removesuffix`, not with `replace`, which would also change text in the middle of the URL.
   - The missing-settings test blanks the variables with `monkeypatch.setenv(..., "")`, not with `delenv`. A real `.env` might otherwise fill them in.
   - `get_llm` has no default that makes a fake or hard-coded model.
   - `.env.example` contains names only, with no values.

9. **Common mistakes:**
   - Checking only the API key. Spot it when the test passes with a blank endpoint.
   - Printing the key or the endpoint in the error message. Spot any f-string that includes a value from `env()`.
   - Forgetting `.strip()`, so a space in `.env` counts as a set value. Spot a check written as `if not os.getenv(name)`.
   - Using `str.replace("/v1/messages", "")` in the middle of the URL. Spot any `replace` on the endpoint.

10. **Verify:** `python -m pytest tests/test_llminfo.py -q` gives `2 passed`.

11. **Known reference issues:**
    - `code/README.md:97-98` ("Verify on first install"): confirm that `ChatAnthropic` accepts `model`, `api_key` and `base_url` as constructor names. If the configured test fails with a Pydantic or unexpected-keyword error, this is the first place to look. Do not guess; read the installed signature.

12. **Recall questions after the stage** (answer points in the details block):

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why does the learner's `get_llm` fail at call time and not at import time? Points: the CLI and tests import the module; a missing setting should fail only when a model is actually needed.
    2. What does `monkeypatch.setenv(name, "")` protect against? Points: a real `.env` loaded by `load_dotenv()` overriding the test; the test must control the environment.
    3. Why is the endpoint normalised in the factory and not in `.env`? Points: the factory accepts what users paste; one place does the normalising.
    </details>

13. **Done when:** `tests/test_llminfo.py` shows `2 passed` and the learner can explain why the message contains names and not values.

### Stage 0.2: Package layout, pytest config and fixtures

1. **Goal:** the package imports, `pytest` collects the `tests/` folder, and the six fictional fixture files are in place.
2. **Files the learner creates or edits:** `code/pytest.ini`, `code/requirements.txt`, `code/tests/__init__.py`, `code/tests/conftest.py`, `code/app/__init__.py` and one `__init__.py` in each of `app/agents`, `app/core`, `app/finance`, `app/market`, `app/memory`, `code/tests/fixtures/` (copy six data files).
3. **Reference:** `code/pytest.ini:1-4`, `code/requirements.txt:1-9`, `code/tests/conftest.py:1-13`, `code/tests/__init__.py:1`, `code/app/__init__.py:1`, `code/app/agents/__init__.py:1`, `code/app/core/__init__.py:1`, `code/app/finance/__init__.py:1`, `code/app/market/__init__.py:1`, `code/app/memory/__init__.py:1`. Fixture data: `code/tests/fixtures/blue_harbor_statements.json`, `blue_harbor_call.txt`, `blue_harbor_news.json`, `blue_harbor_price.json`, `expected_ratios.json`, `stance_cases.json`.
4. **Concepts to look up:** `pytest.ini` keys `pythonpath` and `testpaths`, package `__init__.py`, `conftest.py`, `pytest.fixture`, `pydantic>=2`.
5. **Concept questions before coding:**
   - Why does `from tests.helpers import ...` work only with `tests/__init__.py` and `pythonpath = .`?
   - What does `conftest.py` make available, and to whom?
   - Why is a fixture file data and not code, so it can be copied?

   <details><summary>Answer key (tutor only)</summary>
   `pythonpath = .` puts `code/` on the import path, and `tests/__init__.py` makes `tests` a package. `conftest.py` shares fixtures with every test file in the folder without an import. Fixtures are data that tests read, so copying them does not give the learner a solution.
   </details>

6. **Pseudocode:**
   1. In `pytest.ini`, set `pythonpath` to the code root and `testpaths` to the tests folder.
   2. In `requirements.txt`, list the runtime and test packages with minimum versions. Mark `yfinance` as optional.
   3. Create an empty package file (one docstring line) in each package folder.
   4. In `conftest.py`, add one fixture that returns the fixtures folder path.
   5. Copy the six fixture files from the reference. Do not edit the values.

7. **Learner writes:** the files listed in item 2, with the layout from `code/README.md:21-40` (the tree in the reference README).

8. **Review checklist (tutor):**
   - `pytest.ini` has `pythonpath` and `testpaths` and nothing else that changes test discovery.
   - `requirements.txt` lists `langchain-core`, `langchain-anthropic`, `langgraph`, `pydantic`, `python-dotenv` and `pytest`. `yfinance` is marked optional.
   - Every package folder has an `__init__.py`.
   - `conftest.py` imports `FIXTURES` from `tests.helpers` only if the learner has already written that helper. If not, it should use a path built from `__file__`.
   - The six fixture files are copied byte for byte. Spot a changed number in `blue_harbor_statements.json` (`FY2025` revenue must be `1500.00`).

9. **Common mistakes:**
   - Missing `tests/__init__.py`, so `from tests.helpers import` fails. Spot the `ModuleNotFoundError` on collection.
   - Putting `yfinance` in the required install without a note. Spot it in `requirements.txt` without the "optional" comment.
   - Editing a fixture number to make a test pass later. Spot any fixture change that is not in the reference.

10. **Verify:** from `code/`, run `python -m pytest --collect-only -q`. It should collect the two tests in `test_llminfo.py` with no errors.

11. **Known reference issues:** `code/README.md:21-40` shows `.env.example` in the layout. The reference has it, but only the names are needed. Use only the three names listed at `code/README.md:79-81`. Nothing else in this stage is affected.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. What does `testpaths` change? Points: the folder pytest searches for tests; it stops pytest picking up stray files.
    2. Why is `yfinance` optional? Points: only the live adapter imports it; tests never do (`code/requirements.txt:8`).
    3. Why copy fixtures and not write them? Points: they are fictional data and the ratio values are hand-checked against them; retyping introduces errors.
    </details>

13. **Done when:** `--collect-only` shows the two `test_llminfo.py` tests with no import errors.

---

## Phase 1: Finance words, model choice, prompting (extra)

Delivers: prompts with a house style, and ADR-001 on JSON text output. Done when: `test_prompts.py` (7 tests) passes. Each prompt names its role, asks for JSON only (analysts: plain text), and carries the news, ratios or feedback it needs.

### Stage 1.1: Summary, writer and evaluator prompts

1. **Goal:** `summary_prompt`, `writer_prompt` and `evaluator_prompt` exist, and the house style and ratio formatting are in one place.
2. **Files the learner creates or edits:** `code/app/finance/prompts.py` (the first half), `code/tests/test_prompts.py` (the writer and evaluator tests).
3. **Reference:** `code/app/finance/prompts.py:5-56`, `code/tests/test_prompts.py:30-40`.
4. **Concepts to look up:** f-strings with multi-line concatenation, `sorted(dict.items())`, `str.join`, `dict.items()`, the `ROLE:` line convention.
5. **Concept questions before coding:**
   - Why does every prompt start with `ROLE: <name>.` on its first line?
   - Why does the house style forbid personal investment advice inside the prompt, and why is that not enough on its own?
   - Why must `format_ratios` sort by year?

   <details><summary>Answer key (tutor only)</summary>
   The tests check `startswith("ROLE: ...")`, so a role line is a contract, not decoration. The prompt asks for plain language and no advice, but the disclaimer that matters is added by code (`memo.py:5`). Sorting keeps the prompt text stable, so tests can compare exact strings.
   </details>

6. **Pseudocode:**
   1. Define `HOUSE_STYLE` as one string: plain English, numbers with units and fiscal year, only facts in the prompt, no personal advice.
   2. `format_ratios(ratios)`: one line per year, sorted by year, each line `"<year>: name value, name value"`.
   3. `news_block(news)`: one line per item in the form `[id] date headline: text`.
   4. `summary_prompt(transcript)`: first line `ROLE: summariser.`, then the style, the rule that quotes are copied word for word, the JSON shape with the field names from `CallSummary`, then the transcript.
   5. `writer_prompt(news, ratios_text, previous, feedback)`: `ROLE: news writer.`, style, citation rule (`[N1]`), ratios, news block, previous bullets (or `none (first draft)`), feedback (or `none`), JSON shape.
   6. `evaluator_prompt(draft, news_text, transcript, ratios_text)`: `ROLE: evaluator.`, the three rubric checks named exactly `accurate`, `covers_guidance`, `no_invented_numbers`, then the draft, news, ratios, transcript, and the JSON shape.

7. **Learner writes:**
   - `HOUSE_STYLE` as a module constant.
   - `format_ratios(ratios)`, `news_block(news)`.
   - `summary_prompt(transcript)`, `writer_prompt(...)`, `evaluator_prompt(...)`.
   - In `test_prompts.py`, `test_writer_prompt_carries_news_ids_and_feedback` and `test_evaluator_prompt_lists_the_three_rubric_checks`. Use the module-level `RATIOS` and `NEWS` constants from the reference test file, typed by the learner.

8. **Review checklist (tutor):**
   - Each of the three prompts begins with `ROLE: <role>.` exactly (`summariser`, `news writer`, `evaluator`).
   - Each JSON prompt contains the phrase `Reply with JSON only`.
   - `format_ratios` sorts by year, so `FY2024` comes before `FY2025`.
   - The writer prompt includes the previous bullets and the feedback text, and uses `none (first draft)` when no bullets exist.
   - The evaluator prompt spells each rubric check as `<name> = ` so the test can find it.
   - The summary prompt says quotes must be copied word for word.

9. **Common mistakes:**
   - Starting a prompt with "You are a..." instead of `ROLE:`. Spot it in the first line of the string.
   - Leaving `format_ratios` in insertion order. Spot a missing `sorted()`.
   - Writing the rubric as "accuracy" or "guidance" instead of the exact field names. Spot it in the evaluator text.

10. **Verify:** from `code/`, run `python -m pytest tests/test_prompts.py -q -k "writer or evaluator"`. It should show `2 passed`.

11. **Known reference issues:** none for this stage.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why is the `ROLE:` line tested? Points: it is a contract the tests and the tutor can check quickly; a changed role changes the behaviour.
    2. What does sorting the ratios protect? Points: exact string tests and stable prompts.
    3. Where should the "not investment advice" disclaimer be enforced? Points: in code (memo) and not only in the prompt.
    </details>

13. **Done when:** the two named tests pass, and the learner can point to the rubric names in the evaluator prompt.

### Stage 1.2: Ratio-step, analyst and PM prompts, and ADR-001

1. **Goal:** the remaining three prompts exist, the ratio prompt contains names and years but never values, and the learner's own ADR-001 is written.
2. **Files the learner creates or edits:** `code/app/finance/prompts.py` (the second half), `code/tests/test_prompts.py` (all seven tests), `docs/adr/ADR-001-json-text-over-structured-output.md` (the learner's own words).
3. **Reference:** `code/app/finance/prompts.py:59-91`, `code/tests/test_prompts.py:17-27` and `:49-60`, `docs/adr/ADR-001-json-text-over-structured-output.md:5-19`.
4. **Concepts to look up:** `sorted({...})` on a set comprehension, `", ".join`, the `ROLE:` contract, `text.startswith`, `in` on strings.
5. **Concept questions before coding:**
   - Why must the ratio-step prompt list names and years but never a value?
   - Why does the analyst prompt ask for plain text while the others ask for JSON?
   - Why did the design choose JSON text over `with_structured_output` (ADR-001)?

   <details><summary>Answer key (tutor only)</summary>
   If the prompt holds a value, the model can copy it instead of asking the tool, so the number is no longer traceable. Analysts write prose that the PM reads, so JSON would add a parse step with no benefit. `with_structured_output` needs provider tool-calling, which the offline fake model cannot run; JSON text runs the same code path offline and live (ADR-001 Options 1 and 3).
   </details>

6. **Pseudocode:**
   1. `ratio_step_prompt(ratios, observations)`: `ROLE: ratio lookup.`, the instruction to choose the next ratio and year with `get_ratio` or to `finish`, then `RATIO NAMES` (sorted, from all years), `YEARS` (sorted), `LOOKUPS SO FAR` (or `none yet`), then the JSON shape with `action`, `name`, `year`.
   2. `analyst_prompt(side, facts)`: `ROLE: <side> analyst.`, the case to argue, 3 to 5 sentences of plain text with the words `no JSON`, then the facts.
   3. `pm_prompt(stance, ratios_text, bull, bear, notes)`: `ROLE: portfolio manager.`, the fixed stance stated as already set, the instruction not to change it, style, ratios, both cases, the earlier notes labelled as context only, then the JSON shape `rationale` and `key_risk`.
   4. In `test_prompts.py`, complete the role test, the PM test, the analyst test, the ratio-step test and the format test. The ratio-step test must check that the value `1.1000` is absent from the prompt.
   5. Write ADR-001 with four headings: Context, Options, Decision, Consequences. Use your own words and the three options.

7. **Learner writes:**
   - `ratio_step_prompt`, `analyst_prompt`, `pm_prompt` in `prompts.py`.
   - The remaining tests in `test_prompts.py`.
   - Your own `docs/adr/ADR-001` file.

8. **Review checklist (tutor):**
   - `ratio_step_prompt` does not contain any ratio value. Spot a loop that formats `ratios[year][name]` into the text.
   - The analyst prompt starts with `ROLE: bull analyst.` or `ROLE: bear analyst.` and contains `no JSON`.
   - The PM prompt says the stance is already set and must not change, and labels the notes as context only.
   - The full `test_prompts.py` run gives 7 passing tests.
   - ADR-001 names the three options and states the decision and at least one trade-off (reliance on the model following the shape).

9. **Common mistakes:**
   - Putting `format_ratios(ratios)` output into the ratio-step prompt. Spot the values in the text.
   - Asking the PM for a stance in JSON. Spot a `stance` key in the PM reply shape.
   - Writing the ADR as a list of features, with no trade-off. Spot the Consequences section.

10. **Verify:** from `code/`, run `python -m pytest tests/test_prompts.py -q`. It should show `7 passed`.

11. **Known reference issues:** none for this stage. The reference ADR-001 is consistent with the code (`ask_json` in `code/app/core/llm_calls.py:38-54`).

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. What is the risk of putting a value in a prompt? Points: the model may copy it instead of fetching it; the number then has no source.
    2. Why is the PM prompt's stance a fact and not a question? Points: the stance is set by Python; the model writes only the reasons (ADR-003).
    3. What would change in ADR-001 if the provider's structured output were required? Points: a second code path for tests and live runs; the ADR says revisit when that is needed.
    </details>

13. **Done when:** `test_prompts.py` shows `7 passed` and ADR-001 has a trade-off in its Consequences section.

**Phase 1 end**

- **Evidence Ledger prompt:** ask the learner to report under *Ran & Passed* the `7 passed` line, under *Read statically* the ADR, and under *Untested* that no live model has seen these prompts.
- **Four senior interview questions:**

  1. Why does the JSON shape sit at the end of each prompt? Hint: the model's last instruction is the format; the parser depends on it. Retry covers a miss (ADR-001).

     <details><summary>Answer hint</summary>Recency and a fixed contract; the code, not the model, decides what counts as valid.</details>

  2. A ratio-step prompt that holds values "helps" the model. What do you lose? Hint: traceability; the number's source is no longer the tool.

     <details><summary>Answer hint</summary>The audit trail. A wrong number can appear with no tool call behind it.</details>

  3. How would you test that a prompt does not leak a value? Hint: assert a substring is absent, as `test_ratio_step_prompt_lists_names_and_years_but_no_values` does.

     <details><summary>Answer hint</summary>Use a fixture value, a substring assertion, and a test that fails loudly.</details>

  4. What is the difference between a rule in a prompt and a rule in code? Give one example from this project. Hint: the PM stance and the disclaimer.

     <details><summary>Answer hint</summary>A prompt is advice to the model and can be ignored. Code is enforced: the stance comes from `stance_from_ratios`, and the disclaimer is appended by `build_memo`.</details>

---

## Phase 2: Data, ratios and ratio retriever (extra)

Delivers: the fixture loaders, the statement schemas, `Decimal` ratio maths, the ratio retriever tool, and the market port with a stub. Done when: `test_ratios.py` (6 tests) matches the hand-computed values, and `test_retriever.py` (4 tests) and the two stub tests in `test_market.py` pass.

### Stage 2.1: Schemas, fixture loaders and ratio maths

1. **Goal:** statements load and validate from JSON, and the four ratios compute exactly in `Decimal`, with a `ValueError` on a zero denominator.
2. **Files the learner creates or edits:** `code/app/finance/schemas.py` (Stance, YearStatement, Statements, NewsItem), `code/app/finance/fixtures_io.py`, `code/app/finance/ratios.py`, `code/tests/helpers.py` (only `FIXTURES`), `code/tests/test_ratios.py`.
3. **Reference:** `code/app/finance/schemas.py:9-36`, `code/app/finance/fixtures_io.py:1-29`, `code/app/finance/ratios.py:1-55`, `code/tests/test_ratios.py:14-68`, `code/tests/helpers.py:11` (the `FIXTURES` line).
4. **Concepts to look up:** `decimal.Decimal`, `Decimal.quantize`, `decimal.ROUND_HALF_EVEN`, `pydantic.BaseModel`, `model_validate_json`, `model_validate`, `dict[str, YearStatement]`, `typing.Literal`, `pathlib.Path.read_text`.
5. **Concept questions before coding:**
   - Why must `Decimal` be built from a string, and what does `Decimal(0.1)` do?
   - Why check the denominator before the division?
   - Why must the state store ratios as strings?

   <details><summary>Answer key (tutor only)</summary>
   `Decimal(0.1)` copies the binary float, so the error is baked in. Build from a string such as `"0.1"`. Checking first gives a clear `ValueError` with the message the tests match, instead of a bare `ZeroDivisionError`. LangGraph state must be plain serialisable data, so `to_state_form` turns each `Decimal` into a string (`ratios.py:53-55`).
   </details>

6. **Pseudocode:**
   1. In `schemas.py`, define `Stance` as the literal `BUY`, `HOLD`, `SELL`. Define `YearStatement` with seven `Decimal` fields in USD millions. Define `Statements` with company, ticker, currency and a dict of years. Define `NewsItem` with id, date, source, headline and text.
   2. In `fixtures_io.py`, keep the four file names as constants. Write four loaders: statements (validate JSON), transcript (read text), news (read JSON list and validate each item), price (validate the `PriceQuote` JSON; `PriceQuote` is written in Stage 2.2, so return it after that stage).
   3. In `ratios.py`, define `REPORT_PLACES` as a four-place `Decimal`. Write `_ratio(numerator, denominator, name)`: if the denominator equals zero, raise `ValueError` with `denominator is zero`; otherwise divide and quantize with `ROUND_HALF_EVEN`.
   4. Write four ratio functions, each taking a `YearStatement`: ROE (net income over equity), gross margin ((revenue minus cost of revenue) over revenue), debt to equity (total debt over equity), current ratio (current assets over current liabilities).
   5. Write `RATIO_FUNCS` (a dict from name to function), `compute_all(statements)` returning `{year: {name: Decimal}}`, and `to_state_form(ratios)` returning string values.
   6. In `helpers.py`, define `FIXTURES` as the fixtures folder path (the only content for now).
   7. In `test_ratios.py`, write the two hand-computed tests, the fixture-match test and the zero-denominator parametrised test.

7. **Learner writes:** the files in item 2. Before the tests, run `python -c "import app.finance.ratios"` (no error means the imports are right).

8. **Review checklist (tutor):**
   - No `float` appears in `schemas.py`, `ratios.py` or `fixtures_io.py`. Spot a `float(` call or a float literal in a money path.
   - `_ratio` checks `denominator == 0` before dividing and the message contains `denominator is zero`.
   - `gross_margin` subtracts cost from revenue before dividing by revenue, not the other way round.
   - Quantize uses `Decimal("0.0001")` and `rounding=ROUND_HALF_EVEN` explicitly.
   - `to_state_form` returns `str(value)`, not the `Decimal` itself.
   - `load_statements` takes a `Path` argument; no absolute path is hard-coded.

9. **Common mistakes:**
   - `Decimal(float_value)` in a ratio or a fixture. Spot any `Decimal(` call whose argument is not a string.
   - Dividing first and checking second, so the test that matches `denominator is zero` fails. Spot the order of lines in `_ratio`.
   - Leaving `Decimal` objects in the state dict. Spot a missing `str()` in `to_state_form`.

10. **Verify:** from `code/`, run `python -m pytest tests/test_ratios.py -q`. It should show `6 passed` (two hand-computed tests, the fixture test, and three zero-denominator cases).

11. **Known reference issues:** `code/tests/helpers.py` in the reference is 95 lines. Only `FIXTURES` (line 11) is needed here. Later stages add the rest, so do not copy the whole file yet.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why is `REPORT_PLACES` a `Decimal` and not an `int`? Points: `quantize` needs an exponent such as `0.0001`.
    2. What does a zero equity do to ROE, and what should it do? Points: a `ValueError` (raise, never `inf`); DESIGN section 9.
    3. Why is `compute_all` keyed by year? Points: the stance uses the latest year; the trend is visible in the memo.
    </details>

13. **Done when:** `test_ratios.py` shows `6 passed` and the learner can explain why the zero check comes first.

### Stage 2.2: Ratio retriever tool, market port and stub

1. **Goal:** one ratio can be looked up by name and year through a plain function and a LangChain tool, and a stub market source returns the fixture price.
2. **Files the learner creates or edits:** `code/app/finance/retriever.py`, `code/app/market/base.py`, `code/app/market/stub_source.py`, `code/app/finance/fixtures_io.py` (add `load_price`), `code/tests/helpers.py` (add `tool_call_model`), `code/tests/test_retriever.py`, `code/tests/test_market.py` (stub tests only).
3. **Reference:** `code/app/finance/retriever.py:1-39`, `code/app/market/base.py:1-23`, `code/app/market/stub_source.py:1-13`, `code/tests/test_retriever.py:1-41`, `code/tests/test_market.py:22-30`, `code/tests/helpers.py:92-95`.
4. **Concepts to look up:** `langchain_core.tools.tool`, `langchain_core.tools.BaseTool`, `BaseTool.invoke` (a dict of arguments), `typing.Protocol`, `KeyError`, `Decimal(str_value)`, `max()` over string labels.
5. **Concept questions before coding:**
   - Why does the tool take only a name and a year, and not the company or a value?
   - Why raise `KeyError` for an unknown name instead of returning `None`?
   - Why is `MarketDataSource` a `Protocol` and not a base class?

   <details><summary>Answer key (tutor only)</summary>
   The model may pick which ratio and year, but the company is bound by closure (`make_ratio_tool`) and the value comes from Python, so the model cannot choose a number (ADR-001, decision D11). `None` would hide the error from the loop; `KeyError` becomes an observation the model can read (`ratio_lookup.py:33-39`). A `Protocol` checks the method shape, so any adapter with `latest_price` fits without inheriting.
   </details>

6. **Pseudocode:**
   1. `lookup_ratio(ratios, name, year)`: if the name is not in `RATIO_FUNCS`, raise `KeyError` that lists the valid names. If the year or the name is missing from the dict, raise `KeyError` with `no value for`. Return `Decimal` built from the stored string.
   2. `ratios_for_year(ratios, year)`: a dict of `Decimal` values for one year.
   3. `latest_year(ratios)`: raise `ValueError` when empty; otherwise return the max label (labels such as `FY2025` sort as text).
   4. `make_ratio_tool(ratios)`: define an inner function with `@tool`. Its signature takes `name` and `year` only. Its docstring lists the names and says the year looks like `FY2025`. It returns `str(lookup_ratio(...))`. Return the tool object.
   5. `market/base.py`: `MarketDataError(RuntimeError)`, `PriceQuote` (ticker, price as `Decimal`, currency, `as_of` date, source as `Literal["stub", "yfinance"]`), and a `MarketDataSource` Protocol with `latest_price(ticker)`.
   6. `stub_source.py`: `StubMarketSource(quote)` returns the quote for its own ticker and raises `MarketDataError` for any other.
   7. `fixtures_io.load_price(data_dir)`: validate the price JSON.
   8. In `helpers.py`, add `tool_call_model(name, args)`: a fake chat model whose first reply is one tool call. Use `GenericFakeChatModel` and an `AIMessage` with `tool_calls`.
   9. Tests: four retriever tests (lookup, unknown name and year, latest year and full dict, scripted tool call). Two stub tests in `test_market.py` (fixture quote, other ticker). Do not import `load_company` yet.

7. **Learner writes:** the files in item 2. Keep `from app.graph import load_company` out of `test_market.py` until Stage 7.1, because `app/graph.py` imports agent modules that do not exist yet.

8. **Review checklist (tutor):**
   - `lookup_ratio` checks the name before the year. Messages include `unknown ratio` and `no value`.
   - The tool's signature has `name` and `year` only. Spot a `value` argument or a `ratios` argument the model could fill.
   - `make_ratio_tool` closes over `ratios`; it does not read them from the model's arguments.
   - `PriceQuote.price` is a `Decimal`. `source` is restricted to `stub` or `yfinance`.
   - `StubMarketSource.latest_price` raises `MarketDataError` for a different ticker, not `KeyError`.
   - `tool_call_model` returns a model whose reply has `tool_calls`, and the test reads `reply.tool_calls[0]`.

9. **Common mistakes:**
   - Returning `None` instead of raising. Spot an `else: return None` in `lookup_ratio`.
   - Calling `tool.invoke(name, year)` with positional arguments. Spot anything other than a dict of named arguments.
   - Importing `app.graph` in `test_market.py` too early, so the whole file fails at import. Spot the `from app.graph` line before Stage 7.1.
   - Comparing a `Decimal` with a string in a test, which raises `TypeError`. Spot `== "1.1000"` on a `Decimal` value (the tool returns a string, and the test must compare strings).

10. **Verify:** from `code/`, run `python -m pytest tests/test_retriever.py -q` (`4 passed`), then `python -m pytest tests/test_market.py -q` (`2 passed`, stub tests only).

11. **Known reference issues:**
    - `code/README.md:99` ("Verify on first install"): confirm that `langchain_core.tools` exports `BaseTool` and `tool`, and that `tool.invoke` re-raises a `KeyError` unchanged. `_run_tool` in `ratio_lookup.py:33-39` depends on this. If it does not, the loop will crash instead of recording an observation.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why does the tool not take the company as an argument? Points: the company is bound at build time; the model cannot switch companies.
    2. What is the difference between `KeyError` and `MarketDataError` in this design? Points: a bad lookup is an observation the model can correct; a market failure becomes a warning, not a crash (DESIGN section 9).
    3. How would a second price source plug in? Points: a new class with `latest_price`; no change to the graph.
    </details>

13. **Done when:** `test_retriever.py` shows `4 passed` and `test_market.py` shows `2 passed` without importing `app.graph`.

**Phase 2 end**

- **Evidence Ledger prompt:** the learner reports under *Ran & Passed* the counts `6 passed` (ratios), `4 passed` (retriever) and `2 passed` (market stub). Under *Read statically*: the Verify-on-first-install item for `BaseTool`. Under *Untested*: the yfinance path (not built yet).
- **Four senior interview questions:**

  1. Why `Decimal` and not `float` for ratios? Hint: exact values, exact tests, controlled rounding.

     <details><summary>Answer hint</summary>Float binary error breaks exact equality tests and makes audit hard; `Decimal` with `quantize` gives reproducible values.</details>

  2. What happens if a balance sheet item is zero? Hint: raise, never return `inf` or a default.

     <details><summary>Answer hint</summary>A `ValueError` names the ratio. A silent default would put a wrong number in a memo.</details>

  3. Why is the retriever bound to one company? Hint: the model must not choose the company or the value.

     <details><summary>Answer hint</summary>Closure binding removes a whole class of wrong-company mistakes; the model picks only a name and a year.</details>

  4. How do you add a second market data source without touching the graph? Hint: a Protocol and an adapter behind the port.

     <details><summary>Answer hint</summary>Write a class with `latest_price` and inject it at `build_graph`; the graph sees only the port.</details>

---

## Phase 3: Working and episodic memory (extra)

Delivers: the state object, the episodic store protocol with an in-memory implementation, and the load and memory nodes. Done when: `test_memory.py` (3 tests) passes and the isolation test in `test_graph.py` passes. That graph test runs only after Stage 6.3, so the reference's Phase 3 done-when names a test that cannot run yet (see Stage 3.2).

### Stage 3.1: Episodic store protocol and in-memory store

1. **Goal:** notes are saved and recalled per `user_id`, and no method can read another user's notes.
2. **Files the learner creates or edits:** `code/app/memory/store.py`, `code/tests/test_memory.py`.
3. **Reference:** `code/app/memory/store.py:6-29`, `code/tests/test_memory.py:8-30`, `docs/adr/ADR-002-episodic-store-interface.md:13-19`.
4. **Concepts to look up:** `typing.Protocol`, `dict.setdefault`, list slicing with a negative index, `list(...)` as a copy, `ValueError`.
5. **Concept questions before coding:**
   - Why does `recent(user_id, limit=0)` need a guard, when `notes[-0:]` looks like it would return nothing?
   - Why must every method take `user_id` as a required argument?
   - What does a Protocol give you here that an ABC would not?

   <details><summary>Answer key (tutor only)</summary>
   `-0` is `0`, so `notes[-0:]` is the whole list. The guard `limit > 0` returns `[]` for zero (`store.py:29`). Required `user_id` means no call can skip the filter; there is no read-all method. A Protocol matches the shape, so Postgres can replace it later (ADR-002).
   </details>

6. **Pseudocode:**
   1. Define `EpisodicStore` as a Protocol with `put(user_id, note)` and `recent(user_id, limit=3)`. Use `...` as the body.
   2. Write `_require_user(user_id)`: raise `ValueError` when the id is empty.
   3. `InMemoryEpisodicStore` keeps `dict[str, list[str]]`. `put` appends to the list for that user, creating it if needed.
   4. `recent` looks up the user's list (empty if none), returns a copy of the last `limit` notes, and returns `[]` when `limit` is zero or less.
   5. Tests: two users isolated, put then recent returns the newest notes in order, blank user id raises.

7. **Learner writes:** the protocol and the class in `store.py`, and the three tests in `test_memory.py`.

8. **Review checklist (tutor):**
   - `recent` guards `limit > 0` before slicing.
   - Both `put` and `recent` call `_require_user`.
   - `recent` returns `list(...)`, a copy, so a caller cannot change the stored list.
   - There is no method that returns notes for every user. Spot a `get_all` or `all_notes`.
   - The protocol's `user_id` argument is named `user_id`, not `user` or `uid`.

9. **Common mistakes:**
   - Writing `notes[-limit:]` with no guard, so `limit=0` returns everything. Spot the missing `if`.
   - Returning the stored list without a copy. Spot `return self._notes[user_id]`.
   - Adding a debugging helper that lists every user. Spot any method without `user_id`.

10. **Verify:** from `code/`, run `python -m pytest tests/test_memory.py -q`. It should show `3 passed`.

11. **Known reference issues:** ADR-002 says the design matches the Trip Buddy `BaseStore` shape, but this code uses its own protocol. That is the decision the ADR records. No code change is needed.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. What would break if `recent` lacked the `limit > 0` guard? Points: zero limit returns the whole history, a privacy and cost bug.
    2. Why keep the store behind a Protocol? Points: tests use the in-memory store; Postgres replaces it later with the same calls.
    3. How do you prove isolation? Points: write for two users, read each back, check the other user's note is absent (`test_two_users_are_isolated`).
    </details>

13. **Done when:** `test_memory.py` shows `3 passed` and the learner can explain the `-0` slicing trap.

### Stage 3.2: Working state, identity and the load and memory nodes

1. **Goal:** the run's state is a typed dict, `user_id` comes only from the config, and `load_company`, `compute_ratios_node` and `write_memory` exist as node functions. `graph.py` does not yet build the full graph.
2. **Files the learner creates or edits:** `code/app/state.py`, `code/app/core/identity.py`, `code/app/graph.py` (imports, `load_company`, `compute_ratios_node`, `write_memory`).
3. **Reference:** `code/app/state.py:1-24`, `code/app/core/identity.py:1-12`, `code/app/graph.py:1-19` (imports), `code/app/graph.py:22-60` (three node functions). Do not copy the imports of `app.agents.*` yet (`graph.py:9-12`).
4. **Concepts to look up:** `TypedDict` with `total=False`, `typing.Annotated`, `operator.add` as a reducer, `langchain_core.runnables.RunnableConfig`, `config["configurable"]`, keyword-only arguments (`*`), `Statements.model_validate`.
5. **Concept questions before coding:**
   - Why is there no `user_id` key in `CallState`?
   - What does `operator.add` do for `warnings` and not for the other keys?
   - Why does `load_company` catch only `MarketDataError`?

   <details><summary>Answer key (tutor only)</summary>
   The state is data the model can influence through its replies, so `user_id` stays out of it and comes from `config` (identity.py). The reducer makes `warnings` append-only, so each node adds its own message. Only `MarketDataError` is a known, recoverable failure. A bare `except Exception` would hide a real bug (DESIGN section 9).
   </details>

6. **Pseudocode:**
   1. `state.py`: `CallState` with `total=False`. Keys follow DESIGN section 6, with `warnings` as `Annotated[list[str], operator.add]`. No `user_id`.
   2. `identity.py`: `user_id_from_config(config)` reads `configurable`, strips the `user_id` string, and raises `ValueError` mentioning `user_id is missing` when blank.
   3. `graph.py`: `load_company(state, config, *, data_dir, market, store)`:
      - Load statements, then check `state["ticker"]` equals the fixture ticker. Raise `ValueError` naming both if not.
      - Try the market price. On `MarketDataError`, append a warning string and leave price as `None`.
      - Read `user_id` from config, then `store.recent(user_id, limit=3)`.
      - Return statements, transcript, news, price, recalled notes and warnings as plain dicts (`model_dump(mode="json")`).
   4. `compute_ratios_node(state)`: validate the statements, compute, return the state form under the `ratios` key.
   5. `write_memory(state, config, *, store)`: build one note from the ticker, the stance and the key risk (use `"n/a"` when missing), store it under `user_id`, return `{}`.

7. **Learner writes:** `state.py`, `identity.py`, and the three node functions in `graph.py`. Keep only stdlib, langgraph and app imports that these need.

8. **Review checklist (tutor):**
   - `CallState` has no `user_id` key. Spot a `user_id` key or a `state["user_id"]` read.
   - `user_id_from_config` raises `ValueError` with `user_id is missing` for a missing or blank value.
   - `load_company` raises for a ticker mismatch, naming the requested ticker and the fixture ticker.
   - The only exception caught around the market call is `MarketDataError`.
   - `warnings` is the only key with a reducer. Spot an `Annotated` on any other key.
   - `write_memory` returns `{}` and does not change the state argument.

9. **Common mistakes:**
   - Putting `user_id` into the state, or reading it from the model's reply. Spot either.
   - Catching `Exception` in `load_company`. Spot `except Exception`.
   - Leaving the agent imports at the top of `graph.py`, so `import app.graph` fails. Spot an import of `app.agents` before those modules exist.
   - Forgetting `warnings` in the return dict, so a failed price leaves no trace. Spot a `None` price with no warning.

10. **Verify:** from `code/`, run `python -c "import app.graph"`. It should finish with no error. Then run `python -m pytest tests/test_memory.py -q`. It should show `3 passed`.

11. **Known reference issues:**
    - PHASES.md Phase 3 "done when" names `test_graph.py::test_episodic_memory_is_isolated_per_user_and_recalled_for_the_same_user`. That test calls `build_graph`, which is written in Stage 6.3. Run it at the end of Phase 6, not here.
    - `code/app/graph.py:9-12` imports all four agent modules at the top. The reference's `test_market.py:8` imports `load_company` from `app.graph`, so `test_market.py` cannot import until every agent module exists. Keep the agent imports out until Stage 6.3, and add the `load_company` import in Stage 7.1.
    - `test_graph.py::test_missing_user_id_is_rejected_before_any_model_call` expects `graph.invoke` to propagate the `ValueError` unchanged. This is not in the reference's "Verify on first install" list. Check it when Stage 6.3 runs.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Where does `user_id` come from, and why not from the model? Points: the config set by the caller; the model is not trusted with identity.
    2. Why does a missing price not stop the run? Points: DESIGN section 9; the memo shows the warning and the trade call does not use the price.
    3. What does `write_memory` store, and why only a short string? Points: an episodic note for recall; semantic search later (ADR-002).
    </details>

13. **Done when:** `python -c "import app.graph"` runs with no error, `test_memory.py` still shows `3 passed`, and the learner can state where `user_id` enters and where it is read.

**Phase 3 end**

- **Evidence Ledger prompt:** under *Ran & Passed*, the `3 passed` memory line and the clean import. Under *Read statically*: the three node functions. Under *Untested*: the isolation test in `test_graph.py` (needs Stage 6.3) and the restart behaviour (in-memory notes are lost).
- **Four senior interview questions:**

  1. How is episodic memory isolated per user, and where is the isolation enforced? Hint: the store API requires `user_id`; the test writes for two users and reads each back (DESIGN section 13, question 4).

     <details><summary>Answer hint</summary>In the store's method signatures, not in the prompt. The test `test_two_users_are_isolated` proves it.</details>

  2. What is lost on restart, and what would you change first? Hint: in-memory notes; the Postgres store behind the same protocol (ADR-002).

     <details><summary>Answer hint</summary>All notes. Implement the same protocol on Postgres, filtered by `user_id` in every query.</details>

  3. Why store a plain note string and not structured rows? Hint: small scope; semantic search later with pgvector, filtered by `user_id` before ranking.

     <details><summary>Answer hint</summary>Simplicity now; structure comes when retrieval needs it. Filtering before ranking is the isolation rule.</details>

  4. What stops prompt injection from reading another user's notes? Hint: the store call is made by code with `user_id` from config; the model never receives the call arguments.

     <details><summary>Answer hint</summary>The model does not choose the store key. Even a fully hostile reply cannot change which user the code reads.</details>

---

## Phase 4: Earnings-call summariser (extra)

Delivers: a grounded summary, with quote checks in code and one retry on bad JSON. Done when: `test_summariser.py` (4 tests) and `test_quotes.py` (3 tests) pass.

### Stage 4.1: Quote grounding

1. **Goal:** `split_quotes` keeps a quote only if it appears in the transcript, ignoring whitespace differences, and returns the rejected ones.
2. **Files the learner creates or edits:** `code/app/finance/quotes.py`, `code/tests/test_quotes.py`.
3. **Reference:** `code/app/finance/quotes.py:4-19`, `code/tests/test_quotes.py:9-26`.
4. **Concepts to look up:** `str.split`, `" ".join`, the `in` operator on strings, tuple return values, `list.append`.
5. **Concept questions before coding:**
   - Why normalise whitespace on both sides before the substring check?
   - Why return `(kept, rejected)` instead of raising on the first bad quote?
   - What does a plain substring check miss? (Think about `1,500` and `1500`.)

   <details><summary>Answer key (tutor only)</summary>
   Transcripts wrap lines and contain double spaces, so a literal check gives false rejects. The caller needs every rejected quote to warn about, so the function does not stop early. A substring check accepts only verbatim quotes. A paraphrase or a reformatted number is rejected, which is the intent: the summary may only quote the call.
   </details>

6. **Pseudocode:**
   1. `_squash(text)`: collapse all whitespace runs to single spaces.
   2. `split_quotes(quotes, transcript)`: squash the transcript once. For each quote, squash it. If the squashed quote is non-empty and is a substring of the squashed transcript, keep the original quote; otherwise reject the original quote. Return both lists.

7. **Learner writes:** `quotes.py` (both functions) and the three tests in `test_quotes.py` (exact kept, invented flagged, whitespace does not matter).

8. **Review checklist (tutor):**
   - The transcript is squashed once, outside the loop.
   - An empty quote is not kept (`if needle and needle in haystack`).
   - The kept and rejected lists hold the original text, not the squashed text.
   - Quote order is preserved in both lists.
   - No regex or fuzzy matching is used.

9. **Common mistakes:**
   - Squashing the quote but not the transcript. Spot a `in transcript` with no `_squash`. The whitespace test fails.
   - Keeping an empty string as valid. Spot a missing `needle` check.
   - Returning the squashed text in the kept list. Spot a value that differs from the input.

10. **Verify:** from `code/`, run `python -m pytest tests/test_quotes.py -q`. It should show `3 passed`.

11. **Known reference issues:** none.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why does the check run in code and not in the prompt? Points: the model can ignore the prompt; code cannot.
    2. What does the rejected list feed? Points: a warning per dropped quote (`summariser.py:19`).
    3. Why does `1,500` not match `1500`? Points: the check is verbatim by design.
    </details>

13. **Done when:** `test_quotes.py` shows `3 passed`.

### Stage 4.2: LLM call path and the summariser node

1. **Goal:** one `ask_json` function validates JSON into Pydantic with one retry that includes the error text, and `summarise_call` drops ungrounded quotes with a warning.
2. **Files the learner creates or edits:** `code/app/core/llm_calls.py`, `code/app/agents/summariser.py`, `code/app/finance/schemas.py` (add `CallSummary`), `code/tests/helpers.py` (add the reply constants and `scripted`), `code/tests/test_summariser.py`.
3. **Reference:** `code/app/core/llm_calls.py:1-54` (`InvalidReply` at 15-16, `content_text` at 19-24, `ask_text` at 27-29, `_json_span` at 32-35, `ask_json` at 38-54), `code/app/agents/summariser.py:1-21`, `code/app/finance/schemas.py:39-43`, `code/tests/helpers.py:15-29` (SUMMARY_REPLY) and `:80-89` (`scripted`), `code/tests/test_summariser.py:11-36`.
4. **Concepts to look up:** `langchain_core.runnables.Runnable.invoke`, `langchain_core.language_models.fake_chat_models.GenericFakeChatModel`, `re.search` with `re.DOTALL`, `pydantic.Field(min_length=, max_length=)`, `BaseModel.model_validate_json`, `model_copy(update=...)`, `ValueError` subclassing.
5. **Concept questions before coding:**
   - Why does `ask_json` use the same function for tests and live runs?
   - Why does the retry prompt include the parse error?
   - What does `_json_span` protect against, and what does it not protect against?

   <details><summary>Answer key (tutor only)</summary>
   ADR-001: one code path, so the fake model tests the same code as live. The error text tells the model what to fix; a blind retry often repeats the same mistake. `_json_span` strips code fences and chatter by keeping the outermost braces. It does not fix two JSON objects in one reply, or a truncated reply (the cut-off case is in Stage 7.2).
   </details>

6. **Pseudocode:**
   1. `llm_calls.py`: `InvalidReply(ValueError)`. `content_text(reply)`: return the string content, or join the text parts of a list. `ask_text(llm, prompt)`: invoke, take the text, strip it.
   2. `ask_json(llm, prompt, model, retries=1)`: loop `retries + 1` times. Each attempt calls `ask_text`, then `model.model_validate_json` on the span. On `ValueError`, store the error and build the next prompt as the original prompt plus the error text (first 300 characters) and a request for the object only. After the loop, raise `InvalidReply` naming the model.
   3. `schemas.py`: add `CallSummary` with `key_points` (3 to 5 strings), `guidance`, `risks`, `quotes`.
   4. `summariser.py`: `summarise_call(state, *, llm)`: call `ask_json` with `summary_prompt`. On `InvalidReply`, return `summary` as `{}` and a warning starting `summary skipped`. Otherwise `split_quotes` the quotes, make a warning per rejected quote, `model_copy` with the kept quotes, and return the dump and the warnings.
   5. `helpers.py`: add `SUMMARY_REPLY` (a valid reply whose quotes appear in the transcript) and `scripted(*replies)` returning a `GenericFakeChatModel` over `AIMessage` items.
   6. Tests: good reply, invented quote dropped with a warning, bad twice gives a warning, bad then good succeeds on retry.

7. **Learner writes:** the four files in item 2. `CallSummary` is added to the existing `schemas.py`.

8. **Review checklist (tutor):**
   - `ask_json` makes at most `retries + 1` model calls. The default is two.
   - The retry prompt includes the error text, not only the original prompt.
   - `summarise_call` never raises. Every failure path returns a dict.
   - Each rejected quote gets a warning starting `dropped quote not found in transcript`.
   - `InvalidReply` subclasses `ValueError`, and the code catches `ValueError` (pydantic's `ValidationError` is a `ValueError`).
   - `ask_text` strips whitespace from the reply.

9. **Common mistakes:**
   - Catching only `json.JSONDecodeError`. Spot the `except` clause. Pydantic validation errors are not that type.
   - Retrying with the same prompt. Spot the retry loop reusing `prompt` instead of `attempt_prompt`.
   - Mutating the Pydantic model instead of `model_copy`. Spot an attribute assignment on the summary.

10. **Verify:** from `code/`, run `python -m pytest tests/test_summariser.py tests/test_quotes.py -q`. It should show `7 passed` (4 summariser and 3 quote tests).

11. **Known reference issues:**
    - `code/README.md:96` ("Verify on first install"): confirm that `GenericFakeChatModel` accepts `callbacks=`. The tests use the `scripted` helper with that argument from Stage 5.1 onward. Check it when the `recorder` path is first used.
    - The fake model in `scripted` is consumed in order. Running out of replies raises a `StopIteration` inside the test. That is intended, and the helper docstring says so.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why does a failed summary not stop the graph? Points: DESIGN section 9; the memo shows the warning.
    2. Why is the retry limited to one? Points: cost and latency per run (DESIGN section 11); the bound is 24 calls with retries.
    3. Why does `summarise_call` return a dict and not the Pydantic object? Points: LangGraph state stays plain data (`state.py` comment).
    </details>

13. **Done when:** the seven named tests pass and the learner can explain the two retry paths in `ask_json`.

**Phase 4 end**

- **Evidence Ledger prompt:** under *Ran & Passed*, `7 passed`. Under *Read statically*: `_json_span`'s limits. Under *Untested*: whether a live model keeps to the JSON shape (the first live run tests this).
- **Four senior interview questions:**

  1. How do you prove a quote is not invented, and where does the check run? Hint: a code substring check after the model; not the prompt.

     <details><summary>Answer hint</summary>After the reply, in `split_quotes`. The prompt only asks; the code enforces.</details>

  2. Why is a retry with the error text better than a blind retry, and what does it cost? Hint: the model learns the error; one extra call per failure, bounded.

     <details><summary>Answer hint</summary>Higher success rate at a bounded cost: at most one extra summary call per run.</details>

  3. What is the risk of a `max_tokens` value that is too small for a JSON reply? Hint: truncated JSON fails validation; DESIGN section 11 expects about 0.6k output tokens for the summary.

     <details><summary>Answer hint</summary>The summary is skipped with a warning. See the known issue in Stage 7.2.</details>

  4. Why is the summary stored as a dict and not as the Pydantic object? Hint: LangGraph state stays plain serialisable data.

     <details><summary>Answer hint</summary>State must serialise cleanly for tracing and checkpoints; Pydantic objects are converted at the node boundary.</details>

---

## Phase 5: Evaluator-optimizer news loop (extra)

Delivers: a writer, a rubric evaluator and a bounded revise loop. Done when: `test_news_loop.py` (5 tests) passes. The graph-level news test runs after Stage 6.3.

### Stage 5.1: Writer, evaluator and their schemas

1. **Goal:** `write_news` drafts bullets and counts rounds, and `evaluate_news` scores a draft. An invalid writer reply fails without a call to the evaluator.
2. **Files the learner creates or edits:** `code/app/agents/news_loop.py` (`NO_DRAFT`, `write_news`, `_failed`, `evaluate_news`), `code/app/finance/schemas.py` (add `NewsDraft`, `RubricVerdict`), `code/tests/helpers.py` (add `DRAFT_REPLY`, `PASS_REPLY`, `FAIL_REPLY`, and `PromptRecorder` with `raise_error = True`), `code/tests/test_news_loop.py` (`base_state` and the two invalid tests).
3. **Reference:** `code/app/agents/news_loop.py:12-53`, `code/app/finance/schemas.py:46-59`, `code/tests/helpers.py:30-43` and `:61-77`, `code/tests/test_news_loop.py:9-17`, `:51-57`, `:60-68`.
4. **Concepts to look up:** partial state updates (returning only the changed keys), `RubricVerdict.passed` as a `@property`, the placeholder pattern, `langchain_core.callbacks.BaseCallbackHandler` and its `raise_error` attribute, `on_chat_model_start`.
5. **Concept questions before coding:**
   - Why does a LangGraph node return only the keys it changed?
   - Why is an unparsed writer reply replaced by a placeholder, and why must the placeholder never pass?
   - Why is `passed` all three checks, and not a score?

   <details><summary>Answer key (tutor only)</summary>
   A partial update merges into the state, so untouched keys stay as they were. The placeholder keeps the loop going with a readable message, and `evaluate_news` fails it without a model call, so no model call is wasted judging nothing. A single boolean check per rubric line is auditable; a score hides which check failed.
   </details>

6. **Pseudocode:**
   1. `NO_DRAFT` is a constant string. `MAX_NEWS_ROUNDS = 3` is a module constant.
   2. `write_news(state, *, llm)`: round number is the stored count plus one. Previous bullets come from the state. Build the writer prompt from the news, the formatted ratios, the previous bullets and the feedback. Call `ask_json` with `NewsDraft`. On `InvalidReply`, use `[NO_DRAFT]`. Return the draft and the new round count.
   3. `_failed(feedback)`: a `RubricVerdict` with all three checks false.
   4. `evaluate_news(state, *, llm)`: if the draft is the placeholder, use `_failed`, with no model call. Otherwise build the evaluator prompt and call `ask_json` with `RubricVerdict`; on `InvalidReply`, use `_failed`. Return `news_passed` and `news_feedback`. If the verdict failed and the round equals the maximum, add the warning `news digest not verified after 3 rounds; last draft kept`.
   5. `NewsDraft` (bullets, 1 to 5 strings). `RubricVerdict` (three booleans, `feedback` with a default of empty, and `passed` as the AND of the three).
   6. `helpers.py`: add the three reply constants. Add `PromptRecorder` as a `BaseCallbackHandler` that records each chat-model prompt and has `raise_error = True`. Add `count_prefix(prefix)`.

7. **Learner writes:** the functions in `news_loop.py`, the two schemas, the helper constants and recorder, the `base_state` helper and the two invalid tests.

8. **Review checklist (tutor):**
   - `write_news` increments the round by exactly one.
   - The placeholder is checked by equality in `evaluate_news` before any model call.
   - `passed` is the AND of three booleans and is a property, not a stored field.
   - The warning text matches the one the test searches for: `not verified after 3 rounds`.
   - `evaluate_news` returns only the keys it changes.
   - `PromptRecorder` sets `raise_error = True`, so a bug in it fails the test.

9. **Common mistakes:**
   - Returning the whole state from a node. Spot a return of `state` with additions.
   - Using `or` in `passed`, so one true check passes the draft. Spot `or` in the property.
   - Calling the evaluator on the placeholder. Spot the evaluator prompt being built before the placeholder check.

10. **Verify:** from `code/`, run `python -m pytest tests/test_news_loop.py -q -k invalid`. It should show `2 passed`.

11. **Known reference issues:**
    - `code/README.md:96`: confirm that `GenericFakeChatModel` accepts `callbacks=` and that `BaseCallbackHandler` honours `raise_error` (`code/tests/helpers.py`). If the recorder does not raise, a broken count could pass silently.
    - `code/README.md:124-126` (Review pass): the placeholder path in `evaluate_news` was added in review and is untested by a live run. The test in this stage covers it offline.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. What does a placeholder protect against? Points: a silent pass; a wasted evaluator call.
    2. Why does `passed` need all three booleans? Points: each check is separately testable; a partial pass is not a pass.
    3. Why use a recorder with `raise_error = True`? Points: a bug in test instrumentation must fail the test, not be logged and skipped.
    </details>

13. **Done when:** `-k invalid` shows `2 passed` and the learner can explain the placeholder path without notes.

### Stage 5.2: Loop routing and the round bound

1. **Goal:** the loop returns to the writer only while the draft fails and rounds remain, and stops at round three with the last draft kept.
2. **Files the learner creates or edits:** `code/app/agents/news_loop.py` (`route_after_eval`), `code/tests/test_news_loop.py` (`run_loop_like_the_graph`, the stop-at-three test, the early-pass test, the route test).
3. **Reference:** `code/app/agents/news_loop.py:56-60`, `code/tests/test_news_loop.py:20-48`, `code/tests/test_news_loop.py:71-74`.
4. **Concepts to look up:** `typing.Literal` as a return type, conditional edges (`add_conditional_edges`), `dict.get` with a default, a loop guard in a test.
5. **Concept questions before coding:**
   - Why does the route read `news_round` and not count loops itself?
   - What goes wrong if the bound is `>` instead of `>=`?
   - Why does the test helper have a guard?

   <details><summary>Answer key (tutor only)</summary>
   The round count is state, so the route and the test read the same number. With `>` the writer gets a fourth round. The guard makes a bug in the loop fail the test with a clear message instead of hanging the run.
   </details>

6. **Pseudocode:**
   1. `route_after_eval(state)`: if `news_passed` is true, or `news_round` is at least `MAX_NEWS_ROUNDS`, return `bull_analyst`. Otherwise return `write_news`.
   2. Tests: the helper repeats writer then evaluator, checks the route after each pass, and stops with an assertion if it runs past the guard. The stop-at-three test checks the writer count is 3. The early-pass test checks the writer count is 1.

7. **Learner writes:** `route_after_eval`, and the loop helper and the three loop tests in `test_news_loop.py`.

8. **Review checklist (tutor):**
   - The bound uses `MAX_NEWS_ROUNDS`, not a literal 3.
   - The route uses `>=`.
   - The route uses `.get` with defaults, so a missing key does not crash.
   - The helper has a finite guard (`MAX_NEWS_ROUNDS + 2`).
   - The return type is `Literal["write_news", "bull_analyst"]`, matching the path list in `graph.py:114`.

9. **Common mistakes:**
   - `>` instead of `>=`. Spot the comparison: the writer count becomes 4.
   - Hard-coding 3 in two places. Spot a literal in the route or the warning.
   - Returning a misspelt node name. Spot a string that is not in the `add_conditional_edges` list.

10. **Verify:** from `code/`, run `python -m pytest tests/test_news_loop.py -q`. It should show `5 passed`.

11. **Known reference issues:** `code/app/graph.py:114` passes the path list to `add_conditional_edges`. The reference's Verify list says to confirm that the argument is accepted. Check it in Stage 6.3.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Where does the loop stop, and what is kept? Points: at round three, with the last draft and a warning.
    2. Why is the routing function separate from the node? Points: a pure function is easy to test; the graph wires it.
    3. What does the test guard protect against? Points: a hang or an endless loop in a test run.
    </details>

13. **Done when:** `test_news_loop.py` shows `5 passed`.

**Phase 5 end**

- **Evidence Ledger prompt:** under *Ran & Passed*, `5 passed`. Under *Read statically*: the placeholder path in `evaluate_news`. Under *Untested*: the graph-level test that the loop writes exactly three drafts (after Stage 6.3), and whether a live evaluator ever passes.
- **Four senior interview questions:**

  1. How do you stop an evaluator-optimizer loop from running forever, and what do you return when it never passes? Hint: a round counter in state, a hard limit, and a warning path with the last draft kept (DESIGN section 13, question 2).

     <details><summary>Answer hint</summary>Counter in state, `>=` bound, warning, last draft kept. Name the trade-off: the last draft is not always the best.</details>

  2. Why does the verdict pass only when all three checks are true? Hint: each check is testable on its own; a score hides the failing check.

     <details><summary>Answer hint</summary>An AND of named checks gives an auditable reason for every failure.</details>

  3. Why keep the last draft and not the best one? Hint: the code does not store a score per round.

     <details><summary>Answer hint</summary>Simplicity. A better design stores each round's verdict and keeps the best scoring draft; name that as the next step.</details>

  4. What happens if the evaluator model is wrong? Hint: an invalid reply fails the round; a lenient judge still passes bad drafts; number checks belong in code (DESIGN section 10 live rows).

     <details><summary>Answer hint</summary>The rubric is only as good as the judge. Measure it in a live eval against labelled drafts.</details>

---

## Phase 6: Three-agent trade call (extra)

Delivers: Python thresholds for the stance, the ratio lookup loop with a step limit, and the bull, bear and PM nodes, plus the full graph wiring. Done when: `test_decision.py` (9 tests), `test_ratio_lookup.py` (4 tests), `test_trade_call.py` (3 tests) and `test_graph.py` (4 tests) pass.

### Stage 6.1: Threshold table and stance rules

1. **Goal:** `stance_from_ratios` returns BUY, HOLD or SELL from the latest-year ratios, and all eight fixture cases pass, including each boundary.
2. **Files the learner creates or edits:** `code/app/finance/decision.py`, `code/tests/test_decision.py`, `code/tests/fixtures/stance_cases.json` (copy from Phase 0 if not already there).
3. **Reference:** `code/app/finance/decision.py:7-38` (THRESHOLDS at 7-14, the function at 17-38, SELL checks at 25-30, BUY checks at 31-37), `code/tests/test_decision.py:13-24`, `code/tests/fixtures/stance_cases.json:2-9`, `docs/adr/ADR-003-stance-from-python-thresholds.md:13-14`.
4. **Concepts to look up:** `Decimal` comparison operators, `dict[str, Decimal]`, `typing.Literal` (imported `Stance` from `schemas.py`), `pytest.mark.parametrize` with `ids=`.
5. **Concept questions before coding:**
   - Which tests are strict and which are inclusive, and why?
   - Why check SELL before BUY?
   - Why is a threshold table data and not a prompt?

   <details><summary>Answer key (tutor only)</summary>
   Sell tests are strict: a value exactly on a sell line is not a sell. Buy tests are inclusive: exactly on a buy line is a buy (DESIGN section 9). SELL comes first so a company that trips a red flag is never called BUY. A table is auditable and testable; a prompt is neither.
   </details>

6. **Pseudocode:**
   1. `THRESHOLDS`: a dict of `Decimal` values named `roe_buy_min`, `gross_margin_buy_min`, `debt_to_equity_buy_max`, `current_ratio_buy_min`, `debt_to_equity_sell_above`, `current_ratio_sell_below`.
   2. `stance_from_ratios(ratios)`: if ROE is below zero, or debt to equity is above the sell line, or the current ratio is below the sell line, return `SELL`.
   3. If ROE is at least its buy minimum, and gross margin is at least its minimum, and debt to equity is at most its maximum, and the current ratio is at least its minimum, return `BUY`.
   4. Otherwise return `HOLD`.
   5. Tests: parametrise over the cases with their names as ids, and add one test that the fixture company's FY2025 ratios give `HOLD`.

7. **Learner writes:** `decision.py` and `test_decision.py`. Copy `stance_cases.json` if it is not there yet.

8. **Review checklist (tutor):**
   - Sell checks use `<` and `>`. Buy checks use `>=` and `<=`.
   - The sell block comes before the buy block.
   - Every threshold is a `Decimal` built from a string. Spot a float or a bare number.
   - The function takes `dict[str, Decimal]` and does not read the model's text.
   - All eight parametrised cases plus the fixture test are present (nine tests).

9. **Common mistakes:**
   - Using `>` in a buy check. Spot the boundary case `boundary_buy_all_exact` failing.
   - Comparing a `Decimal` with a string. Spot `ratios["roe"] < "0"`, which raises `TypeError`.
   - Putting the buy block first. Spot a company that trips both gates being called BUY.

10. **Verify:** from `code/`, run `python -m pytest tests/test_decision.py -q`. It should show `9 passed`.

11. **Known reference issues:** ADR-003 and DESIGN D9 are consistent with the code. The Review pass note (`code/README.md:130`) says the ADR was corrected to state the rules; no further change is needed.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. What is the stance for a debt to equity of exactly 1.5? Points: HOLD; the sell test is strict.
    2. Why does the stance ignore the bull and bear text? Points: the stance comes from numbers only (ADR-003).
    3. What does the fixture company's FY2025 stance tell you? Points: HOLD, because the current ratio 1.1 is below the 1.2 buy bar.
    </details>

13. **Done when:** `test_decision.py` shows `9 passed`.

### Stage 6.2: Ratio lookup loop

1. **Goal:** the model asks for one ratio at a time as JSON, Python runs the retriever, the loop stops on `finish` or after three steps, and an unknown ratio becomes an observation.
2. **Files the learner creates or edits:** `code/app/agents/ratio_lookup.py`, `code/app/finance/schemas.py` (add `ToolAction`), `code/tests/test_ratio_lookup.py`.
3. **Reference:** `code/app/agents/ratio_lookup.py:16-39`, `code/app/finance/schemas.py:62-67`, `code/app/finance/prompts.py:59-70` (Phase 1), `code/tests/test_ratio_lookup.py:10-46`, `code/tests/helpers.py:13-14` (the `LOOKUP_REPLY` and `FINISH_REPLY` constants).
4. **Concepts to look up:** `for _ in range(MAX_TOOL_STEPS)`, `BaseTool.invoke` with a dict, `KeyError.args[0]`, `Literal["get_ratio", "finish"]`, `ask_json` reuse.
5. **Concept questions before coding:**
   - Why does the model never pick a value?
   - Why does a bad name become an observation and not a crash?
   - What counts as a step: the lookup, the finish, or both?

   <details><summary>Answer key (tutor only)</summary>
   The model names a ratio and a year, and Python returns the value (ADR-001, D11). A bad name is information the model can use to correct itself; a crash ends the run. Every call to the model counts, including the finish call. The cap is on model calls, so the loop costs at most three calls.
   </details>

6. **Pseudocode:**
   1. `ratio_lookups(state, *, llm)`: build the tool from `state["ratios"]`. Set `observations` to an empty list.
   2. Loop `MAX_TOOL_STEPS` times: call `ask_json` with `ToolAction` and `ratio_step_prompt(ratios, observations)`. On `InvalidReply`, return the lookups so far and a warning starting `ratio lookups stopped`.
   3. If the action is `finish`, return the lookups so far.
   4. Otherwise run the tool with a dict of `name` and `year`, and append its observation.
   5. After the loop, return the lookups and the warning `ratio lookups stopped after 3 steps`.
   6. `_run_tool(tool, action)`: call the tool. On `KeyError`, return `error: <message>`. On success, return `<name> <year> = <value>`.

7. **Learner writes:** the `ToolAction` schema, `ratio_lookups` and `_run_tool`, and the four tests.

8. **Review checklist (tutor):**
   - The tool is built from `state["ratios"]`, not from the model's reply.
   - The loop uses `MAX_TOOL_STEPS`, not a literal.
   - The step-limit path returns a warning with the exact text the test expects.
   - `_run_tool` catches `KeyError` only.
   - The observation format is `name year = value`, with a space on each side of `=`.
   - `tool.invoke` receives a dict with `name` and `year`.

9. **Common mistakes:**
   - Returning from the step-limit path with no warning. Spot the final `return` missing `warnings`.
   - Catching `Exception` in `_run_tool`. Spot a broad except that hides the retriever's real errors.
   - Calling `tool.invoke(name, year)` with positional arguments. Spot it.

10. **Verify:** from `code/`, run `python -m pytest tests/test_ratio_lookup.py -q`. It should show `4 passed`.

11. **Known reference issues:**
    - `code/README.md:99` (Verify on first install): `tool.invoke` must re-raise `KeyError` unchanged. If it wraps the error, `_run_tool` never sees it, and the unknown-ratio test fails with a different exception.
    - `code/README.md:124-126` (Review pass): this loop was added in review, and the model call count changed from 6 to 8 in the happy path. It is untested on a live model.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why is an unknown year an observation and not a crash? Points: the model can correct it on the next step.
    2. What does the step limit bound, and what is its cost? Points: model calls per run; three at most.
    3. Why does the observation text include the value? Points: the model sees the result it asked for; the value still comes from the tool.
    </details>

13. **Done when:** `test_ratio_lookup.py` shows `4 passed`.

### Stage 6.3: Bull, bear and PM nodes, and graph wiring

1. **Goal:** the bull and bear analysts write text, the PM sets the stance from Python and writes the rationale, and `build_graph` wires every node and edge, so the graph tests can run.
2. **Files the learner creates or edits:** `code/app/agents/trade_call.py`, `code/app/finance/schemas.py` (add `PMNotes` and `TradeCall`), `code/app/graph.py` (add the agent imports and `build_graph`), `code/tests/test_trade_call.py`. Then run `code/tests/test_graph.py`.
3. **Reference:** `code/app/agents/trade_call.py:13-46`, `code/app/finance/schemas.py:70-80`, `code/app/graph.py:63-119` (`build_graph`, inner nodes at 70-95, nodes at 97-106, edges at 108-118), `code/tests/test_trade_call.py:9-38`, `code/tests/test_graph.py:26-87`, `code/tests/helpers.py:56-58` (`happy_path_replies`).
4. **Concepts to look up:** `StateGraph`, `add_node`, `add_edge`, `add_conditional_edges` (with a path list), `START`, `END`, `compile()`, `TradeCall.model_dump()`, keyword-only arguments in `build_graph(*, llm, market, store, data_dir)`.
5. **Concept questions before coding:**
   - How does the PM's stance get into `TradeCall` without coming from the model?
   - Why does `build_graph` wrap each node in a named inner function and not a lambda?
   - What does the conditional edge's path list protect against?

   <details><summary>Answer key (tutor only)</summary>
   `PMNotes` has no `stance` field, and the code passes `stance=` from `stance_from_ratios` explicitly. Named functions give a traceback that names the failing step (`graph.py:68-95`). The path list tells LangGraph every target a route can return, so a typo fails at build time.
   </details>

6. **Pseudocode:**
   1. `_facts(state)`: one text block with the formatted ratios, the lookups, the summary, and the news bullets.
   2. `bull_analyst` and `bear_analyst`: `ask_text` with `analyst_prompt("bull" or "bear", facts)`. Return the case as a partial update.
   3. `portfolio_manager(state, *, llm)`: take the latest year, convert its ratios to `Decimal`, call `stance_from_ratios`. Build `pm_prompt` with the stance, the formatted ratios, both cases and the recalled notes. Call `ask_json` with `PMNotes`. On success, build `TradeCall` with the Python stance and the model's rationale and key risk. On `InvalidReply`, build `TradeCall` with the stance, a placeholder rationale, and a warning starting `PM rationale skipped`.
   4. `build_graph(*, llm, market, store, data_dir)`: define inner named functions that call each node with its dependencies. Add the ten nodes by name. Add the straight edges from `START` through load, compute, lookups, summary, news, then the conditional edge from news with the path list `["write_news", "bull_analyst"]`. Then bull, bear, PM, memory, `END`. Return `compile()`.

7. **Learner writes:** `PMNotes` and `TradeCall` in `schemas.py`, the three agent functions, `build_graph` in `graph.py` with the agent imports, and the three trade-call tests. Then run the graph tests.

8. **Review checklist (tutor):**
   - `TradeCall` takes its stance from `stance_from_ratios`, and no code path copies a stance from the model's JSON.
   - `PMNotes` has no `stance` field, and the code never builds `TradeCall(**raw_json)`.
   - The edges match DESIGN section 5: start, load, compute, lookups, summary, news, conditional news loop, bull, bear, PM, memory, end.
   - Each node is a named function. Spot a `lambda`.
   - The conditional edge's path list is `["write_news", "bull_analyst"]`.
   - `build_graph` returns the compiled graph and takes keyword-only arguments.

9. **Common mistakes:**
   - `TradeCall(**notes_json)`, so the model's stance overrides Python. Spot the unpacking of model output.
   - Forgetting the edge from bear to PM, so the PM node never runs. Spot the missing `add_edge`.
   - Writing the PM's ratios in the wrong year (the first year, not the latest). Spot `min(...)` or a fixed year label.

10. **Verify:** from `code/`, run `python -m pytest tests/test_trade_call.py tests/test_graph.py -q`. It should show `7 passed`. This is the first run of the four graph tests, including the episodic isolation test deferred from Phase 3. Then run `python -m pytest -q` for the whole offline suite. The `test_market.py` load-company test is still to come (Stage 7.1), so expect that file to be incomplete.

11. **Known reference issues:**
    - `code/README.md:100` (Verify on first install): `langgraph.graph` exports `START`, `END` and `StateGraph`, and `add_conditional_edges` takes a path list. Check these at first import.
    - `code/tests/test_graph.py:79-87`: the missing-user test assumes LangGraph re-raises the `ValueError` unchanged. Check it on the first run.
    - `code/tests/test_graph.py:50-66` (news loop in the graph): the test expects exactly three writer calls. The reference's happy-path count went from 6 to 8 calls in review (`code/README.md:124`). If the count is off, check the route before the recorder.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. How do you prove the PM cannot change the stance? Points: `test_python_stance_overrides_the_stance_the_model_names` gives the model a SELL reply, and the output is HOLD.
    2. Why does the trade call's graph run the bull before the bear? Points: a simple order in Part 1; parallel fan-out is a stretch phase (DESIGN section 5 note).
    3. What would a missing edge look like in a test? Points: a node that never runs, so the assertion on the recorder count fails.
    </details>

13. **Done when:** `test_trade_call.py` and `test_graph.py` show `7 passed` together, and the learner can trace the graph edges from memory.

**Phase 6 end**

- **Evidence Ledger prompt:** under *Ran & Passed*: `9 passed`, `4 passed`, `7 passed`. Under *Read statically*: the graph edges against DESIGN section 5. Under *Untested*: whether the live model's rationale quotes the numbers correctly (DESIGN section 10, live row).
- **Four senior interview questions:**

  1. Why does the stance come from Python and not from the model? Hint: auditability, repeatability, and the same input giving the same call. What happens to a review when the model changes? (DESIGN section 13, question 1.)

     <details><summary>Answer hint</summary>Same ratios, same call, every time. A model upgrade cannot silently change the stance; the threshold table changes only by a reviewed edit.</details>

  2. How do you prove the PM cannot override the stance? Hint: a test that scripts a wrong stance and asserts the output.

     <details><summary>Answer hint</summary>`test_python_stance_overrides_the_stance_the_model_names`. The model names SELL; the output is HOLD.</details>

  3. Why cap the ratio lookup at three steps, even though the model returns JSON? Hint: runaway loops cost money and time; DESIGN section 9 "never finishes".

     <details><summary>Answer hint</summary>A bounded loop has a known cost. The warning tells the reader the answer may be incomplete.</details>

  4. Which hand-off between agents would you replace with structured data first, and why? Hint: bull and bear write plain text; the PM reads it.

     <details><summary>Answer hint</summary>Hand-offs that carry facts should be structured (the ratio lookups already are); prose stays for the rationale only. Name the trade-off in the answer.</details>

---

## Phase 7: Market failures and offline evals (extra)

Delivers: the yfinance adapter (never called in tests), the failure-to-warning path, the memo with its disclaimer, the CLI, and the offline eval table. Done when: `test_market.py` (3 tests) passes; `python -m app.evals` prints 100% on both rows; the CLI prints the memo once the learner's own `.env` is set.

### Stage 7.1: Market adapter and the failure path

1. **Goal:** a yfinance adapter converts any failure into `MarketDataError`, and the graph turns that error into a warning, so the run continues.
2. **Files the learner creates or edits:** `code/app/market/yfinance_source.py`, `code/tests/test_market.py` (add the `load_company` import and the failure test).
3. **Reference:** `code/app/market/yfinance_source.py:1-33` (`latest_price` at 16-33, the try block at 17-22, the empty check at 23-24, the quantize at 29), `code/app/market/base.py:14-19` (`PriceQuote`), `code/app/graph.py:35-38` (the price block in `load_company`), `code/tests/test_market.py:8`, `:15-19`, `:33-43`.
4. **Concepts to look up:** `raise ... from exc`, `except Exception`, `import yfinance` inside a function, `history.empty`, `history.iloc[-1]`, `history.index[-1].date()`, `Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)`.
5. **Concept questions before coding:**
   - Why import `yfinance` inside the method and not at the top of the module?
   - Why `raise ... from exc` and not a bare `raise`?
   - Why `Decimal(str(float))` and not `Decimal(float)`?

   <details><summary>Answer key (tutor only)</summary>
   The package imports without `yfinance` installed, and tests never touch the adapter. `from exc` keeps the original traceback chained for debugging. `str()` keeps the digits the feed printed; `Decimal(float)` keeps the binary artifact (`0.1` becomes a long tail of digits).
   </details>

6. **Pseudocode:**
   1. `YFinanceSource(currency="USD")`: store the currency. Comment that the caller sets it.
   2. `latest_price(ticker)`: inside a try block, import `yfinance` and fetch five days of history. On any exception, raise `MarketDataError` with a message naming the ticker, chained from the original.
   3. If the history is empty, raise `MarketDataError`.
   4. Take the last row's close. Return a `PriceQuote` with the ticker, the price as `Decimal(str(close))` quantized to four places, the currency, the last index date as a `date`, and `source="yfinance"`.
   5. `test_market.py`: add `from app.graph import load_company` at the top. Add the `BrokenSource` class and the failure test. The failure test calls `load_company` and expects a `None` price and the warning text.

7. **Learner writes:** the adapter, the import and the failure test. Then re-run the graph tests to check the import.

8. **Review checklist (tutor):**
   - The adapter raises only `MarketDataError`. Spot a bare yfinance exception that leaks out.
   - The `yfinance` import is inside the method.
   - `as_of` uses `.date()`. A `Timestamp` would fail `PriceQuote` validation.
   - `source` is `"yfinance"`, matching the `Literal` in `base.py`.
   - `load_company` catches only `MarketDataError` (`graph.py:37`).
   - The failure test asserts the exact warning text.

9. **Common mistakes:**
   - A bare `except:` in the adapter. Spot the clause with no exception type.
   - `Decimal(last["Close"])` with a numpy float, which keeps binary digits. Spot a `Decimal(` call on a feed value.
   - Forgetting `.date()`. Spot an `as_of` that passes a `Timestamp`.

10. **Verify:** from `code/`, run `python -m pytest tests/test_market.py -q`. It should show `3 passed`. Then run `python -c "import app.market.yfinance_source"`. It should finish with no error and no network call.

11. **Known reference issues:**
    - The yfinance adapter has no offline test. It is read statically only (`code/README.md:113`, `:138`).
    - `code/app/market/yfinance_source.py:23-29`: the `history.index[-1].date()` call assumes the index holds dates or timestamps. This is a reader's check, not in the reference's verify list. Confirm it on the first live price call.
    - `code/README.md:124-126` (Review pass): the price path was changed from `float` rounding to `Decimal(str(...))`. This is untested.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Why does a market failure not stop the run? Points: DESIGN section 9; the memo shows the warning; the trade call does not use the price.
    2. Why is the adapter behind a port? Points: yfinance is unofficial and rate-limited; the stub keeps tests offline.
    3. What does `raise ... from exc` keep? Points: the original exception in the traceback chain.
    </details>

13. **Done when:** `test_market.py` shows `3 passed` and the learner can explain why the adapter's import is lazy.

### Stage 7.2: Memo, CLI and offline evals

1. **Goal:** the memo is built in code with the disclaimer appended by code, the CLI runs the graph from the command line, and `python -m app.evals` prints an offline table and exits non-zero on any failure.
2. **Files the learner creates or edits:** `code/app/memo.py`, `code/app/cli.py`, `code/app/evals.py`.
3. **Reference:** `code/app/memo.py:5` (DISCLAIMER), `code/app/memo.py:8-33` (`build_memo`), `code/app/cli.py:16` (DEFAULT_DATA_DIR), `code/app/cli.py:19-35` (`main`), `code/app/cli.py:27-32` (graph build), `code/app/evals.py:15` (DATA_DIR), `code/app/evals.py:22-26` (ratio check), `code/app/evals.py:29-35` (stance check), `code/app/evals.py:38-48` (`main`).
4. **Concepts to look up:** `argparse.ArgumentParser` with `required=True`, `Path(__file__).resolve().parents[1]`, `print`, `raise SystemExit(main())`, `sum()` over booleans, `dict.get` with defaults.
5. **Concept questions before coding:**
   - Why is the disclaimer appended by code and not written by the model?
   - Why does `evals` return a non-zero exit code on any failure?
   - Why does the CLI use the in-memory store, and what does the learner lose by that?

   <details><summary>Answer key (tutor only)</summary>
   A model can omit or rewrite a disclaimer; code cannot. A non-zero exit makes the eval usable as a gate in a script or CI. The in-memory store loses notes at exit, so a second CLI run does not recall the first (ADR-002).
   </details>

6. **Pseudocode:**
   1. `memo.py`: define `DISCLAIMER` as one sentence naming the fictional company and stating it is not investment advice. `build_memo(state)`: build lines in this order: title, stance, rationale, key risk, the price line when present, ratios by year, call summary points and guidance, news digest, bull case, bear case, warnings when any, then the disclaimer. Use `.get` with defaults for every key.
   2. `cli.py`: `main(argv)`: parse `--user-id` (required), `--ticker` (default `BHLX`), `--data-dir`, `--max-tokens`. Build the graph with `get_llm(max_tokens=...)`, the stub market, the in-memory store and the data dir. Invoke with the ticker and the config's `user_id`. Print the memo. Return 0.
   3. `evals.py`: `ratio_check(data_dir)` returns passed and total for each year and ratio pair from `expected_ratios.json`, compared as `Decimal`. `stance_check` returns passed and total over the stance cases. `main()` prints a header and one row per check, and returns 1 if any row is not full.

7. **Learner writes:** the three files. The CLI and the memo are the only places the disclaimer and the LLM settings are used.

8. **Review checklist (tutor):**
   - `DISCLAIMER` is appended by `build_memo`, and the model never writes it.
   - `build_memo` uses `.get` for every key, so a partial state prints `n/a` and does not crash.
   - `main` in `cli.py` takes `argv` as an optional list, and returns an int.
   - `user_id` is passed only through the config dict (`cli.py:33`), not as a state key.
   - `evals.py` compares `Decimal` values, not strings, and returns 1 on any failing row.
   - No env value is printed anywhere.

9. **Common mistakes:**
   - Putting the disclaimer in the prompt only. Spot a memo with no disclaimer line.
   - Passing `user_id` as a state key. Spot `{"ticker": ..., "user_id": ...}` in `invoke`.
   - Printing `os.environ` or a settings value for debugging. Spot any print of a secret.

10. **Verify:** from `code/`, run `python -m app.evals`. It should print a header and two rows, `ratio maths (exact Decimal)` at 8 of 8 and `stance rules (threshold cases)` at 8 of 8, and exit with code 0. Live step (optional, costs money, your own `.env`): run `python -m app.cli --user-id user-asha --ticker BHLX`. The memo ends with the disclaimer. Never paste a value from `.env` into chat.

11. **Known reference issues:**
    - `code/app/cli.py:24` sets `--max-tokens` to 400, and `cli.py:28` passes that one value to a single LLM that every node uses (`graph.py:63`). DESIGN section 11 expects about 0.6k output tokens for the summary, so a long summary can truncate. Truncated JSON fails validation, and the run prints `summary skipped`. Name this in your own README and fix it in your version (for example, one LLM per node). Do not edit the reference.
    - `code/app/memo.py:5`: the disclaimer text says "fictional data (Blue Harbor Logistics Ltd)". Keep it as is.
    - DESIGN section 2 (cost row) says `max_tokens` is set per node. The code does not do that. This is the same issue as above.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. What does `python -m app.evals` check that the test suite does not? Points: it prints a reportable table of the same checks; tests are pass or fail.
    2. Why does the memo show warnings? Points: the reader sees what was dropped or skipped.
    3. What is the difference between a missing price and a missing summary in the memo? Points: a price warning is in the warnings list; a missing summary shows an empty section plus a warning.
    </details>

13. **Done when:** `python -m app.evals` exits 0 with both rows at 8 of 8, and the learner has written the `max_tokens` issue in their own README.

**Phase 7 end**

- **Evidence Ledger prompt:** under *Ran & Passed*: `3 passed` (market) and the eval table with 8 of 8 and 8 of 8. Under *Read statically*: the adapter. Under *Untested*: the live CLI run, the live summary quality, and the yfinance adapter.
- **Four senior interview questions:**

  1. Your market data source is unofficial and rate-limited. How do you keep tests and demos reliable? Hint: an adapter port, a stub implementation, and a clear failure path with a warning (DESIGN section 13, question 3).

     <details><summary>Answer hint</summary>Port plus stub for tests; adapter for live; a typed error that becomes a warning. The run never depends on the source being up.</details>

  2. Why is the eval a command and not only a test? Hint: a table people can read and compare across runs; tests are pass or fail.

     <details><summary>Answer hint</summary>The table gives the rate, not just pass or fail, and a non-zero exit makes it usable as a gate.</details>

  3. What is graceful degradation here, and where is it tested? Hint: `MarketDataError` to warning; `test_source_failure_becomes_a_warning_and_the_run_continues`.

     <details><summary>Answer hint</summary>A failure in one input lowers the output's quality and says so. The test proves the run continues and the warning is recorded.</details>

  4. Where would a live eval fit, and what would it measure? Hint: DESIGN section 10: rubric passes on 2 of 3 calls; rationale numbers match the ratio set.

     <details><summary>Answer hint</summary>A separate command outside the offline suite, run on fixed fictional calls, with a stated target and a recorded result. It is not run in CI.</details>

---

## Phase 8: Ship and retro

Delivers: a clean-checkout run, a learner README, linked ADRs, and an evidence ledger. Done when: `pytest` runs green offline on a clean checkout, the README steps reproduce the CLI output, every ADR is referenced in DESIGN.md, and the ledger lists what is *Ran & Passed*, *Read statically* and *Untested*.

### Stage 8.1: Clean-checkout run

1. **Goal:** the whole offline suite runs green in a fresh environment, and the learner records the exact commands and counts.
2. **Files the learner creates or edits:** none new. The learner runs commands and fixes any failures in their own code.
3. **Reference:** `code/README.md:42-59` (setup and offline tests), `code/README.md:92-100` (Verify on first install), `code/README.md:118-138` (Review pass and open issues).
4. **Concepts to look up:** `python -m venv`, `pip install -r requirements.txt`, `python -m pytest` exit code, `--collect-only`, a clean copy without `.venv` or `__pycache__`.
5. **Concept questions before coding:**
   - Why run the suite in a fresh environment and not the one you have been using?
   - What does a test that passes only because of a leftover `.env` prove?
   - Why read the Verify-on-first-install list before trusting the docs?

   <details><summary>Answer key (tutor only)</summary>
   A fresh environment catches missing dependencies and hidden state. A test that depends on `.env` is not offline. The reference's Verify list names the API shapes that were written from memory, so those are the first places a clean run can fail.
   </details>

6. **Pseudocode:**
   1. Create a new virtual environment in `code/` and activate it.
   2. Install from `requirements.txt`.
   3. Run the full pytest suite and record the summary line.
   4. Run `python -m app.evals` and record the table.
   5. Work through the five Verify-on-first-install items. For each, note the result and where you checked it.
   6. Fix any failure in your own code, then re-run the whole suite.

7. **Learner writes:** a short run log in your own README (stage 8.2). No code change is expected unless a test fails.

8. **Review checklist (tutor):**
   - The learner's suite count matches the expected total of 57 tests when `test_market.py` is complete.
   - The learner names the environment (Python version, OS) with the result.
   - Each of the five Verify items has a recorded result.
   - Any failure has a root cause written down, not only a fix.
   - The learner did not copy the `.env` file into the clean checkout.

9. **Common mistakes:**
   - Running the suite in the old virtual environment and calling it clean. Spot a run with no fresh `venv` step.
   - Recording "all tests pass" with no count. Spot a claim without the `passed` line.
   - Editing a reference fixture to fix a failing test. Spot a changed value in `tests/fixtures/`.

10. **Verify:** from `code/` in a new venv, run `python -m pytest -q`. The last line should read `57 passed`, with no skipped or errored tests. Then run `python -m app.evals` and confirm the two rows are 8 of 8.

11. **Known reference issues:** all five items under `code/README.md:94-98` (Verify on first install) are unconfirmed. The reviewer read them statically, and nothing was run. Each is listed in the stage that uses it: `ChatAnthropic` in Stage 0.1, `BaseTool` and `KeyError` in Stage 2.2, the callback and recorder in Stage 4.2 and 5.1, and `START`, `END` and the path list in Stage 6.3.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. What is the expected test total, and how do you count it? Points: 57 across the thirteen test files; each parametrised case counts as one.
    2. Why is a clean checkout a stronger proof than a warm one? Points: no leftover state, no hidden `.env`, no cached packages.
    3. Which of the Verify items would cause the most damage if wrong? Points: the tool's `KeyError` (the loop would crash on an unknown ratio) and the `ChatAnthropic` names (no model would be built).
    </details>

13. **Done when:** the clean run shows `57 passed` and the learner has a recorded result for all five Verify items.

### Stage 8.2: Learner README, linked ADRs and the evidence ledger

1. **Goal:** the learner's own README describes setup, the offline tests, the live run by variable names only, and the limits. DESIGN.md links ADR-001, ADR-002 and ADR-003. The evidence ledger is written.
2. **Files the learner creates or edits:** `code/README.md` (learner's own), `docs/DESIGN.md` (add links to the three ADRs), `docs/adr/ADR-001` to `ADR-003` (learner's own words, if not already written).
3. **Reference:** `code/README.md:1-40` (layout), `code/README.md:42-59` (setup and offline tests), `code/README.md:75-90` (live run, names only), `code/README.md:102-116` (decisions, not tested here), `docs/DESIGN.md:97-118` (components), `docs/adr/ADR-002-episodic-store-interface.md:13-14`, `docs/adr/ADR-003-stance-from-python-thresholds.md:13-14`.
4. **Concepts to look up:** the README as a reviewer document, an evidence ledger (*Ran & Passed*, *Read statically*, *Untested*), ADR structure (Status, Context, Options, Decision, Consequences), `grep -n "ADR-00" docs/DESIGN.md` as a check.
5. **Concept questions before coding:**
   - Which claim in your README is *Untested*, and how do you say so?
   - Why link the ADRs from the design doc and not only from the README?
   - What must a README never contain, even in a sample command?

   <details><summary>Answer key (tutor only)</summary>
   Any live quality claim, the yfinance path, the Postgres store, and restart behaviour are untested. Say so next to the claim. The design doc is where a reviewer looks for decisions, so the ADRs are linked there. Never put secret values, or a real key name with a value, in a README (AGENTS.md, secrets rule).
   </details>

6. **Pseudocode:**
   1. Write the README sections: what it does (the six steps and the memo), layout, setup, offline tests (with the recorded `passed` line), live run (variable names only, with the rule to never commit `.env`), decisions (links to the three ADRs), not tested here (live quality, yfinance, UI, Postgres, restart), and the `max_tokens` issue from Stage 7.2.
   2. Add a line in `DESIGN.md` that links each ADR at the decision row it supports.
   3. Write the evidence ledger in the README as three short lists.
   4. Check with a search that the three ADR names appear in `DESIGN.md`, and that no `.env` value appears in any markdown file.

7. **Learner writes:** the README, the three links in `DESIGN.md`, and the ledger.

8. **Review checklist (tutor):**
   - The live-run section names the three variables and says never to commit `.env`. It contains no value.
   - The offline section shows the real `passed` count from Stage 8.1.
   - "Not tested here" lists at least the live quality, yfinance, Postgres and restart items.
   - DESIGN.md links ADR-001, ADR-002 and ADR-003.
   - Every ADR has a Status line and a Consequences section with a trade-off.
   - The ledger uses the three exact headings.

9. **Common mistakes:**
   - Writing "tested" next to a live quality claim. Spot the word near a live row.
   - Copying a real key or endpoint into the README as an example. Spot any value.
   - Linking the ADRs only from the README. Spot a DESIGN.md with no ADR link.

10. **Verify:** from the learner folder, run `grep -n "ADR-00" docs/DESIGN.md` and confirm three distinct ADR names appear. Then run `grep -rn "KEY\|TOKEN\|=" --include=*.md .` and check each match is a name, not a value. Read the README against the checklist.

11. **Known reference issues:** `code/README.md:106-108` lists the ADRs as decisions. The reference ADRs are consistent with the code, but ADR-002 says the design "matches the Trip Buddy BaseStore shape", while the code uses its own protocol. Say that plainly in your DESIGN.md. Also `docs/DESIGN.md:4` cites the learner design path, which the learner should check exists in their own repo.

12. **Recall questions after the stage:**

    <details><summary>Recall questions and answer points (tutor only)</summary>
    1. Which of your claims is the weakest, and how does the README say so? Points: live quality, untested, named in the ledger.
    2. Why must the ADR list in DESIGN.md match the files? Points: a reviewer follows links; a missing ADR breaks the decision trail.
    3. What is the one place a secret could leak in this project? Points: `.env`; the README and the logs must show names only.
    </details>

13. **Done when:** the README passes the review checklist, DESIGN.md links all three ADRs, and the ledger is written with the three headings.

**Phase 8 end**

- **Evidence Ledger prompt:** the final ledger. *Ran & Passed*: the 57-test count and the evals table. *Read statically*: the graph edges, the adapter, the placeholder paths. *Untested*: the live model's JSON adherence, the live summary quality, the yfinance adapter, the restart behaviour.
- **Four senior interview questions:**

  1. What is still untested in this project, and what would you measure first in a live run? Hint: DESIGN section 10 live rows: rubric passes on at least 2 of 3 calls; rationale numbers match the ratio set; latency p95 under 45 s; cost per run.

     <details><summary>Answer hint</summary>Rubric pass rate and rationale faithfulness first, because they decide whether the summary and the call can be trusted. Latency and cost come after.</details>

  2. If an LLM writes a wrong number in the rationale, what is the blast radius? Hint: the stance is still right; the words are wrong; a number check is a live eval (ADR-003 consequences).

     <details><summary>Answer hint</summary>The decision is safe because the stance is code; the explanation can mislead. Add a number check and report the rate.</details>

  3. Walk through a restart. What is lost, and is that acceptable for Part 1? Hint: in-memory notes; ADR-002; the Postgres store is the next phase.

     <details><summary>Answer hint</summary>All episodic notes, and it is acceptable for an offline Part 1 that is documented. It is not acceptable in production.</details>

  4. How would you move this from a CLI to a service with per-user auth? Hint: `user_id` from the authenticated request (`X-User-Id`, then `Depends(get_current_user)`, then config), never from the model (AGENTS.md invariants).

     <details><summary>Answer hint</summary>Keep the graph unchanged. The router sets `user_id` from the verified caller and passes it through config. Every query filters by it. Critique the answer: name what breaks if the header can be forged.</details>
