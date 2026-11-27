# p02 Finance Part 1: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p02-finance-part1-agents/`. The package lives in `code/` inside it, the same layout as the reference, so every verify command runs from `excersices/Capstone-Practice/p02-finance-part1-agents/code/`.
Reference: `excersices/AWS-Capstone-Projects/p02-finance-part1-agents/`. Paths in the stage blocks are relative to that folder (for example `code/app/core/llminfo.py:8-18`). Line numbers were read from the files after the 27 Nov fix pass.
Reference fixtures (`code/tests/fixtures/`) are data, not code. The learner may copy them verbatim. Every other file is written by the learner.
Live LLM calls are not part of any offline stage. Do not run `python -m app.cli` until Stage 7.3.
Scope: DESIGN.md "Scope from the site page" maps every item on the site page to a file, a phase or an out-of-scope reason. Items marked "reading" are taught by the tutor and have no code stage.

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

Delivers: config, the LLM factory that fails fast, the package layout and the offline test setup. Done when: `pytest tests/test_llminfo.py` passes, and the test proves missing settings raise `ValueError` and configured settings build a chat model.

### Stage 0.1: Config and LLM factory

1. **Goal:** `core/config.py` reads variable names; `core/llminfo.py` returns a `ChatAnthropic` or raises `ValueError`.
2. **Files the learner creates or edits:** `app/core/config.py`, `app/core/llminfo.py`, `tests/test_llminfo.py`.
3. **Reference:** `code/app/core/config.py:1-12`, `code/app/core/llminfo.py:7-36` (`DEFAULT_TIMEOUT_SECONDS` 7, `DEFAULT_MAX_RETRIES` 8, `timeout_seconds` 11-22, `get_llm` 25-36), `code/tests/test_llminfo.py:9-41` (the offline tests, including the timeout and retry checks added on 27 Nov).
4. **Concepts to look up:** `os.getenv`, `dotenv.load_dotenv`, `str.removesuffix`, `langchain_anthropic.ChatAnthropic`, `pytest.raises`, `monkeypatch.setenv`.
5. **Concept questions before coding:**
   1. Why strip and default an env var to `""` instead of returning `None`?
   2. Why does the error message name the variables but never print their values?
   <details><summary>Answer key (tutor only)</summary>
   1. One type to check. `""` and `None` both mean "missing", and `.strip()` removes whitespace from a pasted key. Empty strings are the common mistake.
   2. Logs and tracebacks are shared. A message with a value leaks a secret.
   </details>
6. **Pseudocode:**
   1. `env(name)` returns `(os.getenv(name) or "").strip()`.
   2. `get_llm(max_tokens)` reads endpoint, key and model name.
   3. Strip a trailing `/v1/messages` from the endpoint.
   4. If any value is empty, raise `ValueError` naming the three variables.
   5. Return `ChatAnthropic(model, api_key, base_url, max_tokens)`.
7. **Learner writes:** `env()`; `get_llm()`; one test for missing settings with `monkeypatch.setenv(name, "")`; one test for configured settings.
8. **Review checklist (tutor):**
   - The `ValueError` message lists the names and contains no value.
   - `removesuffix` is used, not `replace`, so only the trailing path is removed.
   - `get_llm` has no hard-coded fallback model.
   - The test sets all three variables, not one.
9. **Common mistakes:** checking only the key and not the endpoint; returning a default model when the key is missing; printing the key in an f-string error.
10. **Verify:** `pytest tests/test_llminfo.py -q` from `code/`. Pass: 6 test cases pass (two original, the default timeout of 60 s and two retries, and the bad `LLM_TIMEOUT_SECONDS` values `abc`, `0` and `-3` each rejected).
11. **Known reference issues:** "Verify on first install" in `code/README.md`: confirm `ChatAnthropic` takes `base_url` as a constructor name. Nothing has been run.
12. **Recall questions after the stage:**
    1. What does `get_llm` return when `AZURE_API_KEY` is empty?
    2. Why is the offline test a `monkeypatch`, not a real `.env` file?
    3. Why does `max_tokens` sit in the factory and not in a global?
    <details><summary>Recall answer points (tutor only)</summary>
    1. A `ValueError`. Points: names the variables, no model returned.
    2. Points: reproducible on any machine; no network; no secrets in the repo.
    3. Points: per-node cost ceiling; the budget in DESIGN section 11.
    </details>
13. **Done when:** both tests pass and the learner can explain why the error names variables but not values.

### Stage 0.2: Package layout, pytest config and fixtures

1. **Goal:** the package folders exist, `pytest.ini` points at the package, and the fixtures and helper path are in place.
2. **Files the learner creates or edits:** `app/__init__.py` and subpackage `__init__.py` files; `pytest.ini`; `tests/__init__.py`, `tests/conftest.py`, `tests/helpers.py` (FIXTURES only at this stage); copy `tests/fixtures/` verbatim.
3. **Reference:** `code/pytest.ini:1-3`, `code/tests/conftest.py:1-12`, `code/tests/helpers.py:11` (the `FIXTURES` constant).
4. **Concepts to look up:** `pytest.ini` `pythonpath`, `pathlib.Path(__file__).parent`, package `__init__.py`.
5. **Concept questions before coding:**
   1. Why does the test helper compute the fixtures path from `__file__` instead of the current directory?
   2. What breaks if `pythonpath = .` is missing?
   <details><summary>Answer key (tutor only)</summary>
   1. Tests run from any working directory; `__file__` is stable. The current directory is not.
   2. `from app...` imports fail, because pytest does not add `code/` to the import path.
   </details>
6. **Pseudocode:**
   1. Create the folders named in DESIGN section 5 (`core`, `finance`, `market`, `memory`, `agents`).
   2. In `helpers.py`, set `FIXTURES = Path(__file__).parent / "fixtures"`.
   3. In `conftest.py`, define a `fixtures_dir` fixture that returns `FIXTURES`.
7. **Learner writes:** the folders and empty `__init__.py` files; `pytest.ini`; `helpers.py` with `FIXTURES` only; `conftest.py` with the fixture.
8. **Review checklist (tutor):**
   - `helpers.py` imports nothing from later phases. It needs only `pathlib` at this stage.
   - `conftest.py` does not import `app.graph` or any agent.
   - The fixture files are copied unchanged (statements have 16 fields per year).
9. **Common mistakes:** copying fixture numbers with a typo; putting `FIXTURES` as a relative path string; importing the graph in `conftest.py`, which breaks the phase-by-phase collection.
10. **Verify:** `pytest --collect-only -q` from `code/` lists `test_llminfo.py` and no import error.
11. **Known reference issues:** the code README "Which tests collect at which phase" table. Earlier tests imported `app.graph` at the top; the fix pass moved those imports.
12. **Recall questions after the stage:**
    1. Why must `conftest.py` avoid importing later-phase modules?
    2. What does `pythonpath = .` do?
    3. Why are fixtures data, not code?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: a collection error aborts the run; phase-by-phase builds need files that collect alone.
    2. Points: puts the package root on the import path.
    3. Points: data can change without a code change; it is reviewed as data.
    </details>
13. **Done when:** `pytest --collect-only -q` shows `test_llminfo.py` with no errors.

<details><summary>Phase 0 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*, the `2 passed` line from `test_llminfo.py`. Under *Read statically*: `core/llminfo.py`. Under *Untested*: the live endpoint and key.
- **Four senior interview questions:**
  1. Why is the LLM factory a function and not a module-level client? Hint: configuration errors surface at the call, and tests can build a model without a network.
  2. What does a fail-fast config check protect you from in production? Hint: a silent fallback model answers with a wrong or stale result that nobody notices.
  3. Why keep secrets out of the tests and the repo? Hint: a committed key is leaked for good; the names are safe to commit.
  4. How would you add a second provider without changing the graph? Hint: the factory returns a chat model; the graph sees only the interface.
</details>

---

## Phase 1: Finance words, model choice, prompting (extra)

Delivers: the call path (`ask_text`, `ask_json`), the prompt builders with the `AS OF` date (Lab 1B) and the JSON contracts. Done when: `test_prompts.py` passes, and each prompt names its role, asks for JSON only (analysts: plain text) and carries the facts it needs.

### Stage 1.1: Call path and the summary and writer prompts

1. **Goal:** one code path turns a prompt into text, and a validated Pydantic model, with one retry.
2. **Files the learner creates or edits:** `app/core/llm_calls.py`, `app/finance/prompts.py` (HOUSE_STYLE, `format_ratios`, `news_block`, `summary_prompt`, `writer_prompt`).
3. **Reference:** `code/app/core/llm_calls.py:15-54` (`InvalidReply` 15, `content_text` 19, `ask_text` 27, `_json_span` 32, `ask_json` 38); `code/app/finance/prompts.py:6-36` (`HOUSE_STYLE` 6, `format_ratios` 12, `news_block` 19, `summary_prompt` 23) and `:38-49` (`writer_prompt`).
4. **Concepts to look up:** `Runnable.invoke`, `AIMessage.content`, `pydantic.BaseModel.model_validate_json`, `re.search` with `re.DOTALL`, `str.join` with a generator, `f"{...}"` in prompts.
5. **Concept questions before coding:**
   1. Why does `ask_json` put the parse error back into the retry prompt?
   2. Why does `summary_prompt` state the as-of date (Lab 1B)?
   <details><summary>Answer key (tutor only)</summary>
   1. The model is told what was wrong, so the second reply has a better chance. One retry only, so cost stays bounded.
   2. The model cannot know today's date from training. A stated date stops it from answering "the latest" from stale memory.
   </details>
6. **Pseudocode:**
   1. `content_text(reply)`: return the string content, or join the text parts of a list.
   2. `ask_text(llm, prompt)`: `llm.invoke(prompt)`, then `content_text`, then strip.
   3. `ask_json(llm, prompt, model, retries=1)`: loop; call `ask_text`; try `model.model_validate_json` on the outermost `{...}`; on `ValueError` keep the error text and add it to the prompt.
   4. After the loop, raise `InvalidReply` with the model name.
   5. `summary_prompt(transcript, as_of)`: role line first, then `AS OF:`, the style, the quote rule, the JSON shape and the transcript.
7. **Learner writes:** `InvalidReply`; `content_text`; `ask_text`; `ask_json`; `format_ratios`; `news_block`; `summary_prompt`; `writer_prompt`.
8. **Review checklist (tutor):**
   - `ask_json` returns on the first valid reply and never calls the model more than `retries + 1` times.
   - The retry prompt keeps the original prompt and adds the error; it does not replace it.
   - Every prompt starts with `ROLE: <name>.` on its first line (the tests check this).
   - `summary_prompt` contains `AS OF:` followed by the date.
9. **Common mistakes:** a retry loop that never ends; a `json.loads` that does not catch Pydantic's `ValidationError` (it is a `ValueError` subclass); a prompt that says "JSON" but not the key names.
10. **Verify:** `python -c "from app.core.llm_calls import ask_json"` from `code/` imports cleanly. `pytest tests/test_prompts.py -q` passes once Stage 1.2 is done.
11. **Known reference issues:** `_json_span` keeps the outermost braces, so a reply with two JSON objects is not handled. Note it, do not fix it now.
12. **Recall questions after the stage:**
    1. What is the cost ceiling of `ask_json` with the default `retries=1`?
    2. Why is `InvalidReply` a `ValueError` subclass?
    3. Why does `format_ratios` sort by year?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: `retries + 1` calls; default 2.
    2. Points: compatibility with the existing `ValueError` handling.
    3. Points: deterministic prompt text for tests and for review.
    </details>
13. **Done when:** the module imports and the learner can explain the retry and the `AS OF` line.

### Stage 1.2: Evaluator, ratio step, analyst, PM and journal prompts; ADR-001

1. **Goal:** every remaining prompt builder exists, and ADR-001 explains why JSON text beats structured output here.
2. **Files the learner creates or edits:** `app/finance/prompts.py` (the rest), `docs/adr/ADR-001-json-text-over-structured-output.md`.
3. **Reference:** `code/app/finance/prompts.py:52-97` (`evaluator_prompt` 52, `ratio_step_prompt` 64, `analyst_prompt` 78, `pm_prompt` 86); `code/app/finance/prompts.py:99-128` (`journal_prompt` 99, `rebalance_prompt` 111); `code/docs/adr/ADR-001-json-text-over-structured-output.md`.
4. **Concepts to look up:** f-strings with `join`, `", ".join(...)`, the difference between "JSON only" and "plain text" prompts, ADR structure (Status, Context, Options, Decision, Consequences).
5. **Concept questions before coding:**
   1. Why does the ratio-step prompt list names and years but never values?
   2. Why do the analysts reply in plain text while the PM replies in JSON?
   <details><summary>Answer key (tutor only)</summary>
   1. The model must fetch each number through the tool. A value in the prompt would let it copy a number without a tool call.
   2. The analyst text is read by a person and by the PM prompt; the PM's fields are parsed by code.
   </details>
6. **Pseudocode:**
   1. `evaluator_prompt(draft, news, transcript, ratios)`: role, the three rubric checks, the four inputs, the JSON shape.
   2. `ratio_step_prompt(ratios, observations)`: role; names (sorted, unique); years; lookups so far; JSON shape.
   3. `analyst_prompt(side, facts)`: role `side analyst`; "no JSON"; facts.
   4. `pm_prompt(stance, ratios, bull, bear, notes)`: role; the stance is fixed; "use only numbers from the facts"; notes marked "context only".
   5. `journal_prompt(run_facts)` and `rebalance_prompt(history, user_text, weights, violations)`: follow the same shape.
7. **Learner writes:** the six remaining builders; ADR-001 with the four headings.
8. **Review checklist (tutor):**
   - No prompt contains a ratio value in `ratio_step_prompt`.
   - `pm_prompt` says the stance is fixed and must not be changed.
   - `rebalance_prompt` pastes each earlier turn with its role.
   - ADR-001 lists the trade-off (offline tests and any provider) and the cost (one retry).
9. **Common mistakes:** a JSON shape with a trailing comma; a prompt that asks for JSON but the test expects "Reply with JSON only"; a history paste that drops the role.
10. **Verify:** `pytest tests/test_prompts.py -q` from `code/`. Pass: all tests green, including `test_json_prompts_name_their_role_and_ask_for_json_only`.
11. **Known reference issues:** none beyond the Phase 1.1 note.
12. **Recall questions after the stage:**
    1. Why is "name every key, its type and its unit" a prompt rule here?
    2. What does `test_ratio_step_prompt_lists_names_and_years_but_no_values` protect?
    3. Why is the journal prompt limited to the run's facts?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: typed numbers; a dashboard breaks on text.
    2. Points: values come only from the tool.
    3. Points: the journal is a record of the run, not a new source of facts.
    </details>
13. **Done when:** `test_prompts.py` passes and ADR-001 is complete.

<details><summary>Phase 1 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*, the `test_prompts.py` count. Under *Read statically*: `core/llm_calls.py` and the prompt builders. Under *Untested*: whether a live model keeps to the JSON shape and the `AS OF` line changes its answers.
- **Four senior interview questions:**
  1. Why do you keep prompts in functions and not in strings in the nodes? Hint: one place to test the contract; a reviewer reads the prompt.
  2. A model returns valid JSON with a number as text. Is the reply usable? Hint: no; name the type and the unit in the contract, then validate.
  3. How do you stop a prompt from leaking a value the model should fetch with a tool? Hint: leave values out of the prompt and test that they are absent.
  4. Why state today's date in the prompt? Hint: the model's knowledge has a cutoff; "latest" is stale without a date.
</details>

---

## Phase 2: Data, ratios, retriever and guardrails (extra)

Delivers: the fixture loaders, 16-field statements, the 18 ratios in `Decimal`, the ratio retriever tool, the input and tool guardrails, and the market port with its stub. Done when: `test_ratios.py` matches all 18 names for both years, `test_retriever.py` rejects an unknown name and a malformed year, and `test_guards.py` passes.

### Stage 2.1: Schemas, fixture loaders and the 18 ratios

1. **Goal:** statements load and validate; every ratio is a pure function of one year; the state form is strings.
2. **Files the learner creates or edits:** `app/finance/schemas.py` (`YearStatement`, `Statements`, `NewsItem`); `app/finance/fixtures_io.py`; `app/finance/ratios.py`; `tests/test_ratios.py`.
3. **Reference:** `code/app/finance/schemas.py:12-50` (`YearStatement` 12, `Statements` 36, `NewsItem` 43); `code/app/finance/fixtures_io.py:9-28`; `code/app/finance/ratios_core.py:12-90` (`REPORT_PLACES` 12, `safe_ratio` 15, `market_cap` 22, `enterprise_value` 27, `ebitda` 32, the profitability and valuation functions to 90), `code/app/finance/ratios_liquidity.py:1-41` (the six leverage and liquidity functions), `code/app/finance/ratios.py:38-70` (`RATIO_FUNCS` 38, `compute_all` 60, `to_state_form` 68; the registry re-exports every name, so `from app.finance.ratios import roe` still works).
4. **Concepts to look up:** `Decimal`, `Decimal.quantize`, `ROUND_HALF_EVEN`, `pydantic.Field(pattern=...)`, `dict` comprehensions, `model_dump(mode="json")`.
5. **Concept questions before coding:**
   1. Why does `_ratio` raise on a zero denominator instead of returning infinity?
   2. Why is market cap computed from the year's share price and not from a live quote?
   <details><summary>Answer key (tutor only)</summary>
   1. Infinity is not a number a memo can print or a test can compare. Raising names the ratio and stops the run.
   2. Historic ratios must not change when the market moves. A live quote would make last year's ratio different every day.
   </details>
6. **Pseudocode:**
   1. `YearStatement`: 16 `Decimal` fields, including `operating_income`, `depreciation_amortisation`, `shares_outstanding`, `share_price`.
   2. `_ratio(num, den, name)`: raise `ValueError` if `den == 0`; else quantize to 4 places.
   3. `market_cap = share_price * shares_outstanding`; `enterprise_value = market_cap + total_debt - cash_and_equivalents`; `ebitda = operating_income + depreciation_amortisation`.
   4. Write the 18 functions. Valuation ratios use `market_cap`; liquidity uses `inventory` and `cash_and_equivalents`; `working_capital` is an amount, quantized but not a ratio.
   5. `RATIO_FUNCS` maps the 18 names to their functions.
   6. `compute_all` returns `{year: {name: Decimal}}`; `to_state_form` converts values to strings.
7. **Learner writes:** the schemas; the loader; the three helpers; the 18 functions; `RATIO_FUNCS`; `compute_all`; `to_state_form`; `test_hand_computed_fy2024_profitability_and_leverage` first, then the others.
8. **Review checklist (tutor):**
   - Each ratio's formula matches the page's words (for example P/E is market cap over net income).
   - `_ratio` is the only place that divides; the zero check cannot be skipped.
   - `working_capital` is not passed through `_ratio`.
   - `RATIO_FUNCS` has exactly 18 keys, the same keys as `expected_ratios.json`.
9. **Common mistakes:** using `float`; dividing by `shares` in millions and not by `shares` in units; forgetting that valuation uses the same year's price. The FY2024 P/E is 20.8333 (2000 over 96), not 20.8.
10. **Verify:** `pytest tests/test_ratios.py -q` from `code/`. Pass: all tests green. `test_fixture_matches_expected_ratios` asserts 18 names in both years.
11. **Known reference issues:** fixed in the 27 Nov open-items pass. `ratios.py` was 161 lines; it is now split into `ratios_core.py` (profitability and valuation), `ratios_liquidity.py` (leverage and liquidity) and the `ratios.py` registry. Test the split with `pytest tests/test_ratio_modules.py -q`.
12. **Recall questions after the stage:**
    1. Why does the FY2025 P/E use 48.25 and not the live quote?
    2. What does `ROUND_HALF_EVEN` change compared with the default?
    3. Why is `working_capital` not a ratio?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: fixture value; reproducible; the stance and ratios stay fixed.
    2. Points: even rounding on ties; no systematic upward drift.
    3. Points: it is an amount, so no denominator; the page's own wording.
    </details>
13. **Done when:** the learner can compute one FY2025 ratio by hand and it matches the fixture.

### Stage 2.2: Retriever tool, guardrails and the market port

1. **Goal:** the model can ask for one ratio and year; malformed inputs stop or become observations; the price comes through a port.
2. **Files the learner creates or edits:** `app/finance/retriever.py`, `app/finance/guards.py`, `app/market/base.py`, `app/market/stub_source.py`, `tests/test_retriever.py`, `tests/test_guards.py`.
3. **Reference:** `code/app/finance/retriever.py:11-41` (`lookup_ratio` 11, `ratios_for_year` 21, `latest_year` 26, `make_ratio_tool` 33); `code/app/finance/guards.py:12-64` (`TICKER` 12, `FISCAL_YEAR` 13, `NUMBER` 15, `check_ticker` 18, `check_year` 25, `numbers_in` 32, `unsupported_numbers` 37, and the 27 Nov additions `ACCOUNT_LIKE` 43, `check_not_restricted` 46, `account_like_numbers` 53, `risks_without_ratio` 58); `code/app/market/base.py:10-23`; `code/app/market/stub_source.py:6-13`.
4. **Concepts to look up:** `langchain_core.tools.tool`, `BaseTool.invoke`, `re.fullmatch`, the lookbehind `(?<![\w.])`, `Protocol` in `typing`.
5. **Concept questions before coding:**
   1. Why does the tool take `name` and `year` but not a value?
   2. Why does `NUMBER` not match the digits in `FY2025`?
   <details><summary>Answer key (tutor only)</summary>
   1. The model picks what to look up; code returns the number. A model that picks values is a model that invents them.
   2. The lookbehind refuses a digit preceded by a letter or a dot, so `FY2025` gives nothing and `1.1` gives `1.1`.
   </details>
6. **Pseudocode:**
   1. `lookup_ratio`: call `check_year` (raises `ValueError`); unknown name raises `KeyError`; unknown year or name in that year raises `KeyError`; return `Decimal`.
   2. `make_ratio_tool(ratios)`: a closure with `@tool def get_ratio(name, year) -> str`; the docstring lists the 18 names.
   3. `check_ticker`: `fullmatch` on 1 to 5 capital letters, else `ValueError` naming the rule.
   4. `unsupported_numbers(text, facts)`: `numbers_in(text) - numbers_in(facts)`, sorted as strings.
   5. `StubMarketSource`: returns its one quote for its ticker; raises `MarketDataError` for any other.
7. **Learner writes:** `lookup_ratio`; `make_ratio_tool`; `check_ticker`; `check_year`; `numbers_in`; `unsupported_numbers`; the `MarketDataSource` protocol; the stub.
8. **Review checklist (tutor):**
   - `check_year` runs before any dictionary lookup.
   - `make_ratio_tool` reads `ratios` from its closure; the model's arguments never include ratio values.
   - The guard messages name the rule and never echo a secret.
   - `numbers_in` compares `Decimal` values, so `1.1` and `1.1000` are equal.
9. **Common mistakes:** raising `KeyError` for a malformed year (the loop then treats it as a name error); comparing numbers as strings; a stub that answers for any ticker.
10. **Verify:** `pytest tests/test_retriever.py tests/test_guards.py tests/test_market.py -q`. `test_market.py` at this stage must run only its two stub tests; the failure test imports `app.graph` and belongs to Phase 3 onward.
11. **Known reference issues:** the market failure test in `code/tests/test_market.py` imports `app.graph` inside the test, so the stub tests collect at this phase. Check that the learner's version does the same.
12. **Recall questions after the stage:**
    1. Why does a malformed year raise `ValueError` and not `KeyError`?
    2. What is the job of `MarketDataSource`?
    3. Why is the ticker check an input guardrail?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: the cause is named; the loop can show the reason.
    2. Points: decouples the graph from yfinance; offline tests.
    3. Points: stops bad input early; a cheap check.
    </details>
13. **Done when:** the retriever, guard and stub tests pass and the learner can say which of the three guardrails runs in code and which runs after a model reply.

<details><summary>Phase 2 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*: the `test_ratios.py` count (all 18 names, both years), `test_retriever.py`, `test_guards.py`, the stub tests in `test_market.py`. Under *Read statically*: `ratios.py` formulas against the page's definitions. Under *Untested*: the yfinance adapter and any live statement feed.
- **Four senior interview questions:**
  1. Why use `Decimal` for ratios? Hint: exact equality in tests, and an audit trail a reviewer can recompute.
  2. A ratio's denominator is zero. What does the memo show? Hint: nothing; the run stops with a named error, because a default would be wrong.
  3. Why compute valuation from the year's price? Hint: historic ratios must not move with the market.
  4. The model asks for `2025` as a year. What happens? Hint: the guard names the rule; the loop records it and the model can correct it.
</details>

---

## Phase 3: Working memory, episodic store and rebalancing (extra)

Delivers: the user-scoped store with its cap, the working state, `user_id` from config, the load and memory nodes, and the Lab 2B rebalancing rules and chat turn. Done when: the memory isolation and cap tests pass, and `test_rebalance.py` and `test_rebalance_chat.py` pass.

### Stage 3.1: Episodic store protocol and the in-memory store

1. **Goal:** notes are saved and recalled per `user_id`, with the newest 50 kept.
2. **Files the learner creates or edits:** `app/memory/store.py`, `tests/test_memory.py`.
3. **Reference:** `code/app/memory/store.py:5` (`MAX_NOTES_PER_USER`), `:8-11` (protocol), `:14-18` (`require_user`, renamed public on 27 Nov because `memory/cabinet.py` imports it), `:21-37` (`InMemoryEpisodicStore`: `__init__` 24, `put` 30, `recent` 35); `code/tests/test_memory.py`.
4. **Concepts to look up:** `typing.Protocol`, `dict.setdefault`, `del list[:-n]`, `list[-limit:]`.
5. **Concept questions before coding:**
   1. Why does every store method take `user_id` as an argument?
   2. What does `del notes[: -self._max]` do when the list has three notes and the cap is 50?
   <details><summary>Answer key (tutor only)</summary>
   1. Isolation is in the signature. No method returns notes for all users, so a bug cannot leak them.
   2. Nothing. `notes[:-50]` is an empty slice, so the delete removes nothing.
   </details>
6. **Pseudocode:**
   1. `EpisodicStore` protocol: `put(user_id, note)` and `recent(user_id, limit)`.
   2. `_require_user(user_id)`: raise `ValueError` for an empty id.
   3. `put`: get or create the user's list; append; delete the oldest beyond `max_notes`.
   4. `recent`: the last `limit` notes, or `[]` when `limit <= 0`.
7. **Learner writes:** the protocol; `_require_user`; the class with `__init__`, `put`, `recent`; the three tests (isolation, order, cap).
8. **Review checklist (tutor):**
   - `put` and `recent` both call `_require_user` first.
   - The cap runs on every `put`, not only in `recent`.
   - `max_notes < 1` raises at construction.
   - Test `test_only_the_newest_notes_are_kept_per_user` uses `max_notes=3` and five puts.
9. **Common mistakes:** a shared default list (mutable default argument); reading `self._notes[user_id]` and raising `KeyError` for a new user; applying the cap in `recent` only.
10. **Verify:** `pytest tests/test_memory.py -q`. Pass: 5 passed.
11. **Known reference issues:** the store is process memory. Notes are lost on restart; ADR-002 says so. Postgres is a later phase.
12. **Recall questions after the stage:**
    1. Why is isolation enforced in the store and not in the prompt?
    2. What happens to the oldest note at the 51st `put`?
    3. What would the Postgres version change?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: code enforces; prompts can be ignored.
    2. Points: removed; the cap is the built upkeep.
    3. Points: the same signatures; filtered queries.
    </details>
13. **Done when:** the isolation test passes and the learner can explain why no method returns all users' notes.

### Stage 3.2: Working state, identity, and the load and memory nodes

1. **Goal:** the run's state is a TypedDict; `user_id` comes from config and is checked first; the load node recalls notes; the memory node saves one note.
2. **Files the learner creates or edits:** `app/state.py`, `app/core/identity.py`, `app/graph.py` (`load_company`, `write_memory`), `tests/test_graph.py` (the isolation test, later).
3. **Reference:** `code/app/state.py:7-26`; `code/app/core/identity.py:6-12`; `code/app/graph.py:24-52` (`load_company`), `:55-60` (`compute_ratios_node`), `:63-72` (`write_memory`).
4. **Concepts to look up:** `TypedDict(total=False)`, `Annotated[list[str], operator.add]`, `RunnableConfig`, `config.get("configurable")`, `ValueError`.
5. **Concept questions before coding:**
   1. Why is `user_id` not a key in `CallState`?
   2. Why does `load_company` check `user_id` before it reads any file?
   <details><summary>Answer key (tutor only)</summary>
   1. State is data the nodes pass around and can be logged or checkpointed. An identity in state could be overwritten by a node.
   2. A request without a user should fail before any work and any data read.
   </details>
6. **Pseudocode:**
   1. `CallState`: `ticker`, `as_of`, statements, ratios, lookups, price, transcript, news, notes, summary, news fields, bull and bear cases, trade call, journal, warnings (with the add reducer).
   2. `user_id_from_config(config)`: read `configurable.user_id`; raise `ValueError` if empty.
   3. `load_company`: user id first; `check_ticker`; require `as_of`; load statements; check the ticker matches the fixture; price through the port with a warning on `MarketDataError`; recall the newest 3 notes.
   4. `write_memory`: the note starts `"{ticker}: stance {stance}; key risk: ...; lesson: ..."`.
7. **Learner writes:** `CallState`; `user_id_from_config`; `load_company`; `compute_ratios_node`; `write_memory`.
8. **Review checklist (tutor):**
   - `user_id` is read from `config`, never from `state`.
   - `load_company` calls `user_id_from_config` on its first line.
   - `warnings` uses the `operator.add` reducer, so nodes append and never overwrite.
   - The note starts with the ticker and the stance (the isolation test checks it).
9. **Common mistakes:** reading `state["user_id"]`; overwriting `warnings` instead of appending; calling the store with a user id taken from the transcript.
10. **Verify:** `python -c "from app.graph import load_company"` from `code/` imports once Phase 3 is complete. The isolation test runs in Phase 7 with the full graph.
11. **Known reference issues:** `load_company` and `write_memory` import the graph module, which imports later agents. Until Phase 7, run the memory tests only; do not import `app.graph` in a Phase 3 test.
12. **Recall questions after the stage:**
    1. Where does `user_id` come from in the CLI?
    2. Why is `warnings` an add-reducer list?
    3. What is recalled, and what is it used for?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: the CLI argument, then the config.
    2. Points: append-only; no lost warnings.
    3. Points: notes for that user only; labelled context, not facts.
    </details>
13. **Done when:** the learner can show the three lines in `load_company` where isolation and the input guard sit.

### Stage 3.3: Rebalancing rules and the chat turn (Lab 2B)

1. **Goal:** portfolio weights are checked against the desk's rules in Decimal; a chat turn keeps its history in a list the caller passes back.
2. **Files the learner creates or edits:** `app/finance/rebalance.py`, `app/agents/rebalance_chat.py`, `tests/test_rebalance.py`, `tests/test_rebalance_chat.py`.
3. **Reference:** `code/app/finance/rebalance.py:10-44` (`DEFENSIVE_SECTORS` 10, `RebalanceRules` 14, `rule_violations` 19, `apply_trades` 34); `code/app/agents/rebalance_chat.py:16-28` (`rebalance_turn`); `code/app/finance/prompts.py:111-128` (`rebalance_prompt`).
4. **Concepts to look up:** `@dataclass(frozen=True)`, `sum(values, Decimal("0"))`, `dict.get` with a default, list unpacking `[*history, new]`.
5. **Concept questions before coding:**
   1. Why does `rule_violations` return messages and not raise?
   2. Why does the second chat turn get the first turn's text from the caller?
   <details><summary>Answer key (tutor only)</summary>
   1. A memo should list every broken rule; a raise would show only the first one.
   2. The model keeps no memory between calls. The caller's list is the notepad (ADR-004).
   </details>
6. **Pseudocode:**
   1. `rule_violations(weights, rules)`: total must be 100; each sector must be at or under the cap; Healthcare plus Utilities must reach the floor. Return messages.
   2. `apply_trades(weights, trades)`: trades must net to zero; no sector goes below zero; return the new dict.
   3. `rebalance_turn(history, user_text, llm, weights, rules)`: compute violations; build the prompt with the history pasted; ask in text; return the reply and `history + [user, assistant]`.
7. **Learner writes:** `RebalanceRules`; `rule_violations`; `apply_trades`; `rebalance_turn`; the tests from the page's three states (start, agent proposal, client tweak).
8. **Review checklist (tutor):**
   - Every threshold is a `Decimal`, not a `float`.
   - The start portfolio in the test breaks only the 35 percent cap (Technology at 40).
   - `rebalance_turn` never edits the list it was given; it returns a new one.
   - The prompt contains `RULE VIOLATIONS:` and the pasted history.
9. **Common mistakes:** comparing a `Decimal` with an `int` in one place and `float` in another; mutating `history` in place; treating 30 percent defensive as a violation (the floor is inclusive).
10. **Verify:** `pytest tests/test_rebalance.py tests/test_rebalance_chat.py -q` from `code/`. Pass: 7 and 2 tests.
11. **Known reference issues:** the chat turn is not a node in the batch graph (ADR-004). That is a design choice, not a bug; say so if a reviewer asks.
12. **Recall questions after the stage:**
    1. Why is the defensive floor inclusive?
    2. What does `apply_trades` refuse, and why?
    3. What is the chat's working memory, and where does it live?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: the rule says at least; equal passes.
    2. Points: money must net to zero; no negative holding.
    3. Points: the caller's list, passed each turn.
    </details>
13. **Done when:** all nine rebalancing and chat tests pass and the learner can explain why the rules are in code.

<details><summary>Phase 3 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*: `test_memory.py` (5), `test_rebalance.py` (7), `test_rebalance_chat.py` (2). Under *Read statically*: `load_company` and `write_memory`. Under *Untested*: the full graph isolation test (Phase 7) and the restart behaviour (notes are lost).
- **Four senior interview questions:**
  1. Where is per-user isolation enforced, and how would you prove it? Hint: the store signature; a two-user test.
  2. Why does a chat turn need the caller to keep the history? Hint: model calls are stateless; the notepad is data.
  3. What does the newest-50 cap cost you? Hint: old lessons are dropped; Phase 9's decay scoring (`memory/decay.py`) ranks by age and recall instead, but the cap stays as the upkeep rule.
  4. Why are rebalancing limits Decimal checks and not a prompt? Hint: a prompt can be ignored; a check cannot.
</details>

---

## Phase 4: Earnings-call summariser (extra)

Delivers: the summary node with typed figures (Lab 1A) and the quote grounding check. Done when: `test_summariser.py` passes for a good reply, a bad-then-good reply, bad twice, and a figure written as text (rejected); `test_quotes.py` passes.

### Stage 4.1: Quote grounding and typed figures

1. **Goal:** every quote in the summary is a substring of the transcript, and the figures are numbers in a named unit.
2. **Files the learner creates or edits:** `app/finance/quotes.py`, `app/finance/schemas.py` (`CallFigures`, `CallSummary`), `tests/test_quotes.py`.
3. **Reference:** `code/app/finance/quotes.py:4-19` (`_squash` 4, `split_quotes` 8); `code/app/finance/schemas.py:52-66` (`CallFigures` 52, `CallSummary` 61); `code/tests/test_quotes.py`.
4. **Concepts to look up:** `" ".join(text.split())`, `Literal[...]`, `Decimal | None = None`, `Field(min_length=..., max_length=...)`.
5. **Concept questions before coding:**
   1. Why does `split_quotes` squash whitespace on both sides?
   2. Why is EPS `None` and not `0` when the call does not state it?
   <details><summary>Answer key (tutor only)</summary>
   1. Line breaks and double spaces in a transcript must not make a real quote fail.
   2. Zero is a figure. `None` says "not stated", so the dashboard does not show a false EPS of zero.
   </details>
6. **Pseudocode:**
   1. `_squash(text)`: collapse whitespace.
   2. `split_quotes(quotes, transcript)`: squash the transcript once; keep a quote if its squashed form is non-empty and inside the transcript; return `(kept, rejected)`.
   3. `CallFigures`: `revenue_usd_millions: Decimal`, `revenue_growth_yoy_pct: Decimal`, `eps_usd: Decimal | None = None`, `outlook: Literal[...]`.
   4. `CallSummary`: `key_points` (3 to 5), `guidance`, `risks`, `quotes`, `figures: CallFigures`.
7. **Learner writes:** `_squash`; `split_quotes`; `CallFigures`; the new field on `CallSummary`; `test_exact_quote_is_kept`, `test_invented_quote_is_flagged`, `test_extra_whitespace_does_not_matter`.
8. **Review checklist (tutor):**
   - `split_quotes` never returns a quote it did not check.
   - `rejected` keeps the original text, not the squashed text, so the warning shows what the model wrote.
   - `CallFigures` has no default for the three numeric fields; only EPS is optional.
   - Figures as text such as `"$1.5B"` fail validation.
9. **Common mistakes:** a substring check without squashing (fails on a line break); `float` for the figures; an empty quote counted as kept.
10. **Verify:** `pytest tests/test_quotes.py -q`. Pass: 3 passed.
11. **Known reference issues:** the quote check is substring-only. A paraphrase that is not a quote is rejected even when it is right. That is intended; it is a stricter rule than a judge would apply.
12. **Recall questions after the stage:**
    1. Why check quotes in code and not with a judge?
    2. What does the figures contract stop?
    3. Why is `revenue_growth_yoy_pct` 25 for +25 percent?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: exact; cheap; no model call.
    2. Points: text numbers; unknown units.
    3. Points: the unit is in the field name and the prompt.
    </details>
13. **Done when:** the quote tests pass and the learner can explain the `None` for EPS.

### Stage 4.2: The LLM call path and the summariser node

1. **Goal:** the summariser asks for JSON, validates it, keeps the grounded quotes and reports the rest.
2. **Files the learner creates or edits:** `app/agents/summariser.py`, `tests/test_summariser.py`.
3. **Reference:** `code/app/agents/summariser.py:12-21`; `code/tests/test_summariser.py` (the four plus the figure test).
4. **Concepts to look up:** `model_copy(update=...)`, `model_dump()`, `InvalidReply`.
5. **Concept questions before coding:**
   1. What happens to a summary after two bad replies?
   2. Why does the node return a warning and not raise?
   <details><summary>Answer key (tutor only)</summary>
   1. The summary is `{}` and a warning says why. The graph still ends, and the memo shows the gap.
   2. A bad summary should lower quality, not stop a trade-call memo that does not depend on it.
   </details>
6. **Pseudocode:**
   1. `ask_json(llm, summary_prompt(transcript, state["as_of"]), CallSummary)`.
   2. On `InvalidReply`, return `{"summary": {}, "warnings": [...]}`.
   3. `split_quotes` on the parsed quotes; warnings for each rejected one.
   4. Return the summary with only the kept quotes, dumped to a dict.
7. **Learner writes:** `summarise_call` and the six tests.
8. **Review checklist (tutor):**
   - The node reads `state["as_of"]` (required); it does not default the date.
   - The warning text starts with `summary skipped` (the test checks it).
   - `model_copy` is used, not a mutation of the parsed object.
9. **Common mistakes:** reading `state["transcript"]` after a retry; raising on `InvalidReply`; forgetting to pass `as_of`.
10. **Verify:** `pytest tests/test_summariser.py -q`. Pass: 5 passed.
11. **Known reference issues:** the live model may not keep the figures contract on the first try. The retry covers one miss; the live eval checks the rate (DESIGN section 10).
12. **Recall questions after the stage:**
    1. How many model calls can one summary make?
    2. What does the memo show when the summary is skipped?
    3. Why is the as-of date an input and not a constant?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: at most two.
    2. Points: the warning, not a silent gap.
    3. Points: reproducible tests and a caller-chosen window.
    </details>
13. **Done when:** the five summariser tests pass and the learner can trace one dropped quote into the warnings list.

<details><summary>Phase 4 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*: `test_quotes.py` (3) and `test_summariser.py` (5). Under *Read statically*: the prompt's figures contract. Under *Untested*: whether a live model keeps the figures typed and the quotes exact.
- **Four senior interview questions:**
  1. How do you stop an invented quote reaching a fund manager? Hint: a substring check after the reply; drop and warn.
  2. Why type the figures and not only the text? Hint: a dashboard reads numbers; text needs parsing and guessing.
  3. The model cannot state EPS. What should the output say? Hint: null, not zero; the field says "not stated".
  4. Retry once or retry until valid? Hint: unbounded retries are unbounded cost; one retry with the error is the trade-off.
</details>

---

## Phase 5: Evaluator-optimizer news loop (extra)

Delivers: the desk's news rules in code, the writer, the evaluator and the revise loop with its three-round bound. Done when: `test_news_rules.py` passes; the loop tests pass; a stale bullet never reaches the evaluator.

### Stage 5.1: News rules and the writer and evaluator schemas

1. **Goal:** a bullet passes only if it cites an in-window item from an allowed source; the writer and evaluator reply in typed JSON.
2. **Files the learner creates or edits:** `app/finance/news_rules.py`, `app/finance/schemas.py` (`NewsDraft`, `RubricVerdict`), `tests/test_news_rules.py`.
3. **Reference:** `code/app/finance/news_rules.py:13-40` (`ALLOWED_SOURCES` 13, `WINDOW_DAYS` 14, `CITATION` 15, `check_news_draft` 18); `code/app/finance/schemas.py:69-83` (`NewsDraft` 69, `RubricVerdict` 73); `code/tests/test_news_rules.py`.
4. **Concepts to look up:** `datetime.date`, `datetime.timedelta`, `re.findall` with a group, `frozenset`, `@property`.
5. **Concept questions before coding:**
   1. Why are the window and the allow-list checked before the LLM judge?
   2. Why is `passed` a property and not a stored field?
   <details><summary>Answer key (tutor only)</summary>
   1. The rules are mechanical and free to check. A judge costs a call and can miss a stale date.
   2. A stored flag can drift from the three booleans; the property cannot.
   </details>
6. **Pseudocode:**
   1. `start = as_of - WINDOW_DAYS days`.
   2. For each bullet: find the `[N#]` ids; no id is a problem; an unknown id is a problem; a date outside `start..as_of` is a problem; a source outside the allow-list is a problem.
   3. Return the list of messages (empty means pass).
   4. `RubricVerdict.passed` is `accurate and covers_guidance and no_invented_numbers`.
7. **Learner writes:** `check_news_draft`; `NewsDraft`; `RubricVerdict` with `passed`; the six tests.
8. **Review checklist (tutor):**
   - The window is inclusive at both ends.
   - An id with no source is reported once per bullet.
   - `allowed_sources` is a parameter with a default, so a test can pass a different list.
   - `ALLOWED_SOURCES` says it stands in for "Reuters only" (ADR-005).
9. **Common mistakes:** using `datetime.now()` (the window then depends on the day the test runs); checking the source before the id exists; a window that is one day short.
10. **Verify:** `pytest tests/test_news_rules.py -q`. Pass: 6 passed.
11. **Known reference issues:** the fixture source is fictional. The allow-list is a name check; a live feed needs a real source field.
12. **Recall questions after the stage:**
    1. Why does the test pass an explicit `AS_OF`?
    2. What is the cost of a stale bullet that the code check catches?
    3. Why is the link not checked here?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: reproducible.
    2. Points: zero model cost; a clear reason.
    3. Points: the schema enforces it; the memo shows it.
    </details>
13. **Done when:** the learner can say which of the three desk rules each message corresponds to.

### Stage 5.2: The loop, the round bound and the source check in the node

1. **Goal:** the writer and evaluator loop stops at pass or at three rounds; the code check runs before any evaluator call.
2. **Files the learner creates or edits:** `app/agents/news_loop.py`, `tests/test_news_loop.py`.
3. **Reference:** `code/app/agents/news_loop.py:17-18` (`MAX_NEWS_ROUNDS`, `NO_DRAFT`), `:21-34` (`write_news`), `:41-63` (`evaluate_news`), `:66-70` (`route_after_eval`); `code/tests/test_news_loop.py:33-88`.
4. **Concepts to look up:** the walrus operator `:=`, `datetime.date.fromisoformat`, `state.get(..., 0)`, `Literal` return types.
5. **Concept questions before coding:**
   1. Why does the round counter live in state and not in a loop variable inside the node?
   2. What happens to the last draft when the loop gives up?
   <details><summary>Answer key (tutor only)</summary>
   1. Each node run is a separate call; the graph routes on state. A loop variable would be lost between nodes.
   2. It is kept and a warning says it was not verified. The last draft is not always the best (a named trade-off).
   </details>
6. **Pseudocode:**
   1. `write_news`: round = previous + 1; ask for the writer JSON with the previous bullets and the feedback; on `InvalidReply`, use the `NO_DRAFT` placeholder.
   2. `evaluate_news`: if the placeholder, fail without a call; elif the code check returns problems, fail with the first three; else ask the evaluator for `RubricVerdict`.
   3. Update `news_passed` and `news_feedback`; add the warning when it fails at round 3.
   4. `route_after_eval`: back to the writer only if it failed and rounds remain; otherwise to the bull analyst.
7. **Learner writes:** `write_news`; `evaluate_news`; `route_after_eval`; the loop tests (three rounds, early pass, invalid verdict, invalid writer reply, stale source).
8. **Review checklist (tutor):**
   - The code check runs before `ask_json` for the evaluator.
   - `route_after_eval` uses `>=` against `MAX_NEWS_ROUNDS` (three writer rounds in total).
   - The warning text contains `not verified after 3 rounds`.
   - `NO_DRAFT` never passes: the placeholder path fails the round.
9. **Common mistakes:** an off-by-one in the round bound (four rounds); a loop with no bound; a stale bullet that calls the evaluator anyway.
10. **Verify:** `pytest tests/test_news_loop.py -q`. Pass: 6 passed.
11. **Known reference issues:** `route_after_eval` allows exactly three writer rounds. The page's loop allows five searches; DESIGN D13 keeps three on purpose.
12. **Recall questions after the stage:**
    1. How many writer calls happen if the evaluator always fails?
    2. Why does a failed source check not count as an evaluator call?
    3. What would you change to keep the best draft instead of the last?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: three; the bound is in the route and tested.
    2. Points: the code check is free; the round still fails.
    3. Points: score per round in state; pick the best; cost is state size.
    </details>
13. **Done when:** the three-round test passes and the learner can explain why the placeholder never passes.

<details><summary>Phase 5 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*: `test_news_rules.py` (6) and `test_news_loop.py` (6). Under *Read statically*: the window arithmetic. Under *Untested*: whether a live evaluator ever passes and whether it misses a wrong claim that cites a real item.
- **Four senior interview questions:**
  1. Why check sources in code before the judge? Hint: the rules are mechanical; the judge costs money and can miss a date.
  2. How do you stop an evaluator-optimizer loop forever? Hint: a round counter in state, a hard limit, and a warning path.
  3. The loop gives up. What does the reader see? Hint: the last draft with a warning, not a silent pass.
  4. Can a judge catch a claim that is not in the news? Hint: sometimes; measure it on labelled drafts (live eval).
</details>

---

## Phase 6: Three-agent trade call and watchlist (extra)

Delivers: the Python threshold stance and the three-line watchlist, the ratio lookup loop, the bull, bear and PM nodes, and the PM output guardrail. Done when: all eight threshold cases pass, the watchlist test passes, `test_trade_call.py` passes, and the ratio loop tests pass.

### Stage 6.1: Threshold table, stance and watchlist

1. **Goal:** the stance and the watchlist come from Python and never from the model.
2. **Files the learner creates or edits:** `app/finance/decision.py`, `tests/test_decision.py`.
3. **Reference:** `code/app/finance/decision.py:7-14` (`THRESHOLDS`), `:17-38` (`stance_from_ratios`), `:41-53` (`watchlist`); `code/docs/adr/ADR-003-stance-from-python-thresholds.md`; `code/tests/test_decision.py`.
4. **Concepts to look up:** `dict[str, Decimal]`, `Literal` type alias, `Decimal` comparison operators, boundary tests.
5. **Concept questions before coding:**
   1. Why is the SELL test strict and the BUY test inclusive?
   2. Why does the watchlist use the threshold table and not a separate list?
   <details><summary>Answer key (tutor only)</summary>
   1. A value exactly on a sell line is a hold (the company is not yet in trouble); a value on the buy line qualifies. Name the rule and test both edges.
   2. One table; the watchlist cannot drift from the stance.
   </details>
6. **Pseudocode:**
   1. `stance_from_ratios(r)`: SELL if ROE is below 0, or D/E above 1.5, or current ratio below 1.0; BUY if all four buy tests hold (inclusive); else HOLD.
   2. `watchlist(r)`: three strings, one each for current ratio, D/E and ROE, each with the current value and the line that changes the stance.
7. **Learner writes:** the table; `stance_from_ratios`; `watchlist`; the parametrised threshold test; the watchlist test.
8. **Review checklist (tutor):**
   - Red flags are checked first (SELL before BUY).
   - Each boundary case in `stance_cases.json` has its expected side.
   - `watchlist` formats the Decimal values and never a float.
   - The test asserts the three lines' prefixes, so a format change breaks the test on purpose.
9. **Common mistakes:** `>` where `>=` is meant; checking BUY before SELL; a watchlist that repeats a threshold and forgets the current value.
10. **Verify:** `pytest tests/test_decision.py -q`. Pass: 8 threshold cases and the watchlist test.
11. **Known reference issues:** the SELL line for ROE is "below 0" in the watchlist text but the table has no ROE SELL threshold entry. The code tests `ratios["roe"] < 0`. Keep the text and the code aligned if either changes.
12. **Recall questions after the stage:**
    1. Why does the FY2025 fixture come out HOLD?
    2. Why is the watchlist built in Python?
    3. What changes if the buy threshold for ROE moves to 0.12?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: below the buy line; above the sell line.
    2. Points: one source of truth.
    3. Points: edit the table; update the boundary cases and the expected text.
    </details>
13. **Done when:** the learner can state the stance for the FY2025 fixture and the reason in one sentence.

### Stage 6.2: The ratio lookup loop

1. **Goal:** the model asks for one ratio and year at a time; Python returns the value; at most three steps; bad inputs become observations.
2. **Files the learner creates or edits:** `app/agents/ratio_lookup.py`, `tests/test_ratio_lookup.py`.
3. **Reference:** `code/app/agents/ratio_lookup.py:16` (`MAX_TOOL_STEPS`), `:19-30` (`ratio_lookups`), `:33-39` (`_run_tool`); `code/app/finance/prompts.py:64-76` (`ratio_step_prompt`); `code/tests/test_ratio_lookup.py`.
4. **Concepts to look up:** `for _ in range(N)`, `tool.invoke({...})`, `except (KeyError, ValueError)`, `exc.args[0]`.
5. **Concept questions before coding:**
   1. Why is the `finish` action checked before the step limit?
   2. Why does an unknown ratio become an observation and not an error?
   <details><summary>Answer key (tutor only)</summary>
   1. A finish on the last allowed step should return the lookups so far without a warning.
   2. The model can read the message and correct itself on the next step; an exception would end the run.
   </details>
6. **Pseudocode:**
   1. Build the tool bound to `state["ratios"]`.
   2. Loop up to `MAX_TOOL_STEPS`: ask for a `ToolAction` with the observations so far.
   3. On `InvalidReply`, return the lookups with a warning.
   4. On `finish`, return the lookups.
   5. Otherwise run the tool; catch `KeyError` and `ValueError`; append `name year = value` or `error: ...`.
   6. After the loop, return the lookups with the step-limit warning.
7. **Learner writes:** `ratio_lookups`; `_run_tool`; the four tests (one lookup then finish, unknown ratio, step limit, invalid reply), plus the malformed-year test.
8. **Review checklist (tutor):**
   - The model's arguments are only `name` and `year`.
   - `_run_tool` catches both `KeyError` and `ValueError`.
   - The step-limit warning text is exactly `ratio lookups stopped after 3 steps`.
   - The prompt never contains a value (test `test_ratio_step_prompt_lists_names_and_years_but_no_values`).
9. **Common mistakes:** a loop that counts `finish` as a step; an exception from the tool that stops the graph; a tool whose closure is rebuilt with the wrong ratios.
10. **Verify:** `pytest tests/test_ratio_lookup.py -q`. Pass: 5 passed.
11. **Known reference issues:** `tool.invoke` must re-raise `KeyError` and `ValueError` unchanged. Confirm on the first install (code README "Verify on first install").
12. **Recall questions after the stage:**
    1. What is the most steps this loop can make?
    2. Who picks the number the analysts see?
    3. What does the analyst see when the loop stops on the limit?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: three; the bound is tested.
    2. Points: code.
    3. Points: partial lookups, labelled.
    </details>
13. **Done when:** the lookup tests pass and the learner can explain why the model never supplies a value.

### Stage 6.3: Bull, bear and PM nodes, the output guardrail, and the graph wiring

1. **Goal:** the analysts write text; the PM writes the rationale; numbers the PM invents become a warning; the graph runs in order.
2. **Files the learner creates or edits:** `app/agents/trade_call.py`, `app/graph.py` (`build_graph`), `tests/test_trade_call.py`, `tests/test_graph.py` (the happy path, later).
3. **Reference:** `code/app/agents/trade_call.py:19-74` (`_facts` 19, `bull_analyst` 28, `bear_analyst` 32, `portfolio_manager` 36-74, with the 27 Nov warnings for a key risk that names no ratio and for account-like numbers); `code/app/finance/guards.py:37-40` (`unsupported_numbers`); `code/tests/test_guards_extra.py`; `code/app/graph.py:76-145` (`build_graph`, the node registrations at 122-132 and the edges at 134-145).
4. **Concepts to look up:** `StateGraph.add_node`, `add_edge`, `add_conditional_edges`, `END`, `START`, `model_dump()`.
5. **Concept questions before coding:**
   1. Why does the PM's output guardrail not change the stance?
   2. Why are the nodes named functions and not lambdas?
   <details><summary>Answer key (tutor only)</summary>
   1. The stance is code. The guardrail reports the words; it does not decide the call.
   2. A traceback names the step that failed.
   </details>
6. **Pseudocode:**
   1. `portfolio_manager`: take the latest year; compute the stance and the watchlist in Python; ask for `PMNotes`; on `InvalidReply`, return a `TradeCall` with the stance and a warning.
   2. Build the facts text from the ratios, the bull case and the bear case; `unsupported_numbers` on the PM's two fields.
   3. Return the `TradeCall` dict; add a warning if any number is unsupported.
   4. `build_graph`: add nodes in order; add edges; the conditional edge after the news evaluation sends the flow back to the writer or on to the bull analyst.
7. **Learner writes:** the three analyst and PM functions; the edges in `build_graph`; `test_python_stance_overrides_the_stance_the_model_names`, `test_a_number_the_pm_invents_is_reported_as_a_warning`, `test_watchlist_comes_from_python_and_has_three_items`.
8. **Review checklist (tutor):**
   - `stance` and `watchlist` come from Python before the model is called.
   - `unsupported_numbers` runs on the PM's words and the facts, not on the stance.
   - Every node is a named function in `build_graph`.
   - The edges match DESIGN section 5, including the news loop's conditional edge.
9. **Common mistakes:** taking the stance from `PMNotes`; a PM prompt without the fixed stance; an edge that skips the news loop.
10. **Verify:** `pytest tests/test_trade_call.py -q`. Pass: 5 passed (the three original and the two new).
11. **Known reference issues:** `build_graph` returns a compiled graph; the batch run is tested end to end only in Phase 7 (`test_graph.py`).
12. **Recall questions after the stage:**
    1. What does the PM's rationale control?
    2. What does the output guardrail check?
    3. Which node runs after the PM in Phase 7?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: words only; the stance is fixed.
    2. Points: numbers; meaning is a live eval.
    3. Points: the journal, then the memory write.
    </details>
13. **Done when:** the trade-call tests pass and the learner can draw the graph from memory with the news loop's edge.

<details><summary>Phase 6 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*: `test_decision.py` (9), `test_ratio_lookup.py` (5), `test_trade_call.py` (5). Under *Read statically*: the graph edges against DESIGN section 5. Under *Untested*: whether the live rationale's claims match the ratios (a live eval).
- **Four senior interview questions:**
  1. Why does the stance come from Python? Hint: the same ratios give the same call; a model upgrade cannot change it silently.
  2. The model names a different stance. What happens? Hint: the test `test_python_stance_overrides_the_stance_the_model_names`; the output keeps the Python stance.
  3. What is the output guardrail for, and what does it miss? Hint: it finds invented numbers; it cannot tell a wrong claim with the right number.
  4. Why use a list of named nodes? Hint: a traceback points at the step; a lambda hides it.
</details>

---

## Phase 7: Episodic journal, market failures and offline evals (extra)

Delivers: the Lab 2C journal page, the market failure path, the memo with links and the watchlist, the CLI with `--as-of`, and the offline eval table. Done when: `test_journal.py` and `test_graph.py` pass with nine model calls, `test_market.py` passes, and `python -m app.evals` prints 100 percent on both rows.

### Stage 7.1: The journal page (Lab 2C)

1. **Goal:** after each run, the model writes one journal page as typed JSON; the graph files its first lesson with the stance note.
2. **Files the learner creates or edits:** `app/agents/journal.py`, `app/finance/schemas.py` (`EpisodicNote`), `tests/test_journal.py`, and the `write_journal` wiring in `app/graph.py`.
3. **Reference:** `code/app/agents/journal.py:11-28` (`_run_facts` 11, `write_journal` 22); `code/app/finance/schemas.py:100-106` (`EpisodicNote`); `code/app/finance/prompts.py:99-109` (`journal_prompt`); `code/app/graph.py:64-73` (`write_memory`), `:119-120` (the journal node), `:131` (its `add_node`) and `:143-144` (its edges).
4. **Concepts to look up:** `EpisodicNote`, `model_dump()`, `dict.get(...) or [...]`, the Lab 2C "journal, cabinet, retrieve" idea.
5. **Concept questions before coding:**
   1. Who chooses the key the journal is filed under?
   2. Why does a skipped journal still save the stance note?
   <details><summary>Answer key (tutor only)</summary>
   1. Code: `user_id` from config. The journal never chooses a key.
   2. The stance is the decision; the journal is commentary. A missing journal should not lose the record.
   </details>
6. **Pseudocode:**
   1. `_run_facts(state)`: ticker, as-of date, the Python stance and key risk, the bull and bear cases, the warnings so far.
   2. `write_journal(state, llm)`: `ask_json` with `journal_prompt`; on `InvalidReply`, return `{"journal": {}, "warnings": [...]}`; else return the dict.
   3. `write_memory`: take `key_points[0]` if present, else `"no journal"`; the note starts with the ticker and the stance.
7. **Learner writes:** `EpisodicNote`; `_run_facts`; `write_journal`; the journal node and edges; `test_valid_journal_page_is_returned_as_a_dict`, `test_bad_journal_reply_is_skipped_with_a_warning`, `test_journal_key_points_are_limited_to_three`.
8. **Review checklist (tutor):**
   - `key_points` has the 1 to 3 limit in the schema.
   - `write_memory` handles an empty journal.
   - The journal prompt says "do not add market news".
   - The graph edge order is `portfolio_manager` → `write_journal` → `write_memory` → END.
9. **Common mistakes:** saving the whole journal as the note (the test expects the stance first); letting the journal raise; a journal prompt that asks for a user id.
10. **Verify:** `pytest tests/test_journal.py -q`. Pass: 3 passed.
11. **Known reference issues:** the in-memory vector cabinet (Lab 2C's search by meaning) is built in Phase 9 (Stage 9.3), with a fake embedding in tests. The live store with real embeddings is reference code not written. Say so in the evidence ledger.
12. **Recall questions after the stage:**
    1. What does the journal add that the stance note does not?
    2. Why is the recall "the newest three notes" and not "the most similar"?
    3. What is the risk of storing model text as a memory?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: lessons and context.
    2. Points: no embeddings; recency only.
    3. Points: a bad lesson can recur; it is labelled and reviewable.
    </details>
13. **Done when:** the journal tests pass and the learner can explain why a missing journal still leaves a stance note.

### Stage 7.2: The market failure path

1. **Goal:** a failing price source becomes a warning and the run goes on; the yfinance adapter sits behind the port and is never called in tests.
2. **Files the learner creates or edits:** `app/market/yfinance_source.py`, `tests/test_market.py` (the failure test).
3. **Reference:** `code/app/market/yfinance_source.py:11-33`; `code/app/graph.py:24-52` (`load_company`, the `try` at 35-38); `code/tests/test_market.py:33-53`.
4. **Concepts to look up:** `except MarketDataError`, `raise ... from exc`, `yfinance.Ticker(...).history(period=...)`, `Decimal(str(float))`.
5. **Concept questions before coding:**
   1. Why is the yfinance import inside the method?
   2. Why convert the float with `str()` before `Decimal`?
   <details><summary>Answer key (tutor only)</summary>
   1. The package imports without yfinance installed; only the live path needs it.
   2. `str()` keeps the digits the feed printed. `Decimal(float)` keeps the binary error.
   </details>
6. **Pseudocode:**
   1. `latest_price(ticker)`: call yfinance inside a `try`; any exception becomes `MarketDataError` with `from exc`.
   2. If the history is empty, raise `MarketDataError`.
   3. Build a `PriceQuote` with the last close, quantized to 4 places.
   4. `load_company`: catch `MarketDataError`; add a warning; set price to `None`.
7. **Learner writes:** `YFinanceSource.latest_price`; the failure test with `BrokenSource`.
8. **Review checklist (tutor):**
   - Every exception from the library is wrapped, so the graph sees only `MarketDataError`.
   - The test checks `update["price"] is None` and the exact warning text.
   - No test calls `YFinanceSource`.
9. **Common mistakes:** catching only one exception type; a float price; a test that calls the network.
10. **Verify:** `pytest tests/test_market.py -q`. Pass: 3 passed.
11. **Known reference issues:** the yfinance adapter has no offline test; it needs the network. The code README lists it as untested.
12. **Recall questions after the stage:**
    1. Does a price failure stop the trade call?
    2. Why is `from exc` used?
    3. Where would a cache go?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: no; a warning.
    2. Points: traceback chain.
    3. Points: the adapter; the graph is unchanged.
    </details>
13. **Done when:** the failure test passes and the learner can say what the memo shows when the price is missing.

### Stage 7.3: The memo, the CLI and the offline evals

1. **Goal:** the memo shows the stance, the watchlist, the cited news links, the warnings and the disclaimer; the CLI takes `--as-of`; the eval table prints.
2. **Files the learner creates or edits:** `app/memo.py`, `app/cli.py`, `app/evals.py`, `tests/test_graph.py` (end-to-end).
3. **Reference:** `code/app/memo.py:10-45` (`_bullet_with_links` 10, `build_memo` 16); `code/app/cli.py:18-45`; `code/app/evals.py:22-48` (`ratio_check` 22, `stance_check` 29, `main` 38); `code/tests/test_graph.py` (happy path, three-round, memory isolation, the note's lesson, the bad ticker, missing user id).
4. **Concepts to look up:** `re.findall`, `argparse` with `type=Path` and `default`, `sum(... for ...)`, `"; ".join`, `SystemExit` codes.
5. **Concept questions before coding:**
   1. Why does the disclaimer come from code and not from the model?
   2. Why does the eval script return a non-zero code on a miss?
   <details><summary>Answer key (tutor only)</summary>
   1. A model can drop a disclaimer. Code cannot forget it.
   2. A non-zero exit makes the eval usable as a gate in a script.
   </details>
6. **Pseudocode:**
   1. `_bullet_with_links(bullet, news)`: find the cited ids; append their URLs in parentheses.
   2. `build_memo(state)`: title with ticker and as-of; stance; rationale; key risk; watchlist lines; price if present; ratios by year; summary points and guidance; news bullets with links; the bull and bear text; warnings; the disclaimer.
   3. `cli.main`: parse `--user-id`, `--ticker`, `--as-of` (default 2026-11-20), `--data-dir`, `--max-tokens`; build the graph; invoke with `{ticker, as_of}` and config `user_id`; print the memo.
   4. `evals.main`: print the rows; return 1 if any row misses.
7. **Learner writes:** `_bullet_with_links`; `build_memo`; the CLI argument for `--as-of`; `ratio_check`, `stance_check`, `main`; the end-to-end tests.
8. **Review checklist (tutor):**
   - The memo always prints the disclaimer, including when there are warnings.
   - `_bullet_with_links` never prints an empty link list.
   - The CLI passes `as_of` in the input, not in the config.
   - `main` exits 1 when a row misses.
9. **Common mistakes:** a memo that crashes when `summary` is `{}`; passing `as_of` in config; an eval that prints 100 percent on a broken fixture.
10. **Verify:** `pytest -q` from `code/` (the whole suite, offline). Then `python -m app.evals`. Pass: both rows at 100 percent. Live: `python -m app.cli --user-id user-asha --ticker BHLX --as-of 2026-11-20` only after `.env` is set.
11. **Known reference issues:** the CLI's `--as-of` default matches the fixture news dates; a live run with today's date will find no in-window news (documented in the code README).
12. **Recall questions after the stage:**
    1. What must a reviewer see in the memo before trusting it?
    2. Why is the as-of date printed in the title?
    3. What does `python -m app.evals` prove, and what does it not?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: the stance and its reasons, the checks, the warnings, the disclaimer.
    2. Points: a stale date is visible to the reader.
    3. Points: fixture maths and rules; not the live model or the rationale's truth.
    </details>
13. **Done when:** `pytest -q` is green offline, `python -m app.evals` prints 100 percent, and the learner's memo for the fixture shows every section.

<details><summary>Phase 7 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** under *Ran & Passed*: the full `pytest -q` count, the eval table, `test_journal.py`, `test_market.py`. Under *Read statically*: the adapter and the memo. Under *Untested*: the live CLI run, the live summary and PM quality, the yfinance adapter, the vector cabinet (not built).
- **Four senior interview questions:**
  1. Why separate the adapter from the port? Hint: the graph is stable when the source changes; tests use a stub.
  2. A price feed fails. What does the reader see? Hint: a warning in the memo; the trade call does not depend on it.
  3. What does the eval table measure, and what is out of its reach? Hint: exact maths and rule cases; not the model's wording.
  4. The journal writes a bad lesson. How does it hurt the next run, and how do you limit it? Hint: it is labelled context, capped at 50 notes, and reviewable.
</details>

---

## Phase 8: Ship and retro

Delivers: a clean-checkout run, the learner's README, the linked ADRs and the evidence ledger. Done when: `pytest` runs green offline on a clean checkout, the README steps reproduce the CLI output, every ADR is referenced in DESIGN.md, and the ledger lists what is *Ran & Passed*, *Read statically* and *Untested*.

### Stage 8.1: Clean-checkout run

1. **Goal:** a new virtual environment installs the requirements and runs the offline suite and the evals.
2. **Files the learner creates or edits:** none in the package; the learner's `code/README.md` setup section.
3. **Reference:** `code/README.md` "Setup", "Offline tests" and "Verify on first install"; `code/requirements.txt`.
4. **Concepts to look up:** `python -m venv`, `pip install -r`, `python -m pytest`, `pytest.ini` `testpaths`.
5. **Concept questions before coding:**
   1. Why run the tests from `code/` and not from the repo root?
   2. What does "clean checkout" prove that a working folder does not?
   <details><summary>Answer key (tutor only)</summary>
   1. `pytest.ini` and the package path are relative to `code/`.
   2. No stray files, no local `.env`, no cached state. The tests must pass without the learner's machine.
   </details>
6. **Pseudocode:**
   1. Create a new venv; install requirements.
   2. Run `python -m pytest`; read the summary line.
   3. Run `python -m app.evals`; check both rows.
   4. Record any import error under "Verify on first install".
7. **Learner writes:** the setup steps in their own README; a short list of what failed, if anything.
8. **Review checklist (tutor):**
   - No test needs `.env`.
   - The README steps match the commands that were run.
   - Any failure is recorded as *Untested* or *Read statically*, not hidden.
9. **Common mistakes:** running in an old venv; writing "passed" without the count; a README that skips the `cd code` step.
10. **Verify:** `python -m pytest -q` and `python -m app.evals` from a fresh venv.
11. **Known reference issues:** nothing has been run on any machine. The first run is the test of this build.
12. **Recall questions after the stage:**
    1. Why is a clean run a stronger claim than a passing local run?
    2. What goes in the ledger's *Untested* list?
    3. What does the eval table not show?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: no local state; reproducible.
    2. Points: live calls, the network, anything not executed.
    3. Points: live rubric and rationale quality.
    </details>
13. **Done when:** the clean-venv run is recorded in the learner's README with the counts.

### Stage 8.2: Learner README, linked ADRs and the evidence ledger

1. **Goal:** the learner's README describes setup, the offline tests, the live run by variable names only, and the limits. DESIGN.md links ADR-001 to ADR-007. The evidence ledger is written.
2. **Files the learner creates or edits:** the learner's `code/README.md`; the ADR links in `docs/DESIGN.md`.
3. **Reference:** `code/README.md` "Decisions" and "Not tested here"; `code/docs/adr/` (seven files).
4. **Concepts to look up:** the README as a reviewer document; an evidence ledger (*Ran & Passed*, *Read statically*, *Untested*); ADR structure (Status, Context, Options, Decision, Consequences); `grep -n "ADR-00" docs/DESIGN.md` as a check.
5. **Concept questions before coding:**
   1. Why does the README list variable names and never values?
   2. Why does an ADR list options you rejected?
   <details><summary>Answer key (tutor only)</summary>
   1. Names are safe to publish; values are secrets (AGENTS.md).
   2. A reviewer must see the trade-off, not only the choice. A rejected option is evidence that you considered it.
   </details>
6. **Pseudocode:**
   1. Write the README sections: what it does, layout, setup, offline tests, live run (names only), decisions, not tested.
   2. Check each ADR is named in DESIGN.md with `grep -n "ADR-00" docs/DESIGN.md`.
   3. Write the ledger as three short lists.
7. **Learner writes:** the README; the ledger; the ADR check.
8. **Review checklist (tutor):**
   - No value from `.env` appears in any file (`grep` for the key names only).
   - Every ADR from ADR-001 to ADR-007 appears in DESIGN.md.
   - The ledger has three lists, and *Untested* is not empty.
9. **Common mistakes:** a README that claims a live result; an ADR without options; a ledger that moves untested items to *Ran & Passed*.
10. **Verify:** `grep -c "ADR-00" docs/DESIGN.md` returns at least seven hits; `grep -rn "AZURE_API_KEY=" --include=*.md .` returns nothing with a value after the equals sign.
11. **Known reference issues:** `DESIGN.md` section 4 cites ADR-004 to ADR-006; section 12 cites ADR-005 for the live search adapter.
12. **Recall questions after the stage:**
    1. What is the difference between *Read statically* and *Untested*?
    2. Why keep the scope table in DESIGN.md?
    3. What is the one thing the README must never contain?
    <details><summary>Recall answer points (tutor only)</summary>
    1. Points: reading versus running.
    2. Points: traceable coverage and honest exclusions.
    3. Points: secret values.
    </details>
13. **Done when:** the README, the ledger and the ADR check are complete, and the learner can defend the four interview answers in Phase 8's closing block.

<details><summary>Phase 8 end: Evidence Ledger and interview questions (tutor only)</summary>

- **Evidence Ledger prompt:** the final ledger. *Ran & Passed*: the offline test count and the eval table, once the learner has run them. *Read statically*: the graph edges, the adapter, the news rules, the guardrails. *Untested*: the live model's JSON adherence, the live summary and rationale quality, the yfinance adapter, the restart behaviour, the vector cabinet (not built).
- **Four senior interview questions:**
  1. What would you measure first before trusting the live memo? Hint: rubric pass rate and rationale claims first, because they decide whether the summary and the call can be trusted. Latency and cost come after.
  2. The stance is code, but the reasons are the model's. What is the risk, and what is the mitigation? Hint: the reasons can mislead. The output guardrail checks numbers; a live eval checks claims.
  3. Episodic memory is a list per user. What breaks at scale, and what would you change? Hint: all notes are read on every run; move to a store with a `user_id` filter and similarity search.
  4. Where would a second developer break this design first? Hint: the import order and the live-only paths; the phase-by-phase test files are the guard.
</details>

## Phase 9: Site extras, maths, consistency, memory and guardrails (27 Nov open-items pass)

One line: the offline items the site asks for that Phases 0 to 8 did not build (trend, surprise, self-consistency, the forgetting curve, the vector cabinet, the guardrail extras). Done when: `pytest -q` passes the new files (`test_trend.py`, `test_surprise_and_consistency.py`, `test_decay_and_cabinet.py`, `test_guards_extra.py`, `test_ratio_modules.py`). The live parts stay reference-not-written (DESIGN open question 15).

### Stage 9.1: Trend detector and earnings surprise (site 2.5, plain Decimal)

1. **Goal:** `moving_average` and `trend_label` compare today's 20-day average with the one five days earlier. `surprise_pct` gives the beat or miss as a percentage. Both are plain arithmetic, with no LLM.
2. **Files the learner creates or edits:** `app/finance/trend.py` (new), `app/finance/surprise.py` (new), `tests/test_trend.py` (new), `tests/test_surprise_and_consistency.py` (the surprise tests).
3. **Reference:** `code/app/finance/trend.py:8-10` (constants), `:13-18` (`_check_prices`), `:21-31` (`moving_average`), `:34-46` (`trend_label`); `code/app/finance/surprise.py:8` (`PCT_PLACES`), `:11-17` (`surprise_pct`), `:20-26` (`surprise_label`).
4. **Concepts to look up:** `decimal.Decimal`, `Decimal.quantize`, `ROUND_HALF_EVEN`, `sum(..., Decimal(0))`, slicing `prices[end - window:end]`, `pytest.raises(match=...)`.
5. **Concept questions before coding:**
   - Q: Why is `Decimal` used for prices and EPS, when a float would print the same?
     <details><summary>Answer key (tutor only)</summary>Floats carry binary rounding error, so a moving average or a percentage can drift by a last digit. Decimal keeps the decimal digits the bank will quote. The code refuses floats so the rule is enforced.</details>
   - Q: Why is an unchanged average a Downtrend?
     <details><summary>Answer key (tutor only)</summary>The site's rule is `today > earlier`, a strict comparison. The code keeps the site's rule and the docstring says so. A flat series is a judgement call; the learner may prefer a third label.</details>
6. **Pseudocode:**
   1. `_check_prices`: every value is a `Decimal` above zero, else `ValueError`.
   2. `moving_average(prices, window)`: for each end index from `window` to `len(prices)`, sum the slice and divide by `window`, quantize to 0.01.
   3. `trend_label(prices, window, lookback)`: compute the averages; if there are not more than `lookback` averages, raise `ValueError` with the number of prices needed; return "Uptrend" if the last average is above the one `lookback` steps back, else "Downtrend".
   4. `surprise_pct(actual, consensus)`: refuse floats and a consensus of zero or less; return `(actual - consensus) / consensus * 100` quantized to 0.01.
   5. `surprise_label(pct)`: "beat" above zero, "miss" below, "in line" at zero.
7. **Learner writes:** `trend.py` with the constants, `_check_prices`, `moving_average`, `trend_label`; `surprise.py` with `surprise_pct` and `surprise_label`; the tests in the two files.
8. **Review checklist (tutor):**
   - The `trend_label` index is `averages[-1 - lookback]`, which is five steps back for the default `lookback`.
   - `moving_average` raises when there are fewer prices than the window, with the number needed in the message.
   - Floats are refused, not silently converted.
   - `surprise_pct` checks consensus before dividing.
   - Nothing imports an LLM or a network client.
9. **Common mistakes:**
   - Off-by-one slices, such as `prices[end - window:end + 1]`. Spot it by counting the window length in a test.
   - Dividing by the window before the sum is finished, or using `len(chunk)`. Spot it with the 1..20 test.
   - Using `round()` on Decimal instead of `quantize`. Spot it in the output digits (`10.50`).
10. **Verify:** from `code/`, `python -m pytest -q tests/test_trend.py tests/test_surprise_and_consistency.py`. Pass: all tests in both files green, including `4.17` for the site example and the too-few-prices cases.
11. **Known reference issues:** the trend output is not fed into the memo (DESIGN open question 7). The site's 20-day rule uses trading days; the code counts list positions, so pass a list of trading-day closes only.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does `trend_label` need `window + lookback` prices, not `window`? Points: one average needs a window; a lookback needs a second average to compare with.
    2. What does a beat of 4.17 percent say, and what does it not say? Points: EPS above consensus; it says nothing about the stock price reaction.
    3. Which rule did the site give for the trend, and where does the code keep it? Points: strict greater-than; documented in the `trend_label` docstring and the test for a flat series.
    </details>
13. **Done when:** the site example returns `4.17`, the rising and falling series give the right labels, and the too-few-prices cases raise.

### Stage 9.2: Self-consistency vote and the guardrail extras (site 2.5 and 2.6)

1. **Goal:** `self_consistency` runs one chain-of-thought prompt several times, reads each `FINAL:` line and returns the majority, or `None` on a tie. The output guards report account-like numbers and risks that name no ratio.
2. **Files the learner creates or edits:** `app/finance/consistency.py` (new), `app/finance/guards.py` (the three additions), `app/agents/trade_call.py` (the warnings), `tests/test_surprise_and_consistency.py` (the vote tests), `tests/test_guards_extra.py` (new), and `tests/test_trade_call.py` (the one changed assertion).
3. **Reference:** `code/app/finance/consistency.py:13-14` (`FINAL_PREFIX`, `DEFAULT_PATHS`), `:17-26` (`parse_final`), `:29-36` (`majority`), `:39-44` (`self_consistency`); `code/app/finance/guards.py:43` (`ACCOUNT_LIKE`), `:46-50` (`check_not_restricted`), `:53-55` (`account_like_numbers`), `:58-64` (`risks_without_ratio`); `code/app/agents/trade_call.py:35-71` (the warnings after the PM reply).
4. **Concepts to look up:** `collections.Counter.most_common`, `str.splitlines`, `str.startswith`, `re` lookarounds `(?<!\d)`, `re.escape`, `\b` word boundaries, `langchain_core.runnables.Runnable`.
5. **Concept questions before coding:**
   - Q: Why must the labels come from a fixed last line?
     <details><summary>Answer key (tutor only)</summary>Free text cannot be counted. A fixed `FINAL:` line makes the vote a dictionary count, and a reply without it fails fast.</details>
   - Q: Why does a tie return `None` rather than the first label?
     <details><summary>Answer key (tutor only)</summary>The first label in a tie depends on call order, which is noise. `None` tells the caller to decide, which is the honest result.</details>
6. **Pseudocode:**
   1. `parse_final(reply)`: take the last line; it must start with `FINAL:` and have a label, else `ValueError`.
   2. `majority(labels)`: count; if the top two counts are equal, return `None`; else the top label.
   3. `self_consistency(llm, prompt, paths)`: refuse `paths < 1`; call `ask_text` `paths` times; parse each; return `(majority(labels), labels)`.
   4. `risks_without_ratio(risks, keys)`: for each key build a whole-word pattern with spaces for underscores; keep the risks that match none.
   5. `account_like_numbers(text)`: the sorted set of digit runs of eight or more.
   6. In `trade_call.py`, collect the three warnings and set `update["warnings"]` only when the list is not empty.
7. **Learner writes:** the functions in `consistency.py`; the three guard functions in `guards.py`; the warning block in `trade_call.py`; the tests named in the file list.
8. **Review checklist (tutor):**
   - `parse_final` reads `splitlines()[-1]`, so a `FINAL:` line in the middle does not count.
   - `majority` compares the top two counts, not only the top one.
   - `risks_without_ratio` uses word boundaries, so "people" does not match "pe".
   - `account_like_numbers` does not match `FY2025`, a 4-digit year.
   - The old test in `test_trade_call.py` now checks the first warning and that a "names no ratio" warning exists.
9. **Common mistakes:**
   - Matching `pe` inside "people". Spot it in the `test_ratio_names_match_whole_words_only` test.
   - Returning the first label on a tie. Spot it in the 2-2-1 test.
   - Forgetting `paths < 1` is refused. Spot it in the review of the first line of `self_consistency`.
10. **Verify:** `python -m pytest -q tests/test_surprise_and_consistency.py tests/test_guards_extra.py tests/test_trade_call.py`. Pass: all green, including the tie test and the two new warnings.
11. **Known reference issues:** the vote is wired into the PM node behind a flag that is off by default (DESIGN open question 8, Stage 9.4). The risk check finds names, not truth (open question 12). The restricted list is empty by default (open question 9, Stage 9.4).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a majority of 3 out of 5 buy you that one call does not? Points: it reduces variance in the label; it costs five calls.
    2. Why is a guard that reports a warning different from one that raises? Points: the memo still ships with the warning; a raise would stop the run. Name the trade-off.
    3. What can `risks_without_ratio` not catch? Points: a vague risk that names a ratio; whether the risk is true.
    </details>
13. **Done when:** the tie test returns `None`, the account-number and ratio-name guards pass, and `test_trade_call.py` is green.

### Stage 9.3: Forgetting curve and the episodic cabinet (site 2.4 and 2.8)

1. **Goal:** `retention(age, recalls)` falls with age and each recall doubles stability. `EpisodicCabinet` files notes per user with an embedding, ranks them by similarity times retention, and gives each returned note one recall.
2. **Files the learner creates or edits:** `app/memory/decay.py` (new), `app/memory/cabinet.py` (new), `app/memory/store.py` (the public `require_user`), `tests/test_decay_and_cabinet.py` (new).
3. **Reference:** `code/app/memory/decay.py:11` (`BASE_STABILITY_DAYS`), `:14-19` (`stability`), `:23-27` (`retention`); `code/app/memory/cabinet.py:17-32` (`_Entry`, `Recall`), `:35-43` (`cosine`), `:46-52` (`EpisodicCabinet.__init__`), `:54-65` (`put`), `:67-86` (`query`); `code/app/memory/store.py:14-18` (`require_user`).
4. **Concepts to look up:** `math.exp`, `math.sqrt`, `dataclasses.dataclass(frozen=True)`, `langchain_core.embeddings.Embeddings` (`embed_documents`, `embed_query`), `list.sort(key=..., reverse=True)`, `del list[: -n]`.
5. **Concept questions before coding:**
   - Q: What does a recall do to the curve?
     <details><summary>Answer key (tutor only)</summary>It doubles the stability, so the same age gives a higher retention. The note is read again, so it is stronger, as the site's forgetting-curve idea says.</details>
   - Q: Why must the cabinet take `user_id` on every call?
     <details><summary>Answer key (tutor only)</summary>Per-user isolation is an architecture rule. The `require_user` check refuses an empty id, and each user has a separate list, so no query can read another user's notes.</details>
6. **Pseudocode:**
   1. `stability(recalls, base_days)`: refuse negative recalls and a non-positive base; return `base_days * 2 ** recalls`.
   2. `retention(age_days, recalls, base_days)`: refuse a negative age; return `exp(-age / stability)`.
   3. `cosine(a, b)`: refuse different lengths; return 0.0 for a zero vector; else the dot product over the two norms.
   4. `put(user, note_id, text, day)`: check the user, refuse empty text and a duplicate id, embed the text with `embed_documents`, append, sort by day, keep the newest `max_notes`.
   5. `query(user, text, today, k)`: check the user and `k`; embed the question with `embed_query`; score each note as `cosine * retention(age, recalls)`; sort; return the top `k`; add one recall to each returned note.
7. **Learner writes:** `decay.py`; `cabinet.py` with `_Entry`, `Recall`, `cosine`, `EpisodicCabinet`; the `require_user` rename in `store.py`; the tests.
8. **Review checklist (tutor):**
   - `retention` uses the recall count at query time, before the recall is added.
   - `query` adds the recall after scoring, so a note is not boosted by its own query.
   - `put` refuses a duplicate id for the same user only.
   - `cabinet.py` imports only `require_user` and `MAX_NOTES_PER_USER` from the store.
   - No network client: the embedding object is passed in, so tests use `KeywordEmbeddings`.
9. **Common mistakes:**
   - Using `2 * recalls` instead of `2 ** recalls`. Spot it in the stability test (`stability(3) == 56`).
   - Forgetting to sort before `del entries[: -max]`, which drops the newest note. Spot it in the cap test.
   - Dividing by a zero norm. Spot it in the zero-vector test.
10. **Verify:** `python -m pytest -q tests/test_decay_and_cabinet.py tests/test_memory.py tests/test_graph.py`. Pass: all green. The recall test shows `e^-1` (0.3679) for the recalled note and `e^-2` (0.1353) for the other at 14 days.
11. **Known reference issues:** the base of 7 days is a house assumption (DESIGN open question 14). Chroma or pgvector with live embeddings is reference not written (open question 5). The graph still recalls the newest notes, not the best match (row S28).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. After three recalls, how long until a note's retention falls to 1/e with no more recalls? Points: stability is 7 times 2 to the 3, which is 56 days.
    2. Why does `put` keep the newest notes and not the most recalled ones? Points: the cap is about upkeep by age; recall ranking is a query-time choice, and the learner can change it.
    3. What would a Chroma swap change in this code, and what would stay? Points: the storage and the nearest-neighbour search change; the per-user rule, the decay and the ranking stay.
    </details>
13. **Done when:** the decay and cabinet tests pass offline, and the cap and recall tests show the behaviour in the file.

### Stage 9.4: PM stance vote behind a flag, and the restricted-ticker wiring (28 Nov build pass)

1. **Goal:** when the flag is on, the PM stance gets a self-consistency check: five AGREE or DISAGREE answers, counted in Python. The vote only adds a warning, because Python keeps the stance. With the flag off (the default), the PM makes one call, as before. The graph also refuses a restricted ticker before any data call.
2. **Files the learner creates or edits:** `app/agents/stance_vote.py` (new), `app/agents/trade_call.py` (the `vote_paths` argument and the warning block), `app/graph.py` (the `pm_vote_paths` and `restricted` arguments), `app/cli.py` (the `--pm-votes` flag), `tests/test_stance_vote.py` (new), and `tests/test_guards_extra.py` (the graph-level restricted test).
3. **Reference:** `code/app/agents/stance_vote.py:12-13` (`AGREE`, `DISAGREE`), `:16-22` (`stance_prompt`), `:25-31` (`stance_vote_warnings`); `code/app/agents/trade_call.py:36` (`vote_paths: int = 0`), `:68-69` (the vote block, after the other warnings); `code/app/graph.py:76-84` (the new `build_graph` arguments), `:31` and `:34` (`restricted` in `load_company`), `:117` (`vote_paths=pm_vote_paths`); `code/app/cli.py:28` (`--pm-votes`), `:36` (`pm_vote_paths=args.pm_votes`).
4. **Concepts to look up:** `list.extend`, default keyword arguments as a feature flag, `frozenset` and why it is hashable, `langchain_core.runnables.Runnable`, the difference between a warning and a raise, and the cost of N model calls per run.
5. **Concept questions before coding:**
   - Q: Why does the vote only add a warning and never change the stance?
     <details><summary>Answer key (tutor only)</summary>The stance is a rule in Python so that the same ratios give the same call (Module warm-up, question 3). The vote is a second opinion from the model. It can flag a doubt for a human, but it cannot overrule the rule.</details>
   - Q: Why is the flag's default zero and not five?
     <details><summary>Answer key (tutor only)</summary>Five paths are five extra model calls per run, which multiplies the cost (DESIGN section 2, the ₹10 per run target). A default of zero keeps the cost at the base level, and the learner turns the vote on when the budget allows.</details>
6. **Pseudocode:**
   1. `stance_prompt(stance, facts)`: say that Python set the stance, show the facts, and end with `FINAL: AGREE` or `FINAL: DISAGREE`.
   2. `stance_vote_warnings(llm, stance, facts, paths)`: call `self_consistency` with that prompt; return an empty list when the winner is `AGREE`.
   3. If the winner is `None`, return one "split with no majority" warning that shows every label; otherwise return one "disagrees" warning that shows every label.
   4. In `portfolio_manager`, after the other warnings and before building `TradeCall`: when `vote_paths > 0`, extend `warnings` with the vote warnings.
   5. In `build_graph`, accept `pm_vote_paths` and `restricted`, pass `vote_paths=pm_vote_paths` into the PM node, and pass `restricted` into `load_company`.
   6. In `load_company`, wrap the checked ticker with `check_not_restricted(...)` before any data call.
7. **Learner writes:** `stance_vote.py`; the `vote_paths` block in `trade_call.py`; the two arguments in `graph.py`; the `--pm-votes` flag in `cli.py`; the tests named in the file list.
8. **Review checklist (tutor):**
   - The vote block sits after the PM's own warnings, so the stance is set before the vote runs.
   - The vote uses `_facts(state)`, so the model sees the same facts as the analysts.
   - `restricted` defaults to an empty `frozenset`, so the default run is unchanged.
   - A reply without a `FINAL:` line raises, which the test `test_a_vote_reply_without_a_final_line_fails_fast` checks.
   - The graph test expects 14 prompts: nine for the happy path and five for the vote.
9. **Common mistakes:**
   - Changing `stance` from the vote result. Spot it in `test_a_disagreeing_majority_warns_and_keeps_the_python_stance`.
   - Calling the vote when `vote_paths` is 0, which costs five calls by surprise. Spot it in `test_the_pm_makes_one_call_when_the_vote_is_off`.
   - Checking the restricted list after the data call. Spot it in `test_the_graph_stops_a_restricted_ticker_before_any_data_call`, which expects no data call.
10. **Verify:** from `code/`, `python -m pytest -q tests/test_stance_vote.py tests/test_guards_extra.py tests/test_trade_call.py tests/test_graph.py`. Pass: all green, with the 14-prompt count in the graph test.
11. **Known reference issues:** the vote's prompt is a reference wording and has not been judged on a live model (DESIGN open question 8). The restricted list is a fictional placeholder (open question 9). Live runs are not part of this stage.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a DISAGREE majority change in the memo, and what does it leave alone? Points: it adds a warning; the stance and the watchlist stay as Python set them.
    2. Why is a split vote returned as a warning and not as a fallback label? Points: a tie has no honest winner; the memo says so and a person decides.
    3. What is the cost of `--pm-votes 5` for one run? Points: five extra model calls, on top of the base calls; the learner checks it against the per-run budget.
    </details>
13. **Done when:** the vote tests pass with the flag off and on, the restricted ticker stops the run before the data call, and the full suite is green.

**Phase 9 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the offline tests of the phase), *Read statically* (the ratio split, the guard wiring in `trade_call.py`), and *Untested* (the live parts: Chroma, live embeddings, the live news source, a live PM vote).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why does a forgetting curve belong in code and not in the prompt? Hint: the ranking must be reproducible and tested; the LLM cannot be trusted with a number.
2. What does a recall-based ranking do to fairness between users? Hint: per-user lists; a heavy user's recalls do not affect another user.
3. When is a majority vote over five calls worth its cost? Hint: the decision's cost of being wrong against five times the tokens; the learner's budget.
4. What does the risk-to-ratio check prove, and what does it not? Hint: a name is not a truth; a live eval is needed for claims (open question 12).
</details>
