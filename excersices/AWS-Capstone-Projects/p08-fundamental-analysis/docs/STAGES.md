# p08 Fundamental analysis: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p08-fundamental-analysis/`. Reference: `excersices/AWS-Capstone-Projects/p08-fundamental-analysis/code/`.

Path convention: every path in this guide is relative to the learner folder root and mirrors the reference `code/` layout. So `app/ratios.py` means `excersices/Capstone-Practice/p08-fundamental-analysis/app/ratios.py`. If the learner puts everything under a `code/` folder instead, add `code/` to every path and to every verify command.

Run every verify command from the learner folder root (the folder that holds `pytest.ini`).

Tutor note on phase order: `docs/PHASES.md` puts `synthesis.py` in P5, but the P4 tests (`test_fan_out...` and `test_pm_receives...`) need a portfolio manager node and a verdict. So this guide teaches the portfolio manager's happy path in Stage 4.2 and its error branches in Stage 5.1. Tell the learner this at the start of Phase 4.

Reference status (read statically on this guide's date, nothing run): `code/README.md` says "Status: written, not run yet". Treat every reference value as unverified until the learner's own run passes.

## Module warm-up (once, before Phase 1)

Ask these four, one at a time. Let the learner answer before you show a key.

1. Why build `Decimal("0.1")` from a string and not `Decimal(0.1)`? <details><summary>Answer key (tutor only)</summary>A float 0.1 is a binary approximation, so the Decimal inherits its error. A string gives the exact decimal value. This is also why money fields refuse bare JSON numbers (the JSON parser makes them floats first).</details>
2. What does `ROUND_HALF_EVEN` do to `0.12345` at 4 decimal places, and why use it over half-up? <details><summary>Answer key (tutor only)</summary>It gives `0.1234`, because the digit before the 5 is even. Banker's rounding avoids a systematic upward bias when many values are rounded. The test `test_rounding_is_half_even` checks this.</details>
3. An analyst's narrative quotes a margin. Where does that number come from, and what is the LLM allowed to do with it? <details><summary>Answer key (tutor only)</summary>Python computes the number (`metrics.py`) and passes it in the prompt as text. The LLM may only repeat it. It never computes, sets a stance or sets a verdict (DESIGN section 4, ADR-002).</details>
4. Two LangGraph nodes write the same state key in one step, and the key has no reducer. What happens? <details><summary>Answer key (tutor only)</summary>LangGraph raises an error, because it cannot merge two writes into a key that holds one value. A list key with `operator.add` merges them by concatenation. This is why `reports` needs a reducer (`app/state.py`).</details>

---

## Phase 0: Scaffold (P0)

Delivers the folder layout, config files, the fictional fixture, the scripted replies and a fail-fast LLM helper. Done when: `pytest --collect-only` shows no import errors, and `conftest.py` loads the fixture and the scripted replies.

### Stage 0.1: Skeleton and config

**Goal:** the learner folder has the package and config files, and pytest runs with zero tests and no import errors.

**Files the learner creates or edits:** `requirements.txt`, `pytest.ini`, `.env.example` (names only), `app/__init__.py`, `app/core/__init__.py`, `tests/__init__.py`.

**Reference:** `code/requirements.txt:1-7`, `code/pytest.ini:1-3`, `code/app/__init__.py` (empty), `code/app/core/__init__.py` (empty), `code/tests/__init__.py` (empty), `code/.env.example` (names only; this guide did not read its contents, so check the names against `code/app/core/llminfo.py:19-21`).

**Concepts to look up:** `pytest.ini` keys `pythonpath` and `testpaths`; `pytest --collect-only`; lower-bound pins (`>=`); `python-dotenv`; `pydantic>=2.7`.

**Concept questions before coding:**
1. Why does `pytest.ini` set `pythonpath = .`? <details><summary>Answer key (tutor only)</summary>So `from app...` and `from tests.fakes import ...` resolve when pytest runs from the project root.</details>
2. Why are the requirements lower bounds and not exact pins? <details><summary>Answer key (tutor only)</summary>Releases move. ADR-001 says to keep lower bounds and read the changelog on each upgrade. The learner should accept this as a trade-off, not a rule.</details>
3. Why does `.env.example` list names only, with no values? <details><summary>Answer key (tutor only)</summary>Secrets never go in the repo (AGENTS.md; DESIGN N6). The example shows the shape, and the real values go in the repo-root `.env`, which stays out of git.</details>

**Pseudocode:**
1. Create the folders `app/core/` and `tests/`.
2. In `requirements.txt`, list the six packages with `>=` minimums: langgraph, langchain-core, langchain-anthropic, pydantic, python-dotenv, pytest.
3. In `pytest.ini`, add a `[pytest]` section with `pythonpath` set to the current folder and `testpaths` set to the tests folder.
4. In `.env.example`, list the three variable names used by the LLM helper, with empty values.
5. Create the three empty `__init__.py` files.

**Learner writes:**
- `requirements.txt` with the six package lines, and a comment line saying these are lower bounds.
- `pytest.ini` with `[pytest]`, `pythonpath = .` and `testpaths = tests`.
- `.env.example` with the three names and empty values.
- Empty `app/__init__.py`, `app/core/__init__.py` and `tests/__init__.py`.

**Review checklist (tutor):**
1. `.env.example` has names and empty values only. No real key, endpoint or model string.
2. `requirements.txt` lists all six packages, each with `>=`.
3. `pytest.ini` has `pythonpath = .` and `testpaths = tests`.
4. The three `__init__.py` files exist.
5. No `.env` file exists in the learner folder.
6. The `.env.example` names match `code/app/core/llminfo.py:19-21`.

**Common mistakes:**
- Real values in `.env.example`. Spot: any non-empty value after `=`.
- Wrong `testpaths` spelling. Spot: pytest reports "no tests ran" with exit code 5 even when files exist, so check the path.
- A `.env` file created in the learner folder. Spot: `ls -a` shows `.env` in the learner folder.

**Verify:** from the learner folder, `python -m pytest --collect-only -q`. Pass: no ImportError and "no tests collected". Pytest exits with code 5 when it collects nothing, and that is expected at this stage.

**Known reference issues:** none found on reading. `pip install -r requirements.txt` has never been run, so the lower bounds are untested.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 0.1</summary>
1. What does `pythonpath = .` change for imports? Good answer: it puts the project root on `sys.path`, so `app` and `tests` import from any test file.
2. Why lower bounds in `requirements.txt`? Good answer: versions move, and the ADR wants a changelog read on each upgrade, not a silent pin.
3. What must never go in `.env.example`? Good answer: real keys, real endpoints, or any value that is not a placeholder.
</details>

**Done when:** `python -m pytest --collect-only -q` runs with no ImportError, and the learner has confirmed the `.env.example` names.

### Stage 0.2: Fixture, conftest and the fail-fast LLM helper

**Goal:** the fictional company fixture and the scripted replies exist, `conftest.py` loads both, and `get_llm` raises ValueError when the three env values are missing.

**Files the learner creates or edits:** `tests/fixtures/kestrel_financials.json`, `tests/fixtures/scripted_replies.json`, `tests/conftest.py`, `app/core/llminfo.py`.

**Reference:**
- `code/tests/fixtures/kestrel_financials.json:1-55` (the learner types this data; it is input data, not logic. Check the golden values in Stage 2.2 against it).
- `code/tests/fixtures/scripted_replies.json:1-22`.
- `code/tests/conftest.py:1-19` (`company_payload` at 11-13, `scripted_replies` at 16-19).
- `code/app/core/llminfo.py:13-14` (`_env` helper), `:17-27` (`get_llm`), `:18` (`load_dotenv()`), `:19-21` (the three env names), `:22-26` (the fail-fast check).

**Concepts to look up:** `pathlib.Path(__file__).parent`; `json.loads`; `pytest.fixture`; `os.getenv`; `str.strip`; `str.rstrip`; `str.removesuffix`; `dotenv.load_dotenv`; `langchain_anthropic.ChatAnthropic`; `ValueError`.

**Concept questions before coding:**
1. Why are the fixture's money values JSON strings such as `"1210.00"`? <details><summary>Answer key (tutor only)</summary>A bare JSON number is turned into a float by `json.loads` before Decimal sees it. Stage 2.1 refuses floats for this reason.</details>
2. Why build the fixture path from `Path(__file__).parent` and not a relative string? <details><summary>Answer key (tutor only)</summary>The path then works from any working directory, so pytest finds the fixture however it is launched.</details>
3. Why should `get_llm` raise instead of returning a stub model when config is missing? <details><summary>Answer key (tutor only)</summary>AGENTS.md says to fail fast. A silent stub makes a misconfigured run look real, and the learner would only find out at the review meeting.</details>

**Pseudocode:**
1. Fixture: ticker `KCMP`, name `Kestrel Components Ltd (FICTIONAL)`, currency `USD`, and three year rows (2023, 2024, 2025). Every money field is a string. Add a `market` block with an `as_of` date, a share price and a shares-outstanding value, all as strings. The latest-year revenue is `"1210.00"`, total equity `"1100.00"`, share price `"30.00"`, shares `"100.00"`.
2. Scripted replies: one entry per role: `ratio_analyst`, `growth_analyst`, `valuation_analyst`, `risk_quality_analyst` (each with `narrative` and `key_points`), and `portfolio_manager` (with `thesis` and `what_would_change_our_mind`). Each narrative must start with a marker: `RATIO-NARRATIVE`, `GROWTH-NARRATIVE`, `VALUATION-NARRATIVE`, `RISK-NARRATIVE`, or `PM-THESIS`. Stage 4.2 tests check these markers.
3. `conftest.py`: read the fixture file into a dict, and read the replies file and re-encode each entry as a JSON string. Both are pytest fixtures, and both build paths from `Path(__file__).parent`.
4. `get_llm(max_tokens)`: load the dotenv file; read the three env values through a helper that strips whitespace; strip any trailing slash and the `/v1/messages` suffix from the endpoint; if any value is empty, raise ValueError naming the three variables but not their values; otherwise return the chat model class with model, key, base URL and max tokens.

**Learner writes:**
- `tests/fixtures/kestrel_financials.json`: three years, money as strings, plus the market block.
- `tests/fixtures/scripted_replies.json`: five role keys with the markers above.
- `tests/conftest.py`: `company_payload` and `scripted_replies` fixtures.
- `app/core/llminfo.py`: `_env` helper and `get_llm(max_tokens: int = 600)`.
- The ValueError message names the three variables only.

**Review checklist (tutor):**
1. Every money field in the fixture is a quoted string (for example `"revenue": "1210.00"`), with no bare digits.
2. The years are 2023, 2024, 2025, in ascending order.
3. `scripted_replies.json` has the five role keys, and each narrative begins with its marker.
4. `conftest.py` builds paths from `Path(__file__).parent`, not from the working directory.
5. `get_llm` raises ValueError when any of the three values is empty, and has no fallback model.
6. The error message does not print the key or the endpoint value.
7. `load_dotenv()` is called inside `get_llm`, and no `.env` value is ever printed.

**Common mistakes:**
- A bare number such as `"revenue": 1210.0`. Spot: digits with no quotes in the fixture. Stage 2.1's test refuses it.
- `os.getenv` without `.strip()`, so a trailing space passes the check and fails later. Spot: `_env` helper missing.
- A stub model returned when config is missing. Spot: any return path other than the chat model class.

**Verify:** from the learner folder, `python -m pytest --collect-only -q` has no import errors. Then `python -c "from app.core.llminfo import get_llm; get_llm()"` with no `.env` values set raises ValueError that names the three variables.

**Known reference issues:**
- `code/README.md` has no "Verify on first install" section, although the other capstone projects do. Before the first live run (Stage 6.2), check by hand that the Azure AI Foundry Claude base URL, the auth header that `ChatAnthropic` sends, and the `removesuffix("/v1/messages")` on `code/app/core/llminfo.py:19` all match the endpoint form the learner was given.
- `get_llm` sets no request timeout (`code/app/core/llminfo.py:27`). This is open in DESIGN section 12, item 4.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 0.2</summary>
1. Why must the fixture money values be strings? Good answer: `json.loads` makes bare numbers floats before Decimal sees them, and floats drift.
2. Why does `get_llm` raise? Good answer: fail fast on missing config (AGENTS.md); a silent stub would hide a misconfigured run.
3. What does `conftest.py` provide to the tests? Good answer: the fictional company dict and the five scripted replies, both loaded from files, with no network or `.env`.
</details>

**Done when:** `--collect-only` runs with no ImportError, the fixture loads as JSON, and `get_llm()` raises ValueError with no env values set.

---

## Phase 1: Decimal ratio maths (P1, extra)

Delivers `ratios.py`, `valuation.py` and `quality.py`: pure Decimal functions with no I/O and no LLM. Done when: `tests/test_ratios.py` and `tests/test_valuation_quality.py` pass, with exact values: CAGR 0.1000 from 1000 to 1210 over two years; P/E 10.00; quality 52.5 on hand-worked inputs; a zero denominator raises; a CAGR with a non-positive start or end raises.

### Stage 1.1: ratios.py and its tests

**Goal:** `app/ratios.py` provides `round_to`, `divide`, `yoy_growth`, `cagr`, `interest_cover` and `fcf_conversion`, and `tests/test_ratios.py` passes.

**Files the learner creates or edits:** `app/ratios.py`, `tests/test_ratios.py`.

**Reference:** `code/app/ratios.py:1-52` (constants 8-11; `round_to` 14-15; `divide` 18-22; `yoy_growth` 25-27; `cagr` 30-40; `interest_cover` 43-47; `fcf_conversion` 50-52). `code/tests/test_ratios.py:1-55` (CAGR tests 11-22; rejects 25-29; yoy 32-34; zero denominator 37-39; half-even 42-44; interest cover 47-49; FCF conversion 52-55).

**Concepts to look up:** `decimal.Decimal`; `decimal.ROUND_HALF_EVEN`; `Decimal.quantize`; `Decimal` exponentiation with a `Decimal` exponent; `pytest.raises(ValueError, match=...)`.

**Concept questions before coding:**
1. Why is `Decimal("0.1") + Decimal("0.2") == Decimal("0.3")` True while the float version is False? <details><summary>Answer key (tutor only)</summary>Decimal stores decimal digits exactly, so 0.1 + 0.2 is exactly 0.3. Floats store binary approximations, so the sum is 0.30000000000000004.</details>
2. What does the `places` argument of `quantize` set? <details><summary>Answer key (tutor only)</summary>The exponent, which fixes the number of decimal places in the output. `Decimal("0.0001")` gives 4 decimal places.</details>
3. Why must `cagr` raise on a zero start, and not return 0? <details><summary>Answer key (tutor only)</summary>A made-up rate is worse than a clear "cannot compute" (DESIGN section 4). Returning 0 would tell the reader the company did not grow.</details>

**Pseudocode:**
1. Define the places constants: ratio 4 decimal places, multiple 2, money 2. Define the interest-cover cap as 10.
2. `round_to(value, places)`: quantize the value to the places, with half-even rounding.
3. `divide(numerator, denominator, label)`: if the denominator is less than or equal to zero, raise ValueError with a message that starts with the label. Otherwise return the plain quotient, unrounded.
4. `yoy_growth(previous, current)`: divide the change by the previous value, using `divide` with label `previous value`.
5. `cagr(start, end, years)`: if years is below 1, raise. Divide end by start with label `CAGR start value`. If the ratio is not positive, raise. Otherwise raise the ratio to the power of one divided by years, and subtract 1.
6. `interest_cover(ebit, interest)`: if interest is exactly zero, return the cap. Otherwise divide.
7. `fcf_conversion(fcf, net_income)`: divide with label `net income`.

**Learner writes:**
- `app/ratios.py`: docstring, the four constants, and the six functions with those exact names.
- `tests/test_ratios.py` with these checks: CAGR of 1000 to 1210 over two years is 0.1000; CAGR of 100 to 200 over three years is 0.2599; CAGR can be negative (100 to 50 over one year is -0.5000); CAGR rejects zero and negative values; yoy growth is 0.1000; `divide` refuses zero with a message matching `revenue`; half-even rounding (0.12345 gives 0.1234, 0.123456 gives 0.1235); interest cover gives 11 and the cap 10; FCF conversion refuses a loss with a message matching `net income`.

**Review checklist (tutor):**
1. `divide` refuses `denominator <= 0`, not only `== 0`, so negative denominators also raise.
2. The ValueError message begins with `label`, so `match="revenue"` works.
3. `cagr` raises on `years < 1` and on a non-positive ratio, both as ValueError.
4. `round_to` passes `ROUND_HALF_EVEN` explicitly.
5. `interest_cover` returns the cap only when interest is exactly zero, and otherwise divides.
6. No float literal appears in this file or in its tests (test inputs are strings).

**Common mistakes:**
- Float inputs in tests, such as `Decimal(0.1)`. Spot: a `Decimal(` call with an unquoted number.
- Checking `if not denominator` instead of `<= 0`. Spot: negative inputs pass through.
- A float exponent such as `** 0.5`. Spot: a float literal after `**`. Decimal raises TypeError. Use the Decimal division `Decimal(1) / Decimal(years)`.

**Verify:** from the learner folder, `python -m pytest tests/test_ratios.py -q`. Pass: 9 passed.

**Known reference issues:** none found on reading. The reference was never run.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 1.1</summary>
1. Why does `quantize` take places as a Decimal such as `Decimal("0.01")`? Good answer: it sets the exponent, so the output always has that many decimal places.
2. Why refuse a negative denominator and not just a zero one? Good answer: a negative equity or EPS makes a multiple or ratio meaningless, so refusing gives an error report instead of a misleading number.
3. What does `cagr` return for a start of 1000 and an end of 1210 over 2 years? Good answer: 0.1 (exactly, before rounding).
</details>

**Done when:** `python -m pytest tests/test_ratios.py -q` shows 9 passed.

### Stage 1.2: valuation.py, quality.py and their tests

**Goal:** market cap, enterprise value, multiples, FCF yield and the quality score return the hand-worked values, and `tests/test_valuation_quality.py` passes.

**Files the learner creates or edits:** `app/valuation.py`, `app/quality.py`, `tests/test_valuation_quality.py`.

**Reference:** `code/app/valuation.py:1-22` (`market_cap` 8-9; `enterprise_value` 12-13; `multiple` 16-18; `fcf_yield` 21-22). `code/app/quality.py:1-43` (constants 8-13; `_clamp01` 16-17; `component_scores` 20-31; `quality_score` 34-42). `code/tests/test_valuation_quality.py:1-47`.

**Concepts to look up:** `min` and `max` for clamping; `sum(values, start)`; `Decimal.quantize` with `SCORE_PLACES`; reuse of `app.ratios.divide` and `round_to`; `pytest.raises(match=...)`.

**Concept questions before coding:**
1. Why should `valuation.py` call `ratios.divide` and not write its own zero check? <details><summary>Answer key (tutor only)</summary>One refusal rule and one message format across the project. A second check could drift from the first.</details>
2. Why clamp each quality component to 0 to 1 before averaging? <details><summary>Answer key (tutor only)</summary>One extreme input (for example a huge ROE) would otherwise dominate the score, and the 0 to 100 range would be lost.</details>
3. The four components have equal weight. What is the cost of that choice? <details><summary>Answer key (tutor only)</summary>Equal weight is a judgement, not a fact. The learner should name it as a teaching value and be able to say what would change it (the thresholds note at the top of `quality.py` says the same).</details>

**Pseudocode:**
1. `market_cap(price, shares)`: price times shares.
2. `enterprise_value(cap, debt, cash)`: cap plus debt minus cash.
3. `multiple(numerator, denominator, label)`: divide with `ratios.divide`, then round to 2 decimal places.
4. `fcf_yield(fcf, cap)`: divide with label `market cap`.
5. Quality constants: ROE full score at 0.20, leverage zero score at debt-to-equity 2, interest cover full score at 10, score rounded to 0.1.
6. `_clamp01(value)`: the value limited to the range 0 to 1.
7. `component_scores(roe, debt_to_equity, cover, conversion)`: a dict of four components. ROE divided by the full-score ROE. Leverage is one minus debt-to-equity divided by the zero-score leverage. Cover divided by the full-score cover. Cash conversion as given. Clamp each.
8. `quality_score(...)`: average the four clamped components, multiply by 100, round to one decimal place with half-even.

**Learner writes:**
- `app/valuation.py`: `market_cap`, `enterprise_value`, `multiple`, `fcf_yield`.
- `app/quality.py`: the constants, `_clamp01`, `component_scores`, `quality_score`.
- `tests/test_valuation_quality.py` with: P/E of 50 over 5 is 10.00; EV/EBITDA of 12000 over 2000 is 6.00; P/B 10000 over 8000 is 1.25; P/S 10000 over 20000 is 0.50; cap of 50 times 200 is 10000, and EV of 10000 + 3000 - 1000 is 12000; `multiple` refuses EPS of -1 with a message matching `EPS`; quality of 52.5 for the hand-worked inputs; clamping gives 100 for full inputs and leverage 0 for debt-to-equity 3.

**Review checklist (tutor):**
1. `multiple` rounds once, at the end, with the 2-place constant.
2. `enterprise_value` subtracts cash.
3. Leverage is one minus debt-to-equity over 2, and it clamps at 0.
4. `quality_score` divides by the number of components (4), not a fixed 3 or 5.
5. The score is multiplied by 100 before quantize.
6. Clamping happens per component, not on the average.
7. No LLM, file or network call in either module.

**Common mistakes:**
- P/E with price and EPS swapped. Spot: `multiple(eps, price, ...)`.
- Clamping the average instead of each component. Spot: `_clamp01` called on the sum.
- Missing `* 100`, so a score of 52.5 comes out as 0.525. Spot: no multiplication before quantize.

**Verify:** `python -m pytest tests/test_valuation_quality.py -q`. Pass: 7 passed. Then `python -m pytest tests/test_ratios.py tests/test_valuation_quality.py -q` gives 16 passed.

**Known reference issues:** none found on reading. The reference was never run.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 1.2</summary>
1. What is the enterprise value of a company with cap 3000, debt 360 and cash 190? Good answer: 3170.
2. Why multiply the average by 100 and quantize to one decimal? Good answer: the score is reported on 0 to 100 with one decimal place (DESIGN section 6, PortfolioView inputs).
3. Why does `valuation` reuse `divide`? Good answer: one refusal rule and one message format.
</details>

**Done when:** all 16 tests in `test_ratios.py` and `test_valuation_quality.py` pass.

### Phase end: Evidence Ledger and interview questions (P1)

- **Evidence Ledger prompt:** ask the learner to list what they ran (the two test files, with pass counts), what they only read (the rounding and clamping logic), and what is untested (no live data, no property-based tests). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why is `Decimal` the right type for ratios and money, and what do you do with a CAGR on negative earnings? <details><summary>Answer hint</summary>Float drift breaks exact golden tests. ROUND_HALF_EVEN at output. CAGR is undefined for a non-positive start or end, so raise and report. Do not invent a rate (DESIGN section 13, Q4).</details>
  2. The quality score weights four components equally. How would you justify that to a reviewer, and how would you prove a weight change is deliberate? <details><summary>Answer hint</summary>Name it as a teaching value. Move weights into named constants. Any change needs a golden test to move with it and, if it matters, an ADR.</details>
  3. `divide` refuses a negative denominator as well as zero. Why is refusal better than returning the sign-flipped number? <details><summary>Answer hint</summary>A negative equity or EPS makes the multiple meaningless. A refusal turns into an error report for that lens. A flipped sign would look like a real multiple to the reader.</details>
  4. How would you show the rounding policy is the same for ratios, multiples and money? <details><summary>Answer hint</summary>One `round_to` function with an explicit rounding mode. Tests at half-even boundaries. Rounding only at the output, not in the middle of the maths (although see the Stage 2.2 known issue).</details>

---

## Phase 2: Metrics and stance rules (P2, extra)

Delivers the input contract in `schemas.py`, the metric builders in `metrics.py` and the stance rules in `stance.py`. Done when: `tests/test_metrics_stance.py` passes, with golden values: revenue CAGR 0.1000; EV/EBITDA 10.50; quality 84.4. Stances: ratio, growth and risk positive; valuation neutral. Missing market data and negative EPS fail as designed.

### Stage 2.1: schemas.py (input contract and validators)

**Goal:** `CompanyFinancials.model_validate` accepts the fixture, refuses bare JSON numbers for money, and refuses years that are not unique and ascending.

**Files the learner creates or edits:** `app/schemas.py`, `tests/test_metrics_stance.py` (the first four tests only: the fixture is valid; years must be ascending; money as a JSON number is refused; and the `load` helper).

**Reference:** `code/app/schemas.py:10-17` (`_refuse_json_number` and `DecimalStr`), `:20-21` (`MissingInputError`), `:24-36` (`YearStatement`), `:39-42` (`MarketData`), `:45-70` (`CompanyFinancials`; the validator at 53-58; the properties at 60-70). Test: `code/tests/test_metrics_stance.py:12-19`, `:75-86`.

**Concepts to look up:** `typing.Annotated`; `pydantic.BeforeValidator`; `pydantic.Field` with `ge`, `gt`, `min_length`, `max_length`; `pydantic.model_validator(mode="after")`; `datetime.date`; `pydantic.ValidationError` (a subclass of ValueError); `@property`.

**Concept questions before coding:**
1. Why does a bare JSON money value lose precision before Pydantic sees it? <details><summary>Answer key (tutor only)</summary>`json.loads` turns any JSON number with a decimal point into a float. Decimal then receives a float, which may already be inexact.</details>
2. What does `years != sorted(set(years))` check in one comparison? <details><summary>Answer key (tutor only)</summary>That the years are unique (the set removes duplicates) and in ascending order (sorting puts them in order). If either fails, the lists differ.</details>
3. Why does `MissingInputError` subclass ValueError? <details><summary>Answer key (tutor only)</summary>The analyst's compute `try` catches ValueError, so a missing input becomes an error report with no extra code. This only works because of the subclassing.</details>

**Pseudocode:**
1. `_refuse_json_number(value)`: if the value is a float, raise ValueError telling the sender to use a JSON string. Otherwise return the value unchanged.
2. `DecimalStr`: a Decimal annotated with a before-validator that runs `_refuse_json_number`.
3. `YearStatement`: fiscal year an int between 1990 and 2100; the money fields use `DecimalStr`; interest expense, total debt and cash must be 0 or more.
4. `MarketData`: an `as_of` date; share price and shares outstanding must be above 0.
5. `CompanyFinancials`: ticker 1 to 10 characters; name 1 to 120; currency defaults to USD; a data note; `years` a list of at least 2; `market` optional.
6. After-validator: fiscal years must equal their sorted, unique form. Otherwise raise ValueError. Return the model.
7. Properties: `first` is the first year, `previous` is the second-to-last, `latest` is the last.

**Learner writes:**
- `app/schemas.py`: `DecimalStr`, `MissingInputError`, `YearStatement`, `MarketData`, `CompanyFinancials` with the validator named `years_must_be_unique_and_ascending`, and the three properties `first`, `previous`, `latest`.
- `tests/test_metrics_stance.py`: the `load` helper; `test_fixture_is_a_valid_three_year_company`; `test_years_must_be_ascending`; `test_money_as_a_json_number_is_refused`.

**Review checklist (tutor):**
1. Every money field uses `DecimalStr`, not `Decimal` alone.
2. `interest_expense`, `total_debt` and `cash` carry `ge=0`; `share_price` and `shares_outstanding` carry `gt=0`.
3. `_refuse_json_number` checks `isinstance(value, float)` before any conversion.
4. The validator uses `mode="after"` and returns `self`.
5. `previous` is `years[-2]` and `latest` is `years[-1]`, not reversed.
6. `name` is capped at 120 and `ticker` at 10 (DESIGN section 8).

**Common mistakes:**
- A money field typed as `Decimal` alone, so a JSON number passes as a float. Spot: `: Decimal` where `: DecimalStr` should be.
- The after-validator with no `return self`. Spot: a validator body that ends without return.
- `latest` returning `years[0]`. Spot: the property index.

**Verify:** `python -m pytest tests/test_metrics_stance.py -q -k "valid or ascending or json_number"`. Pass: 3 passed.

**Known reference issues:**
- `code/app/schemas.py:50` sets `min_length=2`, so the contract accepts two years. DESIGN section 1 targets three. Not in the reference README and no test covers it. Ask the learner whether to tighten it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 2.1</summary>
1. Which exception does a bare float money value raise, and why does the caller not need to know which one? Good answer: a ValueError (the validator raises it, and Pydantic wraps it in ValidationError, which is also a ValueError), so `prepare` handles it as input_error.
2. Why is the years check a model validator and not a field validator? Good answer: it needs the whole list at once.
3. What makes `DecimalStr` a single point of control for money? Good answer: every money field uses the same annotation, so the float refusal applies everywhere.
</details>

**Done when:** the three validator tests pass.

### Stage 2.2: metrics.py and stance.py with golden tests

**Goal:** the four metric builders return named Decimals that match the golden values, and the four stance rules return the expected stances.

**Files the learner creates or edits:** `app/metrics.py`, `app/stance.py`, `tests/test_metrics_stance.py` (the golden tests and the two failure tests added to the file from Stage 2.1).

**Reference:** `code/app/metrics.py:14-25` (`ratio_metrics`), `:28-40` (`growth_metrics`), `:43-58` (`valuation_metrics`), `:61-74` (`risk_metrics`). `code/app/stance.py:8` (POSITIVE, NEUTRAL, NEGATIVE), `:11-16` (`ratio_stance`), `:19-24` (`growth_stance`), `:27-32` (`valuation_stance`), `:35-40` (`risk_stance`). Tests: `code/tests/test_metrics_stance.py:22-58` (golden), `:61-72` (failure cases).

**Concepts to look up:** `dict[str, Decimal]`; `round_to` with `RATIO_PLACES` and `MONEY_PLACES`; `ratios.cagr`; `ratios.yoy_growth`; `valuation.multiple`; `quality.quality_score`; `MissingInputError`; `copy.deepcopy` for test payloads; `del` on a dict key.

**Concept questions before coding:**
1. Why compare Decimal metrics with Decimal thresholds such as `Decimal("0.05")`? <details><summary>Answer key (tutor only)</summary>To keep one number type through the maths. Mixing in float literals invites drift at the boundary.</details>
2. In `risk_metrics`, why is ROE and debt-to-equity used unrounded inside the quality score? <details><summary>Answer key (tutor only)</summary>The score is computed from the exact ratios, and rounding happens only when the value goes in the output dict. This matches the rule in REMEMBER.md, but see the known issue below: the builders round their own outputs.</details>
3. A stance rule reads `m["pe"]`. What happens if the key is missing? <details><summary>Answer key (tutor only)</summary>A KeyError. Stage 5.2's `analyst_report` catches only ValueError and ArithmeticError, so a KeyError would stop the whole run. Ask the learner to say why this matters.</details>

**Pseudocode:**
1. `ratio_metrics`: gross margin from revenue minus cost of sales over revenue; operating margin for the latest and the first year; the change between them; net margin; ROE. Divide each with `ratios.divide` on the right denominator, round each with the ratio places.
2. `growth_metrics`: years equal latest fiscal year minus first fiscal year. Revenue CAGR and EPS CAGR with `ratios.cagr`. Latest-year revenue growth with `ratios.yoy_growth`.
3. `valuation_metrics`: if market data is missing, raise MissingInputError. Otherwise compute market cap; EV; EBITDA as operating income plus D&A; P/E, EV/EBITDA, P/B and P/S with `valuation.multiple`; FCF yield. Round money to money places.
4. `risk_metrics`: ROE, debt-to-equity, interest cover and FCF conversion using the `ratios` helpers; quality score from `quality.quality_score`; round the outputs.
5. Each stance rule: check the negative rules first, then the positive rules, else neutral. Return the stance constants from `stance.py`.

**Learner writes:**
- `app/metrics.py`: the four builders. Keys: `gross_margin`, `operating_margin`, `operating_margin_change`, `net_margin`, `roe`; `revenue_cagr`, `eps_cagr`, `revenue_growth_latest_year`; `market_cap`, `enterprise_value`, `pe`, `ev_to_ebitda`, `price_to_book`, `price_to_sales`, `fcf_yield`; `roe`, `debt_to_equity`, `interest_cover`, `fcf_conversion`, `quality_score`.
- `app/stance.py`: the constants and the four stance functions with those names.
- Golden tests: revenue CAGR 0.1000; EV/EBITDA 10.50; quality 84.4; the four stances. Add the failure tests: missing market data raises MissingInputError; negative EPS in the last year makes the EPS CAGR raise ValueError.

**Review checklist (tutor):**
1. Every metric key is present, with the right rounding: ratios to 4 places, multiples through `valuation.multiple` (2 places), money to 2 places.
2. `valuation_metrics` raises MissingInputError when market data is missing. It does not return None.
3. `growth_metrics` uses latest minus first fiscal year, which is 2 for the fixture.
4. Revenue CAGR is 0.1000, and EV/EBITDA is 10.50 (EBITDA 302, EV 3170).
5. Each stance function checks its negative rule first, then the positive rule, then returns neutral.
6. `metrics.py` and `stance.py` import nothing from the LLM layer.

**Common mistakes:**
- EBITDA as operating income minus D&A. Spot: a minus sign on the EBITDA line (it must be plus).
- The margin change using the latest year for the baseline. Spot: `op_margin_then` computed from `now`.
- Wrong golden values, such as debt-to-equity as 360/1210. Spot: the denominator in the test comment. The correct figure is 360/1100, which is 0.3273.

**Verify:** `python -m pytest tests/test_metrics_stance.py -q`. Pass: 9 passed (the reference file has 9 test functions, so the learner's file should match once complete).

**Known reference issues:**
- `code/tests/test_metrics_stance.py:36` comment says "about 8.2 percent". The asserted value 0.0818 is 8.18 percent. The assertion is correct and the comment is wrong. Ask the learner to fix the comment in their own file.
- REMEMBER.md says "Round only at the output", but the builders round when they build the dict (`code/app/metrics.py:20-23`, `:31-36`). Ask the learner to decide the rule and make the document match the code.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 2.2</summary>
1. What is the revenue CAGR for the fixture, and how is it computed? Good answer: 0.1000, from 1000 to 1210 over 2 years (fiscal years 2023 to 2025).
2. What is the quality score for the fixture? Good answer: 84.4, from four components: ROE 0.75, leverage about 0.8364, cover 1 (capped), conversion about 0.7879, averaged and times 100.
3. Which stance does valuation return for the fixture, and why? Good answer: neutral. P/E is 18.18, which is above 15 and below 30, so neither the positive nor the negative rule fires.
</details>

**Done when:** all 9 tests in `test_metrics_stance.py` pass, and the golden values match.

### Phase end: Evidence Ledger and interview questions (P2)

- **Evidence Ledger prompt:** ask the learner to list the test run with its count, the golden values checked by hand (with the arithmetic), and what is untested (live data, sector-specific thresholds). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. How would you know a refactor did not change any metric? <details><summary>Answer hint</summary>Golden tests on the fixture that assert every key, not a sample. Hand-worked arithmetic in the test comments. A failing golden test is checked by hand before the expected value changes.</details>
  2. When a lens cannot compute, should its stance be negative, neutral, or missing? <details><summary>Answer hint</summary>Missing. `AnalystReport.stance` allows None (`code/app/reports.py:15`) and the error report carries the reason. A neutral stance would count as a real vote in the verdict.</details>
  3. Why are stances rules and not LLM judgement, and what does that cost you? <details><summary>Answer hint</summary>Rules are stable and testable, and a rewording cannot flip a view. The cost: cliff effects at the thresholds (for example a margin of 0.0499 against 0.05), and thresholds that suit one sector and not another (DESIGN section 12, item 3).</details>
  4. Why does a Pydantic model-level validator suit the year-order check better than a field validator? <details><summary>Answer hint</summary>The check needs the whole list at once. A field validator sees one value at a time.</details>

---

## Phase 3: JSON reply contract (P3, extra)

Delivers the reply parser in `narrative.py`, the prompt builders in `prompts.py`, the report models in `reports.py` and the graph state in `state.py`. Done when: `tests/test_narrative.py` passes. A fenced JSON reply parses; prose and an empty key-point list raise ValueError.

### Stage 3.1: narrative.py and its tests

**Goal:** LLM reply text is parsed into strict Pydantic models, with a markdown fence removed first, and `ask_json` wraps the chat call.

**Files the learner creates or edits:** `app/narrative.py`, `tests/test_narrative.py`.

**Reference:** `code/app/narrative.py:16-18` (`LLMAnalystJSON`), `:21-23` (`LLMSynthesisJSON`), `:26-31` (`parse_json_text`; the fence strip is at 28-30), `:34-36` (`ask_json`). Tests: `code/tests/test_narrative.py:1-25`.

**Concepts to look up:** `langchain_core.language_models.BaseChatModel`; `langchain_core.messages.SystemMessage` and `HumanMessage`; `BaseModel.model_validate_json`; `str.strip`; `str.removeprefix`; `Field(min_length, max_length)`; `typing.TypeVar(bound=BaseModel)`; `await llm.ainvoke(...)`.

**Concept questions before coding:**
1. When `model_validate_json` gets prose, which exception does it raise, and why does the caller not need to know which? <details><summary>Answer key (tutor only)</summary>It raises a ValidationError, which is a ValueError. The analyst catches any failure and makes an error report, so one type is enough.</details>
2. Why strip a fence before parsing, rather than asking the model not to use one? <details><summary>Answer key (tutor only)</summary>Models add fences anyway. ADR-002 chooses to be tolerant about the wrapper and strict about the schema.</details>
3. Why do the key points have a minimum of 1 and a maximum of 5? <details><summary>Answer key (tutor only)</summary>An empty list is a bad reply, and the cap bounds the output size. The limits are the reply contract (DESIGN section 6).</details>

**Pseudocode:**
1. `LLMAnalystJSON`: `narrative` is 1 to 1200 characters; `key_points` is a list of 1 to 5 strings.
2. `LLMSynthesisJSON`: `thesis` is 1 to 1500 characters; `what_would_change_our_mind` is a list of 1 to 5 strings.
3. `parse_json_text(text, model)`: strip whitespace. If the text starts with three backticks, strip backticks from the ends, remove a leading `json` word, and strip again. Return `model.model_validate_json` on the result.
4. `ask_json(llm, system, user, model)`: await `llm.ainvoke` with a SystemMessage first and a HumanMessage second. Parse `str(reply.content)` with `parse_json_text`.

**Learner writes:**
- `app/narrative.py`: `LLMAnalystJSON`, `LLMSynthesisJSON`, `parse_json_text`, `ask_json`, and a `TypeVar` named `T` bound to BaseModel.
- `tests/test_narrative.py`: plain JSON parses; a fenced JSON reply parses; prose raises ValueError; an empty `key_points` list raises ValueError.

**Review checklist (tutor):**
1. Limits: narrative 1200, thesis 1500, key points 1 to 5 in both models.
2. The fence strip runs before `model_validate_json`, not after.
3. `ask_json` puts the SystemMessage first, then the HumanMessage.
4. `ask_json` is `async` and uses `await llm.ainvoke`, not `invoke`.
5. `parse_json_text` does not catch exceptions. They reach the analyst.
6. The reply is converted with `str(reply.content)`.

**Common mistakes:**
- Stripping the backticks but leaving the word `json`. Spot: a parse error on a fenced reply. The test `test_strips_a_markdown_code_fence` catches it.
- Using `.invoke(` inside an async function. Spot: `invoke` in `ask_json`. This blocks the event loop when four analysts run in parallel.
- No `min_length` on the narrative, so an empty string passes. Spot: `Field` on `narrative` without `min_length`.

**Verify:** `python -m pytest tests/test_narrative.py -q`. Pass: 4 passed.

**Known reference issues:**
- `code/app/narrative.py:30` removes a leading `json` case-sensitively, so a reply starting with `JSON` keeps the word and fails to parse. It is a small gap, not in the reference README. Ask the learner whether to handle it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 3.1</summary>
1. What does the analyst do with a ValueError from `parse_json_text`? Good answer: it turns it into an error report for that analyst (Stage 5.2), so the other lenses run.
2. Why is the fence strip tolerant but the schema strict? Good answer: ADR-002. Wrapper differences are harmless; the schema is the contract that the code relies on.
3. Why `await llm.ainvoke` and not `invoke`? Good answer: the four analysts run concurrently in one event loop, so a blocking call would serialise them.
</details>

**Done when:** all 4 narrative tests pass.

### Stage 3.2: prompts.py, reports.py and state.py

**Goal:** the prompt builders put the ROLE line first; `AnalystReport` and `PortfolioView` carry the output contract; `AnalysisState` holds the list reducer for parallel writes.

**Files the learner creates or edits:** `app/prompts.py`, `app/reports.py`, `app/state.py`.

**Reference:** `code/app/prompts.py:8` (`ROLE_PREFIX`), `:9-13` (`RULES`), `:14-15` (JSON shapes), `:18-19` (`system_prompt`), `:22-24` (`analyst_user_prompt`), `:27-31` (`synthesis_user_prompt`), `:34-38` (`_report_block`). `code/app/reports.py:8` (`NOT_ADVICE`), `:11-23` (`AnalystReport`, with `failed` at 21-23), `:26-36` (`PortfolioView`). `code/app/state.py:10-15`.

**Concepts to look up:** `typing.Literal`; `typing.Annotated`; `operator.add`; `typing.TypedDict(total=False)`; `collections.abc.Sequence`; `Field(default_factory=dict)`; a classmethod constructor.

**Concept questions before coding:**
1. Why does the ROLE line come first in the system prompt? <details><summary>Answer key (tutor only)</summary>The test fake reads the first message and splits on `ROLE: ` to choose a scripted reply. Moving the line breaks routing.</details>
2. What does the `operator.add` reducer do when two analysts write `reports` in one step? <details><summary>Answer key (tutor only)</summary>It concatenates the two lists, so both reports survive. Without a reducer LangGraph refuses the concurrent writes (warm-up question 4).</details>
3. Why does `AnalystReport.stance` allow None? <details><summary>Answer key (tutor only)</summary>An error report has no stance. The portfolio manager counts only ok reports, so None must be a valid value.</details>

**Pseudocode:**
1. Constants: `ROLE_PREFIX` is `ROLE: ` (with a trailing space); the shared RULES text; the two JSON shape strings.
2. `system_prompt(role, instructions, json_shape)`: join with newlines: the ROLE prefix plus role, the instructions, the RULES, and the shape line.
3. `analyst_user_prompt(company, metrics, stance)`: company name, the stance marked as set by rules, then one line per metric.
4. `synthesis_user_prompt(company, verdict, score, reports)`: a header with company, verdict and score (marked as set by rules), then one block per report.
5. `_report_block(report)`: error reports show their error. Ok reports show the stance, the narrative and the key points joined with semicolons.
6. `AnalystReport`: role, title, status (ok or error), stance (one of three values, or None), metrics (a dict of Decimals, default empty), narrative, key points, error. A classmethod `failed` builds an error report with no stance.
7. `PortfolioView`: ticker, company, verdict (four values), score, complete, reports, thesis (optional), what-would-change list, pm_error, and a disclaimer defaulting to `NOT_ADVICE`.
8. `AnalysisState`: a TypedDict with `total=False`. Keys: company, financials, input_error, reports (annotated with `operator.add`), portfolio.

**Learner writes:**
- `app/prompts.py`: `ROLE_PREFIX`, `RULES`, the shapes, `system_prompt`, `analyst_user_prompt`, `synthesis_user_prompt`, `_report_block`.
- `app/reports.py`: `NOT_ADVICE` with the exact text "Educational output on FICTIONAL data. Not investment advice.", `AnalystReport` with `failed`, and `PortfolioView`.
- `app/state.py`: `AnalysisState`.

**Review checklist (tutor):**
1. `ROLE_PREFIX` is exactly `"ROLE: "` with a trailing space, and `system_prompt` starts with the prefix and the role. `tests/fakes.py` depends on this.
2. `NOT_ADVICE` matches DESIGN section 2, F8 exactly.
3. `AnalystReport.status` is a Literal of ok and error. `failed` sets status error and no stance.
4. `PortfolioView.verdict` is a Literal of exactly constructive, mixed, cautious and incomplete.
5. `reports` in the state is `Annotated[list[AnalystReport], operator.add]`, not a plain list.
6. The user prompts say "set by rules, do not change", so the LLM is told the numbers are fixed.

**Common mistakes:**
- A mutable default such as `metrics: dict = {}`. Spot: `= {}` instead of `Field(default_factory=dict)`.
- `ROLE_PREFIX = "ROLE:"` with no trailing space. Spot: the constant's value. The fake's split then fails.
- `reports` as a plain list with no reducer. Spot: the state annotation has no `Annotated`.

**Verify:** `python -m pytest --collect-only -q` has no import errors. Then `python -c "from app.prompts import system_prompt; print(system_prompt('x', 'y', 'z').splitlines()[0])"` prints `ROLE: x`.

**Known reference issues:**
- `code/app/prompts.py:9-13` says "Reply with JSON text only, no markdown", while `narrative.py` tolerates fences by design (ADR-002). This is intended, but a learner may read it as a contradiction. Explain it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 3.2</summary>
1. What breaks if `ROLE_PREFIX` loses its trailing space? Good answer: the fake's split on `ROLE: ` finds no match, so routing fails.
2. What does `failed()` return and why does it have no stance? Good answer: an error report with status error and the reason; the portfolio manager counts only ok reports.
3. Why is the verdict type a Literal with four values? Good answer: the output contract is closed. Any other string is a bug, and Pydantic rejects it.
</details>

**Done when:** `--collect-only` is clean, and the first line of the system prompt reads `ROLE: <role>`.

### Phase end: Evidence Ledger and interview questions (P3)

- **Evidence Ledger prompt:** ask the learner to list the narrative test run (4 passed), the import checks, and what is untested (the live model's reply shape). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why does the LLM never compute a ratio, and how would you prove the narrative did not drift from the numbers? <details><summary>Answer hint</summary>Deterministic metrics with golden tests. The LLM gets the numbers as input only. A narrative number check and a judge are the next layers (DESIGN section 13, Q1; DESIGN section 12, item 1).</details>
  2. The reply contract is JSON text, not structured output. What do you give up? <details><summary>Answer hint</summary>Provider-native validation and tool-calling reliability. You gain offline tests with a scripted fake and a provider-neutral path (ADR-002). Name the revisit trigger.</details>
  3. A prompt-injection attempt sits in the company name. What can it change? <details><summary>Answer hint</summary>The narrative text, which is untrusted. It cannot change a number, a stance or a verdict, because those are set in Python. Say what residual risk remains (DESIGN section 8).</details>
  4. Why keep the reply's markdown fence tolerant but the field limits strict? <details><summary>Answer hint</summary>Wrapper noise is harmless and common. Field limits protect the output size and the schema the code depends on.</details>

---

## Phase 4: Analysts and LangGraph fan-out (P4, extra)

Delivers the four analyst specs and runner, the graph wiring (parallel edges out of `prepare`, fan-in to the portfolio manager), and the happy-path portfolio manager. Done when: `test_fan_out_runs_each_analyst_once_then_the_pm_once` and `test_pm_receives_all_four_analyst_reports` pass.

### Stage 4.1: analysts.py (happy path) and the scripted fake

**Goal:** `ANALYSTS` holds four specs; `analyst_report` returns an ok report for one analyst; `analyst_node` wraps it as a graph node; `tests/fakes.py` routes each call by its ROLE line.

**Files the learner creates or edits:** `app/analysts.py`, `tests/fakes.py`.

**Reference:** `code/app/analysts.py:24-30` (`AnalystSpec`), `:33-54` (`ANALYSTS`), `:57-68` (runner start; the error guards at 58-67 are for Stage 5.2), `:78-86` (ok report), `:89-93` (`analyst_node`). `code/tests/fakes.py:13-38` (`ScriptedFakeChatModel`), `:25-38` (`_generate`), `:32` (ROLE routing), `:33-34` (call and prompt recording).

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`; `collections.abc.Callable`; `typing.Awaitable`; `langchain_core.language_models.chat_models.BaseChatModel`; `ChatResult`; `ChatGeneration`; `AIMessage`; `pydantic.Field(default_factory=...)`.

**Concept questions before coding:**
1. Why is `AnalystSpec` frozen and why does it hold functions as fields? <details><summary>Answer key (tutor only)</summary>One runner handles four lenses. Each lens is data (its compute function, its stance function, its title). Frozen makes the spec immutable, so no node can change another's configuration.</details>
2. Why does the fake route on the ROLE line and not on call order? <details><summary>Answer key (tutor only)</summary>The four analysts run in parallel, so the call order is not fixed (ADR-002). Only the role in the prompt is reliable.</details>
3. A node returns `{"reports": [report]}`. Why a list, not the report itself? <details><summary>Answer key (tutor only)</summary>The key is a list with the `operator.add` reducer. The reducer appends each node's list to the total, so four analysts give four reports.</details>

**Pseudocode:**
1. `AnalystSpec`: a frozen dataclass with role, title, instructions, a compute function (financials to metrics), and a stance function (metrics to stance).
2. `ANALYSTS`: a tuple of four specs, in the order ratio, growth, valuation, risk and quality. Use the roles `ratio_analyst`, `growth_analyst`, `valuation_analyst`, `risk_quality_analyst`. Titles and one-sentence instructions as in the reference.
3. `analyst_report(spec, state, llm)` (happy path): read financials from state; compute metrics with the spec's function; compute the stance with the spec's stance function; build the user prompt from the company name, metrics and stance; call `ask_json` with a system prompt built from the role, instructions and the analyst JSON shape; return an ok AnalystReport with the stance, the metrics, the narrative and the key points.
4. `analyst_node(spec, llm)`: a closure that returns an async node. The node returns a dict with key `reports` holding a list with one report.
5. `ScriptedFakeChatModel`: a BaseChatModel subclass with fields `script`, `raise_for`, `calls`, `prompts`. Define `_llm_type`. In `_generate`: read the role from the first message after the ROLE prefix; append the role to `calls`; store the last message as the prompt for that role; raise RuntimeError if the role is in `raise_for`; otherwise return an AIMessage with the scripted reply, or `{}` by default.

**Learner writes:**
- `app/analysts.py`: `AnalystSpec` (frozen dataclass), `ANALYSTS` (four specs), `analyst_report` (happy path only), `analyst_node`.
- `tests/fakes.py`: `ScriptedFakeChatModel` with the four fields and the `_llm_type` property.

**Review checklist (tutor):**
1. `ANALYSTS` has exactly four specs, with roles matching the scripted replies keys and later graph node names.
2. `analyst_report` calls compute before stance, and builds the user prompt from metrics and stance.
3. The system prompt is built by `system_prompt(spec.role, ...)`, so the ROLE line exists.
4. The fake's routing uses the same `"ROLE: "` prefix as `prompts.py`.
5. The fake appends to `calls` before it raises (Stage 5.2's test counts the call).
6. `analyst_node` returns a dict with key `reports` and a list value.

**Common mistakes:**
- Returning the bare report from the node. Spot: a return with no `reports` key or no list.
- Reading the role from `messages[1]`. Spot: index 1 in `_generate`. The role is in the system message at index 0.
- No `_llm_type` property. Spot: the class body. BaseChatModel requires it, so the fake will not instantiate without it.

**Verify:** `python -c "from app.analysts import ANALYSTS; print([s.role for s in ANALYSTS])"` prints the four roles in order. Then `python -m pytest --collect-only -q` has no import errors.

**Known reference issues:**
- `code/app/analysts.py:66` and `:76` are error paths that this stage leaves out. Stage 5.2 adds them. Do not add them now.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 4.1</summary>
1. Why is the spec a dataclass of functions? Good answer: one runner for four lenses; the lens is data, so the runner has no per-lens branches.
2. Why route the fake by role? Good answer: parallel calls have no fixed order, so a list of canned replies would give the wrong reply to the wrong analyst.
3. What does a node return, and what does the reducer do with it? Good answer: a partial update with `reports` as a one-item list; the reducer concatenates it into the shared list.
</details>

**Done when:** the four roles print in order, and collect-only is clean.

### Stage 4.2: graph.py, the happy-path portfolio manager, and the fan-out tests

**Goal:** `build_graph(llm)` runs prepare, then the four analysts in parallel, then the portfolio manager once. The two fan-out tests pass.

**Files the learner creates or edits:** `app/graph.py`, `app/synthesis.py` (happy path only), `tests/test_graph.py` (the first two tests, with the helpers).

**Reference:** `code/app/graph.py:19-28` (`prepare`), `:31-42` (`build_graph`; the fan-out edge is line 39, the fan-in edge is line 40). `code/app/synthesis.py:14-20` (`PM_ROLE`, `PM_INSTRUCTIONS`, `ORDER`, `POINTS`), `:23-30` (`verdict_for`), `:33-64` (node; the happy path is 51-64, and the early return at 49-50 is for Stage 5.1), `:69-73` (`_labels`). `code/tests/test_graph.py:10-35` (`ONE_EACH`, `run`, `by_role`, fan-out test), `:38-47` (PM receives test).

**Concepts to look up:** `langgraph.graph.StateGraph`; `START`; `END`; `StateGraph.add_node`; `StateGraph.add_edge`; `StateGraph.compile`; `graph.ainvoke`; `asyncio.run`; `collections.Counter`; `pydantic.ValidationError`.

**Concept questions before coding:**
1. Why does the portfolio manager run once when four edges point into it? <details><summary>Answer key (tutor only)</summary>All four analysts finish in the same superstep, so the next superstep schedules the manager once. This holds only because each analyst is exactly one step deep. The reference README lists this as a fragile point (see below).</details>
2. What is a superstep in LangGraph? <details><summary>Answer key (tutor only)</summary>One round of execution in which every node that is ready runs, concurrently. Nodes fanned out from one node share a superstep.</details>
3. Why does `build_graph` take `llm` as an argument? <details><summary>Answer key (tutor only)</summary>The same graph serves the CLI (real model) and the tests (scripted fake). Only the argument differs (ADR-002).</details>

**Pseudocode:**
1. `prepare(state)`: try to validate the `company` value from state into CompanyFinancials (empty dict if missing). On ValidationError, return financials None and an input_error that counts the field errors. Otherwise return the financials and no input_error.
2. `verdict_for(score, complete)`: if not complete, return `incomplete`. If the score is 2 or more, return `constructive`. If -2 or less, return `cautious`. Otherwise `mixed`.
3. `portfolio_manager_node(llm)` (happy path): sort the reports into the fixed analyst order; count the ok reports; score is the sum of points for each ok stance; complete is true when all four analysts are ok; compute the verdict; build the synthesis prompt from the company, verdict, score and reports; call `ask_json` with the PM system prompt and the synthesis shape; return a PortfolioView with the thesis and the what-would-change list.
4. `build_graph(llm)`: create a StateGraph over AnalysisState. Add the `prepare` node and the PM node. Add an edge from START to prepare. For each analyst spec: add its node, add an edge from prepare to it (fan-out), and add an edge from it to the PM node (fan-in). Add an edge from the PM node to END. Compile.
5. `_labels(state)`: if financials is None, return the fallback pair; otherwise return name and ticker. (The fallback is used in Stage 5.1.)

**Learner writes:**
- `app/graph.py`: `prepare` (including its input_error branch) and `build_graph(llm)`.
- `app/synthesis.py`: `PM_ROLE`, `PM_INSTRUCTIONS`, `ORDER`, `POINTS`, `verdict_for`, `portfolio_manager_node` (happy path), `_labels`.
- `tests/test_graph.py`: `ONE_EACH`, `run`, `by_role`, `test_fan_out_runs_each_analyst_once_then_the_pm_once`, `test_pm_receives_all_four_analyst_reports`.

**Review checklist (tutor):**
1. `build_graph` has four edges out of prepare (fan-out), four edges into the PM node (fan-in), one edge from START to prepare and one from the PM node to END.
2. Node names match the roles in `ANALYSTS` and `PM_ROLE` (`portfolio_manager`). No node name equals a state key (company, financials, input_error, reports, portfolio).
3. `prepare` returns input_error on bad input and never raises.
4. `verdict_for` uses 2 and -2 as the thresholds.
5. `ONE_EACH` counts one call for each of the five roles.
6. The PM prompt contains one `[role]` block per analyst.

**Common mistakes:**
- Only one edge into the PM node. Spot: the loop adds the fan-in edge for one analyst only. The PM then runs with partial reports or not at all.
- Taking `llm` from a global, or calling `get_llm()` inside `graph.py`. Spot: any import or call of `get_llm` in the graph module.
- Mutating state in a node, such as `state["reports"].append(...)`. Spot: an in-place change. Nodes must return partial updates.

**Verify:** `python -m pytest tests/test_graph.py -q -k "fan_out or pm_receives"`. Pass: 2 passed.

**Known reference issues:**
- `code/app/graph.py:40` gives fan-in by the edge count only. It works because every analyst is one step deep. `add_edge([...], PM)` (a waiting edge) would state "after all four" in the code. The reference README lists this as open, so decide it before Phase 5.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 4.2</summary>
1. How many times does the PM run, and what makes that true? Good answer: once, because the four analysts share one superstep. Mention the one-step-deep condition.
2. What does the fan-out edge from prepare do? Good answer: it makes all four analysts ready in the same step, so they run concurrently.
3. Why does the graph take an llm argument? Good answer: one graph for tests and CLI; only the model differs.
</details>

**Done when:** the two fan-out tests pass.

### Phase end: Evidence Ledger and interview questions (P4)

- **Evidence Ledger prompt:** ask the learner to list the two passing graph tests, what they only read (the PM's sort and score logic), and what is untested (the waiting edge, the error paths). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why LangGraph for this job, and when would you pick CrewAI instead? <details><summary>Answer hint</summary>Explicit typed state, reducers and fan-in; LangChain model classes; offline fakes. CrewAI suits role-play crews with little branching. See ADR-001 (DESIGN section 13, Q2).</details>
  2. What happens if you add a fifth analyst that takes two steps, not one? <details><summary>Answer hint</summary>The fan-in edges no longer line up: the PM may run before the slow analyst, or run twice. A waiting edge that names all analysts is the fix (reference open item at code/app/graph.py:40).</details>
  3. How would you make the fan-out test fail if someone added a second call to one analyst? <details><summary>Answer hint</summary>The `Counter` of calls against `ONE_EACH` (test_graph.py:32). A duplicate call changes the count, so the assertion fails.</details>
  4. Why does the portfolio manager take all four reports and not the raw metrics? <details><summary>Answer hint</summary>The PM sees the reports and the rule-set verdict. Passing raw metrics would widen the PM's inputs and the prompt. This is an open question (DESIGN section 12, item 6), so say what you would test.</details>

---

## Phase 5: Synthesis and failure isolation (P5, extra)

Delivers the verdict rules, the PM's error branches, and the analyst error paths. Done when: `test_missing_input_gives_four_error_reports_and_no_llm_calls`, `test_bad_json_from_one_analyst_is_an_error_report`, `test_provider_exception_in_one_analyst_is_isolated` and `test_pm_provider_failure_keeps_the_rule_based_view` all pass, and the whole offline suite passes.

### Stage 5.1: Portfolio manager edge cases

**Goal:** the PM skips the LLM when no analyst is ok, and keeps the rule-based view with `pm_error` when the thesis call fails.

**Files the learner creates or edits:** `app/synthesis.py` (the early return and the failure branch), `tests/test_graph.py` (`test_pm_provider_failure_keeps_the_rule_based_view`).

**Reference:** `code/app/synthesis.py:35` (sort), `:36-38` (ok, score, complete), `:40` (verdict), `:41-48` (base dict), `:49-50` (early return), `:52-57` (try and pm_error), `:58-64` (success return). `code/tests/test_graph.py:93-99`.

**Concepts to look up:** `sorted(..., key=...)`; `dict.get` with a default; `sum` over a generator; `**` dict unpacking into a Pydantic model; `except Exception`.

**Concept questions before coding:**
1. Why does the PM skip the LLM when no analyst is ok? <details><summary>Answer key (tutor only)</summary>There is nothing to synthesise. Skipping saves a call, and the view says incomplete with no invented thesis.</details>
2. Why is the verdict `incomplete` even when the score is 3? <details><summary>Answer key (tutor only)</summary>Any error report makes the view incomplete, so a partial view never looks like a full one. `complete` is the test, not the score.</details>
3. Why keep the rule-based view when the thesis call fails? <details><summary>Answer key (tutor only)</summary>The stances and the verdict still hold. Only the words are missing, and `pm_error` records that.</details>

**Pseudocode:**
1. Sort the reports into the fixed analyst order. Use a default position for unknown roles.
2. ok is the list of reports with status ok. score is the sum of points for their stances. complete is true when the count of ok reports equals the number of analysts.
3. verdict is `verdict_for(score, complete)`. base is a dict of ticker, company, verdict, score, complete and reports.
4. If ok is empty, return a PortfolioView built from base, with no LLM call.
5. Build the synthesis prompt. Try `ask_json` with the PM system prompt. On any Exception, return a PortfolioView from base with `pm_error` set to the exception's type name and message.
6. On success, return a PortfolioView from base with the thesis and the what-would-change list.

**Learner writes:**
- The sort, ok, score and complete lines; the early return; the try and the `pm_error` branch in `app/synthesis.py`.
- `test_pm_provider_failure_keeps_the_rule_based_view` in `tests/test_graph.py`.

**Review checklist (tutor):**
1. The early return is before any `ask_json` call.
2. `complete` is `len(ok) == len(ANALYSTS)`, not `len(reports) == 4`.
3. `score` sums only ok reports.
4. The failure branch sets `pm_error` and leaves thesis None.
5. `_labels` returns the fallback pair when financials is None.
6. `verdict_for` gets `complete`, so any error gives `incomplete`.

**Common mistakes:**
- `complete` from the count of all reports. Spot: `len(reports)` in the complete line. An error report is still a report, so the check passes wrongly.
- A default thesis string returned on failure. Spot: a thesis value in the except branch. It must stay None.
- Catching the exception without setting `pm_error`. Spot: the except branch has no `pm_error=`.

**Verify:** `python -m pytest tests/test_graph.py -q -k pm_provider_failure`. Pass: 1 passed.

**Known reference issues:**
- `code/app/synthesis.py:56` catches `Exception`. A coding bug in the PM (for example a missing key) becomes a quiet `pm_error`. This is not in the reference README. Ask the learner whether a narrower catch is better.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 5.1</summary>
1. What does a view with no ok analysts look like? Good answer: verdict incomplete, score 0, no thesis, no LLM call.
2. What does `pm_error` tell a reader? Good answer: the view has the rule-based result but the thesis failed, with the reason.
3. Why does `complete` drive the verdict? Good answer: any error must make the view incomplete, regardless of the score.
</details>

**Done when:** `test_pm_provider_failure_keeps_the_rule_based_view` passes.

### Stage 5.2: Analyst error paths and isolation tests

**Goal:** every expected failure becomes an error report for its own lens; the other three still run; no LLM call is made for a lens that cannot compute.

**Files the learner creates or edits:** `app/analysts.py` (the error branches in `analyst_report`), `tests/test_graph.py` (`test_missing_input_gives_four_error_reports_and_no_llm_calls`, `test_missing_market_data_fails_only_the_valuation_analyst`, `test_bad_json_from_one_analyst_is_an_error_report`, `test_provider_exception_in_one_analyst_is_isolated`).

**Reference:** `code/app/analysts.py:58-59` (input_error guard), `:61-62` (no financials guard), `:63-67` (compute try with `except (ValueError, ArithmeticError)`), `:69-77` (narrative try with `except Exception`). `code/tests/test_graph.py:50-56`, `:59-69`, `:72-81`, `:84-90`.

**Concepts to look up:** `try` and `except` with a tuple of exception types; `AnalystReport.failed`; `MissingInputError`; `ArithmeticError`; `copy.deepcopy`; `del` on a dict key.

**Concept questions before coding:**
1. Why does the compute try catch only ValueError and ArithmeticError, but the narrative try catches Exception? <details><summary>Answer key (tutor only)</summary>A compute failure is an expected data problem with a known type. A model call can fail in many ways (network, auth, rate limit, parse), and isolation needs one broad net there. That breadth is a trade-off, and the learner should be able to name it.</details>
2. Why must the LLM call be skipped for a lens that cannot compute? <details><summary>Answer key (tutor only)</summary>The stance is undefined without metrics, so the prompt would have nothing true to say. The call also costs money for no result.</details>
3. What does isolation mean when four analysts run in one superstep? <details><summary>Answer key (tutor only)</summary>An exception that escapes a node stops the superstep. Each analyst must catch its own expected failures and return a report, so the others are not disturbed.</details>

**Pseudocode:**
1. If the state has an input_error, return an error report for this analyst with that error text.
2. If financials is None, return an error report with "no financials to analyse".
3. Try: compute the metrics and the stance. On ValueError or ArithmeticError, return an error report that starts with "cannot compute:".
4. Build the user prompt (outside any try).
5. Try: `ask_json`. On any Exception, return an error report whose text starts with "narrative failed:" and includes the exception type name.
6. Otherwise return the ok report from Stage 4.1.

**Learner writes:**
- The two guards, the compute try and the narrative try in `analyst_report`.
- The four named tests in `tests/test_graph.py`, plus the existing two from Stage 4.2, so the file has seven test functions.

**Review checklist (tutor):**
1. The guards run before any LLM call. In the missing-input test, `fake.calls` is empty.
2. The compute try wraps only `compute` and `stance`, not the LLM call.
3. The narrative try wraps `ask_json` only.
4. Each failure returns `AnalystReport.failed(spec.role, spec.title, ...)` with the correct role and title.
5. The LLM error text begins with "narrative failed", as the test checks.
6. The missing-market test asserts that `valuation_analyst` is not in `fake.calls`.

**Common mistakes:**
- The LLM call inside the compute try, so a provider error is reported as "cannot compute". Spot: `ask_json` indented under the first try block.
- `return None` in place of a failed report. Spot: a bare return. The reducer then appends None and the PM fails on `r.role`.
- Catching only ValueError around the LLM call. Spot: `except ValueError` in the narrative block. Then `test_provider_exception_in_one_analyst_is_isolated` fails, because the RuntimeError escapes and stops the run.

**Verify:** `python -m pytest tests/test_graph.py -q`. Pass: 7 passed. Then `python -m pytest -q` for the whole offline suite. Pass: 36 passed (9 ratio + 7 valuation and quality + 9 metrics and stance + 4 narrative + 7 graph). Check the count against the file list before reporting it.

**Known reference issues:**
- `code/app/analysts.py:66` catches only ValueError and ArithmeticError in the compute try. Any other exception in compute fails the whole run. The reference README calls this deliberate and asks for a review.
- `code/app/analysts.py:76` catches `Exception` around the LLM call. The reference README calls this deliberate.
- No request timeout (`code/app/core/llminfo.py:27`). DESIGN section 9 lists the timeout as not covered offline, and section 12, item 4 leaves retries and timeouts open.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 5.2</summary>
1. Why does a bad JSON reply leave the other three reports alone? Good answer: the failure is caught inside that analyst's node and returned as a report, so the superstep completes.
2. What does an analyst return when its input is missing, and why no LLM call? Good answer: a failed report with the input error; no call, because there is no metric to describe.
3. What is the trade-off in catching Exception around the model call? Good answer: a broad catch isolates provider failures, but it also hides programming errors in that block. Name the risk.
</details>

**Done when:** all 7 graph tests pass, and the whole offline suite passes.

### Phase end: Evidence Ledger and interview questions (P5)

- **Evidence Ledger prompt:** ask the learner to list the full offline run with its pass count, and what they only read (the broad catches). Name the untested live failure modes: timeouts, rate limits and real provider error shapes. Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. One analyst's model call times out. What does the user see, and what does the system cost you? <details><summary>Answer hint</summary>That lens shows an error report and the verdict is incomplete. No silent retry, because retries multiply latency and cost. Name a per-call timeout and a retry cap as the next step (DESIGN section 13, Q3).</details>
  2. Why does the error report keep the exception type name for the model failure? <details><summary>Answer hint</summary>It tells the reader and the on-call engineer what kind of failure happened, without leaking the traceback. It also makes the test assertion precise (the prefix "narrative failed").</details>
  3. A provider returns a 429 for the PM only. What happens to the portfolio? <details><summary>Answer hint</summary>The PM's `try` catches it, `pm_error` is set, and the rule-based view is returned with four ok reports and the rule verdict (Stage 5.1). The thesis is missing, and the reader is told why.</details>
  4. Why does isolation between parallel branches matter more than retry logic in v1? <details><summary>Answer hint</summary>A failure in one branch must not stop the others. Retries are an optimisation on top of isolation. Without isolation, one bad reply kills the run and the reader gets nothing.</details>

---

## Phase 6: CLI and live run (P6, extra)

Delivers `cli.py`, which prints a PortfolioView as JSON, and one live run on the fixture with Claude Haiku on Azure AI Foundry. Done when: offline `python -m pytest -q` is green. Live (manual, not in the offline suite): the CLI prints a PortfolioView, 20 runs give p95 at or below 12 s and at or below US$0.01 per run, and two runs give the same metrics.

### Stage 6.1: cli.py

**Goal:** `python -m app.cli <file>` reads the company JSON, runs the graph, and prints the PortfolioView as JSON. A missing argument prints usage and returns exit code 2.

**Files the learner creates or edits:** `app/cli.py`.

**Reference:** `code/app/cli.py:16-24` (`main`), `:20` (read and `json.loads`), `:21` (`get_llm` and `build_graph`), `:22` (`asyncio.run` and `ainvoke`), `:23` (print with `model_dump_json(indent=2)`), `:27-28` (the `__main__` guard).

**Concepts to look up:** `sys.argv`; `pathlib.Path.read_text(encoding="utf-8")`; `json.loads`; `asyncio.run`; `graph.ainvoke`; `BaseModel.model_dump_json(indent=2)`; `SystemExit`; `raise SystemExit(main(sys.argv))`.

**Concept questions before coding:**
1. Why does `main` return an int instead of calling `sys.exit` inside? <details><summary>Answer key (tutor only)</summary>A function that returns a code can be tested directly. Only the `__main__` guard exits the process.</details>
2. Why use `model_dump_json` and not `json.dumps` on the view? <details><summary>Answer key (tutor only)</summary>`json.dumps` cannot serialise a Decimal. Pydantic writes Decimals as strings and handles the nested models.</details>
3. Why is `get_llm()` called only in `main`? <details><summary>Answer key (tutor only)</summary>The CLI is the only place that picks the real provider. Tests inject a fake through `build_graph`. This is the seam the known issue below asks about.</details>

**Pseudocode:**
1. If there is not exactly one argument after the program name, print a usage line to stderr and return 2.
2. Read the file named by the argument as UTF-8, and parse it as JSON.
3. Get the LLM with `get_llm()`, and build the graph with it.
4. Run `graph.ainvoke` on `{"company": payload}` inside `asyncio.run`.
5. Print the `portfolio` value's JSON with indent 2. Return 0.
6. In the `__main__` guard, raise SystemExit with the result of `main(sys.argv)`.

**Learner writes:**
- `app/cli.py`: `main(argv: list[str]) -> int` and the `__main__` guard, with the usage message.
- Stretch (optional, and the reference's open item): a `main` parameter that takes an LLM factory, defaulting to `get_llm`. Then a test can pass a fake. Mark this as beyond the reference.

**Review checklist (tutor):**
1. The usage check is `len(argv) != 2`, and it returns 2. `argv[0]` is the program name.
2. The file is read with `encoding="utf-8"`.
3. `asyncio.run` wraps `graph.ainvoke`, and nothing else calls it.
4. The output is `state["portfolio"].model_dump_json(indent=2)`, not the whole state.
5. `main` returns an int, and the guard passes it to SystemExit.
6. Nothing prints a key or an endpoint, and an error from `get_llm` is not silently swallowed.

**Common mistakes:**
- Printing the whole state. Spot: `print(state)` or `json.dumps(state)`. The state holds objects that do not serialise.
- No `if __name__ == "__main__":` guard, so importing the module runs the CLI. Spot: a top-level call to `main`.
- `sys.argv[1]` with no length check. Spot: no usage branch, so a missing argument raises IndexError.

**Verify:** `python -m app.cli` with no argument prints the usage line, and `echo $?` prints 2. Then `python -m pytest -q` still reports the offline suite green.

**Known reference issues:**
- `cli.py` has no offline test, because `main` calls `get_llm()` directly (`code/app/cli.py:21`). The reference README asks for an injected factory. The stretch item above is that fix.
- `get_llm()` raises ValueError when config is missing (`code/app/core/llminfo.py:22-26`), and `main` does not catch it. The learner gets a traceback, not a message.
- `json.loads` on a bad file is not caught (`code/app/cli.py:20`).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 6.1</summary>
1. Why does the CLI print only the portfolio? Good answer: it is the output contract (F9); the state holds intermediate objects.
2. Why does `main` take argv as a parameter? Good answer: it can be called from a test with any argument list.
3. What is the seam for testing the CLI? Good answer: the LLM. Injecting it lets a test avoid env values and network calls.
</details>

**Done when:** the usage check prints and exits 2, and the offline suite is still green.

### Stage 6.2: Live run, determinism, latency and cost

**Goal:** one live run on the fixture prints a complete PortfolioView. Twenty timed runs give a p95 and a cost estimate. Two runs give the same metrics.

**Files the learner creates or edits:** no code. The learner creates `.env` at the repo root from `code/.env.example`, and keeps a local run log outside git.

**Reference:** `code/app/cli.py:21-23` (the call path), `code/app/core/llminfo.py:17` (default `max_tokens` 600), `docs/DESIGN.md:29-30` (N1 and N2 targets), `:179-183` (live evaluation), `:185-197` (cost and latency budget).

**Concepts to look up:** `time.perf_counter`; the nearest-rank percentile; `response.usage_metadata` on the chat model reply; environment variables loaded from the repo root.

**Concept questions before coding:**
1. Why measure p95 and not the average? <details><summary>Answer key (tutor only)</summary>The user waits for the slowest call of the run. The tail is what the user feels, and an average hides it.</details>
2. Why is the cost an estimate until token counts are read? <details><summary>Answer key (tutor only)</summary>DESIGN section 11 uses placeholder prices. Real token counts and the current price sheet are needed before quoting a number.</details>
3. Why compare the metrics of two runs but not their narratives? <details><summary>Answer key (tutor only)</summary>The metrics are deterministic (N4). The narratives are model text, so two runs will differ in wording.</details>

**Pseudocode:**
1. Create `.env` at the repo root from `code/.env.example`, with the three real values. Do not commit it, and do not paste its values into any file or chat.
2. Run the CLI once on the fixture. Check that the JSON has `complete` true, a verdict, and four reports with status ok.
3. Run the CLI 20 times. Time each whole run with a monotonic clock, around the full command. Sort the 20 times. The nearest-rank p95 is the 19th value (the value at position ceiling of 0.95 times 20, which is 19).
4. Record the token counts per run, or estimate them with DESIGN section 11 and the current price sheet. State the price source and date.
5. Compare the metrics block of two runs. Ignore narratives and key points. The metrics must match exactly.

**Learner writes:**
- The repo-root `.env` (local only).
- A local run log with 20 timings, token counts and the two-run comparison, kept outside git.

**Review checklist (tutor):**
1. `.env` is at the repo root, is not committed, and no values appear in any markdown file.
2. The live PortfolioView on the fixture has `complete` true and four ok reports.
3. The timing wraps the whole CLI run, not one model call. N1 is end to end.
4. The p95 comes from the 19th of 20 sorted timings, not an average.
5. Cost uses the current price sheet, with its source and date. The placeholder is not quoted as measured.
6. The metrics match across two runs. Narratives may differ.
7. No run history or real company data is committed (DESIGN N6).

**Common mistakes:**
- Timing one `ainvoke` and comparing it with N1, which is end to end. Spot: a timer around a model call only.
- An average in place of p95. Spot: sum divided by count.
- Committing `.env` or the run log. Spot: `git status` shows either file.

**Verify:** `python -m app.cli tests/fixtures/kestrel_financials.json` (run from the learner folder) prints JSON with `"complete": true` and a verdict. Pass criteria: p95 at or below 12 s over 20 runs; cost at or below US$0.01 per run at the current price; metrics identical across two runs. Until these runs happen, record the live checks as Untested.

**Known reference issues:**
- `code/README.md:62` says the live run is "not run yet". This stage is the first live run.
- Before the first live run, check by hand the Azure AI Foundry Claude base URL, the auth header that `ChatAnthropic` sends, and the `removesuffix("/v1/messages")` on `code/app/core/llminfo.py:19`. The reference README has no "Verify on first install" section.
- `max_tokens` defaults to 600 (`code/app/core/llminfo.py:17`). A truncated JSON reply fails to parse, which becomes an error report. Check the output token counts before deciding whether the PM needs a higher cap.
- DESIGN section 11 prices are placeholders (US$1 and US$5 per million tokens).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 6.2</summary>
1. Why is p95 the number to quote for N1? Good answer: the target is a tail target, and the user waits for the slowest call.
2. What would make the two-run comparison fail, even with a correct design? Good answer: a changed fixture or a changed rounding rule. A model change alone cannot change the metrics, because the LLM is not in the maths.
3. What does a truncated reply cause? Good answer: a parse failure for that analyst, so an error report, verdict incomplete.
</details>

**Done when:** 20 timed runs are logged, p95 and cost are computed with their sources, and the two-run metric comparison is recorded for Phase 7.

### Phase end: Evidence Ledger and interview questions (P6)

- **Evidence Ledger prompt:** ask the learner to separate the offline run (Ran & Passed) from the live runs, which are the learner's own and must be stated with counts. Anything not run live is Untested. Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. How did you measure p95 and cost, and what would make your number wrong? <details><summary>Answer hint</summary>Twenty samples are a small tail. Warm and cold starts differ. Placeholder or stale prices. Token counts from the provider, not guesses. Say which of these applied.</details>
  2. The metrics match across runs. What would break that, and what would not? <details><summary>Answer hint</summary>A changed fixture, a changed rounding rule or a changed threshold would break it. A different model wording would not, because the LLM is outside the maths (N4).</details>
  3. The default `max_tokens` is 600. What breaks if the model truncates its JSON? <details><summary>Answer hint</summary>The JSON parse fails and that lens becomes an error report with verdict incomplete. Measure output tokens, then raise the cap for the PM only if needed. Name the trade-off in cost.</details>
  4. Why fail fast on missing env values instead of falling back to the fake for the CLI? <details><summary>Answer hint</summary>AGENTS.md says fail fast. A fallback would make a misconfigured run look like a real answer, and the learner would not notice until the review meeting.</details>

---

## Phase 7: Ship and retro (P7, extra)

Delivers the evidence record: the offline and live results written into the docs, the ADR statuses and revisit triggers, and the four interview answers critiqued. Done when: the Evidence Ledger is filled in (Ran & Passed, Read statically, Untested), and each ADR has a status and a revisit trigger.

### Stage 7.1: Evidence Ledger and measured numbers

**Goal:** DESIGN section 11 holds measured latency, cost and token figures, and REMEMBER.md matches the code and the measurements.

**Files the learner creates or edits:** `docs/DESIGN.md` (section 11, and the status of N1 and N2), `docs/REMEMBER.md`.

**Reference:** `docs/DESIGN.md:29-30` (N1 and N2), `:34-35` (N6 and N7), `:185-197` (section 11). `docs/REMEMBER.md:1-52`. `code/README.md:51` ("Status: written, not run yet") and `:62`. `code/README.md:79-95` (review pass and open issues).

**Concepts to look up:** evidence levels (Ran & Passed, Read statically, Untested); measured versus estimated figures; placeholder prices.

**Concept questions before coding:**
1. What is the difference between "Read statically" and "Untested"? <details><summary>Answer key (tutor only)</summary>Read statically means the learner read the code and it looks right. Untested means nothing was run that would show it. Both are honest; neither is Ran & Passed.</details>
2. Why replace the DESIGN section 11 price before quoting cost? <details><summary>Answer key (tutor only)</summary>The price is a placeholder, and a quoted cost needs the current price sheet with its date.</details>
3. Why keep run logs out of the repo? <details><summary>Answer key (tutor only)</summary>DESIGN N6: no real company data, keys or run history in the repo.</details>

**Pseudocode:**
1. Run `python -m pytest -q` and record the count and the time (N7 says under 5 s).
2. Fill the ledger: list each item under exactly one of Ran & Passed, Read statically and Untested.
3. In section 11, replace the estimate with the measured p50 and p95 from Phase 6 and the token counts. Keep the estimate beside it for comparison. Cite the price source and date.
4. Update the limits in REMEMBER.md so they match what was measured and what was not.

**Learner writes:**
- The Evidence Ledger, in the DESIGN or REMEMBER document (the learner picks one and says where).
- The measured section 11 table, with the price source and date.
- Updated status of N1 and N2 (met or missed, with the numbers).
- Edited REMEMBER.md limits.

**Review checklist (tutor):**
1. The offline result is a real count from a run, not "should pass".
2. Each ledger item sits in exactly one of the three levels.
3. Section 11 cites the price source and date, and the placeholder is marked as such.
4. N1 and N2 each say met or missed, with the figure.
5. REMEMBER.md still names the narrative number check and the missing retries as limits.
6. No key, endpoint or real data appears in any markdown file. Check by searching for `https://` and for any value the learner typed into `.env`.

**Common mistakes:**
- "Tests pass" in Ran & Passed with no count or command. Spot: the ledger line has no number.
- A placeholder cost quoted as measured. Spot: the US$1 and US$5 figures under a "measured" heading.
- An endpoint URL pasted into the doc. Spot: `https://` in any markdown file.

**Verify:** the saved `python -m pytest -q` output is in the ledger. `grep -rn "https://" docs/` shows no endpoint from the learner's `.env`.

**Known reference issues:**
- DESIGN section 11 prices are placeholders (`docs/DESIGN.md:195`).
- `code/README.md:62` says the live run is not yet run.
- REMEMBER.md line 40 says golden values are worked by hand. Stage 2.2 found one wrong comment (`test_metrics_stance.py:36`) in the reference, so the learner should check the arithmetic, not trust the comment.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 7.1</summary>
1. What goes in Ran & Passed? Good answer: only what was run, with the command and the count.
2. Why is a placeholder price not a measurement? Good answer: it was chosen, not observed, so it cannot support a claim about cost.
3. What must the ledger say about live runs if none were done? Good answer: they are Untested, and the claim about p95 and cost is not made.
</details>

**Done when:** the ledger and section 11 hold real numbers with sources, and the grep for endpoints and keys is clean.

### Stage 7.2: ADR statuses, revisit triggers and interview answers

**Goal:** each ADR carries a dated status and a revisit trigger that can be checked, and the four interview questions have written answers the learner has critiqued.

**Files the learner creates or edits:** `docs/adr/ADR-001-framework-choice.md`, `docs/adr/ADR-002-numbers-in-python-json-narrative.md`, and the answers in `docs/DESIGN.md` section 13.

**Reference:** `docs/adr/ADR-001-framework-choice.md:3` (status), `:40-44` (revisit). `docs/adr/ADR-002-numbers-in-python-json-narrative.md:3` (status), `:33-36` (revisit). `docs/DESIGN.md:209-219` (section 13).

**Concepts to look up:** ADR structure (Context, Options, Decision, Consequences, Revisit when); status values such as Accepted and Superseded; a revisit trigger as a measurable condition.

**Concept questions before coding:**
1. What makes a revisit trigger useful? <details><summary>Answer key (tutor only)</summary>A condition you can measure or observe, such as "narrative numbers drift in live runs at a rate above X". "When needed" is not a trigger.</details>
2. When do you mark an ADR Superseded instead of editing it? <details><summary>Answer key (tutor only)</summary>When the decision changes. Keep the old record, mark it superseded, and link the new ADR, so the reasoning stays visible.</details>
3. ADR-001 says to re-check framework details before you rely on them. Why? <details><summary>Answer key (tutor only)</summary>Framework features and release status change fast, so a claim written in one month can be wrong the next. The ADR asks the reader to verify before using a claim in a decision.</details>

**Pseudocode:**
1. For each ADR, set the Status line with the date you decided. Keep Accepted unless the decision actually changed.
2. Compare each Revisit section with the Phase 6 measurements. Sharpen any trigger that cannot be checked.
3. Write answers to DESIGN section 13, questions 1 to 4, in your own words, before you read the hints.
4. Critique each answer: what is missing, and what is a claim without evidence. Rewrite the weakest one.

**Learner writes:**
- The Status line in both ADRs, with a date.
- Revisit edits that make each trigger checkable.
- Written answers to DESIGN section 13, and a short critique of each.

**Review checklist (tutor):**
1. Each ADR Status line has a date and one allowed status word.
2. Each revisit trigger names a condition the learner can measure or observe.
3. The ADR-001 claims about other frameworks are marked as opinions, or are re-checked, not stated as settled fact.
4. Each interview answer names a file or a line, for example `app/graph.py`, `app/ratios.py`.
5. No answer claims a number the learner did not measure.

**Common mistakes:**
- Answering question 3 with "use better prompts". Spot: no mention of rules, thresholds or tests.
- A revisit trigger of "when needed". Spot: no measurable condition.
- Changing an ADR's decision text without changing its status. Spot: the Decision section changed, the status line still says Accepted from the original date.

**Verify:** `grep -n "^- Status" docs/adr/*.md` shows a status and a date for each ADR.

**Known reference issues:**
- ADR-001 framework claims are dated 26 Nov 2026 and say to re-check version-specific claims. Nothing has re-checked them.
- DESIGN section 12 items 1 (narrative number check) and 4 (retries and timeouts) are still open. The revisit triggers should point at them.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 7.2</summary>
1. What is a good revisit trigger for ADR-002? Good answer: a measurable one, such as narrative numbers that drift from the metrics in live runs above a stated rate (the ADR's own trigger, sharpened with a number from Phase 7).
2. What should happen to an ADR when the decision changes? Good answer: mark the old one superseded, link the new one, and keep the history.
3. Why is a critique of your own interview answers part of the retro? Good answer: it shows which claims lack evidence, which is what a senior interviewer will probe.
</details>

**Done when:** both ADRs have a dated status and checkable revisit triggers, and the four section 13 answers are written and critiqued.

### Phase end: Evidence Ledger and interview questions (P7)

- **Evidence Ledger prompt:** ask the learner for the final ledger in one place: Ran & Passed (the offline suite count and the live checks they ran), Read statically (the parts they only read), and Untested (live timeouts, rate limits, narrative number drift, real data). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*, and to say what each level means.
- **Four senior interview questions (new for this phase):**
  1. Which of your numbers would you bet a review meeting on, and which would you not? Why? <details><summary>Answer hint</summary>Bet on the golden metrics (N3): exact, tested on the fixture, produced in Python. Do not bet on narrative wording, measured p95 from 20 runs, or the placeholder cost until the price sheet is cited.</details>
  2. If the company file came from a real data vendor, what would change in this design first? <details><summary>Answer hint</summary>The input contract and its currency and fiscal calendar (DESIGN section 12, item 2). The money-as-string rule stays. Stance thresholds would need a per-sector review (item 3).</details>
  3. What would you cut if the team had one week to ship a second version? <details><summary>Answer hint</summary>Cut the narrative before the numbers. Keep the rules, the isolation and the golden tests. Name what you would measure first to justify the cut.</details>
  4. How would you handle a provider outage during the review meeting? <details><summary>Answer hint</summary>The design gives error reports and verdict incomplete, with no retry in v1. Adding a cached last-good run is a new persistence decision and needs its own ADR, because ADR-002 and the design say no persistence in v1.</details>
