# p08 Fundamental analysis: tutoring stages

Fix pass 27 Nov 2026. Line numbers below were re-read on 29 Nov 2026, after the per-call LLM timeout was added to `code/app/core/llminfo.py`. Re-check them with `grep -n` before you quote them, because the learner's file will differ.

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Answer keys and hints stay hidden until the learner has answered.

Learner folder: `excersices/Capstone-Practice/p08-fundamental-analysis/`. Reference: `excersices/AWS-Capstone-Projects/p08-fundamental-analysis/code/`.

Path convention: every path in this guide is relative to the learner folder root and mirrors the reference `code/` layout. So `app/ratios.py` means `excersices/Capstone-Practice/p08-fundamental-analysis/app/ratios.py`. If the learner puts everything under a `code/` folder instead, add `code/` to every path and to every verify command.

Run every verify command from the learner folder root (the folder that holds `pytest.ini`).

Tutor note on phase order: `docs/PHASES.md` puts `synthesis.py` in P5, but the P4 tests (the fan-out test and the PM prompt test) need a portfolio manager node and a verdict. So this guide teaches the portfolio manager's happy path in Stage 4.2 and its error branches in Stage 5.1. Tell the learner this at the start of Phase 4. The rating in P10 and the brief in P11 extend the same node and the same view, so each later phase adds fields, not a new node.

Phase order: P0 to P6 are the first build. P7 to P11 extend it (fix pass). P12 is the retro. P13 is later work with no reference code. P14 (28 Nov build pass) adds backoff, the USD cap, the sensitivity table, number words and the thesis check. Each phase's tests collect with only the files of that phase and earlier phases.

Test names: the final test file uses five lenses. Where a stage in P4 or P5 names a test, it gives the name used in that phase and the name in the final file.

Reference status (read statically on the fix-pass date, nothing run): `code/README.md` says "Status: written, not run yet". Treat every reference value as unverified until the learner's own run passes.

## Module warm-up (once, before Phase 1)

Ask these four, one at a time. Let the learner answer before you show a key.

1. Why build `Decimal("0.1")` from a string and not `Decimal(0.1)`? <details><summary>Answer key (tutor only)</summary>A float 0.1 is a binary approximation, so the Decimal inherits its error. A string gives the exact decimal value. This is also why money fields refuse bare JSON numbers (the JSON parser makes them floats first).</details>
2. What does `ROUND_HALF_EVEN` do to `0.12345` at 4 decimal places, and why use it over half-up? <details><summary>Answer key (tutor only)</summary>It gives `0.1234`, because the digit before the 5 is even. Banker's rounding avoids a systematic upward bias when many values are rounded. The test `test_rounding_is_half_even` checks this.</details>
3. A lens's narrative quotes a margin. Where does that number come from, and what is the LLM allowed to do with it? <details><summary>Answer key (tutor only)</summary>Python computes the number (`metrics.py`) and passes it in the prompt as text. The LLM may only repeat it. It never computes, sets a stance, a label or the rating (DESIGN section 4, ADR-002, ADR-003).</details>
4. Two LangGraph nodes write the same state key in one step, and the key has no reducer. What happens? <details><summary>Answer key (tutor only)</summary>LangGraph raises an error, because it cannot merge two writes into a key that holds one value. A list key with `operator.add` merges them by concatenation. This is why `reports` needs a reducer (`app/state.py`).</details>

---

## Phase 0: Scaffold (P0)

Delivers the folder layout, config files, the base fictional fixture, the scripted replies and a fail-fast LLM helper. Done when: `pytest --collect-only` shows no import errors, and `conftest.py` loads the fixture and the scripted replies.

### Stage 0.1: Skeleton and config

**Goal:** the learner folder has the package and config files, and pytest runs with zero tests and no import errors.

**Files the learner creates or edits:** `requirements.txt`, `pytest.ini`, `.env.example` (names only), `app/__init__.py`, `app/core/__init__.py`, `tests/__init__.py`.

**Reference:** `code/requirements.txt:1-7`, `code/pytest.ini:1-3`, `code/app/__init__.py` (empty), `code/app/core/__init__.py` (empty), `code/tests/__init__.py` (empty), `code/.env.example` (names only; check the names against `code/app/core/llminfo.py:37-39`).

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
6. The `.env.example` names match `code/app/core/llminfo.py:37-39`.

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

### Stage 0.2: Base fixture, conftest and the fail-fast LLM helper

**Goal:** the base fictional fixture (three years, money as strings, market block) and the scripted replies exist, `conftest.py` loads both, and `get_llm` raises ValueError when the three env values are missing.

**Files the learner creates or edits:** `tests/fixtures/kestrel_financials.json`, `tests/fixtures/scripted_replies.json`, `tests/conftest.py`, `app/core/llminfo.py`.

**Reference:**
- `code/tests/fixtures/kestrel_financials.json:1-117` (the learner types the base data in this stage; P7, P8 and P9 add fields and blocks, named in those stages). The fixture is input data, not logic.
- `code/tests/fixtures/scripted_replies.json:1-26` (six role keys in the final version; this stage needs only the first five).
- `code/tests/conftest.py:1-25` (`company_payload` at 17-19, `scripted_replies` at 22-25).
- `code/app/core/llminfo.py:17-18` (`_env` helper), `:35-48` (`get_llm`; `load_dotenv()` at 36, the env names at 37-39, the fail-fast check at 40-44, the client call at 46-48). The timeout helper `llm_timeout_seconds` (`:21-32`) and its `timeout=` argument came in the 29 Nov fix pass; they are optional for this stage (see Known reference issues).

**Concepts to look up:** `pathlib.Path(__file__).parent`; `json.loads`; `pytest.fixture`; `os.getenv`; `str.strip`; `str.removesuffix`; `dotenv.load_dotenv`; `langchain_anthropic.ChatAnthropic`; `ValueError`.

**Concept questions before coding:**
1. Why are the fixture's money values JSON strings such as `"1210.00"`? <details><summary>Answer key (tutor only)</summary>A bare JSON number is turned into a float by `json.loads` before Decimal sees it. Stage 2.1 refuses floats for this reason.</details>
2. Why build the fixture path from `Path(__file__).parent` and not a relative string? <details><summary>Answer key (tutor only)</summary>The path then works from any working directory, so pytest finds the fixture however it is launched.</details>
3. Why should `get_llm` raise instead of returning a stub model when config is missing? <details><summary>Answer key (tutor only)</summary>AGENTS.md says to fail fast. A silent stub makes a misconfigured run look real, and the learner would only find out at the review meeting.</details>

**Pseudocode:**
1. Fixture: ticker `KCMP`, name `Kestrel Components Ltd (FICTIONAL)`, currency `USD`, and three year rows (2023, 2024, 2025). Every money field is a string. The 2025 revenue is `"1210.00"`, total equity `"1100.00"`. Add a `market` block with `as_of`, `share_price` `"30.00"` and `shares_outstanding` `"100.00"`.
2. Scripted replies: one entry per role for `ratio_analyst`, `growth_analyst`, `valuation_analyst`, `risk_quality_analyst` (each with `narrative` and `key_points`), and `portfolio_manager` (with `thesis` and `what_would_change_our_mind`). Each narrative starts with a marker (`RATIO-NARRATIVE`, `GROWTH-NARRATIVE`, `VALUATION-NARRATIVE`, `RISK-NARRATIVE`, `PM-THESIS`). Stage 4.2 tests check these markers.
3. `conftest.py`: read the fixture into a dict, and read the replies and re-encode each entry as a JSON string. Both are pytest fixtures and both build paths from `Path(__file__).parent`.
4. `get_llm(max_tokens)`: load the dotenv file; read the three env values through a helper that strips whitespace; strip a trailing slash and the `/v1/messages` suffix from the endpoint; if any value is empty, raise ValueError naming the three variables but not their values; otherwise return the chat model with model, key, base URL and max tokens.

**Learner writes:**
- `tests/fixtures/kestrel_financials.json`: three years, money as strings, plus the market block.
- `tests/fixtures/scripted_replies.json`: the five role keys with the markers above.
- `tests/conftest.py`: `company_payload` and `scripted_replies` fixtures.
- `app/core/llminfo.py`: `_env` helper and `get_llm(max_tokens: int = 600)`.
- The ValueError message names the three variables only.

**Review checklist (tutor):**
1. Every money field in the fixture is a quoted string (for example `"revenue": "1210.00"`).
2. The years are 2023, 2024, 2025, in ascending order.
3. `scripted_replies.json` has the five role keys, and each narrative begins with its marker.
4. `conftest.py` builds paths from `Path(__file__).parent`, not from the working directory.
5. `get_llm` raises ValueError when any of the three values is empty, and has no fallback model.
6. The error message does not print the key or the endpoint value.
7. `load_dotenv()` is called inside `get_llm`, and no `.env` value is ever printed.

**Common mistakes:**
- A bare number such as `"revenue": 1210.0`. Spot: digits with no quotes in the fixture. Stage 2.1's test refuses it.
- `os.getenv` without `.strip()`, so a trailing space passes the check and fails later. Spot: the `_env` helper is missing.
- A stub model returned when config is missing. Spot: any return path other than the chat model.

**Verify:** from the learner folder, `python -m pytest --collect-only -q` has no import errors. Then `python -c "from app.core.llminfo import get_llm; get_llm()"` with no `.env` values set raises ValueError that names the three variables.

**Known reference issues:**
- `code/README.md` has no "Verify on first install" section for the LLM values. Before the first live run (Stage 6.2), check by hand that the Azure AI Foundry Claude base URL, the auth header that `ChatAnthropic` sends, and the `removesuffix("/v1/messages")` on `code/app/core/llminfo.py:37` all match the endpoint form the learner was given.
- The reference now has a per-call timeout: `LLM_TIMEOUT_S` (default 60 s), read by `llm_timeout_seconds` (`code/app/core/llminfo.py:21-32`) and passed as `timeout=` to `ChatAnthropic` (`:46-48`). It is optional for this stage. If the learner adds it, check it with `code/tests/test_llm_timeout.py` (offline). A bad value must raise, never fall back. A live timeout has not been run (DESIGN section 9 and section 12, item 4).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 0.2</summary>
1. Why must the fixture money values be strings? Good answer: `json.loads` makes bare numbers floats before Decimal sees them, and floats drift.
2. Why does `get_llm` raise? Good answer: fail fast on missing config (AGENTS.md); a silent stub would hide a misconfigured run.
3. What does `conftest.py` provide to the tests? Good answer: the fictional company dict and the scripted replies, both loaded from files, with no network or `.env`.
</details>

**Done when:** `--collect-only` runs with no ImportError, the fixture loads as JSON, and `get_llm()` raises ValueError with no env values set.

### Phase end: Evidence Ledger and interview questions (P0)

- **Evidence Ledger prompt:** ask the learner to list what they ran (`pytest --collect-only -q`, and the `get_llm()` check with no values set), what they only read (the `.env.example` names against `code/app/core/llminfo.py`, and the fixture's money strings), and what is untested (`pip install -r requirements.txt` on a clean machine, and the live Azure endpoint). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Where could a secret reach git in this project, and which guard stops it? <details><summary>Answer hint</summary>Three guards: the real values live only in the repo-root `.env`, `.env.example` holds names only, and `get_llm` names the missing variables without printing a value. The gap that remains is a pasted key in `.env.example` by mistake, so a scan before commit is the next guard.</details>
  2. Why does the test suite need no `.env` and no network, and how would you prove that? <details><summary>Answer hint</summary>The fixtures are local JSON, and the graph and CLI tests inject a scripted fake instead of calling `get_llm`. Tests that build a real client stub `load_dotenv` (`tests/test_llm_timeout.py`). Prove it by running `pytest -q` with the three variables unset and the network off.</details>
  3. Why pin lower bounds rather than exact versions in this project, and what does that cost you? <details><summary>Answer hint</summary>Lower bounds keep the learner on current releases, and Stage 0.1 asks for a changelog read on each upgrade. The cost: two installs can resolve different versions, so a green run on one machine may not reproduce on another. A lock file or a CI matrix is the fix, and that is a later decision.</details>
  4. What does `pythonpath = .` in `pytest.ini` hide from you? <details><summary>Answer hint</summary>It puts the project root on the import path, so an import that works from the repo may fail once the code is installed or run from another folder. Running the tests from another working directory, or adding a packaging step, would expose that gap.</details>

---

## Phase 1: Decimal ratio maths (P1, extra)

Delivers `ratios.py`, `valuation.py` and `quality.py`: pure Decimal functions with no I/O and no LLM. Done when: `tests/test_ratios.py` and `tests/test_valuation_quality.py` pass, with exact values: CAGR 0.1000 from 1000 to 1210 over two years; P/E 10.00; quality 52.5 on hand-worked inputs; a zero denominator raises; a CAGR with a non-positive start or end raises.

### Stage 1.1: ratios.py and its tests

**Goal:** `app/ratios.py` provides `round_to`, `divide`, `yoy_growth`, `cagr`, `interest_cover` and `fcf_conversion`, and `tests/test_ratios.py` passes.

**Files the learner creates or edits:** `app/ratios.py`, `tests/test_ratios.py`.

**Reference:** `code/app/ratios.py:8-12` (constants; `PERCENT_PLACES` at 11 was added in the fix pass for P8 and can wait), `:15-16` (`round_to`), `:19-23` (`divide`), `:26-28` (`yoy_growth`), `:31-41` (`cagr`), `:44-48` (`interest_cover`), `:51-53` (`fcf_conversion`). `code/tests/test_ratios.py:1-55` (CAGR tests 11-22; rejects 25-29; yoy 32-34; zero denominator 37-39; half-even 42-44; interest cover 47-49; FCF conversion 52-55).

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
- `app/ratios.py`: docstring, the constants, and the six functions with those exact names.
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
- A float exponent such as `** 0.5`. Spot: a float literal after `**`. Use the Decimal division `Decimal(1) / Decimal(years)`.

**Verify:** from the learner folder, `python -m pytest tests/test_ratios.py -q`. Pass: all tests in the file pass.

**Known reference issues:** none found on reading. The reference was never run.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 1.1</summary>
1. Why does `quantize` take places as a Decimal such as `Decimal("0.01")`? Good answer: it sets the exponent, so the output always has that many decimal places.
2. Why refuse a negative denominator and not just a zero one? Good answer: a negative equity or EPS makes a multiple or ratio meaningless, so refusing gives an error report instead of a misleading number.
3. What does `cagr` return for a start of 1000 and an end of 1210 over 2 years? Good answer: 0.1 (exactly, before rounding).
</details>

**Done when:** `python -m pytest tests/test_ratios.py -q` passes with no failures.

### Stage 1.2: valuation.py, quality.py and their tests

**Goal:** market cap, enterprise value, multiples, FCF yield and the quality score return the hand-worked values, and `tests/test_valuation_quality.py` passes.

**Files the learner creates or edits:** `app/valuation.py`, `app/quality.py`, `tests/test_valuation_quality.py`.

**Reference:** `code/app/valuation.py:8-9` (`market_cap`), `:12-13` (`enterprise_value`), `:16-18` (`multiple`), `:21-22` (`fcf_yield`). `code/app/quality.py:8-13` (constants), `:16-17` (`_clamp01`), `:20-31` (`component_scores`), `:34-42` (`quality_score`). `code/tests/test_valuation_quality.py:1-47`.

**Concepts to look up:** `min` and `max` for clamping; `sum(values, start)`; `Decimal.quantize` with `SCORE_PLACES`; reuse of `app.ratios.divide` and `round_to`; `pytest.raises(match=...)`.

**Concept questions before coding:**
1. Why should `valuation.py` call `ratios.divide` and not write its own zero check? <details><summary>Answer key (tutor only)</summary>One refusal rule and one message format across the project. A second check could drift from the first.</details>
2. Why clamp each quality component to 0 to 1 before averaging? <details><summary>Answer key (tutor only)</summary>One extreme input (for example a huge ROE) would otherwise dominate the score, and the 0 to 100 range would be lost.</details>
3. The four components have equal weight. What is the cost of that choice? <details><summary>Answer key (tutor only)</summary>Equal weight is a judgement, not a fact. The learner should name it as a teaching value and say what would change it (the note at the top of `quality.py` says the same).</details>

**Pseudocode:**
1. `market_cap(price, shares)`: price times shares.
2. `enterprise_value(cap, debt, cash)`: cap plus debt minus cash.
3. `multiple(numerator, denominator, label)`: divide with `ratios.divide`, then round to 2 decimal places.
4. `fcf_yield(fcf, cap)`: divide with label `market cap`.
5. Quality constants: ROE full score at 0.20, leverage zero score at debt-to-equity 2, interest cover full score at 10, score rounded to 0.1.
6. `_clamp01(value)`: limit the value to the range 0 to 1.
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

**Verify:** `python -m pytest tests/test_valuation_quality.py -q`. Then `python -m pytest tests/test_ratios.py tests/test_valuation_quality.py -q` passes.

**Known reference issues:** none found on reading. The reference was never run.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 1.2</summary>
1. What is the enterprise value of a company with cap 3000, debt 360 and cash 190? Good answer: 3170.
2. Why multiply the average by 100 and quantize to one decimal? Good answer: the score is reported on 0 to 100 with one decimal place.
3. Why does `valuation` reuse `divide`? Good answer: one refusal rule and one message format.
</details>

**Done when:** all tests in `test_ratios.py` and `test_valuation_quality.py` pass.

### Phase end: Evidence Ledger and interview questions (P1)

- **Evidence Ledger prompt:** ask the learner to list what they ran (the two test files, with pass counts), what they only read (the rounding and clamping logic), and what is untested (no live data, no property-based tests). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why is `Decimal` the right type for ratios and money, and what do you do with a CAGR on negative earnings? <details><summary>Answer hint</summary>Float drift breaks exact golden tests. ROUND_HALF_EVEN at output. CAGR is undefined for a non-positive start or end, so raise and report. Do not invent a rate (DESIGN section 13, Q4).</details>
  2. The quality score weights four components equally. How would you justify that to a reviewer, and how would you prove a weight change is deliberate? <details><summary>Answer hint</summary>Name it as a teaching value. Move weights into named constants. Any change needs a golden test to move with it and, if it matters, an ADR.</details>
  3. `divide` refuses a negative denominator as well as zero. Why is refusal better than returning the sign-flipped number? <details><summary>Answer hint</summary>A negative equity or EPS makes the multiple meaningless. A refusal turns into an error report for that lens. A flipped sign would look like a real multiple to the reader.</details>
  4. How would you show the rounding policy is the same for ratios, multiples and money? <details><summary>Answer hint</summary>One `round_to` function with an explicit rounding mode. Tests at half-even boundaries. Rounding only at the output, not in the middle of the maths.</details>

---

## Phase 2: Metrics and stance rules (P2, extra)

Delivers the input contract in `schemas.py`, the metric builders in `metrics.py` and the stance rules in `stance.py`. Done when: `tests/test_metrics_stance.py` passes, with golden values: revenue CAGR 0.1000; EV/EBITDA 10.50; quality 84.4. Stances: ratio, growth and risk positive; valuation neutral. Missing market data and negative EPS fail as designed.

The P2 references below point at the final files. In P2, use only the lines that exist for P2 (the base fields and the first metrics). Later phases add the rest (P7 to P10).

### Stage 2.1: schemas.py (input contract and validators)

**Goal:** `CompanyFinancials.model_validate` accepts the fixture, refuses bare JSON numbers for money, and refuses years that are not unique and ascending.

**Files the learner creates or edits:** `app/schemas.py`, `tests/test_metrics_stance.py` (the first four tests only: the fixture is valid; years must be ascending; money as a JSON number is refused; and the `load` helper).

**Reference:** `code/app/schemas.py:13-20` (`_refuse_json_number` and `DecimalStr` at 20), `:23-24` (`MissingInputError`), `:27-44` (`YearStatement`; the balance-sheet fields 37-44 come in P7), `:47-51` (`MarketData`; `eps_forward` at 51 comes in P7), `:79-106` (`CompanyFinancials` with the validator at 89-94 and the properties at 96-106). Tests: `code/tests/test_metrics_stance.py:12-13` (load), `:16-19`, `:82-86`.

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

**Verify:** `python -m pytest tests/test_metrics_stance.py -q -k "valid or ascending or json_number"`. Pass: the three tests pass.

**Known reference issues:**
- `code/app/schemas.py:84` sets `min_length=2` on `years`, so the contract accepts two years. DESIGN section 1 targets three. No test covers it. Ask the learner whether to tighten it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 2.1</summary>
1. Which exception does a bare float money value raise, and why does the caller not need to know which one? Good answer: a ValueError (the validator raises it, and Pydantic wraps it in ValidationError, which is also a ValueError), so `prepare` handles it as input_error.
2. Why is the years check a model validator and not a field validator? Good answer: it needs the whole list at once.
3. What makes `DecimalStr` a single point of control for money? Good answer: every money field uses the same annotation, so the float refusal applies everywhere.
</details>

**Done when:** the three validator tests pass.

### Stage 2.2: metrics.py and stance.py with golden tests

**Goal:** the metric builders return named Decimals that match the golden values, and the stance rules return the expected stances.

**Files the learner creates or edits:** `app/metrics.py`, `app/stance.py`, `tests/test_metrics_stance.py` (the golden tests and the two failure tests added to the file from Stage 2.1).

**Reference:** `code/app/metrics.py:25-44` (`ratio_metrics`; the balance-sheet keys 37-41 come in P7), `:47-59` (`growth_metrics`), `:62-87` (`valuation_metrics`; the P7 and P8 blocks inside it are named in those stages), `:116-133` (`risk_metrics`; the stress keys come in P10 at 130-132). `code/app/stance.py:11-16` (`ratio_stance`), `:19-24` (`growth_stance`), `:27-32` (`valuation_stance`), `:35-40` (`risk_stance`). Tests: `code/tests/test_metrics_stance.py:22-58` (golden), `:61-86` (failure cases and the JSON-number refusal).

**Concepts to look up:** `dict[str, Decimal]`; `round_to` with `RATIO_PLACES` and `MONEY_PLACES`; `ratios.cagr`; `ratios.yoy_growth`; `valuation.multiple`; `quality.quality_score`; `MissingInputError`; `copy.deepcopy` for test payloads; `del` on a dict key.

**Concept questions before coding:**
1. Why compare Decimal metrics with Decimal thresholds such as `Decimal("0.05")`? <details><summary>Answer key (tutor only)</summary>To keep one number type through the maths. Mixing in float literals invites drift at the boundary.</details>
2. In `risk_metrics`, why is ROE and debt-to-equity used unrounded inside the quality score? <details><summary>Answer key (tutor only)</summary>The score is computed from the exact ratios, and rounding happens only when the value goes in the output dict. The known issue below says the builders round their own outputs, so the rule and the code differ.</details>
3. A stance rule reads `m["pe"]`. What happens if the key is missing? <details><summary>Answer key (tutor only)</summary>A KeyError. Stage 5.2's `analyst_report` catches only ValueError and ArithmeticError, so a KeyError would stop the whole run. Ask the learner to say why this matters.</details>

**Pseudocode:**
1. `ratio_metrics`: gross margin from revenue minus cost of sales over revenue; operating margin for the latest and the first year; the change between them; net margin; ROE. Divide each with `ratios.divide` on the right denominator, and round each with the ratio places.
2. `growth_metrics`: years equal latest fiscal year minus first fiscal year. Revenue CAGR and EPS CAGR with `ratios.cagr`. Latest-year revenue growth with `ratios.yoy_growth`.
3. `valuation_metrics`: if market data is missing, raise MissingInputError. Otherwise compute market cap; EV; EBITDA as operating income plus D&A; P/E, EV/EBITDA, P/B and P/S with `valuation.multiple`; FCF yield. Round money to money places.
4. `risk_metrics`: ROE, debt-to-equity, interest cover and FCF conversion using the `ratios` helpers; quality score from `quality.quality_score`; round the outputs.
5. Each stance rule: check the negative rules first, then the positive rules, else neutral. Return the stance constants from `stance.py`.

**Learner writes:**
- `app/metrics.py`: the four builders. Keys: `gross_margin`, `operating_margin`, `operating_margin_change`, `net_margin`, `roe`; `revenue_cagr`, `eps_cagr`, `revenue_growth_latest_year`; `market_cap`, `enterprise_value`, `pe`, `ev_to_ebitda`, `price_to_book`, `price_to_sales`, `fcf_yield`; `roe`, `debt_to_equity`, `interest_cover`, `fcf_conversion`, `quality_score`.
- `app/stance.py`: the constants and the four stance functions with those names.
- Golden tests: revenue CAGR 0.1000; EV/EBITDA 10.50; quality 84.4; the four stances. The failure tests: missing market data raises MissingInputError; negative EPS in the last year makes the EPS CAGR raise ValueError.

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

**Verify:** `python -m pytest tests/test_metrics_stance.py -q`. Pass: the golden and failure tests pass.

**Known reference issues:**
- `code/tests/test_metrics_stance.py:36`: the comment gives 0.08176 and "about 8.2 percent", and the assertion is 0.0818 (four places). The two agree after rounding, so the comment is not wrong. Ask the learner to say why the test quotes four places.
- REMEMBER.md says "Round only at the output", but the builders round when they build the dict (`code/app/metrics.py:25-44`). Ask the learner to decide the rule and make the document match the code.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 2.2</summary>
1. What is the revenue CAGR for the fixture, and how is it computed? Good answer: 0.1000, from 1000 to 1210 over 2 years (fiscal years 2023 to 2025).
2. What is the quality score for the fixture? Good answer: 84.4, from four components: ROE 0.75, leverage about 0.8364, cover 1 (capped), conversion about 0.7879, averaged and times 100.
3. Which stance does valuation return for the fixture, and why? Good answer: neutral. P/E is 18.18, which is above 15 and below 30, so neither the positive nor the negative rule fires.
</details>

**Done when:** all golden and failure tests in `test_metrics_stance.py` pass, and the golden values match.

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

**Reference:** `code/app/narrative.py:15` (`T`), `:18-20` (`LLMAnalystJSON`), `:23-25` (`LLMSynthesisJSON`), `:28-33` (`parse_json_text`; the fence strip is at 30-32), `:42-50` (`ask_json`). Tests: `code/tests/test_narrative.py:8-25`.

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
- Using `.invoke(` inside an async function. Spot: `invoke` in `ask_json`. This blocks the event loop when the lenses run in parallel.
- No `min_length` on the narrative, so an empty string passes. Spot: `Field` on `narrative` without `min_length`.

**Verify:** `python -m pytest tests/test_narrative.py -q`. Pass: all four tests pass.

**Known reference issues:**
- `code/app/narrative.py:32` removes a leading `json` case-sensitively, so a reply starting with `JSON` keeps the word and fails to parse. It is a small gap. Ask the learner whether to handle it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 3.1</summary>
1. What does the analyst do with a ValueError from `parse_json_text`? Good answer: it turns it into an error report for that analyst (Stage 4.1), so the other lenses run.
2. Why is the fence strip tolerant but the schema strict? Good answer: ADR-002. Wrapper differences are harmless; the schema is the contract the code relies on.
3. Why `await llm.ainvoke` and not `invoke`? Good answer: the lenses run concurrently in one event loop, so a blocking call would serialise them.
</details>

**Done when:** all four narrative tests pass.

### Stage 3.2: prompts.py, reports.py and state.py

**Goal:** the prompt builders put the ROLE line first; `AnalystReport` and `PortfolioView` carry the output contract; `AnalysisState` holds the list reducer for parallel writes.

**Files the learner creates or edits:** `app/prompts.py`, `app/reports.py`, `app/state.py`.

**Reference:** `code/app/prompts.py:8` (`ROLE_PREFIX`), `:9-13` (`RULES`), `:14-15` (JSON shapes), `:18-19` (`system_prompt`), `:22-24` (`analyst_user_prompt`), `:27-32` (`synthesis_user_prompt`; the rating line is the P10 addition), `:35-39` (`_report_block`). `code/app/reports.py:8` (`NOT_ADVICE`), `:11-23` (`AnalystReport`, with `failed` at 21-23), `:26-43` (`PortfolioView`; the label and rating fields 37-42 come in P10). `code/app/state.py:10-15`.

**Concepts to look up:** `typing.Literal`; `typing.Annotated`; `operator.add`; `typing.TypedDict(total=False)`; `collections.abc.Sequence`; `Field(default_factory=dict)`; a classmethod constructor.

**Concept questions before coding:**
1. Why does the ROLE line come first in the system prompt? <details><summary>Answer key (tutor only)</summary>The test fake reads the first message and splits on `ROLE: ` to choose a scripted reply. Moving the line breaks routing.</details>
2. What does the `operator.add` reducer do when two lenses write `reports` in one step? <details><summary>Answer key (tutor only)</summary>It concatenates the two lists, so both reports survive. Without a reducer LangGraph refuses the concurrent writes (warm-up question 4).</details>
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

- **Evidence Ledger prompt:** ask the learner to list the narrative test run, the import checks, and what is untested (the live model's reply shape). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why does the LLM never compute a ratio, and how would you prove the narrative did not drift from the numbers? <details><summary>Answer hint</summary>Deterministic metrics with golden tests. The LLM gets the numbers as input only. A narrative number check and a judge are the next layers (DESIGN section 12, item 1).</details>
  2. The reply contract is JSON text, not structured output. What do you give up? <details><summary>Answer hint</summary>Provider-native validation and tool-calling reliability. You gain offline tests with a scripted fake and a provider-neutral path (ADR-002). Name the revisit trigger.</details>
  3. A prompt-injection attempt sits in a headline or the company name. What can it change? <details><summary>Answer hint</summary>The narrative text, which is untrusted. It cannot change a number, a stance, a label or the rating, because those are set in Python. Say what residual risk remains (DESIGN section 8).</details>
  4. Why keep the reply's markdown fence tolerant but the field limits strict? <details><summary>Answer hint</summary>Wrapper noise is harmless and common. Field limits protect the output size and the schema the code depends on.</details>

---

## Phase 4: Analysts and LangGraph fan-out (P4, extra)

Delivers the analyst specs and runner, the graph wiring (parallel edges out of `prepare`, fan-in to the portfolio manager), and the happy-path portfolio manager. In P4 the first version has four lenses (ratio, growth, valuation, risk). P9 adds the fifth (news). Done when: the two fan-out tests pass with four lenses. The final tests in `tests/test_graph.py` (five lenses) are updated in P9 and P10.

### Stage 4.1: analysts.py (happy path) and the scripted fake

**Goal:** `ANALYSTS` holds the specs; `analyst_report` returns an ok report for one lens; `analyst_node` wraps it as a graph node; `tests/fakes.py` routes each call by its ROLE line.

**Files the learner creates or edits:** `app/analysts.py`, `tests/fakes.py`.

**Reference:** `code/app/analysts.py:33-39` (`AnalystSpec`), `:42-70` (`ANALYSTS`; the news spec at 64-69 comes in P9, so in P4 use the first four), `:73-120` (`analyst_report`; the guards at 80-84 are for Stage 5.2, and the retry loop at 93-107 is for Stage 5.3), `:123-129` (`analyst_node`). Line numbers re-checked 29 Nov 2026. `code/tests/fakes.py:13-38` (`ScriptedFakeChatModel`), `:25-38` (`_generate`, ROLE routing at 32).

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`; `collections.abc.Callable`; `typing.Awaitable`; `langchain_core.language_models.chat_models.BaseChatModel`; `ChatResult`; `ChatGeneration`; `AIMessage`.

**Concept questions before coding:**
1. Why is `AnalystSpec` frozen and why does it hold functions as fields? <details><summary>Answer key (tutor only)</summary>One runner handles every lens. Each lens is data (its compute function, its stance function, its title). Frozen makes the spec immutable, so no node can change another's configuration.</details>
2. Why does the fake route on the ROLE line and not on call order? <details><summary>Answer key (tutor only)</summary>The lenses run in parallel, so the call order is not fixed (ADR-002). Only the role in the prompt is reliable.</details>
3. A node returns `{"reports": [report]}`. Why a list, not the report itself? <details><summary>Answer key (tutor only)</summary>The key is a list with the `operator.add` reducer. The reducer appends each node's list to the total, so each lens adds one report.</details>

**Pseudocode:**
1. `AnalystSpec`: a frozen dataclass with role, title, instructions, a compute function (financials to metrics), and a stance function (metrics to stance).
2. `ANALYSTS`: a tuple of specs in the order ratio, growth, valuation, risk. Roles `ratio_analyst`, `growth_analyst`, `valuation_analyst`, `risk_quality_analyst`. Titles and one-sentence instructions as in the reference.
3. `analyst_report(spec, state, llm)` (happy path): read financials from state; compute metrics with the spec's function; compute the stance with the spec's stance function; build the user prompt from the company name, metrics and stance; call `ask_json` with a system prompt built from the role, instructions and the analyst JSON shape; return an ok AnalystReport with the stance, the metrics, the narrative and the key points.
4. `analyst_node(spec, llm)`: a closure that returns an async node. The node returns a dict with key `reports` holding a list with one report.
5. `ScriptedFakeChatModel`: a BaseChatModel subclass with fields `script`, `raise_for`, `calls`, `prompts`. Define `_llm_type`. In `_generate`: read the role from the first message after the ROLE prefix; append the role to `calls`; store the last message as the prompt for that role; raise RuntimeError if the role is in `raise_for`; otherwise return an AIMessage with the scripted reply, or `{}` by default.

**Learner writes:**
- `app/analysts.py`: `AnalystSpec` (frozen dataclass), `ANALYSTS` (the four specs), `analyst_report` (happy path only), `analyst_node`.
- `tests/fakes.py`: `ScriptedFakeChatModel` with the four fields and the `_llm_type` property.

**Review checklist (tutor):**
1. `ANALYSTS` has the specs with roles matching the scripted replies keys and the graph node names.
2. `analyst_report` calls compute before stance, and builds the user prompt from metrics and stance.
3. The system prompt is built by `system_prompt(spec.role, ...)`, so the ROLE line exists.
4. The fake's routing uses the same `"ROLE: "` prefix as `prompts.py`.
5. The fake appends to `calls` before it raises (Stage 5.2's test counts the call).
6. `analyst_node` returns a dict with key `reports` and a list value.

**Common mistakes:**
- Returning the bare report from the node. Spot: a return with no `reports` key or no list.
- Reading the role from `messages[1]`. Spot: index 1 in `_generate`. The role is in the system message at index 0.
- No `_llm_type` property. Spot: the class body. BaseChatModel requires it, so the fake will not instantiate without it.

**Verify:** `python -c "from app.analysts import ANALYSTS; print([s.role for s in ANALYSTS])"` prints the roles in order. Then `python -m pytest --collect-only -q` has no import errors.

**Known reference issues:**
- `code/app/analysts.py:80-89` holds the error guards and the compute try that Stage 5.2 adds, and `:93-107` holds the retry loop from Stage 5.3. Do not add them now.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 4.1</summary>
1. Why is the spec a dataclass of functions? Good answer: one runner for every lens; the lens is data, so the runner has no per-lens branches.
2. Why route the fake by role? Good answer: parallel calls have no fixed order, so a list of canned replies would give the wrong reply to the wrong analyst.
3. What does a node return, and what does the reducer do with it? Good answer: a partial update with `reports` as a one-item list; the reducer concatenates it into the shared list.
</details>

**Done when:** the roles print in order, and collect-only is clean.

### Stage 4.2: graph.py, the happy-path portfolio manager, and the fan-out tests

**Goal:** `build_graph(llm)` runs prepare, then the four lenses in parallel, then the portfolio manager once. The two fan-out tests pass.

**Files the learner creates or edits:** `app/graph.py`, `app/synthesis.py` (happy path only), `tests/test_graph.py` (the fan-out test and the PM prompt test, with four lenses).

**Reference:** `code/app/graph.py:20-29` (`prepare`), `:32-47` (`build_graph`; the fan-out edge is at 44, the fan-in edge at 45). `code/app/synthesis.py:21-27` (`PM_ROLE`, `PM_INSTRUCTIONS`, `ORDER`, `POINTS`), `:30-37` (`verdict_for`), `:40-84` (the PM node; the happy path is at 46-53 and 66-82, and the early return and failure branches at 64-65 and 67-72 belong to Stage 5.1), `:97-101` (`_labels`). `code/tests/test_graph.py:25-32` (the fan-out test; in the final file it is named `test_fan_out_runs_each_analyst_once_then_the_pm_once`), `:35-45` (the PM receives test; in the final file it is `test_pm_receives_all_five_reports_and_the_rating`, which adds the news marker and the rating line in P9 and P10).

**Concepts to look up:** `langgraph.graph.StateGraph`; `START`; `END`; `StateGraph.add_node`; `StateGraph.add_edge`; `StateGraph.compile`; `graph.ainvoke`; `asyncio.run`; `collections.Counter`; `pydantic.ValidationError`.

**Concept questions before coding:**
1. Why does the portfolio manager run once when four edges point into it? <details><summary>Answer key (tutor only)</summary>All four lenses finish in the same superstep, so the next superstep schedules the manager once. This holds only because each lens is exactly one step deep. The reference README lists this as a fragile point.</details>
2. What is a superstep in LangGraph? <details><summary>Answer key (tutor only)</summary>One round of execution in which every node that is ready runs, concurrently. Nodes fanned out from one node share a superstep.</details>
3. Why does `build_graph` take `llm` as an argument? <details><summary>Answer key (tutor only)</summary>The same graph serves the CLI (real model) and the tests (scripted fake). Only the argument differs (ADR-002).</details>

**Pseudocode:**
1. `prepare(state)`: try to validate the `company` value from state into CompanyFinancials (empty dict if missing). On ValidationError, return financials None and an input_error that counts the field errors. Otherwise return the financials and no input_error.
2. `verdict_for(score, complete)`: if not complete, return `incomplete`. If the score is 2 or more, return `constructive`. If -2 or less, return `cautious`. Otherwise `mixed`.
3. `portfolio_manager_node(llm)` (happy path): sort the reports into the fixed lens order; score is the sum of points for each ok stance; complete is true when all lenses are ok; compute the verdict; build the synthesis prompt from the company, verdict, score and reports; call `ask_json` with the PM system prompt and the synthesis shape; return a PortfolioView with the thesis and the what-would-change list.
4. `build_graph(llm)`: create a StateGraph over AnalysisState. Add the `prepare` node and the PM node. Add an edge from START to prepare. For each lens spec: add its node, add an edge from prepare to it (fan-out), and add an edge from it to the PM node (fan-in). Add an edge from the PM node to END. Compile.
5. `_labels(state)`: if financials is None, return the fallback pair; otherwise return name and ticker. (The fallback is used in Stage 5.1.)

**Learner writes:**
- `app/graph.py`: `prepare` (including its input_error branch) and `build_graph(llm)`.
- `app/synthesis.py`: `PM_ROLE`, `PM_INSTRUCTIONS`, `ORDER`, `POINTS`, `verdict_for`, `portfolio_manager_node` (happy path), `_labels`.
- `tests/test_graph.py`: `ONE_EACH`, `run`, `by_role`, the fan-out test, the PM receives test.

**Review checklist (tutor):**
1. `build_graph` has one fan-out edge out of prepare and one fan-in edge into the PM node per lens, plus one edge from START to prepare and one from the PM node to END.
2. Node names match the roles in `ANALYSTS` and `PM_ROLE` (`portfolio_manager`). No node name equals a state key (company, financials, input_error, reports, portfolio).
3. `prepare` returns input_error on bad input and never raises.
4. `verdict_for` uses 2 and -2 as the thresholds.
5. `ONE_EACH` counts one call for each role.
6. The PM prompt contains one `[role]` block per lens.

**Common mistakes:**
- Only one edge into the PM node. Spot: the loop adds the fan-in edge for one lens only. The PM then runs with partial reports or not at all.
- Taking `llm` from a global, or calling `get_llm()` inside `graph.py`. Spot: any import or call of `get_llm` in the graph module.
- Mutating state in a node, such as `state["reports"].append(...)`. Spot: an in-place change. Nodes must return partial updates.

**Verify:** `python -m pytest tests/test_graph.py -q -k "fan_out or pm_receives"`. Pass: both tests pass.

**Known reference issues:**
- `code/app/graph.py:44-45` gives fan-in by the edge count only. It works because every lens is one step deep. `add_edge([...], PM)` (a waiting edge) would state "after all lenses" in the code. The reference README lists this as open, so decide it before Phase 5.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 4.2</summary>
1. How many times does the PM run, and what makes that true? Good answer: once, because the lenses share one superstep. Mention the one-step-deep condition.
2. What does the fan-out edge from prepare do? Good answer: it makes every lens ready in the same step, so they run concurrently.
3. Why does the graph take an llm argument? Good answer: one graph for tests and CLI; only the model differs.
</details>

**Done when:** the two fan-out tests pass with four lenses.

### Phase end: Evidence Ledger and interview questions (P4)

- **Evidence Ledger prompt:** ask the learner to list the two passing graph tests, what they only read (the PM's sort and score logic), and what is untested (the waiting edge, the error paths). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why LangGraph for this job, and when would you pick CrewAI instead? <details><summary>Answer hint</summary>Explicit typed state, reducers and fan-in; LangChain model classes; offline fakes. CrewAI suits role-play crews with little branching. See ADR-001 (DESIGN section 13, Q2).</details>
  2. What happens if you add a lens that takes two steps, not one? <details><summary>Answer hint</summary>The fan-in edges no longer line up: the PM may run before the slow lens, or run twice. A waiting edge that names all lenses is the fix (reference open item at code/app/graph.py:44-45).</details>
  3. How would you make the fan-out test fail if someone added a second call to one lens? <details><summary>Answer hint</summary>The `Counter` of calls against `ONE_EACH` (test_graph.py:14), checked in `test_fan_out_runs_each_analyst_once_then_the_pm_once` (test_graph.py:25-32). A duplicate call changes the count, so the assertion fails.</details>
  4. Why does the portfolio manager take all reports and not the raw metrics? <details><summary>Answer hint</summary>The PM sees the reports and the rule-set verdict. Passing raw metrics would widen the PM's inputs and the prompt. This is an open question (DESIGN section 12, item 6), so say what you would test.</details>

---

## Phase 5: Synthesis and failure isolation (P5, extra)

Delivers the PM's error branches and the analyst error paths. Done when: `test_missing_input_gives_five_error_reports_and_no_llm_calls`, `test_bad_json_from_one_analyst_is_an_error_report`, `test_provider_exception_in_one_analyst_is_isolated` and `test_pm_provider_failure_keeps_the_rule_based_view` all pass, and the whole offline suite passes. The test names are the final names with five lenses. Until P9 is done, the counts in them are for four lenses, so use the P4 counts while you work through P5.

### Stage 5.1: Portfolio manager edge cases

**Goal:** the PM skips the LLM when no lens is ok, and keeps the rule-based view with `pm_error` when the thesis call fails.

**Files the learner creates or edits:** `app/synthesis.py` (the early return and the failure branch), `tests/test_graph.py` (`test_pm_provider_failure_keeps_the_rule_based_view`).

**Reference:** `code/app/synthesis.py:40-84` (the PM node): the sort and ok lines at 46-47, `complete` and the verdict at 49-51, the base dict at 54-63, the no-ok early return (the `if not ok` block at 64-65), the `ask_json` try with `pm_error` in its except at 67-72, and the success return at 76-82. `code/app/synthesis.py:30-37` (`verdict_for`). `code/tests/test_graph.py:58-65` (missing input), `:123-130` (PM provider failure).

**Concepts to look up:** `sorted(..., key=...)`; `dict.get` with a default; `sum` over a generator; `**` dict unpacking into a Pydantic model; `except Exception`.

**Concept questions before coding:**
1. Why does the PM skip the LLM when no lens is ok? <details><summary>Answer key (tutor only)</summary>There is nothing to synthesise. Skipping saves a call, and the view says incomplete with no invented thesis.</details>
2. Why is the verdict `incomplete` even when the score is 3? <details><summary>Answer key (tutor only)</summary>Any error report makes the view incomplete, so a partial view never looks like a full one. `complete` is the test, not the score.</details>
3. Why keep the rule-based view when the thesis call fails? <details><summary>Answer key (tutor only)</summary>The stances and the verdict still hold. Only the words are missing, and `pm_error` records that.</details>

**Pseudocode:**
1. Sort the reports into the fixed lens order. Use a default position for unknown roles.
2. ok is the list of reports with status ok. score is the sum of points for their stances. complete is true when the count of ok reports equals the number of lenses.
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

**Verify:** `python -m pytest tests/test_graph.py -q -k pm_provider_failure`. Pass: the test passes.

**Known reference issues:**
- `code/app/synthesis.py` catches `Exception` around the thesis call. A coding bug in the PM (for example a missing key) becomes a quiet `pm_error`. Ask the learner whether a narrower catch is better.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 5.1</summary>
1. What does a view with no ok lenses look like? Good answer: verdict incomplete, score 0, no thesis, no LLM call.
2. What does `pm_error` tell a reader? Good answer: the view has the rule-based result but the thesis failed, with the reason.
3. Why does `complete` drive the verdict? Good answer: any error must make the view incomplete, regardless of the score.
</details>

**Done when:** `test_pm_provider_failure_keeps_the_rule_based_view` passes.

### Stage 5.2: Analyst error paths and isolation tests

**Goal:** every expected failure becomes an error report for its own lens; the other lenses still run; no LLM call is made for a lens that cannot compute.

**Files the learner creates or edits:** `app/analysts.py` (the error branches in `analyst_report`), `tests/test_graph.py` (`test_missing_input_gives_five_error_reports_and_no_llm_calls`, `test_missing_market_data_fails_only_the_valuation_analyst`, `test_bad_json_from_one_analyst_is_an_error_report`, `test_provider_exception_in_one_analyst_is_isolated`).

**Reference:** `code/app/analysts.py:73-120` (`analyst_report`): the input_error guard and the no-financials guard at the top (80-84), the compute try with `except (ValueError, ArithmeticError)` (85-89), the narrative try with `except Exception` (97-107, now inside the retry loop from Stage 5.3). `code/tests/test_graph.py:58-65`, `:68-80`, `:102-111`, `:114-120`.

**Concepts to look up:** `try` and `except` with a tuple of exception types; `AnalystReport.failed`; `MissingInputError`; `ArithmeticError`; `copy.deepcopy`; `del` on a dict key.

**Concept questions before coding:**
1. Why does the compute try catch only ValueError and ArithmeticError, but the narrative try catches Exception? <details><summary>Answer key (tutor only)</summary>A compute failure is an expected data problem with a known type. A model call can fail in many ways (network, auth, rate limit, parse), and isolation needs one broad net there. That breadth is a trade-off, and the learner should be able to name it.</details>
2. Why must the LLM call be skipped for a lens that cannot compute? <details><summary>Answer key (tutor only)</summary>The stance is undefined without metrics, so the prompt would have nothing true to say. The call also costs money for no result.</details>
3. What does isolation mean when the lenses run in one superstep? <details><summary>Answer key (tutor only)</summary>An exception that escapes a node stops the superstep. Each lens must catch its own expected failures and return a report, so the others are not disturbed.</details>

**Pseudocode:**
1. If the state carries an input error, return an error report for this lens with that message.
2. If financials is None, return an error report with "no financials to analyse".
3. Try: compute the metrics and the stance. On ValueError or ArithmeticError, return an error report that starts with "cannot compute:".
4. Build the user prompt (outside any try).
5. Try: `ask_json`. On any Exception, return an error report whose text starts with "narrative failed:" and includes the exception type name.
6. Otherwise return the ok report from Stage 4.1.

**Learner writes:**
- The two guards, the compute try and the narrative try in `analyst_report`.
- The four named tests in `tests/test_graph.py`, plus the existing two from Stage 4.2.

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

**Verify:** `python -m pytest tests/test_graph.py -q`. Pass: the graph tests pass. Then `python -m pytest -q` for the whole offline suite. Check the count against the file list before reporting it.

**Known reference issues:**
- `code/app/analysts.py:85-89` catches only ValueError and ArithmeticError in the compute try. Any other exception in compute fails the whole run. The reference README calls this deliberate and asks for a review.
- `code/app/analysts.py:105` catches `Exception` around the LLM call. The reference README calls this deliberate. Since 27 Nov the call is retried once (Stage 5.3).
- A per-call timeout now exists: `LLM_TIMEOUT_S`, default 60 s (`code/app/core/llminfo.py:21-32`, passed at `:46-48`). Its settings are tested offline (`code/tests/test_llm_timeout.py`). A live timeout has not been run (DESIGN section 9, section 12 item 4).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 5.2</summary>
1. Why does a bad JSON reply leave the other lenses alone? Good answer: the failure is caught inside that lens's node and returned as a report, so the superstep completes.
2. What does a lens return when its input is missing, and why no LLM call? Good answer: a failed report with the input error; no call, because there is no metric to describe.
3. What is the trade-off in catching Exception around the model call? Good answer: a broad catch isolates provider failures, but it also hides programming errors in that block. Name the risk.
</details>

**Done when:** the isolation tests pass, and the whole offline suite passes.

### Stage 5.3: Narrative number check and one retry

**Goal:** no number in an analyst's words is one the Python metrics do not hold, and a failed call gets one retry before the lens reports an error. Added in the 27 Nov open-items pass.

**Files the learner creates or edits:** `app/numbercheck.py` (new), `app/analysts.py` (the retry loop in `analyst_report`), `tests/test_numbercheck.py` (new), `tests/test_analyst_retry.py` (new). `tests/test_graph.py::test_provider_exception_in_one_analyst_is_isolated` now expects two calls for the failing lens.

**Reference:** `code/app/numbercheck.py:17` (`NUMBER`), `:32-38` (`allowed_values`), `:62-69` (`unmatched`). `code/app/analysts.py:30` (`MAX_ATTEMPTS`), `:91-120` (the allowed set at 91, the retry loop at 93-107, the number check at 108-109 and the ok return at 110-118). `code/tests/test_numbercheck.py:8-50`, `code/tests/test_analyst_retry.py:16-51`.

**Concepts to look up:** a regex lookbehind `(?<![\w.])`; `Decimal.scaleb`; `Decimal` quantize with `ROUND_HALF_EVEN` (`app/ratios.py:round_to`); a `for` loop with `continue` and early `return`; `str.join`.

**Concept questions before coding:**
1. Why compare numbers at the precision the text uses, not at full precision? <details><summary>Answer key (tutor only)</summary>The text says "17 percent" for a metric of 16.9. Full-precision equality would reject every honest rounding. Matching at the written precision accepts the rounding and still rejects a wrong figure.</details>
2. Why do the fiscal years and the 20% stress go into the allowed set? <details><summary>Answer key (tutor only)</summary>They are not metrics, but the prompt uses them. Without them, correct prose about the years or the stress test would fail the check.</details>
3. Why one retry and not three? <details><summary>Answer key (tutor only)</summary>Each retry is another paid call and more delay. One retry covers a transient fault or one bad sample. A repeated miss is usually a prompt problem, and more calls will not fix it.</details>

**Pseudocode:**
1. Build the allowed list: every metric and that metric times 100, each fiscal year, and the stress percent (the `allowed_values` call in `analyst_report`).
2. Loop up to `MAX_ATTEMPTS` times.
3. Call `ask_json`. On any exception, remember the message and go round again.
4. Join the narrative and key points with spaces, then find the numbers that no allowed value explains (`unmatched`).
5. If none are missed, return the ok report. Otherwise remember "narrative number not in the metrics: ..." and go round again.
6. After the loop, return the failed report with the last remembered problem.

**Learner writes:**
- `allowed_values` and `unmatched` in `app/numbercheck.py`.
- The loop in `analyst_report`.
- The two new test files.

**Review checklist (tutor):**
1. The rounding uses the places of each token, not a fixed 2 dp (`numbercheck.py:65-67`).
2. The loop returns on the first success, so a good first reply is never retried.
3. The scripted fixture narratives pass with no retry, so the happy-path count stays one per lens (`test_fan_out_runs_each_analyst_once_then_the_pm_once`).
4. The error text names the missed numbers and does not print metric values.
5. The stress constant comes from `app/risk.py`, not a retyped 20.

**Common mistakes:**
- Comparing a rounded token with an unrounded metric using `==` on the raw value. Spot: `numbercheck.py:67`. Then "17" never equals 16.9.
- Forgetting the `* 100` for fraction metrics, so "40 percent" is rejected. Spot: `numbercheck.py:35`.
- Retrying after a success. Spot: a missing `return` before the ok report in the loop.

**Verify:** `python -m pytest tests/test_numbercheck.py tests/test_analyst_retry.py tests/test_graph.py -q`. Pass: all three files pass. By hand: "about 17 percent" passes against 16.9, and "45 percent" for a gross margin of 40 fails.

**Known reference issues:**
- Closed later. Stage 14.2 adds number words with a unit (`code/app/numbercheck.py:24-29`). Until then, a figure written as a word ("three") is not checked.
- Closed later. Stage 14.2 adds the thesis check (`code/app/synthesis.py:73-75` and `:87-94`).
- Closed later. Stage 14.1 adds backoff (1 s, then 2 s). The per-call timeout is covered in Stage 0.2 and Stage 5.2.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 5.3</summary>
1. Why does "17 percent" pass against a metric of 16.9? Good answer: the number is compared at its own precision (0 places), and 16.9 rounds to 17.
2. Why does a number miss on the first call get one more chance? Good answer: `MAX_ATTEMPTS = 2` covers one transient fault or one bad sample. It does not cover a prompt that keeps producing the wrong number.
3. What does the check not catch at this stage? Good answer: words written as numbers, and the portfolio manager's thesis. Name both as open until Stage 14.2.
</details>

**Done when:** the three test files pass, and the whole offline suite passes.

### Phase end: Evidence Ledger and interview questions (P5)

- **Evidence Ledger prompt:** ask the learner to list the full offline run with its pass count, and what they only read (the broad catches). Name the untested live failure modes: timeouts, rate limits and real provider error shapes. Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. One lens's model call times out. What does the user see, and what does the system cost you? <details><summary>Answer hint</summary>That lens shows an error report and the verdict is incomplete, with no rating. No silent retry, because retries multiply latency and cost. The per-call timeout now exists (`LLM_TIMEOUT_S`, default 60 s). Say what value you would set, and how one retry and the SDK's own retries multiply the worst case (DESIGN section 13, Q3).</details>
  2. Why does the error report keep the exception type name for the model failure? <details><summary>Answer hint</summary>It tells the reader and the on-call engineer what kind of failure happened, without leaking the traceback. It also makes the test assertion precise (the prefix "narrative failed").</details>
  3. A provider returns a 429 for the PM only. What happens to the portfolio? <details><summary>Answer hint</summary>The PM's try catches it, `pm_error` is set, and the rule-based view is returned with the ok reports and the rule verdict (Stage 5.1). The thesis is missing, and the reader is told why.</details>
  4. Why does isolation between parallel branches matter more than retry logic in v1? <details><summary>Answer hint</summary>A failure in one branch must not stop the others. Retries are an optimisation on top of isolation. Without isolation, one bad reply kills the run and the reader gets nothing.</details>

---

## Phase 6: CLI and live run (P6, extra)

Delivers the first `cli.py`: read a file, run the graph, print the view as JSON. The final CLI (`--brief`, `--trace`, injected factory) comes in P11. Done when: `python -m pytest -q` is green and one live run prints a `PortfolioView`.

### Stage 6.1: cli.py (first version)

**Goal:** `main` reads one file, builds the graph with the real LLM, runs it, and prints the view as JSON. It returns an exit code.

**Files the learner creates or edits:** `app/cli.py`.

**Reference:** `code/app/cli.py:23-24` (imports of `get_llm` and `build_graph`), `:44-58` (`main` in the final file; the flag parsing and `--brief`/`--trace` are P11 additions, so for P6 use the usage check and the JSON print only), `:61-62` (the `__main__` guard, the last two lines of the file).

**Concepts to look up:** `pathlib.Path.read_text`; `json.loads`; `asyncio.run`; `model_dump_json(indent=2)`; `sys.argv`; `raise SystemExit`.

**Concept questions before coding:**
1. Why does `main` return an int instead of calling `sys.exit` inside? <details><summary>Answer key (tutor only)</summary>A function that returns a code can be tested directly. Only the `__main__` guard exits the process.</details>
2. Why use `model_dump_json` and not `json.dumps` on the view? <details><summary>Answer key (tutor only)</summary>`json.dumps` cannot serialise a Decimal. Pydantic writes Decimals as strings and handles the nested models.</details>
3. Why is `get_llm()` called only in `main`? <details><summary>Answer key (tutor only)</summary>The CLI is the only place that picks the real provider. Tests inject a fake through `build_graph`. In P11 the factory becomes a parameter so the CLI itself is testable.</details>

**Pseudocode:**
1. Check the argument count. On a wrong count, print the usage line to stderr and return 2.
2. Read and parse the JSON file.
3. Build the graph with `get_llm()`.
4. Run it with `asyncio.run` on the `ainvoke` call, with the payload as `company`.
5. Print the view as indented JSON. Return 0.

**Learner writes:**
- `app/cli.py`: the usage check, the read, the graph run, the print, and the `__main__` guard.

**Review checklist (tutor):**
1. `main` returns an int and never calls `sys.exit`.
2. The printed text comes from `model_dump_json`, not `json.dumps`.
3. The `__main__` guard calls `raise SystemExit(main(sys.argv))`.
4. The usage message goes to stderr.

**Common mistakes:**
- `print(state["portfolio"])` without the JSON method. Spot: the print shows the Python repr, not JSON.
- Calling `get_llm()` at import time. Spot: a module-level call.

**Verify:** `python -m app.cli` (no argument) prints the usage line and exits with 2. With keys set, `python -m app.cli tests/fixtures/kestrel_financials.json` prints JSON.

**Known reference issues:**
- The final `cli.py` has an injected factory and flags (P11). For P6, `main` takes `argv` only, and the factory is not yet a parameter. The CLI has no offline test until P11.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 6.1</summary>
1. Why return an int from main? Good answer: testable, and only the guard exits.
2. Why `model_dump_json`? Good answer: it serialises Decimals and nested models correctly.
3. Where does the provider get chosen? Good answer: in `main`, through `get_llm`, which fails fast on missing config.
</details>

**Done when:** the usage check works, and the file prints JSON with keys set.

### Stage 6.2: Live run, determinism, latency and cost

**Goal:** one live run on the fixture prints a complete PortfolioView. Twenty timed runs give a p95 and a cost estimate. Two runs give the same metrics.

**Files the learner creates or edits:** no code. The learner creates `.env` at the repo root from `code/.env.example`, and keeps a local run log outside git.

**Reference:** `code/app/cli.py:52-53` (the call path), `code/app/core/llminfo.py:35` (default `max_tokens` 600), `docs/DESIGN.md` section 2 (N1 and N2 targets) and section 11 (cost and latency budget).

**Concepts to look up:** `time.perf_counter`; the nearest-rank percentile; `response.usage_metadata` on the chat model reply; environment variables loaded from the repo root.

**Concept questions before coding:**
1. Why measure p95 and not the average? <details><summary>Answer key (tutor only)</summary>The user waits for the slowest call of the run. The tail is what the user feels, and an average hides it.</details>
2. Why is the cost an estimate until token counts are read? <details><summary>Answer key (tutor only)</summary>DESIGN section 11 uses placeholder prices. Real token counts and the current price sheet are needed before quoting a number.</details>
3. Why compare the metrics of two runs but not their narratives? <details><summary>Answer key (tutor only)</summary>The metrics are deterministic (N4). The narratives are model text, so two runs will differ in wording.</details>

**Pseudocode:**
1. Create `.env` at the repo root from `code/.env.example`, with the three real values. Do not commit it, and do not paste its values into any file or chat.
2. Run the CLI once on the fixture. Check that the JSON has `complete` true, a verdict, and five reports with status ok.
3. Run the CLI 20 times. Time each whole run with a monotonic clock, around the full command. Sort the 20 times. The nearest-rank p95 is the 19th value.
4. Record the token counts per run, or estimate them with DESIGN section 11 and the current price sheet. State the price source and date.
5. Compare the metrics block of two runs. Ignore narratives and key points. The metrics must match exactly.

**Learner writes:**
- The repo-root `.env` (local only).
- A local run log with 20 timings, token counts and the two-run comparison, kept outside git.

**Review checklist (tutor):**
1. `.env` is at the repo root, is not committed, and no values appear in any markdown file.
2. The live PortfolioView on the fixture has `complete` true and the lens reports ok.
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
- `code/README.md` says the live run is "not run yet". This stage is the first live run.
- Before the first live run, check by hand the Azure AI Foundry Claude base URL, the auth header that `ChatAnthropic` sends, and the `removesuffix("/v1/messages")` on `code/app/core/llminfo.py:37`.
- `max_tokens` defaults to 600 (`code/app/core/llminfo.py:35`). A truncated JSON reply fails to parse, which becomes an error report. Check the output token counts before deciding whether the PM needs a higher cap.
- DESIGN section 11 prices are placeholders (US$1 and US$5 per million tokens).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 6.2</summary>
1. Why is p95 the number to quote for N1? Good answer: the target is a tail target, and the user waits for the slowest call.
2. What would make the two-run comparison fail, even with a correct design? Good answer: a changed fixture or a changed rounding rule. A model change alone cannot change the metrics, because the LLM is not in the maths.
3. What does a truncated reply cause? Good answer: a parse failure for that lens, so an error report, verdict incomplete.
</details>

**Done when:** 20 timed runs are logged, p95 and cost are computed with their sources, and the two-run metric comparison is recorded for Phase 7. If the live runs do not happen, record the checks as Untested.

### Phase end: Evidence Ledger and interview questions (P6)

- **Evidence Ledger prompt:** ask the learner to separate the offline run (Ran & Passed) from the live runs, which are the learner's own and must be stated with counts. Anything not run live is Untested. Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. How did you measure p95 and cost, and what would make your number wrong? <details><summary>Answer hint</summary>Twenty samples are a small tail. Warm and cold starts differ. Placeholder or stale prices. Token counts from the provider, not guesses. Say which of these applied.</details>
  2. The metrics match across runs. What would break that, and what would not? <details><summary>Answer hint</summary>A changed fixture, a changed rounding rule or a changed threshold would break it. A different model wording would not, because the LLM is outside the maths (N4).</details>
  3. The default `max_tokens` is 600. What breaks if the model truncates its JSON? <details><summary>Answer hint</summary>The JSON parse fails and that lens becomes an error report with verdict incomplete and no rating. Measure output tokens, then raise the cap for the PM only if needed. Name the trade-off in cost.</details>
  4. Why fail fast on missing env values instead of falling back to the fake for the CLI? <details><summary>Answer hint</summary>AGENTS.md says fail fast. A fallback would make a misconfigured run look like a real answer, and the learner would not notice until the review meeting.</details>

---

## Phase 7: Input fields and extra ratios (P7, extra, fix pass)

Delivers the balance-sheet and dividend fields, `eps_forward`, and the extra ratios: ROA, current ratio, quick ratio, EV/revenue, dividend yield, payout ratio and forward P/E. These cover 21 ratio names on the site's dictionary (DESIGN scope row 15). Done when: `tests/test_extra_ratios.py` passes with the golden values ROA 0.0825, current 2.0000, quick 1.5000, EV/revenue 2.62, dividend yield 0.0133, payout 0.2424, forward P/E 16.67.

### Stage 7.1: Input fields in schemas.py and the balance-sheet ratios

**Goal:** `YearStatement` gains total assets, current assets, current liabilities, inventory and dividends; `MarketData` gains `eps_forward`; the ratio metrics gain ROA, current and quick ratio.

**Files the learner creates or edits:** `app/schemas.py` (new fields), `app/metrics.py` (`ratio_metrics` additions), `tests/fixtures/kestrel_financials.json` (the new fields for all three years), `tests/test_extra_ratios.py` (the first two tests and the zero-assets test).

**Reference:** `code/app/schemas.py:37-44` (the five new `YearStatement` fields), `:51` (`eps_forward`). `code/app/metrics.py:25-44` (`ratio_metrics`; the new keys are the three after `roe`). `code/tests/test_extra_ratios.py:20-24` (balance-sheet test), `:48-52` (zero total assets). `code/tests/fixtures/kestrel_financials.json:1-117` (each year block now ends with the five new fields).

**Concepts to look up:** `Field(gt=0)` versus `Field(ge=0)`; `Decimal` quantize to 4 places; the `ratios.divide` refusal label.

**Concept questions before coding:**
1. Why does `total_assets` use `gt=0` but `dividends_paid` uses `ge=0`? <details><summary>Answer key (tutor only)</summary>A divisor must be positive, so total assets and current liabilities are `gt=0`. Dividends are a numerator (and a company may pay none), so zero is valid.</details>
2. Why does `quick_ratio` subtract inventory from current assets? <details><summary>Answer key (tutor only)</summary>The quick ratio leaves out inventory, which is the least liquid current asset. The site defines it this way.</details>
3. Why is a new required field a breaking change for old payloads? <details><summary>Answer key (tutor only)</summary>An old payload without the field fails validation with a missing-field error. That is the contract working. The fixture is updated in the same stage, and the learner notes the change in the README.</details>

**Pseudocode:**
1. In `YearStatement`, add five fields after the cash-flow field. Use `gt=0` for the two divisors and `ge=0` for the others, with `DecimalStr`.
2. In `MarketData`, add `eps_forward` as an optional `DecimalStr` defaulting to None.
3. Update the fixture: add the five fields to each of the three years with the values in the table below.
4. In `ratio_metrics`, add ROA as net income over total assets, current ratio as current assets over current liabilities, and quick ratio as current assets minus inventory over current liabilities. Round each with the ratio places.

Fixture values (2023 / 2024 / 2025): total assets 1800 / 1900 / 2000; current assets 560 / 580 / 600; current liabilities 320 / 310 / 300; inventory 140 / 145 / 150; dividends 30 / 35 / 40. The market block adds `"eps_forward": "1.80"`.

**Learner writes:**
- The five new `YearStatement` fields and the `eps_forward` field.
- The three ratio keys in `ratio_metrics`.
- The fixture additions.
- Two tests: the ratio golden values, and a zero total assets refused.

**Review checklist (tutor):**
1. Each divisor has `gt=0`. Each numerator has `ge=0` or is a plain `DecimalStr`.
2. `eps_forward` is optional and is not required for the valuation lens to run.
3. The fixture has all five fields in all three years, as quoted strings.
4. The three new keys use `RATIO_PLACES`.

**Common mistakes:**
- Forgetting one year in the fixture, so validation fails for that year. Spot: a year block with a missing key.
- Subtracting inventory in the wrong place. Spot: `current_assets - inventory` in the numerator only.

**Verify:** `python -m pytest tests/test_extra_ratios.py -q -k "balance_sheet or zero_total"`. Pass: both tests pass.

**Known reference issues:** `code/app/schemas.py:37-44` makes the new fields required. Older payloads fail validation (intended). Say so in the README.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 7.1</summary>
1. What is the ROA for the fixture 2025, and how is it computed? Good answer: 0.0825, net income 165 over total assets 2000.
2. What is the current ratio for 2025? Good answer: 2.0000, current assets 600 over current liabilities 300.
3. Why is `dividends_paid` allowed to be zero? Good answer: it is a numerator, and a company may pay no dividend.
</details>

**Done when:** the balance-sheet tests pass, and the fixture loads.

### Stage 7.2: Dividend, payout and forward multiples in the valuation lens

**Goal:** the valuation metrics gain EV/revenue, dividend yield, payout ratio, and forward P/E when `eps_forward` is present. Forward P/E is optional.

**Files the learner creates or edits:** `app/metrics.py` (`valuation_metrics` additions, the optional forward block), `tests/test_extra_ratios.py` (the dividend, optional-forward and JSON-number tests).

**Reference:** `code/app/metrics.py:62-87` (`valuation_metrics`; the extra keys are in the dict, and the optional forward block follows it). `code/tests/test_extra_ratios.py:27-45` (dividend and multiples, optional forward, JSON number refusal).

**Concepts to look up:** `valuation.multiple`; `ratios.divide`; optional dict keys with `if ... is not None`; `copy.deepcopy` with `del` for the optional test.

**Concept questions before coding:**
1. Why does forward P/E live in an `if` rather than always being present? <details><summary>Answer key (tutor only)</summary>Forward EPS is a forecast a payload may not carry. A missing optional input must drop the metric, not invent a value or fail the lens.</details>
2. Why is payout divided by net income and not by EPS? <details><summary>Answer key (tutor only)</summary>Payout is dividends over earnings, in money. Dividing by EPS would need a share count and a per-share dividend the payload does not carry.</details>
3. Why does the forward P/E use `valuation.multiple` and not a raw division? <details><summary>Answer key (tutor only)</summary>One refusal rule and one rounding rule (2 places). A raw division would skip the refusal of a zero or negative EPS.</details>

**Pseudocode:**
1. Keep the existing market-cap and EV steps.
2. In the returned dict, add EV/revenue with `valuation.multiple` on EV and revenue; dividend yield as dividends over market cap; payout as dividends over net income. Use `ratios.divide` with labels.
3. If `eps_forward` is not None, add forward P/E as price over forward EPS with `valuation.multiple`.

**Learner writes:** the three new keys, the optional block, and the rest of `test_extra_ratios.py` (dividend and multiples golden values, optional forward, JSON-number refusal for `eps_forward`).

**Review checklist (tutor):**
1. The optional key is added only inside the `if`.
2. Dividend yield and payout use `ratios.divide` with labels.
3. EV/revenue uses the enterprise value from the same function, not a recomputed one.

**Common mistakes:**
- Setting `forward_pe` to None when absent. Spot: the key appears with a None value, and the metrics then hold a None where the type is Decimal. Leave the key out.
- Dividing by market cap in the wrong order. Spot: cap over dividends.

**Verify:** `python -m pytest tests/test_extra_ratios.py -q`. Pass: all tests in the file pass, including the forward-P/E-optional test.

**Known reference issues:** none found on reading. The forward P/E in the scope table is optional by design.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 7.2</summary>
1. What is the forward P/E for the fixture? Good answer: 16.67, price 30 over forward EPS 1.80.
2. What is the payout ratio for 2025? Good answer: 0.2424, dividends 40 over net income 165.
3. What happens when `eps_forward` is absent? Good answer: the forward key is left out, and the other metrics still come out.
</details>

**Done when:** `tests/test_extra_ratios.py` passes.

### Phase end: Evidence Ledger and interview questions (P7)

- **Evidence Ledger prompt:** ask the learner to list the golden values checked by hand, the fixture change, and what is untested (the live balance sheet from a real source). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why are some inputs optional (`eps_forward`, `peers`, `news`) and others required? <details><summary>Answer hint</summary>A required input is needed for the core numbers; an optional one drops a metric or a lens. Optional inputs never invent a value (F7).</details>
  2. A data vendor sends dividends in cents. What breaks first? <details><summary>Answer hint</summary>Units. The payout and yield become 100 times too large and look like a real signal. The contract says USD millions, so a unit check belongs in the input mapping (DESIGN section 12, item 2).</details>
  3. Why does ROA not use the `divide` refusal for a loss? <details><summary>Answer hint</summary>The numerator may be negative: a loss gives a negative ROA, which is real information. Only the denominator must be positive.</details>
  4. How would you show the 21 ratio names are all covered? <details><summary>Answer hint</summary>A test per family with golden values, and the scope table mapping each name to a key (DESIGN scope row 15).</details>

---

## Phase 8: DCF and peer valuation (P8, extra, fix pass)

Delivers rule-based DCF inputs with reasons, the five-year DCF, bear, base and bull cases, and the weighted peer premium with the cap. Done when: `tests/test_dcf.py` and `tests/test_peers.py` pass, with the hand-worked values: DCF per share 30.92, the zero-growth identity 8.00, the terminal share about three-quarters, peer premium 16.9, the no-forward-P/E case 22.4, and the capped P/B case 33.3.

### Stage 8.1: dcf.py (rules, DCF and scenarios)

**Goal:** `choose_inputs` returns growth, discount, terminal and the reasons; `dcf_value` returns the per-share value, the EV and the terminal share; `scenarios` returns bear, base and bull; `upside_pct` returns the upside.

**Files the learner creates or edits:** `app/dcf.py`, `tests/test_dcf.py`.

**Reference:** `code/app/dcf.py:13-25` (constants, one per line; `GROWTH_CAP` at 19 and `LEVERAGE_TRIGGER` at 21 carry our choices), `:28-40` (`DcfInputs`, `DcfResult`), `:43-49` (`_pct`, `_revenue_fell_twice`), `:52-61` (`_growth`), `:64-71` (`_discount`), `:74-80` (`choose_inputs`), `:83-99` (`dcf_value`), `:102-115` (`scenarios`), `:118-120` (`upside_pct`). `code/tests/test_dcf.py:16-49` (rule tests), `:52-59` (hand-worked value), `:62-76` (identity and refusals), `:79-92` (ordering, missing market, upside).

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`; `tuple` for reasons; `Decimal` power with an integer exponent; `min` and `max` for clamping; `ratios.cagr`; `ratios.yoy_growth`; `f"{value:.1f}"` on a Decimal.

**Concept questions before coding:**
1. Why is the terminal formula divided by `(discount - terminal)`, and what happens when the two get close? <details><summary>Answer key (tutor only)</summary>The Gordon formula gives a value that grows without bound as the gap shrinks. That is why the terminal growth is capped at 3% and the discount must stay above it.</details>
2. Why does a bull case lower the discount rate and not raise growth only? <details><summary>Answer key (tutor only)</summary>Bull means both better growth and a lower required return. The scenario moves both inputs in the favourable direction, so the case is coherent and not a one-input stress.</details>
3. Why are the reasons returned with the inputs and not logged? <details><summary>Answer key (tutor only)</summary>The brief must show them, and a test can check them. A log line is not part of the output contract.</details>

**Pseudocode:**
1. `choose_inputs(f)`: compute the FCF CAGR over the fiscal years. Growth: if revenue fell in both latest years, use the shrinking value; else if the FCF CAGR is more than 3 points from 8%, use the CAGR clamped to 6% to 12%; else use 8%. Discount: if debt/equity is above 3.0 and FCF fell, use 10%; else 9%. Terminal: 3%. Return the three values with one reason line each.
2. `dcf_value(fcf, net_debt, shares, growth, discount, terminal)`: refuse terminal above 3%, discount not above terminal, shares not positive. Project five years, discounting each. Add the Gordon terminal value discounted by five years. Equity is EV minus net debt. Per share is equity over shares, rounded to cents. Terminal share is terminal PV over EV.
3. `scenarios(f)`: refuse missing market data. Run `dcf_value` for bear (growth minus 2 points, discount plus 1), base, and bull (growth plus 2, discount minus 1).
4. `upside_pct(intrinsic, price)`: intrinsic over price, minus 1, times 100, rounded to 1 place.

**Learner writes:**
- The constants, the two dataclasses, the helpers, `choose_inputs`, `dcf_value`, `scenarios`, `upside_pct`.
- `tests/test_dcf.py` with the golden, identity, refusal and ordering tests.

**Review checklist (tutor):**
1. `dcf_value` raises before doing any maths when a guard fails.
2. The explicit projection multiplies the flow by `(1 + growth)` each year, so year one is FCF times 1.08 (or the chosen growth).
3. The terminal value is discounted by `YEARS` (5), not by one year.
4. `choose_inputs` lists the reasons in the order growth, discount, terminal.
5. No float literal appears in `dcf.py`.

**Common mistakes:**
- Discounting the terminal value by 4 years. Spot: `** (YEARS - 1)`.
- Using `discount` where the growth belongs in the terminal formula. Spot: the terminal line.
- The shrinking rule checked after the CAGR rule, so it never wins. Spot: the order of the two `if` blocks in `_growth`.

**Verify:** `python -m pytest tests/test_dcf.py -q`. Pass: all tests in the file pass, including `test_fixture_dcf_value_is_hand_worked` (30.92).

**Known reference issues:**
- The hand-worked value 30.92 was re-worked by hand on 27 Nov 2026. The steps are in DESIGN section 12, "Hand check of the golden values": explicit PV 705.68, terminal PV 2556.15, per share 30.92. The value holds. Not run. If the test fails, check the arithmetic by hand before changing the expected value (REMEMBER.md, testing rules).
- The growth cap, the shrinking value, the 10% discount and the 6% floor are our choices, not the site's. DESIGN section 12, item 9, and ADR-003 say so.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 8.1</summary>
1. What growth does the fixture get, and why? Good answer: 12%. The FCF CAGR is about 20.2%, more than 3 points from 8%, so it is capped at 12%.
2. Why does the zero-growth identity hold? Good answer: with growth and terminal both zero, EV is FCF over the rate exactly; here 100 over 0.10 is 1000.
3. What is the terminal share for the fixture, and what does the site say? Good answer: about 0.784, close to the site's about three-quarters.
</details>

**Done when:** `tests/test_dcf.py` passes.

### Stage 8.2: peers.py and the peer keys in valuation_metrics

**Goal:** the weighted premium uses five multiples with the weights 30, 25, 20, 15 and 10; missing multiples drop out with their weight; each premium is capped at plus or minus 100%; `valuation_metrics` gains the DCF keys and the peer premium.

**Files the learner creates or edits:** `app/peers.py`, `app/metrics.py` (`SUBJECT_KEYS`, `_dcf_metrics`, `_peer_premium`, and the DCF and peer lines in `valuation_metrics`), `tests/test_peers.py`.

**Reference:** `code/app/peers.py:14-21` (`WEIGHTS`, `PREMIUM_CAP`), `:24-26` (`premium_pct`), `:29-40` (`weighted_premium`). `code/app/metrics.py:16-22` (`SUBJECT_KEYS`), `:62-87` (`valuation_metrics`; the call to `_dcf_metrics` and the peer line are inside it), `:90-101` (`_dcf_metrics`), `:104-113` (`_peer_premium`). `code/tests/test_peers.py:12-17` (fixture premium 16.9), `:20-25` (missing forward P/E 22.4), `:28-34` (cap 33.3), `:37-51` (refusals).

**Concepts to look up:** `dict` comprehension with a filter; `max` and `min` for a symmetric cap; `sum(..., Decimal(0))`; `raise MissingInputError`.

**Concept questions before coding:**
1. Why are the weights re-scaled when a multiple is missing? <details><summary>Answer key (tutor only)</summary>The weights should describe the multiples used. If the forward P/E is missing, the other four weights must sum to one, or the premium is biased towards zero.</details>
2. Why keep the raw premium in the breakdown but cap only the weighted sum? <details><summary>Answer key (tutor only)</summary>The reader needs the true premium to judge the input. The cap is a rule for the verdict, and it should not hide the raw number.</details>
3. Why is `SUBJECT_KEYS` a mapping and not one name for both sides? <details><summary>Answer key (tutor only)</summary>The peer keys (`ev_ebitda`) and the valuation keys (`ev_to_ebitda`) differ. The mapping keeps the two names apart in one place.</details>

**Pseudocode:**
1. `premium_pct(subject, peer, label)`: divide with `ratios.divide` (refuses a zero or negative peer), then percent above peer as `(subject / peer - 1) * 100`.
2. `weighted_premium(subject, peers)`: for each weighted key present on both sides, compute the premium. If none, raise MissingInputError. The weight used is the sum of their weights. Cap each premium at plus or minus 100 for the sum. Return the weighted sum over the weight used, rounded to 1 place, and the rounded breakdown with the raw premiums.
3. `_dcf_metrics(f)`: run the scenarios; return bear, base and bull per share, the base upside against the price, and the base terminal share rounded to 4 places.
4. In `valuation_metrics`, after the existing keys: update with the DCF keys; build the subject from `SUBJECT_KEYS`; add the peer premium from `f.peers.as_dict()`.

**Learner writes:**
- `peers.py`: `WEIGHTS`, `PREMIUM_CAP`, `premium_pct`, `weighted_premium`.
- `metrics.py`: `SUBJECT_KEYS`, `_dcf_metrics`, `_peer_premium`, and the call lines in `valuation_metrics`.
- `tests/test_peers.py`: the fixture premium, the missing forward P/E, the cap, the zero peer refusal, the no-common-multiple case, the missing peer block.

**Review checklist (tutor):**
1. The weighted sum uses the capped premiums, and the breakdown uses the raw ones.
2. `weight used` is the sum of the weights of the premiums that exist, not a constant 1.
3. A missing peer block raises MissingInputError with the words "peer multiples" in the message.
4. `valuation_metrics` raises before computing when `peers` is None or `market` is None.

**Common mistakes:**
- Dividing by the full weight sum (always 1) when a multiple is missing. Spot: `total / Decimal(1)`.
- Capping before computing the breakdown, so the breakdown shows the capped number. Spot: the breakdown reads the capped dict.
- Using the valuation key `ev_to_ebitda` for the peer key `ev_ebitda`. Spot: the subject dict has no `ev_ebitda` and the premium is silently skipped.

**Verify:** `python -m pytest tests/test_peers.py -q`. Pass: all tests in the file pass.

**Known reference issues:**
- With the cap, a P/B premium of 242.7% contributes at most 10 points, not 24 (site section 4.4). The cap is our choice; the median is still open (DESIGN section 12, item 8).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 8.2</summary>
1. What is the weighted peer premium for the fixture, and what are its five premiums? Good answer: 16.9; forward 4.19, EV/EBITDA 16.67, P/E 21.2, P/S 24.0, P/B 36.5, each weighted.
2. What does a missing forward P/E do to the weights? Good answer: the forward weight drops out and the other four rescale to sum to one, giving 22.4 on the no-forward example.
3. Why does a zero peer multiple raise and not return a huge premium? Good answer: a zero denominator has no meaningful premium; the refusal turns it into an error report.
</details>

**Done when:** `tests/test_peers.py` passes, and the valuation lens reports the DCF and peer keys on the fixture.

### Phase end: Evidence Ledger and interview questions (P8)

- **Evidence Ledger prompt:** ask the learner to list the DCF and peer golden values, show the hand arithmetic for 30.92 and 16.9, and state what is untested (the live peer lists). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. About three-quarters of the value comes from the terminal value. What does that tell you about the model? <details><summary>Answer hint</summary>A DCF is mostly a bet on the long run. Small changes to the long-run rate swing the value a lot, so the valuation must show its inputs and a sensitivity range (the bear and bull cases).</details>
  2. The discount rate goes from 9% to 11%. Roughly how much does the value fall, and why does it matter? <details><summary>Answer hint</summary>Compute it on the fixture with the test helpers, do not guess. The point is sensitivity: the inputs are the decision, so a human should approve them (homework 2, P13).</details>
  3. A peer premium of +240% is in the data. What do you do? <details><summary>Answer hint</summary>Cap it or use the median, and show the raw number in the breakdown. Name the choice and its effect on the verdict (DESIGN section 12, item 8).</details>
  4. Why do the DCF and the peer verdict use the same label scale, and why is that a trap? <details><summary>Answer hint</summary>The labels read the same, but a positive DCF upside means cheap and a positive peer premium means expensive. Compare them by rank on one scale, and say which way each points (the mirror trap, ADR-003).</details>

---

## Phase 9: News and sentiment lens (P9, extra, fix pass)

Delivers headline scoring with whole-word matching, the themes, the aggregate, the five-level sentiment label, the confidence rule, and the fifth lens in the graph. Done when: `tests/test_news.py` passes; the fixture aggregate is 0.000 (neutral, medium confidence); "redefines" is not a risk headline; `test_no_news_fails_only_the_news_analyst` passes.

### Stage 9.1: news.py (scores, flags, themes, aggregate)

**Goal:** `score_headline`, `has_risk_keyword`, `clamp_limit`, `sentiment_label`, `sentiment_confidence`, `themes` and `summarise` return the golden values.

**Files the learner creates or edits:** `app/news.py`, `tests/test_news.py`.

**Reference:** `code/app/news.py:14-30` (keyword sets and constants; `_WORD` at 30), `:33-35` (`words`), `:38-45` (`score_headline`), `:48-53` (`headline_lean`), `:56-57` (`has_risk_keyword`), `:60-62` (`clamp_limit`), `:65-74` (`sentiment_label`), `:77-83` (`sentiment_confidence`), `:86-91` (`themes`), `:94-110` (`summarise`). `code/tests/test_news.py:15-35`, `:38-47` (fixture aggregate), `:50-53` (themes), `:56-78` (empty, clamp, confidence, labels).

**Concepts to look up:** `re.compile` and `findall`; `frozenset`; `sorted`; `set` comprehension; `timedelta.days` (from `date` subtraction); `Decimal` division and `round_to`.

**Concept questions before coding:**
1. Why does a substring test flag "redefines" and a word test does not? <details><summary>Answer key (tutor only)</summary>"redefines" contains the letters of "fine". A substring test checks letters; a whole-word test splits into words first, so "redefines" is one word that is not "fine".</details>
2. Why is the headline score between -1 and +1 by its formula, and why does "no signal words" give zero? <details><summary>Answer key (tutor only)</summary>The formula divides the difference by the sum, so the result is always between -1 and +1. A headline with no signal words says nothing, so zero is the honest value.</details>
3. Why is an average of headlines more useful than any single one? <details><summary>Answer key (tutor only)</summary>One headline can only lean; a strong sentiment shows only across many. The aggregate is what the lens reads, and the risk headlines are listed separately because one lawsuit matters more than ten routine stories.</details>

**Pseudocode:**
1. `words(text)`: lower-case the text and find all runs of letters.
2. `score_headline(text)`: count bullish and bearish words. If both are zero, return zero with three places. Else return the difference over the sum, rounded to three places.
3. `has_risk_keyword(title)`: true when any word is in the risk set.
4. `clamp_limit(n)`: keep the number between 1 and 20.
5. `sentiment_label(avg)`: thresholds 0.40 and 0.15 each side, else NEUTRAL, with the five labels.
6. `sentiment_confidence(count, recent)`: LOW under 5; HIGH at 10 or more with 7 or more recent; else MEDIUM.
7. `themes(items)`: collect the words of every title; return the sorted bullish signal words found, and the sorted bearish ones, each at most five.
8. `summarise(items)`: refuse an empty list; sort newest first and keep up to the clamped limit; score each title; average the scores; count bullish and bearish leans and risk headlines; count the headlines within 30 days of the newest.

**Learner writes:**
- `app/news.py`: the sets, the constants, and the functions above with those names.
- `tests/test_news.py`: the "redefines" test; the real-fine test; the three scores (1.000, -1.000, 0.333); the fixture aggregate; the fixture themes; the empty refusal; the clamp; the confidence rule; the label bands.

**Review checklist (tutor):**
1. `words` uses a regex on lower-case text, not `in` on the raw string.
2. `score_headline` returns zero with three places when there are no signal words.
3. `summarise` raises ValueError on an empty list (the lens turns it into an error report).
4. The recency count uses `(newest - date).days <= 30`.
5. `themes` returns sorted lists, so the output is the same on every run.

**Common mistakes:**
- `if word in text` substring checks. Spot: a substring check on the title string instead of on the word list.
- Dividing by the headline count before summing. Spot: a per-item division in the loop.
- Forgetting `Decimal(0)` as the start of `sum`. Spot: `sum(scores)` on an empty list returns the int 0.

**Verify:** `python -m pytest tests/test_news.py -q`. Pass: all tests in the file pass.

**Known reference issues:**
- The site's keyword lists are copied as they are. Some words are arguable ("upgrade" as a bullish word); the learner should say so (DESIGN section 12, item 3).
- `fine` and `fined` are both risk keywords (`code/app/news.py:22-24`). The whole-word test stops "redefines" from matching, but a good-news headline that uses the word "fine" still raises the flag. The flag goes to the reader, as in the Phase 9 second question. Check that the learner accepts that.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 9.1</summary>
1. What is the score for "Strong buyback offsets weak margins"? Good answer: 0.333, two bullish words and one bearish: (2 - 1) / 3.
2. Why is the fixture's average zero, and what is the label? Good answer: the six scores sum to zero (+1, +1, -1, 0, 0, -1), so the label is NEUTRAL.
3. Why does the recency count use the newest article and not today? Good answer: the payload has no clock, so the rule stays deterministic; the reference point is the newest headline.
</details>

**Done when:** `tests/test_news.py` passes.

### Stage 9.2: The fifth lens (stance, metric lens and the analyst spec)

**Goal:** the news lens returns its metrics, a three-level stance from the average, and runs as the fifth node in the graph.

**Files the learner creates or edits:** `app/stance.py` (`sentiment_stance`), `app/metrics.py` (`news_lens`), `app/analysts.py` (the fifth spec), `tests/test_graph.py` (the five-lens counts and the news marker).

**Reference:** `code/app/stance.py:43-49` (`sentiment_stance`). `code/app/metrics.py:136-140` (`news_lens`). `code/app/analysts.py:64-69` (the fifth `AnalystSpec`). `code/tests/test_graph.py:13-14` (`LENSES`, `ONE_EACH`), `:48-55` (each lens's prompt shows only its own metrics), `:92-99` (no news fails only the news lens). `code/tests/test_news.py:81-84` (stance test).

**Concepts to look up:** `dict` union (`|`) for the Counter; a frozen tuple of specs; `pytest` asserting in a loop.

**Concept questions before coding:**
1. Why does the news stance use the average and not the risk-headline count? <details><summary>Answer key (tutor only)</summary>The stance is a vote on tone. Risk headlines are reported separately in the brief so they are not counted twice. The learner should say whether that is the right split (DESIGN section 12, item 3).</details>
2. Why does `news_lens` raise for an empty list and not return zeros? <details><summary>Answer key (tutor only)</summary>Zero would look like a neutral reading. The lens must say it cannot read the news, which F7 requires.</details>
3. Why does adding a fifth lens leave the fixture's score unchanged? <details><summary>Answer key (tutor only)</summary>The fixture's news stance is neutral (0 points). The test checks that the score stays at 3, which proves the new lens is wired but neutral.</details>

**Pseudocode:**
1. `sentiment_stance(m)`: average above 0.15 is positive; below minus 0.15 is negative; else neutral.
2. `news_lens(f)`: return `news.summarise(f.news)`.
3. Add the fifth `AnalystSpec` to the tuple: role `news_sentiment_analyst`, a title, an instruction that names the tone, the themes and the risk headlines, the `news_lens` compute and the `sentiment_stance` stance.
4. Tests: `ONE_EACH` counts five lenses plus the PM; the PM prompt contains the NEWS marker; the no-news test expects only the news lens to fail.

**Learner writes:** the stance function, the lens function, the fifth spec, the test updates.

**Review checklist (tutor):**
1. `sentiment_stance` returns the stance constants (`positive`, `neutral`, `negative`) from `stance.py`.
2. The fifth spec is last in the tuple, so the ORDER map in the PM stays correct.
3. The fixture scripted reply for `news_sentiment_analyst` exists, or the lens gets the default `{}` and fails parsing.
4. `news_lens` does not call the LLM.

**Common mistakes:**
- The news spec placed before the risk spec, so the PM's ORDER changes. Spot: the tuple order.
- A scripted reply missing for the new role, so the lens fails and the fixture view is incomplete. Spot: `scripted_replies.json` has no `news_sentiment_analyst` key.

**Verify:** `python -m pytest tests/test_graph.py tests/test_news.py -q`. Pass: the fan-out test with five lenses and the no-news test pass.

**Known reference issues:**
- The P9 graph tests assert the rating only in P10. Until P10, drop the `rating` asserts from `tests/test_graph.py`.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 9.2</summary>
1. What stance does the fixture's news lens get, and what does the score stay at? Good answer: neutral, and the score stays at 3.
2. Why must the news spec come last? Good answer: the PM's order map follows the tuple, and the reference order is ratio, growth, valuation, risk, news.
3. What does the news lens do with no headlines? Good answer: it raises ValueError, the analyst reports an error, and the rest run.
</details>

**Done when:** the five-lens fan-out and the no-news isolation tests pass.

### Phase end: Evidence Ledger and interview questions (P9)

- **Evidence Ledger prompt:** ask the learner to list the news tests run, the substring bug they reproduced by reading, and what is untested (recency, real headlines). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. The keyword score says "upgrade" is bullish. Defend or attack that. <details><summary>Answer hint</summary>Keyword rules are crude and fast; the LLM reads the subtle cases. Name a test that would catch a bad keyword (a fixture headline with a known tone) and say what you would change (DESIGN section 12, item 3).</details>
  2. A headline says "Company denies fraud allegations". What does the code do? <details><summary>Answer hint</summary>It flags "fraud" as a risk headline, although the sense is good news for the company. The flag goes to the reader, not into a number, so a human judges it. Say so.</details>
  3. How would you make the sentiment confidence measurable? <details><summary>Answer hint</summary>Score it on a labelled set of headlines and compare the labels with a human rubric (live evaluation, not offline). Until then the rule is a written choice (DESIGN section 10).</details>
  4. Why does the news lens need no tools or LLM call to compute its numbers? <details><summary>Answer hint</summary>The numbers come from the payload and from fixed word lists. Adding a model would add cost and randomness to a number the reader needs to reproduce.</details>

---

## Phase 10: Rating table, risk register and stress test (P10, extra, fix pass)

Delivers the five-level labels, the combine rule with confidence, the risk verdict, the financial health, the 5 by 4 rating table, the stress test and the risk register, and the labels and rating on the portfolio view. Done when: `tests/test_verdicts.py` passes (all 20 rating cells and the band edges), `tests/test_risk.py` passes (stressed cover 6.6000, runway 2.3554), and the fixture rating is HOLD.

### Stage 10.1: verdicts.py (scales, combine rule and the rating table)

**Goal:** the valuation scale, the DCF and peer labels on one scale, the combine rule with confidence, the risk verdict, the financial health, the rating table, and `labels_from_reports` all return the site's values.

**Files the learner creates or edits:** `app/verdicts.py`, `tests/test_verdicts.py`.

**Reference:** `code/app/verdicts.py:12-18` (`VALUATION_SCALE`), `:19` (`RISK_COLUMNS`), `:20-26` (`RATING_TABLE`), `:27-29` (`LABEL_KEYS` and role names), `:32-42` (`dcf_verdict`), `:45-55` (`peer_verdict`), `:58-59` (`rank`), `:62-69` (`combine_valuation`), `:72-80` (`risk_verdict`), `:83-93` (`financial_health`), `:96-97` (`rating_for`), `:100-104` (`rating_from`), `:107-125` (`labels_from_reports`). `code/tests/test_verdicts.py:15-29` (bands), `:32-44` (mirror trap, same label, one level apart), `:47-52` (fixture combination), `:64-71` (rating table and site example), `:80-96` (risk and health), `:103-127` (labels from reports and the missing lenses).

**Concepts to look up:** `tuple.index`; a dict keyed by label, with a tuple of rating per risk column; `max` over ranks; `dict.fromkeys`; `abs` for the gap between ranks.

**Concept questions before coding:**
1. Why put the DCF label and the peer label on the same scale, and what does a positive rank mean? <details><summary>Answer key (tutor only)</summary>A positive rank means expensive. Both labels are about fair value against price, so one scale compares them. The DCF label already points the right way, because its label is about the price against value.</details>
2. Why take the more expensive reading when the two labels differ? <details><summary>Answer key (tutor only)</summary>The site says to believe the more cautious of the two. It is a stated choice, and the learner should say when it would be wrong (for example a cheap DCF that is a stale input).</details>
3. Why is the rating withheld for an incomplete view? <details><summary>Answer key (tutor only)</summary>A rating looks final. Showing one on an incomplete view would hide a missing lens. The rule is the same as the verdict's (F7, DESIGN section 6).</details>

**Pseudocode:**
1. Define the valuation scale as five labels in order from SIGNIFICANTLY UNDERVALUED to SIGNIFICANTLY OVERVALUED. Define the risk columns, and the rating table as a dict from each label to four ratings.
2. `dcf_verdict(upside)`: above 30 is the first label; above 15 the second; from minus 15 up to 15 the middle; from minus 30 to minus 15 the fourth; below minus 30 the fifth.
3. `peer_verdict(premium)`: the same bands, but mirrored so that a large positive premium is the fifth label.
4. `rank(label)`: the position in the scale, minus 2.
5. `combine_valuation(a, b)`: the gap between the ranks gives the confidence (0 HIGH, 1 MEDIUM, else LOW). The label is the scale entry at the larger rank plus 2.
6. `risk_verdict(de, quality)`: HIGH at 1.5 or more debt/equity or quality below 40; ELEVATED at 1.0 or more or quality below 50; MODERATE above 0.5 or quality below 60; else LOW.
7. `financial_health(stances)`: STRONG if all positive; WEAK if two or more negative; SOLID if no negative and at least one positive; else MIXED.
8. `rating_for(valuation, risk)`: the table cell. `rating_from(labels, complete)`: None unless complete and both labels exist.
9. `labels_from_reports(by_role)`: fill the labels from the ok reports, with None for missing lenses.

**Learner writes:**
- `app/verdicts.py` with the names above.
- `tests/test_verdicts.py`: band edges, the mirror trap, same label, one level apart, the fixture combination, the 20-cell table, the site example and the fixture rating, the complete-view rule, the risk bands, the health rules, the labels from the fixture, and the missing-lens case.

**Review checklist (tutor):**
1. The rating table has five rows of four ratings, copied from the site without changing a cell.
2. `combine_valuation` returns the label for `max(rank) + 2`, the cautious reading.
3. `risk_verdict` returns the bare column names (LOW, MODERATE, ELEVATED, HIGH), which the table indexes.
4. `rating_from` returns None when `complete` is False.
5. `labels_from_reports` leaves a label None when its lens is missing, and does not raise.

**Common mistakes:**
- Table rows shifted by one column. Spot: the SLIGHTLY OVERVALUED row has HOLD in the LOW column, and a test catches a shift.
- Using `min` instead of `max` in the combine rule. Spot: the label becomes the cheaper reading.
- Returning "LOW RISK" from `risk_verdict` when the table wants "LOW". Spot: the table index fails with a ValueError.

**Verify:** `python -m pytest tests/test_verdicts.py -q`. Pass: all tests in the file pass, including the 20 table cells.

**Known reference issues:**
- `test_fixture_combination` takes the fixture as a parameter it does not use. Harmless. Ask the learner to remove it.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 10.1</summary>
1. What is the rating for SLIGHTLY OVERVALUED with LOW risk, and for SLIGHTLY UNDERVALUED with LOW risk? Good answer: HOLD, and BUY (the site's worked example).
2. What confidence does a DCF label of FAIRLY VALUED and a peer label of SLIGHTLY OVERVALUED get? Good answer: MEDIUM, one level apart, and the combined label is SLIGHTLY OVERVALUED.
3. Why does a DCF upside of +40 and a peer premium of +40 give LOW confidence? Good answer: opposite readings on one scale, so the ranks are four apart.
</details>

**Done when:** `tests/test_verdicts.py` passes.

### Stage 10.2: risk.py, the view labels and the rating in the PM node

**Goal:** the stress test and the risk register return the golden values; the PM node sets the labels and the rating on the view; the PM prompt carries the rating line.

**Files the learner creates or edits:** `app/risk.py`, `app/metrics.py` (the stress keys in `risk_metrics`), `app/reports.py` (the label and rating fields), `app/prompts.py` (the rating line in `synthesis_user_prompt`), `app/synthesis.py` (the labels and the rating), `tests/test_risk.py`, `tests/test_graph.py` (the rating assertions).

**Reference:** `code/app/risk.py:12-14` (the stress constants), `:17-28` (`stress_metrics`), `:31-64` (`register`). `code/app/metrics.py:116-133` (`risk_metrics`; the stress update is at 132). `code/app/reports.py:37-42` (label and rating fields). `code/app/prompts.py:27-32` (`synthesis_user_prompt` with the rating line). `code/app/synthesis.py:40-84` (the PM node; the labels and rating are set in the happy path at 52-53, and `**labels` is in `base` at 62). `code/tests/test_risk.py:13-31` (stress golden and register). `code/tests/test_graph.py:35-45` (PM prompt shows the rating), `:123-130` (rating survives a failed thesis call).

**Concepts to look up:** `divide` with a month count; `round_to`; `dict.get` with a default for an optional metric; `**labels` unpacking into a Pydantic model; `Optional[str]`.

**Concept questions before coding:**
1. Why does the stress test take 20% of revenue times the gross margin, and not 20% of EBIT? <details><summary>Answer key (tutor only)</summary>A revenue fall with the cost base unchanged removes the gross profit on the lost sales. EBIT falls by that amount, which is the margin on the lost revenue, not a flat percentage of EBIT.</details>
2. Why is cash runway counted only when the company burns cash? <details><summary>Answer key (tutor only)</summary>Runway is months of costs covered by cash with no new money. A company with positive FCF makes new cash, so a low runway would mislead the reader.</details>
3. Why does the rating use `complete` and not just the two labels? <details><summary>Answer key (tutor only)</summary>F7: a view with an error lens must not show a rating, even if valuation and risk are fine.</details>

**Pseudocode:**
1. `stress_metrics(f)`: gross margin from revenue and cost of sales; stressed EBIT as EBIT minus 20% of revenue times the gross margin; total costs as revenue minus EBIT; monthly costs as total costs over 12 (refused if not positive); runway as cash over monthly costs. Return the three values rounded.
2. `register(m)`: four rows, each a (risk, category, severity, evidence). Leverage severity from debt/equity thresholds 1.5 and 1.0. Interest severity from stressed cover thresholds 3 and 6. Runway severity only when conversion is below zero (thresholds 3 and 6), else LOW with "(not burning cash)" in the name. News flags severity from the count (2 HIGH, 1 MEDIUM).
3. `risk_metrics`: add the three stress keys to the dict.
4. `PortfolioView`: add the six label fields with None defaults.
5. PM node: after the scores, compute the labels from the ok reports; compute the rating with `rating_from` and the completeness flag; add them to the base dict; pass the rating to the prompt.
6. `synthesis_user_prompt`: add a rating line, or the line "not issued" when there is no rating.

**Learner writes:** the functions above, the view fields, the prompt line, the PM changes, `tests/test_risk.py`, and the rating assertions in `test_graph.py`.

**Review checklist (tutor):**
1. `stress_metrics` refuses non-positive total costs through `divide` with a label.
2. The register's runway row changes its name when the company is not burning cash, so the reader sees why.
3. The view's label fields are all optional with None defaults, so the no-ok path still builds.
4. The PM computes the rating only from the labels and the completeness flag. The LLM does not see a rating it can change.
5. `test_graph.py` asserts `rating == "HOLD"` on the complete fixture view and `None` on incomplete ones.

**Common mistakes:**
- Computing the rating before the labels exist. Spot: `rating_from` called above `labels_from_reports`.
- Treating a missing news flag count as an error. Spot: `m.get("risk_flag_count", Decimal(0))` in `code/app/risk.py:36` is the right default.
- A runway severity that ignores the burning-cash rule. Spot: the severity line does not test `burning`.

**Verify:** `python -m pytest tests/test_risk.py tests/test_graph.py -q`. Pass: the risk tests and the rating assertions pass.

**Known reference issues:**
- The runway row for the fixture reads 2.3554 months. A reader could take that as alarming. The register's "not burning cash" label is there for that reason, and the learner should say so.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 10.2</summary>
1. What is the stressed interest cover for the fixture, and how is it computed? Good answer: 6.6000; stressed EBIT 145.2 over interest 22.
2. What is the register's severity for the fixture, in order? Good answer: LOW, LOW, LOW, MEDIUM (leverage, interest, runway not burning, one news flag).
3. What happens to the rating when a news lens fails? Good answer: the view is incomplete, so the rating is None, even though valuation and risk are fine.
</details>

**Done when:** the risk tests and the rating assertions pass.

### Phase end: Evidence Ledger and interview questions (P10)

- **Evidence Ledger prompt:** ask the learner to list the 20 rating cells, the label bands and the risk golden values checked, and what is untested (the rules' sensitivity). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. The rating is a lookup table. Why is that better for an audit than a model's judgement? <details><summary>Answer hint</summary>Same inputs give the same rating, and an auditor checks one cell in seconds. The brief prints the derivation (ADR-003, DESIGN section 4).</details>
  2. Change the risk verdict from MODERATE to ELEVATED for one company. What changes in the rating? <details><summary>Answer hint</summary>Work it out from the table for the company's valuation row, then check it with a test. It is a good way to show the table is not arbitrary.</details>
  3. How would you prove the stress test is right? <details><summary>Answer hint</summary>Hand-worked golden values (145.2, 6.6, 2.3554), a second method on a simple case, and a review by a finance reader of the assumption that the cost base is fixed.</details>
  4. What does a HOLD rating tell a portfolio manager, and what does it not tell them? <details><summary>Answer hint</summary>It says the combined valuation and the risk net to neutral on the rule table. It does not say the company is good, or when to act. Human judgement and the open questions sit on top (DESIGN section 12).</details>

---

## Phase 11: Brief, CLI trace and token costs (P11, extra, fix pass)

Delivers the text brief in the site's layout (every verdict, the DCF inputs and their reasons, the risk register, the themes, the risk headlines, the sources), the final CLI with `--brief`, `--trace` and an injected factory, and the token-cost calculator. Done when: `tests/test_cli.py` passes (JSON output; the brief with the rating derivation and the DCF input line, under 800 words; the trace with the five lenses before the PM; the usage error), and `tests/test_costs.py` passes ($747.45, $343.6125 and $30,364.875 a month).

### Stage 11.1: brief.py and costs.py

**Goal:** `render_brief` builds the site's sections from the view and the financials, and `monthly_cost` reproduces the site's calculator.

**Files the learner creates or edits:** `app/brief.py`, `app/costs.py`, `tests/test_costs.py`.

**Reference:** `code/app/brief.py:15-19` (`_metric`), `:22-30` (`_risk_table`), `:33-37` (`_valuation_inputs`), `:40-49` (`_news_lines`), `:52-59` (`_sources`), `:62-95` (`render_brief`). `code/app/costs.py:11-14` (constants), `:17-21` (`Tier`), `:24-27` (the tiers and the two measured token pairs), `:30-38` (`cost_per_question`), `:41-50` (`monthly_cost`). `code/tests/test_costs.py:8-28`.

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`; `Decimal` arithmetic with a batch factor; `str.join`; a `list` of lines joined with newlines; `enumerate(..., start=1)`.

**Concept questions before coding:**
1. Why is the brief built by code and not by the PM's LLM call? <details><summary>Answer key (tutor only)</summary>An auditor checks every line against a number, and the layout must not drift. The LLM writes only the thesis, and the code copies the rest verbatim (ADR-001, DESIGN section 4).</details>
2. Why does the cost formula put the cache factor on the input tokens only? <details><summary>Answer key (tutor only)</summary>Cached input is billed at a discount, but output is billed as normal. The site's calculator does the same, so the test reproduces its numbers.</details>
3. Why does the batch discount apply to the whole question and not to the input only? <details><summary>Answer key (tutor only)</summary>The site's calculator applies the batch factor to the per-question total. The learner should say whether that matches the provider's terms (check the current price sheet, DESIGN section 11).</details>

**Pseudocode:**
1. `render_brief(view, financials)`: build the header, the investment verdict lines (valuation, risk, the rating derivation, the overall rating, sentiment and health), the intrinsic value and price lines when the valuation lens is ok, the valuation section with the DCF input reasons and the peer premium, the risk register, the market sentiment lines (themes and risk headlines), the thesis or the reason it is missing, and the sources with the disclaimer.
2. `_sources(financials)`: a numbered line per headline with its title, publisher, date, lean and link; "none supplied" when there are none.
3. `cost_per_question(in_tokens, out_tokens, tier, cached, batched)`: input tokens times the input price times the cache factor (if cached), plus output tokens times the output price, over one million, times the batch factor if batched.
4. `monthly_cost(per_day, in_tokens, out_tokens, tier, cached, batched)`: the per-question cost times questions per day times 30.

**Learner writes:** `brief.py` (the helpers and `render_brief`), `costs.py` (the tiers, the two token pairs, the two functions), and `tests/test_costs.py` (the five cost tests).

**Review checklist (tutor):**
1. The brief's rating line reads "Applying rating table => ..." so the derivation is visible.
2. The DCF input lines come from `dcf.choose_inputs`, so they match the rules, not a copy.
3. The sources show the lean from `score_headline`, not a stored value.
4. `cost_per_question` multiplies the output tokens by the output price, not the input price.
5. The monthly cost multiplies by 30 days, the constant in `costs.py`.

**Common mistakes:**
- The cache factor applied to output tokens. Spot: `cache` in the output term.
- A brief that prints the rating without the valuation and risk labels. Spot: the verdict section lacks the derivation.
- Monthly cost with 31 days. Spot: the constant is 30 (site's calculator).

**Verify:** `python -m pytest tests/test_costs.py -q`. Pass: the five cost tests pass. The brief is checked in Stage 11.2.

**Known reference issues:**
- The site's per-question token split (1,606 and 1,045, and 20,373 and 7,575) is a measurement from the site, not from our code. The learner should say so in the costs note.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 11.1</summary>
1. What is the monthly cost of the single-agent question on the small model at 10,000 a day? Good answer: $747.45 (per question $0.0024915, times 300,000).
2. What is the cheapest setup in the site's calculator? Good answer: single agent, small model, cached and batched: $343.6125 a month.
3. Why does the brief print the DCF inputs with their reasons? Good answer: so the reader can check the rules that drove the valuation (ADR-003).
</details>

**Done when:** `tests/test_costs.py` passes.

### Stage 11.2: cli.py (flags, trace and the injected factory)

**Goal:** the CLI accepts `--brief` and `--trace`, rejects unknown flags with a usage code, takes an injected LLM factory, and prints the trace order to stderr.

**Files the learner creates or edits:** `app/cli.py`, `tests/test_cli.py`.

**Reference:** `code/app/cli.py:28` (`FLAGS`), `:31-41` (`_run`, which reads each event and records the financials and the view), `:44-58` (`main`: the factory parameter at 44, the flag and usage checks at 46-50, the print at 57). `code/tests/test_cli.py:17-23` (JSON output), `:26-36` (brief), `:39-44` (trace order), `:47-49` (usage).

**Concepts to look up:** `graph.astream(..., stream_mode="updates")`; `dict.get` on an update that may be None; `str.removeprefix`; output capture with pytest `capsys`; `Callable[[], BaseChatModel]`.

**Concept questions before coding:**
1. Why is the factory a parameter with a default, not a module-level import? <details><summary>Answer key (tutor only)</summary>A test passes a fake, so no key is needed. The default keeps the real CLI behaviour unchanged.</details>
2. What does the finish order prove, and what does it not prove? <details><summary>Answer key (tutor only)</summary>It shows the lenses finished before the PM, which fits the fan-out. It does not prove they ran at the same time in wall-clock terms; the learner would need timing for that.</details>
3. Why are the flags checked before the file is read? <details><summary>Answer key (tutor only)</summary>A usage error should not cost a file read or a graph build. The check is cheap and gives an immediate, clear exit code.</details>

**Pseudocode:**
1. `main(argv, make_llm=get_llm)`: take the arguments after the program name. Paths are the arguments without a leading dash. Unknown dash arguments are an error. If the path count is not one or there is an unknown flag, print the usage line to stderr and return 2.
2. Read the payload; build the graph with `make_llm()`.
3. `_run`: stream the updates. For each node, print its name to stderr when tracing. Keep the financials from the prepare update and the view from the PM update.
4. If no view, print a message and return 1. Else print the brief when `--brief` is set, or the view as JSON. Return 0.

**Learner writes:** `cli.py` (the flag set, `_run`, `main` with the factory) and `tests/test_cli.py` (the four tests). Each test passes a factory that returns the scripted fake.

**Review checklist (tutor):**
1. `main` does not call `get_llm()` at import time, only as the default of the parameter.
2. The trace prints to stderr, and the output goes to stdout, so pipes stay clean.
3. A bad flag returns 2 before reading the file.
4. The brief test checks the word count is under 800 on the fixture.

**Common mistakes:**
- Printing the trace to stdout, which breaks the JSON for a pipe. Spot: `print(...)` without `file=sys.stderr`.
- Keeping only the last update's financials. Spot: `financials = update.get(...)` overwrites with None.
- A test that depends on the scripted replies being in a particular order. Spot: a test that assumes the lens call order; the trace test checks the set, not the order.

**Verify:** `python -m pytest tests/test_cli.py -q`. Pass: all four tests pass.

**Known reference issues:**
- The trace test checks that the five lenses come before the PM, not their wall-clock overlap (the learner should note the limit).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 11.2</summary>
1. Why does `--trace` go to stderr? Good answer: stdout carries the JSON or brief, so the trace must not mix into it.
2. What does the usage test expect? Good answer: exit code 2 and a usage line on stderr for an unknown flag.
3. Why is the factory injected? Good answer: the tests run the whole CLI offline with a scripted fake and no keys.
</details>

**Done when:** `tests/test_cli.py` passes.

### Phase end: Evidence Ledger and interview questions (P11)

- **Evidence Ledger prompt:** ask the learner to list the cost values checked by hand and the CLI tests run, and what is untested (the live brief, the price sheet date). Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why print the derivation of the rating on the page? <details><summary>Answer hint</summary>The reader checks a rating in seconds, and an audit trail sits next to the number. It also stops the LLM from becoming the only source of the verdict (DESIGN section 4).</details>
  2. The token bill is 10 times larger for a meeting of agents. What would you do first? <details><summary>Answer hint</summary>Measure, then tier the model, shorten the context and cache the prompt prefix. The site's six levers are the list (DESIGN section 11). Do not change the design before the numbers exist.</details>
  3. A reviewer asks why the brief says "not issued". What do you say? <details><summary>Answer hint</summary>The view is incomplete: a lens failed, so no rating is shown, by rule (F7). The reason is in the lens's error report.</details>
  4. How would you test the brief layout against drift? <details><summary>Answer hint</summary>A golden test on the fixture for the key lines, a word-count limit, and a review of the layout against the site's sample.</details>

---

## Phase 12: Ship and retro (P12, extra)

Delivers the retro: the Evidence Ledger for the whole project, the measured numbers (or the reason they are open), the ADR statuses and the interview answers. Done when: the offline suite has been run once and its result recorded, N1 and N2 are measured or marked open, and the ADRs (001 to 004) each have a status and a revisit trigger.

### Stage 12.1: Evidence Ledger and measured numbers

**Goal:** the learner states what was run, what was only read, and what is untested, and puts the measured or open numbers into DESIGN §11.

**Files the learner creates or edits:** `docs/DESIGN.md` (§11 numbers), `code/README.md` (the Evidence Ledger and "Verify on first install" results). No code changes.

**Reference:** `code/README.md` "Verify on first install" and "Remaining open items". `docs/DESIGN.md` section 2 (N1 to N8) and section 11.

**Concepts to look up:** the Evidence Ledger categories; p95 from sorted samples; the price sheet date.

**Concept questions before coding:**
1. Which of your numbers would you bet a review meeting on, and which would you not? <details><summary>Answer key (tutor only)</summary>Bet on the golden metrics (N3): exact, tested on the fixture, computed in Python. Do not bet on narrative wording, a measured p95 from twenty runs, or a placeholder cost until the price sheet is cited.</details>
2. What is the difference between "Read statically" and "Untested"? <details><summary>Answer key (tutor only)</summary>Read statically means the learner read the code and it looks right. Untested means nothing was run that would show it. Both are honest; neither is Ran and Passed.</details>
3. Why keep run logs out of the repo? <details><summary>Answer key (tutor only)</summary>DESIGN N6: no real company data, keys or run history in the repo.</details>

**Pseudocode:**
1. Run the offline suite once. Record the pass count, the failures and the time.
2. Fill the Evidence Ledger with three lists: Ran and Passed (the suite result), Read statically (the files re-read), Untested (live runs, the hand-worked numbers not yet run).
3. Put the measured p95 and cost in DESIGN §11, with the price sheet date, or mark N1 and N2 open with the reason.

**Learner writes:** the Evidence Ledger in `code/README.md`, and the §11 numbers in `docs/DESIGN.md`.

**Review checklist (tutor):**
1. The ledger names the test files, not just the total.
2. The cost has a price sheet date and a source.
3. No keys, endpoints or run logs are in any file.
4. The DCF value 30.92 is listed as hand-worked and checked, or as untested if it failed.

**Common mistakes:**
- Calling the hand-worked numbers "verified" without a run. Spot: the word "verified" in the ledger.
- A cost quoted without its price date. Spot: the §11 line has no date.

**Verify:** the ledger lists the three categories, and DESIGN §11 has either the measured numbers with their date or the open flag.

**Known reference issues:** the reference was never run. Every number is a hand-worked estimate until this stage.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 12.1</summary>
1. Name one number you would not defend in review, and why. Good answer: the narrative wording or the placeholder cost, since neither is exact or dated.
2. What goes in Untested? Good answer: live runs, real data, the rules' sensitivity, and any hand-worked value that has not been run.
3. Why does N3 need no LLM? Good answer: the metrics are Python, so their golden values are exact and repeatable.
</details>

**Done when:** the Evidence Ledger and DESIGN §11 are filled, or the open items are named.

### Stage 12.2: ADR statuses, revisit triggers and interview answers

**Goal:** each ADR has a status and a revisit trigger, and the four senior interview answers are written and critiqued.

**Files the learner creates or edits:** `docs/adr/ADR-001` to `ADR-004` (status lines only if needed), `docs/REMEMBER.md` (the one-page summary).

**Reference:** `docs/adr/ADR-001-framework-choice.md` (the "Revisit when" section and the fix-pass update), `docs/adr/ADR-002-numbers-in-python-json-narrative.md`, `docs/adr/ADR-003-rules-not-llm-for-inputs-and-labels.md`, `docs/adr/ADR-004-input-file-not-live-market-data.md`. `docs/REMEMBER.md` (the whole file).

**Concepts to look up:** the ADR format (status, context, decision, consequences, revisit when); superseding an ADR rather than editing its decision.

**Concept questions before coding:**
1. What makes a revisit trigger useful? <details><summary>Answer key (tutor only)</summary>A condition you can measure or observe, such as "labels move by one level when an input moves by 1%". "When needed" is not a trigger.</details>
2. When do you mark an ADR Superseded instead of editing it? <details><summary>Answer key (tutor only)</summary>When the decision changes. Keep the old record, mark it superseded, and link the new ADR, so the reasoning stays visible.</details>
3. ADR-001 says to re-check framework details before you rely on them. Why? <details><summary>Answer key (tutor only)</summary>Framework features and release status change fast, so a claim written in one month can be wrong the next.</details>

**Pseudocode:**
1. For each ADR, check the status line and add one revisit trigger that is measurable.
2. Update `REMEMBER.md` so it matches the final code: five lenses, the rules, the rating and the limits.
3. Write the four interview answers, then critique each one bluntly: what is missing, what is overstated, what the reviewer would ask next.

**Learner writes:** the status and trigger lines, the REMEMBER update, and the four written answers.

**Review checklist (tutor):**
1. Each ADR has a status, a date and a revisit trigger.
2. `REMEMBER.md` names five lenses and the rating table.
3. The interview answers cite the design section or ADR they rely on.
4. The critique names one claim the learner cannot yet defend.

**Common mistakes:**
- A revisit trigger such as "when needed". Spot: no number, no observable condition.
- REMEMBER repeating the old four-lens design. Spot: the word "four" in the lens count.

**Verify:** `grep -n "Revisit when" docs/adr/*.md` shows a trigger in each ADR. `grep -n "four analysts" docs/REMEMBER.md` returns nothing.

**Known reference issues:** ADR-002 and ADR-001 carry the fix-pass updates. Check that their revisit sections still read correctly after the learner's edits.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 12.2</summary>
1. Give one measurable revisit trigger for ADR-003. Good answer: a label that flips when an input moves by a small amount, measured in a sensitivity run.
2. What does "superseded" tell a reader? Good answer: the decision changed, and the link shows what replaced it.
3. Why re-check framework claims? Good answer: they drift fast, so a claim can be stale before it is quoted.
</details>

**Done when:** every ADR has a status and a trigger, and REMEMBER matches the code.

### Phase end: Evidence Ledger and interview questions (P12)

- **Evidence Ledger prompt:** the final ledger for the whole project: Ran and Passed (the suite and its files), Read statically (every file re-read), Untested (live runs, real data, sensitivity). Remind the tutor to report all three.
- **Four senior interview questions:**
  1. Which of your rules would a regulator ask about first, and what is your evidence? <details><summary>Answer hint</summary>The valuation rules and the rating table. The evidence is the test list, the hand-worked numbers and the ADR-003 trade-off with its revisit trigger.</details>
  2. Your design gives a HOLD for a company you would not hold. What do you do? <details><summary>Answer hint</summary>Check the inputs first (the file, the peers, the news), then the rule that moved the label, then the table cell. A bad input is a data problem; a bad rule is a design change with its own ADR.</details>
  3. What would you cut if the team had one week to ship a second version? <details><summary>Answer hint</summary>Cut the narrative before the numbers. Keep the rules, the isolation and the golden tests. Name what you would measure first to justify the cut.</details>
  4. How would you handle a provider outage during the review meeting? <details><summary>Answer hint</summary>The design gives error reports, an incomplete verdict and no rating, with no retry in v1. A cached last-good run is a new persistence decision and needs its own ADR, because ADR-002 and the design say no persistence in v1.</details>

---

## Phase 13: Later work (P13, design only, reference code not written)

Covers the scope rows marked Later (DESIGN scope rows 18, 41, 67 to 70 and 77 to 80). The reference code is not written, and the stages say what it would need. Done when: each stage's "Done when" is met by writing the design and naming the reference it would need. No code is required.

### Stage 13.1: Live data behind the payload contract

**Goal:** a fetch that writes the P0 payload from a licensed source, with a tested field mapping, so the lenses do not change (ADR-004).

**Files the learner creates or edits:** none in this stage. A design note in `docs/` (a new ADR for the source) and a mapping table.

**Reference:** `code/app/schemas.py:13-106` (the contract the fetch must fill). The reference code for the fetch is not written, and `code/README.md` says so under "Not tested".

**Concepts to look up:** units (USD millions, percent versus ratio); fiscal calendars; licence terms; rate limits.

**Concept questions before coding:**
1. Which field units would a fetch most likely get wrong? <details><summary>Answer key (tutor only)</summary>Money in thousands versus millions, percent versus ratio, and a fiscal year that ends in a different month. The contract fixes the unit, so the mapping must convert.</details>
2. Why is the mapping a tested function? <details><summary>Answer key (tutor only)</summary>The lenses trust the payload. A mapping bug moves every number at once, so it needs a golden test on a recorded sample, with no network in the offline suite.</details>
3. What does the licence say about storing the data? <details><summary>Answer key (tutor only)</summary>Storage rules differ. A recorded cassette is a copy, so check the licence before committing one (DESIGN N6).</details>

**Pseudocode:**
1. Choose the source and write its ADR, including the licence and the rate limits.
2. Write the mapping from each source field to each contract field, with its unit conversion.
3. Plan one recorded sample and the golden values it must produce.
4. Name the function that fetches, and say where the network call sits (outside the offline suite).

**Learner writes:** the ADR and the mapping table. No live code.

**Review checklist (tutor):**
1. Every contract field has a source field or a stated reason it is absent.
2. Each unit conversion is written down.
3. The network call is outside the offline tests.
4. The licence is checked before any sample is stored.

**Common mistakes:**
- A mapping with no unit check. Spot: a field copied without a conversion column.
- Live calls in the offline suite. Spot: a test that needs a key or the network.

**Verify:** the ADR and the mapping table exist, and every contract field appears in the table.

**Known reference issues:** the reference code is not written. Sector peer lists and live headlines are part of this stage too (scope rows 32 and 41).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 13.1</summary>
1. Why does the lens code not change when the source changes? Good answer: the lenses read the payload contract, and the fetch fills that contract.
2. Name two unit traps. Good answer: thousands versus millions; percent versus ratio.
3. Where does the network call belong? Good answer: outside the offline suite, behind a function the tests do not call.
</details>

**Done when:** the ADR and the mapping table are written and reviewed.

### Stage 13.2: Human approval of DCF inputs and memory of past briefs

**Goal:** a pause before valuation for an analyst to confirm or change the growth and discount inputs, with LangGraph `interrupt()`, and a store of past briefs for a "what changed" comparison.

**Files the learner creates or edits:** none in this stage. A design note in `docs/` with the graph change and the state it needs.

**Reference:** `code/app/graph.py:32-47` (`build_graph`, where a pause would sit). `code/app/dcf.py` `choose_inputs` (`:74-80`), the values a human would confirm. The reference for the pause is not written.

**Concepts to look up:** `langgraph.types.interrupt`; checkpointers; resume with `Command`; no side effects above an interrupt (AGENTS invariant: nodes re-run from the top on resume).

**Concept questions before coding:**
1. Why must a node with an interrupt have no writes above it? <details><summary>Answer key (tutor only)</summary>On resume the node runs again from the top. A write above the pause would happen twice.</details>
2. What does a human change, and where is the change recorded? <details><summary>Answer key (tutor only)</summary>The growth or discount input, with a reason. It goes into the state and into the brief, so the reader sees who changed it.</details>
3. What does a "what changed" comparison need from memory? <details><summary>Answer key (tutor only)</summary>Stored briefs keyed by ticker and date, with the same fields each time, so two briefs can be compared line by line.</details>

**Pseudocode:**
1. Choose the node that pauses, after `choose_inputs` and before the valuation values are used.
2. Write the resume input: the approved or changed growth and discount, with a reason string.
3. Note that the pausing node has no writes above the `interrupt()` call.
4. Design the brief store: one row per run with the ticker, date and the view's fields. Name the query for the comparison.

**Learner writes:** the design note and the store schema. No live code.

**Review checklist (tutor):**
1. The pause sits before any state write in its node.
2. The resume input carries a reason, and the brief shows it.
3. The store keys each brief by ticker and date.
4. The per-user rule applies if an API is added (AGENTS invariant).

**Common mistakes:**
- A write before the interrupt in the same node. Spot: a `state` update above the pause.
- A store with no date key, so two runs cannot be told apart. Spot: no date column.

**Verify:** the design note names the node, the resume input and the store schema, and a reviewer can follow it.

**Known reference issues:** the reference pause and store are not written. The approval gate needs a checkpointer, which the v1 design excludes (DESIGN section 4, persistence).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 13.2</summary>
1. Why must the pausing node have no writes above the interrupt? Good answer: resume re-runs the node from the top, so earlier writes repeat.
2. Why is a checkpointer needed? Good answer: a pause must survive a restart, and the v1 design has no persistence, so this is a new decision.
3. What does the store need for a comparison? Good answer: ticker, date and fixed fields, so two briefs line up.
</details>

**Done when:** the design note names the node, the resume input, the checkpointer decision and the store schema.

### Phase end: Evidence Ledger and interview questions (P13)

- **Evidence Ledger prompt:** the design-only items are Untested by definition. Ask the learner to list them and say what would make each testable.
- **Four senior interview questions:**
  1. Why is live data a later phase and not part of v1? <details><summary>Answer hint</summary>Tests must be offline and repeatable (N4, N7). A live feed adds licences, rate limits and changing numbers. Build the contract first, then the feed (ADR-004).</details>
  2. Why put a human approval on the DCF inputs and not on the rating? <details><summary>Answer hint</summary>The inputs are the judgement the model cannot make. The rating is a table on those inputs, so approving the inputs governs the rating too.</details>
  3. What is the simplest memory that answers "what changed since last quarter"? <details><summary>Answer hint</summary>A table of briefs keyed by ticker and date, with the same fields, and a diff on the labels and the rating.</details>
  4. Which later item would you build first, and why? <details><summary>Answer hint</summary>The live data mapping, because every other item reads the contract it fills. Name the measurement that would show it works (a golden test on a recorded sample).</details>

---

## Phase 14: 28 Nov build pass (P14, extra)

One line: the cost, retry and sensitivity items the 27 Nov pass left open, plus number words and the PM thesis check. Done when: `pytest -q` passes `test_budget.py`, `test_analyst_retry.py`, `test_sensitivity.py`, `test_numbercheck.py` and `test_thesis_check.py`.

### Stage 14.1: Backoff, the USD cap and the sensitivity table

**Goal:** each retry waits 1 s, then 2 s; a run stops calling the model once it has spent its USD cap; the DCF choices have a table that shows which ones move the value.

**Files the learner creates or edits:** `app/retry.py` (new), `app/budget.py` (new), `app/narrative.py` (the `budget` argument on `ask_json`), `app/analysts.py` (the pause loop), `app/sensitivity.py` (new), `tests/test_budget.py` (new), `tests/test_sensitivity.py` (new), `tests/test_analyst_retry.py` (the backoff tests).

**Reference:** `code/app/retry.py:6` (`BACKOFF_BASE_SECONDS`), `:9-16` (`backoff_delays`); `code/app/budget.py:12` (`DEFAULT_CAP_USD`), `:15-16` (`BudgetExceeded`), `:19-34` (`RunBudget`, with `check` and `charge`); `code/app/narrative.py:36-39` (`usage_tokens`), `:42-50` (`ask_json` with the budget); `code/app/analysts.py:93-96` (the pause before each retry); `code/app/sensitivity.py:15-22` (`GRID`), `:37-58` (`sensitivity_rows`, with `patch.object` restored after each row).

**Concepts to look up:** exponential backoff; `unittest.mock.patch.object` as a context manager; `Decimal` for money; `usage_metadata` on the chat model reply; why a cap is checked before a call and not after it.

**Concept questions before coding:**
1. Why does the budget check run before the call and the charge after it? <details><summary>Answer key (tutor only)</summary>Before the call the run can refuse new spend. After it the real token count is known. So one call can overshoot the cap by its own cost. The learner decides whether that is acceptable.</details>
2. Why does the sensitivity table show "moved: no" for most rows? <details><summary>Answer key (tutor only)</summary>The fixture only trips the growth cap. A constant only changes the value when the company hits its rule, so the table is a test of which rules are live for this company.</details>

**Pseudocode:**
1. `backoff_delays(attempts, base)`: one pause per retry, `base x 2^(n-1)`; refuse `attempts < 1` and a negative base.
2. In `analyst_report`, before each attempt after the first, await the matching pause.
3. `RunBudget.check()`: raise `BudgetExceeded` when `spent >= cap`. `charge(input, output)`: add `cost_per_question(...)` to `spent`.
4. `ask_json`: check, call the model, charge from `usage_metadata`, then parse.
5. `sensitivity_rows(f)`: for each constant and value, patch it, rerun `choose_inputs` and the base scenario, record the change against the stated default.

**Learner writes:** the files in the list above, plus their tests.

**Review checklist (tutor):**
1. `backoff_delays(MAX_ATTEMPTS)` gives one entry, so there is no pause after the last attempt.
2. The charge happens before the parse, so a bad reply still counts.
3. The `patch.object` is inside the loop, so each row is restored after it runs.
4. `change_pct` is `None` when the base is zero or negative.

**Common mistakes:**
- Sleeping in tests. The conftest sets the base to zero; `test_the_retry_waits_the_backoff_pause_before_the_second_call` sets it back to one second on purpose.
- Comparing percent against a negative base. Spot it in `test_a_leverage_row_moves_only_when_the_company_is_levered_and_falling`.
- Sharing one graph across runs, which shares the budget. Noted in `app/budget.py`.

**Verify:** from the learner folder root, `python -m pytest -q tests/test_budget.py tests/test_analyst_retry.py tests/test_sensitivity.py`. Pass: all green.

**Known reference issues:** the 0.05 USD cap and the 1 s base are reference defaults (DESIGN section 12, items 4 and 9). The price tiers in `app/costs.py` are illustrative; check the current price sheet before quoting a figure.

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 14.1</summary>
1. How long is the pause before the second attempt? Good answer: 1 s. There is no third attempt at the default (`MAX_ATTEMPTS = 2`), so the 2 s pause would apply only with a third attempt.
2. Why does a DCF constant that the fixture does not trigger leave the value unchanged? Good answer: the constant only matters when its rule fires.
3. What does a missing `usage_metadata` do to the cap? Good answer: it counts as zero, so the cap can be under-counted. Name the risk.
</details>

**Done when:** the three test files are green, and the sensitivity table in DESIGN section 12 matches the test values.

### Stage 14.2: Number words and the PM thesis check

**Goal:** a number word such as "forty-five percent" is checked like a digit, but only when a unit word follows. The PM thesis and its change-of-mind lines get the same check, and a failure drops the thesis but keeps the rule-based view.

**Files the learner creates or edits:** `app/numbercheck.py` (the word pattern and `_tokens`), `app/synthesis.py` (`_thesis_numbers_missed`), `tests/test_numbercheck.py` (the word tests), `tests/test_thesis_check.py` (new).

**Reference:** `code/app/numbercheck.py:21-23` (`WORD_VALUES`), `:24-29` (`UNITS`, `WORD_NUMBER`), `:41-47` (`_word_value`), `:50-59` (`_tokens`, sorted by position), `:62-69` (`unmatched`); `code/app/synthesis.py:73-75` (the thesis check and `pm_error`), `:87-94` (`_thesis_numbers_missed`).

**Concepts to look up:** regex lookahead `(?=...)`; `re.IGNORECASE`; `re.Match.start()`; sorting tuples by position; a list of allowed values versus a dict (a dict loses duplicate keys).

**Concept questions before coding:**
1. Why check a number word only when a unit follows? <details><summary>Answer key (tutor only)</summary>"One of the reasons" is prose. Checking every "one" would fail reports that are correct. A unit word is the signal that a figure is being quoted.</details>
2. Why is the allowed list a list and not a dict? <details><summary>Answer key (tutor only)</summary>Two lenses can hold the same metric name with different values. A dict keeps only the last one, so a valid number would be flagged.</details>

**Pseudocode:**
1. Build the number words from `ONES`, `TEENS` and `TENS`, and one pattern that needs a unit word after it.
2. `_tokens(text)`: collect digit runs and word numbers with their positions, sorted by position.
3. `unmatched(text, allowed)`: keep each token that no allowed value rounds to at its own precision.
4. `_thesis_numbers_missed`: build a list of allowed values from every ok lens, the years and the stress rule; check the thesis and the change-of-mind lines.

**Learner writes:** the word pattern and `_tokens`; `_thesis_numbers_missed`; the tests.

**Review checklist (tutor):**
1. `WORD_VALUES` for "twenty-five" is 25, not 20 plus 5 counted twice.
2. `_tokens` sorts by position, so the error list follows the text.
3. The PM check runs before the thesis is returned, so a bad thesis never reaches the memo.

**Common mistakes:**
- Matching "one" with no unit. Spot it in `test_a_number_word_without_a_unit_is_prose_and_is_not_checked`.
- Using a dict for the allowed values. Spot it in the lens-merge reasoning in `_thesis_numbers_missed`.
- Dropping the rule-based view when the thesis fails. Spot it in `test_a_thesis_with_a_number_the_metrics_do_not_hold_is_dropped`, which checks `rating` is kept.

**Verify:** from the learner folder root, `python -m pytest -q tests/test_numbercheck.py tests/test_thesis_check.py tests/test_graph.py`. Pass: all green.

**Known reference issues:** hundreds and larger number words are not checked. The PM has no retry on a thesis failure (DESIGN section 12, item 1).

**Recall questions after the stage:**
<details><summary>Answer key (tutor only): recall questions after Stage 14.2</summary>
1. Does "four of the five lenses" fail the check? Good answer: no. Neither "four" nor "five" has a unit after it.
2. Why does a failed thesis keep the rule-based view? Good answer: the stance and rating come from Python; only the words are dropped.
3. What would a retry for the PM add, and what does it cost? Good answer: a second call and its budget. The learner decides.
</details>

**Done when:** the number-word and thesis tests are green, and `test_graph.py` still passes the fixture thesis.

### Phase end: Evidence Ledger and interview questions (P14)

- **Evidence Ledger prompt:** *Ran & Passed*: the offline tests of Phase 14. *Read statically*: the price tiers and the PM prompt. *Untested*: a live run with real token usage and a live price sheet. Remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions:**
  1. Why is a USD cap checked before the call and not after it? <details><summary>Answer hint</summary>The overshoot is one call's cost; a cap that the call itself can break is not a cap.</details>
  2. When is a retry the wrong answer? <details><summary>Answer hint</summary>A number the metrics do not hold will fail again the same way; only a provider error is worth a retry.</details>
  3. What does a sensitivity table prove, and what does it not? <details><summary>Answer hint</summary>It shows which choices move this company's value; it does not show which choice is right.</details>
  4. Why is a thesis check better as a drop than as a block? <details><summary>Answer hint</summary>The stance and rating are still correct; only the words are removed.</details>
