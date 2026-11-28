# p16 Understand the system before you deploy it: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep answer keys hidden until the learner has answered. Every answer, hint and recall point sits inside a `<details>` block.

Learner folder: `excersices/Capstone-Practice/p16-inventory-understand-system/`. Reference: `excersices/AWS-Capstone-Projects/p16-inventory-understand-system/code/`.

Path rules:
- Reference paths below are relative to `excersices/AWS-Capstone-Projects/`. Example: `p16-inventory-understand-system/code/reorder/maths.py:15-39` (reorder_point). Paths without a prefix (for example `code/reorder/decision.py:26-64`) are relative to the p16 folder. Line numbers were re-read on 28 Nov, after the strict-input change (Task A). The package has three modules.
- Learner paths are relative to the learner folder and drop the `code/` prefix. Reference `code/reorder/maths.py` becomes `reorder/maths.py`. The helpers and `Result` live in `reorder/common.py`, and the site decision lives in `reorder/decision.py`.
- Run every `pytest` command from the learner folder, where `pytest.ini` lives.
- The reference was never run. Its known issues are listed in each stage.
- This project needs no secrets. Never create a `.env` here.
- Test counts (the learner's file): `tests/test_reorder_maths.py` has 15 tests after Phase 1 (14 formula and edge-case tests, and the 150-line guard). Stage 4.2 adds three strict-input tests, so 18. `tests/test_site_decision.py` has 9 tests after Phase 5. The learner has 18 + 9 = 27 passing tests after Stage 5.2, or 15 + 9 = 24 if Stage 4.2 is skipped. The reference now has 22 + 11 = 33 tests. Its extra strict-input and rounding tests (28 Nov) are noted in Stages 4.2 and 1.3.

## Module warm-up (once, before Phase 1)

1. Why round a reorder point up with `ROUND_CEILING`, and not to the nearest unit?
   <details><summary>Answer key (tutor only)</summary>

   Rounding down or to nearest can leave a shortfall before the trigger. Rounding up holds a few extra units, a known cost. Reference: `p16-inventory-understand-system/docs/adr/ADR-001-round-up-reorder-quantities.md:11`, `:17-18`.
   </details>

2. Why `Decimal` and not `float` for these inputs?
   <details><summary>Answer key (tutor only)</summary>

   Binary floats cannot hold 0.1 exactly, so results drift. `Decimal` keeps the arithmetic exact at the input precision. Reference: `code/reorder/common.py:6-7` (docstring), `:28-35` (the input rules).
   </details>

3. Why return `Result(error=...)` instead of raising?
   <details><summary>Answer key (tutor only)</summary>

   An agent calling this as a tool gets a value it can explain, not a stack trace. Reference: `code/reorder/common.py:8`; `docs/adr/ADR-001-round-up-reorder-quantities.md:20`.
   </details>

4. If `draft_reorder` in p15 used these formulas, which lines would change?
   <details><summary>Answer key (tutor only)</summary>

   p15 already computes the reorder point: `calculate` in `p15-inventory-start-here/code/app/agent/reorder.py:26-39`, called by `draft_reorder` at `tools.py:90`. The change is the choice of source for the formulas, not new maths. Reference: `docs/DESIGN.md` section 12, item 1.
   </details>

## Phase 0: Scaffold

Delivers: the reorder package, pytest config, requirements, and the 15-test file. Done when (PHASES.md:7): `pytest` collects 15 tests from `test_reorder_maths.py`. They fail until the functions exist.

**Tutor note on order:** `docs/PHASES.md` puts `_prepare` in Phase 4, but Phases 1 to 3 all call it. This guide moves the input helpers into Stage 0.2 so the order works. Phase 4 becomes a check plus a gap-fill. The site-decision tests are not in Phase 0. They are created in Phase 5, so Phase 0 to 4 tests collect without them.

### Stage 0.1: Project files and the 15 tests

**Goal:** `pytest.ini`, `requirements.txt`, `.env.example`, the package marker and the 15-test file exist. Pytest starts.

**Files the learner creates or edits:** `pytest.ini`, `requirements.txt`, `.env.example`, `reorder/__init__.py`, `tests/test_reorder_maths.py`.

**Reference:** `p16-inventory-understand-system/code/pytest.ini:1-3`; `code/requirements.txt:1-2`; `code/.env.example:1-2`; `code/reorder/__init__.py:1`; `code/tests/test_reorder_maths.py:10-21` (the line-count guard, which skips modules that do not exist yet), `:24-27` (ROP worked), `:30-33` (SS worked), `:36-39` (EOQ worked), `:42-44` (rounds up), `:47-52` (zero demand), `:55-58` (zero EOQ), `:61-64` (zero sigma), `:67-71` (negative demand), `:74-77` (negative lead time), `:80-83` (float), `:86-89` (NaN), `:136-139` (zero holding), `:142-145` (zero order), `:148-151` (non-numeric text).

**Concepts to look up:** pytest `pythonpath` and `testpaths`; pip version floor `pytest>=8.0`; `from __future__ import annotations`; `Decimal("...")` string literals.

**Concept questions before coding:**
1. Why does this project need no `.env` values?
   <details><summary>Answer key (tutor only)</summary>

   The maths is pure Python with no network and no database (`code/.env.example:1-2`).
   </details>

2. Why write the tests before the functions?
   <details><summary>Answer key (tutor only)</summary>

   The tests are the contract. The worked numbers in the docstrings become checks that fail until the code is right.
   </details>

3. Why compare Decimals with exact `==` and not `approx`?
   <details><summary>Answer key (tutor only)</summary>

   An approximate check would hide a one-unit error, such as 30 instead of 31 (`code/tests/test_reorder_maths.py:42-44`).
   </details>

**Pseudocode:**
1. Create the folders `reorder/` and `tests/`.
2. `pytest.ini`: a `[pytest]` section with `pythonpath` set to the project root and `testpaths` set to `tests`.
3. `requirements.txt`: one line, `pytest` with a floor.
4. `.env.example`: a comment saying the project has no variables.
5. `reorder/__init__.py`: a one-line docstring.
6. `tests/test_reorder_maths.py`: import `reorder_point`, `safety_stock`, `economic_order_quantity` from `reorder.maths` and `Decimal`. Write the 14 formula and edge-case test functions with the reference names and expected values, and the line-count guard, which skips `common.py` and `decision.py` until they exist.

**Learner writes:**
- [ ] `pytest.ini` with `pythonpath` and `testpaths`
- [ ] `requirements.txt` with `pytest>=8.0`
- [ ] `.env.example` with a comment and no variables
- [ ] `reorder/__init__.py` with a docstring
- [ ] `tests/test_reorder_maths.py` with the 14 tests and the guard (15 in total)

**Review checklist (tutor):**
1. There are 15 test functions with reference names (`grep -c "^def test_"` gives 15, the guard included).
2. The worked examples use the docstring numbers: ROP 12, 5, 20 gives 80; SS 1.65, 4, 9 gives 20; EOQ 1200, 50, 6 gives 142 (`code/tests/test_reorder_maths.py:25`, `:31`, `:37`).
3. The rounding test uses 10.1 times 3 = 30.3 and expects 31 (`:43`).
4. Error tests check a substring of the message, such as "not float" (`:82`).
5. `pytest.ini` sets `pythonpath = .` (`code/pytest.ini:2`).

**Common mistakes:**
- Float inputs in success tests, such as `reorder_point(12.0, ...)`. Spot: a float literal where a Decimal is expected.
- Tests that assert only `ok`. Spot: no `value ==` line.
- Only 13 tests written. Spot: the `grep` count.

**Verify:** `pytest --collect-only -q`. Pass: the 15 tests are collected. Until Stage 0.2 adds the names, this fails with ImportError. That is expected.

**Known reference issues:** none in these files. Review pass: the suite had 14 tests after `test_non_numeric_text_is_refused` was added (`code/README.md:51`; `docs/DESIGN.md:138`). The 27 Nov pass adds the guard (15).

**Recall questions after the stage:**
1. Why is `pythonpath` set in `pytest.ini`?
2. What does a worked-example test prove?
3. Why keep the error tests?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: the tests import `reorder.maths` from the project root.
2. Points: the formula matches the docstring.
3. Points: bad input must return an error value, not a crash.
</details>

**Done when:** the file holds 15 test functions and the collection error is only the missing names.

### Stage 0.2: Result type and input helpers

**Goal:** `Result`, `_to_decimal`, `_prepare` and `_round_up` exist in `reorder/common.py`. The three public functions exist as stubs in `reorder/maths.py` that raise `NotImplementedError`. The tests import, and all 14 formula tests fail.

**Files the learner creates or edits:** `reorder/common.py` (new: Result and the helpers) and `reorder/maths.py` (the three stubs).

**Reference:** `p16-inventory-understand-system/code/reorder/common.py:1-9` (module docstring), `:18-25` (Result), `:28-40` (_to_decimal), `:43-59` (_prepare), `:62-63` (_round_up); the three signatures in `code/reorder/maths.py` at `:15`, `:42` and `:66`.

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `property`, `Decimal(str_or_int)`, `Decimal.is_finite`, `decimal.ROUND_CEILING`, `Decimal.to_integral_value(rounding=...)`, `NotImplementedError`.

**Concept questions before coding:**
1. Why check `bool` and `float` before calling `Decimal(raw)`?
   <details><summary>Answer key (tutor only)</summary>

   `bool` is a subclass of `int`, so `True` would pass silently. A float would bring binary rounding in. Reference: `code/reorder/common.py:30-35`.
   </details>

2. Why a `Result` object and not a tuple?
   <details><summary>Answer key (tutor only)</summary>

   Callers check the named `ok` property (`code/reorder/common.py:23-25`; `code/README.md:47`).
   </details>

3. Why `to_integral_value` and not `math.ceil`?
   <details><summary>Answer key (tutor only)</summary>

   `math.ceil` returns an int and drops the Decimal type. `to_integral_value` keeps a Decimal with the named rounding mode (`code/reorder/common.py:62-63`).
   </details>

**Pseudocode:**
1. `Result`: a frozen dataclass with `value` and `error`, both optional. The `ok` property is true when `error` is None.
2. `_to_decimal(name, raw)`: strict (decided 28 Nov). Check in this order: bool returns a message with "not bool", float returns "not float", str returns a message with "must be a number, not text" that asks for the number without quotes. A `Decimal` is returned as it is, and an `int` is converted with `Decimal(raw)`. Any other type returns "<name> must be a Decimal or int, not <type name>". Never call `Decimal` on text.
3. `_prepare(values, positive)`: loop over the inputs. On the first problem, return `({}, message)`. Check in this order: not finite ("must be a finite number"), negative ("must be zero or more"), zero for names in `positive` ("must be above zero"). Otherwise return the prepared dict and None.
4. `_round_up(value)`: `value.to_integral_value(rounding=ROUND_CEILING)`.
5. Three stubs with the reference signatures. Each body raises `NotImplementedError`.

**Learner writes:**
- [ ] `Result` with the `ok` property
- [ ] `_to_decimal`
- [ ] `_prepare` with the checks in order and an early return
- [ ] `_round_up`
- [ ] three stubs with the reference signatures

**Review checklist (tutor):**
1. `_to_decimal` refuses bool, float and text before any `Decimal` call (`common.py:30-35`).
2. The float message contains "not float" (`common.py:33`).
3. `_prepare` checks finite before negative (`common.py:52-55`). A quiet NaN raises `InvalidOperation` if it is compared with `<` first.
4. `_prepare` returns on the first error (`common.py:50-51`).
5. `_round_up` uses `ROUND_CEILING` (`common.py:63`).
6. `Result` is frozen (`common.py:18`).

**Common mistakes:**
- `Decimal(float)` with no refusal. Spot: `Decimal(0.1)` gives a long binary-looking value.
- Checking `< 0` before `is_finite()`. Spot: `InvalidOperation` on NaN.
- `math.ceil` in `_round_up`. Spot: the result is an int, not a Decimal.
- `Decimal(raw)` on text, so a string quantity passes. Spot: `reorder_point("12", 5, 20)` returns a value instead of an error.

**Verify:** `pytest --collect-only -q` gives 15 tests collected. `pytest -q` gives 14 failures, all `NotImplementedError`, and 1 pass (the guard), and none `ImportError`.

**Known reference issues:**
- `docs/PHASES.md:8-10` needs `_prepare` before Phase 4. Moved here (see the tutor note above).
- Review pass: the module used to say two private helpers. There are three (`_to_decimal`, `_prepare`, `_round_up`) (`code/README.md:53`; `docs/DESIGN.md:135`).

**Recall questions after the stage:**
1. Which inputs does `_to_decimal` refuse, and why?
2. What order does `_prepare` check in, and why?
3. What does `ok` return for a successful call?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: bool and float, for exactness.
2. Points: finite before comparisons.
3. Points: True when `error` is None.
</details>

**Done when:** 14 formula tests fail with `NotImplementedError`, none with `ImportError`, and the guard passes.

### Phase 0 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the collection and the 14 stub failures), *Read statically* (`maths.py` helpers) and *Untested* (nothing yet). The ledger is defined in [`AGENTS.md`](../../../../AGENTS.md).
- **Senior interview questions:**
  1. Why keep tests and docstrings both?
     <details><summary>Answer hint</summary>

     Docstrings can drift from the code. A failing test catches the drift. Reference: `code/tests/test_reorder_maths.py:24-27`.
     </details>
  2. Why does this project need no environment file?
     <details><summary>Answer hint</summary>

     No secrets, no network, no model. Reference: `docs/DESIGN.md` sections 7 and 8.
     </details>
  3. Why write a stub that raises first?
     <details><summary>Answer hint</summary>

     A failing test is the red step. It proves the test really checks the function.
     </details>
  4. What is the risk of exact Decimal equality in tests?
     <details><summary>Answer hint</summary>

     It is the point. A rounding mode change shows up as a one-unit difference that an approximate check would hide.
     </details>

## Phase 1: Reorder point

Delivers: `reorder_point(d, L, SS)` returns demand times lead time plus safety stock, rounded up. Done when (PHASES.md:8): `test_reorder_point_worked_example` and `test_zero_demand_is_refused_like_p15` pass (zero demand was `test_zero_demand_gives_zero_reorder_point` before the 28 Nov build pass).

### Stage 1.1: reorder_point worked example

**Goal:** `reorder_point` validates its inputs, computes `d * L + SS`, and rounds up. The worked example gives 80.

**Files the learner creates or edits:** `reorder/maths.py` (replace the `reorder_point` stub).

**Reference:** `p16-inventory-understand-system/code/reorder/maths.py:15-39` (docstring 16-31; body 32-39). Tests: `code/tests/test_reorder_maths.py:24-27`, `:47-52`.

**Concepts to look up:** `Decimal` multiplication and addition, `_prepare` with a dict of named inputs, `_round_up`, the docstring formula.

**Concept questions before coding:**
1. What does a reorder point measure?
   <details><summary>Answer key (tutor only)</summary>

   The stock level that triggers a new order. Stock falls to this level while the delivery is still on its way (`code/reorder/maths.py:16-21`).
   </details>

2. What does lead time multiply?
   <details><summary>Answer key (tutor only)</summary>

   Average daily demand, giving the demand during the delivery wait (`code/reorder/maths.py:19-20`).
   </details>

3. Why is zero demand refused, not given a reorder point of zero? (Changed 28 Nov 2026.)
   <details><summary>Answer key (tutor only)</summary>

   A zero demand is almost always a missing sales history or a typo. p15 refuses it (`p15-inventory-start-here/code/app/agent/reorder.py`, the guard that raises on a demand of zero or less), so this package refuses it too. One rule in both packages (`code/reorder/maths.py:31-34`, DESIGN section 12 item 4).
   </details>

**Pseudocode:**
1. Call `_prepare` on the three inputs with the names `avg_daily_demand`, `lead_time_days`, `safety_stock`. If there is an error, return `Result(error=...)`.
2. Compute the demand times the lead time, plus the safety stock, using the prepared values.
3. Return `Result(value=_round_up(...))`.

**Learner writes:**
- [ ] the body of `reorder_point` with the `_prepare` call, the formula, and `_round_up`

**Review checklist (tutor):**
1. All three inputs go through `_prepare` before any arithmetic (`maths.py:32-35`).
2. The error return comes before the formula (`maths.py:36-37`).
3. The formula is demand times lead time plus safety stock (`maths.py:38`).
4. The result is rounded up (`maths.py:39`).
5. The function returns `Result`, not a bare number (`maths.py:39`).

**Common mistakes:**
- `d + L` instead of `d * L`. Spot: the worked example gives 37, not 80.
- No rounding step. Spot: a result of 30.3 stays as it is.
- Using `value` without checking `error`. Spot: `None` reaches later arithmetic.

**Verify:** `pytest -q -k reorder_point`. Pass: `2 passed`.

**Known reference issues:** Review pass: the worked examples were rechecked by hand, and no number was wrong (`code/README.md:52`; `docs/DESIGN.md:143`).

**Recall questions after the stage:**
1. What does the reorder point trigger?
2. What does the safety stock add?
3. What does `Result` hold on success?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: a new order.
2. Points: a buffer for demand variation.
3. Points: `value` set, `error` None.
</details>

**Done when:** the two reorder-point tests pass.

### Stage 1.2: The rounding rule

**Goal:** the learner can show why the rule is "round up", using 30.3 to 31, and can say what it costs.

**Files the learner creates or edits:** none in code. `reorder/maths.py` stays as it is. The learner writes a short note in their own notes.

**Reference:** `p16-inventory-understand-system/docs/adr/ADR-001-round-up-reorder-quantities.md:11` (decision), `:15-20` (alternatives), `:24-25` (consequences), `:26` (review-pass note). Test: `code/tests/test_reorder_maths.py:42-44`.

**Concepts to look up:** `ROUND_CEILING`, `ROUND_HALF_UP`, `ROUND_FLOOR`, `Decimal("10.1") * 3`.

**Concept questions before coding:**
1. What does 30.3 round to under nearest rounding, and what does that cost?
   <details><summary>Answer key (tutor only)</summary>

   30, one unit short of the trigger. The shortfall is a fraction, but it is still short (`docs/adr/ADR-001-round-up-reorder-quantities.md:17`).
   </details>

2. Why does the 19.8 example not prove the rule?
   <details><summary>Answer key (tutor only)</summary>

   19.8 rounds to 20 under both rules. The review note says so (`docs/adr/ADR-001-round-up-reorder-quantities.md:26`).
   </details>

3. What is the cost of rounding up?
   <details><summary>Answer key (tutor only)</summary>

   Holding a few extra units (`docs/adr/ADR-001-round-up-reorder-quantities.md:24`).
   </details>

**Pseudocode:**
1. Read `test_rounds_up_not_to_nearest` and compute 10.1 times 3 by hand.
2. Write the result of the three rounding modes for 30.3 in your notes.
3. Write three sentences on the trade-off: extra holding cost against a stockout.

**Learner writes:**
- [ ] a note with the three rounding results and the three-sentence trade-off

**Review checklist (tutor):**
1. The learner names 30.3 and 141.42 as the inputs that prove the rule (`code/tests/test_reorder_maths.py:42`, `:37`).
2. The learner does not name 19.8 as proof (`docs/adr/ADR-001-round-up-reorder-quantities.md:26`).
3. The trade-off names both costs: holding and stockout.
4. The note does not claim that rounding up is always right.

**Common mistakes:**
- "Rounding up is always right." Spot: no mention of holding cost.
- Testing rounding with a float. Spot: `reorder_point(10.1, ...)` is refused with "not float".

**Verify:** `pytest -q -k rounds_up`. Pass: `1 passed`.

**Known reference issues:** `docs/adr/ADR-001-round-up-reorder-quantities.md:26` (review pass) fixed an earlier wrong claim about which examples prove the rule.

**Recall questions after the stage:**
1. Why does 30.3 become 31?
2. What does rounding down risk?
3. Which example does not prove the rule, and why?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: ceiling.
2. Points: under-stock.
3. Points: 19.8, same under both rules.
</details>

**Done when:** the learner explains 30.3 to 31 and the cost of the choice.

### Stage 1.3: Refuse zero demand, like p15 (28 Nov build pass)

**Goal:** `reorder_point` returns an error value when `avg_daily_demand` is zero, as p15's reorder guard raises. One rule in both packages, so this package never returns a reorder point that p15 refuses.

**Files the learner creates or edits:** `reorder/maths.py` (add `positive=` to the `_prepare` call in `reorder_point`), `tests/test_reorder_maths.py` (replace the zero-demand test).

**Reference:** `p16-inventory-understand-system/code/reorder/maths.py:15-39` (`reorder_point`; the `positive=` argument at `:34`; the docstring note at `:29-31`). Test: `code/tests/test_reorder_maths.py:47-52`. The p15 rule: `p15-inventory-start-here/code/app/agent/reorder.py` (`app/agent/reorder.py:29-30`, the guard that raises on a demand of zero or less).

**Concepts to look up:** `frozenset`, keyword-only arguments (`positive=`), error values (`Result`) against exceptions, `_prepare` check order (finite, negative, zero).

**Concept questions before coding:**
1. Why refuse zero demand? The formula already gives a reorder point of 0 without an error.
   <details><summary>Answer key (tutor only)</summary>

   A zero demand usually means no sales history or a typo. A reorder point of 0 hides that, and an agent may quote it as a real answer. p15 refuses it, so this package refuses it too (`code/reorder/maths.py:29-34`).
   </details>

2. Why is `positive` a set of names, not a check inside `reorder_point`?
   <details><summary>Answer key (tutor only)</summary>

   `_prepare` already applies the same check order to every input. Passing `positive` keeps the error text and order the same as for EOQ (`code/reorder/common.py:56-57`).
   </details>

3. What does a caller do with `Result(error=...)` that it would not do with a raised `ValueError`?
   <details><summary>Answer key (tutor only)</summary>

   It checks `.ok` and shows the `error` text. An agent gets a string it can report, and the program does not stop (`code/reorder/common.py:7-8`, and the `Result` type at `:18-25`).
   </details>

**Pseudocode:**
1. Keep the three inputs in the dict passed to `_prepare`.
2. Add `positive=frozenset({"avg_daily_demand"})` as a keyword argument.
3. Keep the existing `if error: return Result(error=error)` line. Add no second check.
4. Replace the zero-demand test: expect `ok` False, `value` None, and the text "avg_daily_demand must be above zero".

**Learner writes:**
- [ ] the `positive=` argument in `reorder_point` (`maths.py:34`)
- [ ] the replaced zero-demand test (`test_reorder_maths.py:47-52`)

**Review checklist (tutor):**
1. `positive` names `avg_daily_demand` and no other input (`maths.py:34`).
2. The docstring says zero demand is refused, and no longer says ROP = 0 (`maths.py:29-32`).
3. The test checks `ok`, `value` and the substring (`test_reorder_maths.py:47-52`).
4. EOQ still returns 0 for zero demand (`test_zero_demand_gives_zero_eoq`, `:55-58`). EOQ is not in p15.

**Common mistakes:**
- Adding `if demand == 0` after `_prepare`. It works, but it duplicates the rule and the text. Spot: two places to change later.
- Keeping the old test that expects 0. Spot: `result.ok` is True, so the test fails.
- Refusing zero demand in `safety_stock` too. Spot: the sigma tests fail. Only demand is named in the decision.

**Verify:** `cd code && pytest -q tests/test_reorder_maths.py`. Pass: `15 passed`. The site decision tests come in Phase 5.

**Known reference issues:** none for zero demand. The rounding of days is still open: p15 rounds to one decimal, this package keeps the exact value (DESIGN section 12, item 1).

**Teaching-tip exercise (after the tests pass):** in p15's seed, find a SKU whose demand is zero, or invent one. Write down what p15 says to the user, and what this package returns. Keep it in your notes.

**Recall questions after the stage:**
1. Which package is the source of truth for the reorder maths, and why?
2. What does the `positive` argument do, and where is it checked?
   <details><summary>Answer key (tutor only)</summary>

   Check the learner's answer against the points: p15 is the source of truth (DESIGN section 12 item 1). `positive` names inputs that must be above zero, checked inside `_prepare` after the finite and negative checks.
   </details>
3. Why does EOQ still return 0 for zero demand?
   <details><summary>Answer key (tutor only)</summary>

   Points: EOQ does not exist in p15, so p15's rule does not apply to it, and a demand of zero gives an order size of zero.
   </details>

**Done when:** `pytest -q tests/test_reorder_maths.py` gives 15 passed, and the zero-demand test expects a refusal.

### Phase 1 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the two reorder-point tests and the rounds-up test), *Read statically* (ADR-001) and *Untested* (nothing else).
- **Senior interview questions:**
  1. Why round up to a whole unit, and what does that choice cost?
     <details><summary>Answer hint</summary>

     An under-order causes a stockout and lost sales. An over-order costs holding money. Rounding up biases toward a small, known holding cost. Reference: `docs/DESIGN.md` section 13, question 1.
     </details>
  2. Why must demand and lead time share a time unit?
     <details><summary>Answer hint</summary>

     Multiplying days by units per week gives a wrong number with no error. Name the unit in every input.
     </details>
  3. What would you test first in the reorder point?
     <details><summary>Answer hint</summary>

     A bad input that looks right, such as a negative lead time or a float demand. Reference: `code/tests/test_reorder_maths.py:67-71`, `:74-77`.
     </details>
  4. Why is the reorder point not the order size?
     <details><summary>Answer hint</summary>

     It is the trigger level. The order size comes from EOQ, in Phase 3.
     </details>

## Phase 2: Safety stock

Delivers: `safety_stock(z, sigma, L)` returns z times sigma times the square root of L, rounded up. Done when (PHASES.md:9): `test_safety_stock_worked_example` and `test_zero_sigma_gives_zero_safety_stock` pass.

### Stage 2.1: safety_stock function

**Goal:** `safety_stock` validates its inputs, computes `z * sigma * sqrt(L)`, and rounds up. The worked example gives 20.

**Files the learner creates or edits:** `reorder/maths.py` (replace the `safety_stock` stub).

**Reference:** `p16-inventory-understand-system/code/reorder/maths.py:42-63` (docstring 43-58; body 59-63). Tests: `code/tests/test_reorder_maths.py:30-33`, `:61-64`.

**Concepts to look up:** `Decimal.sqrt()`, the 28-digit default precision, z-score, service level.

**Concept questions before coding:**
1. What does z = 1.65 mean?
   <details><summary>Answer key (tutor only)</summary>

   About a 95% cycle service level. The docstring notes that 1.645 is the more exact value (`code/reorder/maths.py:46`).
   </details>

2. Why is the lead time inside the square root?
   <details><summary>Answer key (tutor only)</summary>

   The formula takes the square root of L, not L itself (`code/reorder/maths.py:45`). The reason is that the variance of independent daily demand adds up over the lead time, so the spread grows with the square root of L.
   </details>

3. Why does zero sigma give zero safety stock?
   <details><summary>Answer key (tutor only)</summary>

   No variation means no buffer is needed (`code/reorder/maths.py:57`).
   </details>

**Pseudocode:**
1. Call `_prepare` on `z`, `sigma_daily`, `lead_time_days`. On error, return `Result(error=...)`.
2. Take the square root of the prepared lead time with the Decimal method.
3. Compute `z * sigma * sqrt_L`.
4. Return `Result(value=_round_up(...))`.

**Learner writes:**
- [ ] the body of `safety_stock`

**Review checklist (tutor):**
1. All three inputs go through `_prepare` (`maths.py:59-61`).
2. The square root applies to the lead time only (`maths.py:62`).
3. The result is rounded up (`maths.py:63`).
4. Tests pass `Decimal("1.65")` for z (`test_reorder_maths.py:31`).
5. Zero sigma returns 0 (`test_reorder_maths.py:61-64`).

**Common mistakes:**
- The square root of z or sigma instead of L. Spot: the worked example gives the wrong number.
- `math.sqrt` on a Decimal. Spot: the result type is a float.
- `1.65` as a float in a test. Spot: refused with "not float".

**Verify:** `pytest -q -k safety`. Pass: `2 passed`.

**Known reference issues:** `docs/DESIGN.md:119` lists the z-score choice as a decision, with quantiles as a later refinement. The docstring's z value is approximate (`code/reorder/maths.py:46`).

**Recall questions after the stage:**
1. What does the square root apply to?
2. What does z represent?
3. Why round up the safety stock?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: lead time.
2. Points: a service-level factor.
3. Points: ADR-001, a buffer is never short.
</details>

**Done when:** the two safety-stock tests pass.

### Stage 2.2: Hand check and the z choice

**Goal:** the learner predicts the safety stock for a 99% service level by hand, then checks the prediction.

**Files the learner creates or edits:** none required. The learner keeps a note. Optionally, an extra test in `tests/test_reorder_maths.py`.

**Reference:** `p16-inventory-understand-system/code/reorder/maths.py:46-54` (z comment and worked example); `docs/DESIGN.md:119` (D4), section 12, item 3 (open question 3).

**Concepts to look up:** z-score for a service level, daily sigma, square root of L, rounding up.

**Concept questions before coding:**
1. Predict the rounded safety stock for z = 2.33, sigma = 4, L = 9.
   <details><summary>Answer key (tutor only)</summary>

   2.33 times 4 is 9.32. Times 3 is 27.96. Rounded up, it is 28.
   </details>

2. Why does the buffer grow with z?
   <details><summary>Answer key (tutor only)</summary>

   A higher service level needs more buffer, so holding cost rises too. That is a business choice (`docs/DESIGN.md:119`).
   </details>

3. Which assumption breaks first?
   <details><summary>Answer key (tutor only)</summary>

   Stable daily sigma. Open question 3 proposes an empirical quantile of sales (`docs/DESIGN.md` section 12, item 3).
   </details>

**Pseudocode:**
1. Write the calculation on paper with each step.
2. Run `pytest -q -k safety`.
3. Compare the paper result with your prediction.

**Learner writes:**
- [ ] a note with the prediction and the result
- [ ] optionally, a test with z = 2.33 that expects 28

**Review checklist (tutor):**
1. The prediction is 28, or the learner explains a different result.
2. The learner names sigma stability as the assumption.
3. The learner names one open question from `docs/DESIGN.md` section 12.

**Common mistakes:**
- Forgetting to round 27.96 up to 28.
- Treating 1.65 and 1.645 as the same without a note.

**Verify:** `pytest -q -k safety` gives `2 passed`. The note says 28.

**Known reference issues:** no test in the reference covers z = 2.33.

**Recall questions after the stage:**
1. What is 27.96 rounded for stock?
2. Why is z a business input?
3. What replaces the z-score later?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: 28.
2. Points: service level versus holding cost.
3. Points: an empirical quantile of history.
</details>

**Done when:** the note holds the prediction 28 and the learner has compared it with the test run.

### Phase 2 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the two safety-stock tests), *Read statically* (the z comment) and *Untested* (z = 2.33 unless the learner added the test).
- **Senior interview questions:**
  1. Why does time appear as a square root in safety stock and linearly in the reorder point?
     <details><summary>Answer hint</summary>

     Variance of independent daily demand adds up over the lead time. The expected demand adds linearly. Reference: `code/reorder/maths.py:18-21` (the ROP formula) and `:45` (the SS formula).
     </details>
  2. Who should choose the z value?
     <details><summary>Answer hint</summary>

     The business, through a service-level target. The developer implements it. Reference: `docs/DESIGN.md:119`.
     </details>
  3. Does 28-digit Decimal precision matter here?
     <details><summary>Answer hint</summary>

     Not for unit counts. The reference says to note it, not change it (`docs/DESIGN.md` section 9, the very-large-input row).
     </details>
  4. How would you test the formula against real behaviour?
     <details><summary>Answer hint</summary>

     Simulate demand over the lead time and measure the stockout rate. Reference: `docs/DESIGN.md` section 12, item 3.
     </details>

## Phase 3: Economic order quantity

Delivers: `economic_order_quantity(D, S, H)` returns the ceiling of the square root of 2DS/H. Done when (PHASES.md:10): `test_eoq_worked_example` passes (142), and zero demand gives 0.

### Stage 3.1: EOQ function

**Goal:** `economic_order_quantity` validates its inputs, computes `2 * D * S / H`, takes the square root, and rounds up. The worked example gives 142.

**Files the learner creates or edits:** `reorder/maths.py` (replace the EOQ stub).

**Reference:** `p16-inventory-understand-system/code/reorder/maths.py:66-95` (docstring 67-83; body 84-95). Tests: `code/tests/test_reorder_maths.py:36-39`, `:55-58`.

**Concepts to look up:** `Decimal` multiplication and division, `Decimal.sqrt()`, `_prepare` with the `positive` argument, `frozenset`, `_round_up`.

**Concept questions before coding:**
1. What trade-off does EOQ balance?
   <details><summary>Answer key (tutor only)</summary>

   Ordering cost falls as the order grows, and holding cost rises. The square root balances them (`code/reorder/maths.py:67-70`).
   </details>

2. Why must H be above zero, but D may be zero?
   <details><summary>Answer key (tutor only)</summary>

   H is a divisor. Zero demand is valid and gives zero (`code/reorder/maths.py:81-82`).
   </details>

3. What does `positive=frozenset({...})` do?
   <details><summary>Answer key (tutor only)</summary>

   It makes zero an error for the named inputs only (`code/reorder/maths.py:90`).
   </details>

**Pseudocode:**
1. Call `_prepare` on the three inputs with `positive` set to the names `order_cost` and `holding_cost_per_unit_year`. On error, return.
2. Compute `2 * D * S / H` with the prepared values.
3. Take `.sqrt()`, then `_round_up`.

**Learner writes:**
- [ ] the body of `economic_order_quantity`

**Review checklist (tutor):**
1. `positive` names only S and H (`maths.py:90`).
2. The formula is 2 times D times S, divided by H (`maths.py:94`).
3. `.sqrt()` runs before `_round_up` (`maths.py:95`).
4. The error return comes before the arithmetic (`maths.py:92-93`).

**Common mistakes:**
- No `positive` entry for H. Spot: a zero H raises a division error.
- Swapping demand and order cost. Spot: the worked example gives a different number.
- Forgetting the square root. Spot: the result is far too large.

**Verify:** `pytest -q -k eoq`. Pass: `2 passed`.

**Known reference issues:** review pass hand check gave 142 (`code/README.md:52`; `docs/DESIGN.md:143`). The rounded EOQ can be one unit larger than the exact optimum (`docs/adr/ADR-001-round-up-reorder-quantities.md:25`).

**Recall questions after the stage:**
1. Why is EOQ a square root?
2. Why is H a `positive` input?
3. What does the rounding add?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: the ordering and holding trade-off.
2. Points: a divisor.
3. Points: up to one extra unit.
</details>

**Done when:** the two EOQ tests pass.

### Stage 3.2: Sensitivity by hand

**Goal:** the learner predicts how EOQ changes when H doubles, then checks the prediction.

**Files the learner creates or edits:** none required. Optionally, one extra test in `tests/test_reorder_maths.py`.

**Reference:** `p16-inventory-understand-system/code/reorder/maths.py:74-79` (worked example); `docs/DESIGN.md` section 12, item 2 (pack sizes); section 13, question 3.

**Concepts to look up:** square-root scaling, sensitivity analysis, supplier pack sizes.

**Concept questions before coding:**
1. If H doubles from 6 to 12, what is EOQ?
   <details><summary>Answer key (tutor only)</summary>

   2 times 1200 times 50 over 12 is 10000. The square root is 100. The result is 100. It falls by about 0.71, not by half.
   </details>

2. Why does rounding to a pack size differ from rounding up to a unit?
   <details><summary>Answer key (tutor only)</summary>

   A pack size is a supplier constraint. The reference has no data for it (`docs/DESIGN.md` section 12, item 2).
   </details>

3. Which input is the assumption that breaks first in a seasonal business?
   <details><summary>Answer key (tutor only)</summary>

   Constant demand D (`docs/DESIGN.md` section 13, question 3).
   </details>

**Pseudocode:**
1. Compute the EOQ with H = 12 on paper.
2. Add a test with H = 12 that expects 100, if you choose.
3. Run `pytest -q -k eoq`.

**Learner writes:**
- [ ] a note with the prediction 100
- [ ] optionally, the H = 12 test

**Review checklist (tutor):**
1. The prediction is 100.
2. The learner does not claim EOQ halves. It falls by about 0.71.
3. The learner names one open question (`docs/DESIGN.md` section 12).

**Common mistakes:**
- Predicting 71 by halving 142 instead of scaling by one over the square root of two.

**Verify:** `pytest -q -k eoq` gives `2 passed`. The note says 100.

**Known reference issues:** the reference has no test with H = 12.

**Recall questions after the stage:**
1. By what factor does EOQ change when H doubles?
2. What does a pack-size rule change?
3. Which assumption matters most for seasonal stock?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: one over the square root of two, about 0.71.
2. Points: rounding to a supplier multiple.
3. Points: constant demand.
</details>

**Done when:** the note holds the prediction 100.

### Phase 3 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the two EOQ tests), *Read statically* (the EOQ docstring) and *Untested* (H = 12 unless added).
- **Senior interview questions:**
  1. Which EOQ assumption breaks first in a real warehouse?
     <details><summary>Answer hint</summary>

     Seasonal demand, or volume discounts. Name one and say how to test it. Reference: `docs/DESIGN.md` section 13, question 3.
     </details>
  2. Why do doubling D and doubling H both change EOQ by a square root?
     <details><summary>Answer hint</summary>

     Doubling D raises EOQ by about 41%. Doubling H lowers it by about 29%. Both come from the square root.
     </details>
  3. Which EOQ number would you quote in an interview, and why?
     <details><summary>Answer hint</summary>

     The one with its assumptions stated. Quote 142 with the inputs, not the bare number.
     </details>
  4. Why is the EOQ result a whole unit?
     <details><summary>Answer hint</summary>

     Stock is counted in units, and ADR-001 rounds up (`docs/adr/ADR-001-round-up-reorder-quantities.md:11`).
     </details>

## Phase 4: Input rules

Delivers: the input rules that return error values. Done when (PHASES.md:11): the 7 error tests pass, and `grep -rn "^ *raise " reorder/` shows no raised exceptions.

### Stage 4.1: Trace the seven error branches

**Goal:** the learner traces each of the seven error tests to the line that returns its message.

**Files the learner creates or edits:** none. The learner reads `reorder/maths.py` and `tests/test_reorder_maths.py`.

**Reference:** `p16-inventory-understand-system/code/reorder/common.py:28-59` (`_to_decimal` and `_prepare`). Error tests: `code/tests/test_reorder_maths.py:67-71` (negative demand), `:74-77` (negative lead time), `:80-83` (float), `:86-89` (NaN), `:136-139` (zero holding), `:142-145` (zero order), `:148-151` (non-numeric text).

**Concepts to look up:** `isinstance`, `Decimal.is_finite`, `InvalidOperation`, the `Result` error path, pytest substring assertions.

**Concept questions before coding:**
1. Why check finite before `< 0`?
   <details><summary>Answer key (tutor only)</summary>

   A comparison with NaN raises `InvalidOperation`, so the finite check must come first (`code/reorder/common.py:52-55`).
   </details>

2. Which branch catches the string "twelve"?
   <details><summary>Answer key (tutor only)</summary>

   The text branch. `_to_decimal` returns the "must be a number, not text" message before it calls `Decimal` (`code/reorder/common.py:34-35`). Before 28 Nov, `Decimal("twelve")` raised `InvalidOperation` and was caught; that path is gone.
   </details>

3. Why does zero holding need `positive`, but zero demand does not?
   <details><summary>Answer key (tutor only)</summary>

   H is a divisor. Zero demand is a valid input (`code/reorder/maths.py:81-82`).
   </details>

**Pseudocode:**
1. For each of the seven test names, find the function and line that returns the error.
2. Predict the message each test checks.
3. Run the seven tests by name with `-k`.
4. Compare each prediction with the assertion.

**Learner writes:**
- [ ] a table in notes: test name, returning line, predicted message (seven rows)

**Review checklist (tutor):**
1. Each error test maps to a line in `_to_decimal` or `_prepare`.
2. The learner states the substring each test checks.
3. The learner explains why NaN gives "finite" (`common.py:53`).
4. The table has seven rows.

**Common mistakes:**
- Thinking NaN fails the `< 0` branch. Spot: the table says "zero or more" for NaN.
- Expecting "not float" for a bool. Spot: the bool message says "not bool" (`common.py:31`).

**Verify:** `pytest -q -k "negative_demand or negative_lead or float_input or nan_input or zero_holding or zero_order_cost or non_numeric"`. Pass: `7 passed`.

**Known reference issues:** non-numeric test added at review (`code/README.md:51`).

**Recall questions after the stage:**
1. Which function returns the "not float" message?
2. Which check runs first for NaN?
3. Which inputs need `positive`?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: `_to_decimal`.
2. Points: finite.
3. Points: order cost and holding cost.
</details>

**Done when:** seven tests pass and the table has seven rows.

### Stage 4.2: Close the gaps: bool, numeric text and None

**Goal:** the learner adds three strict-input tests, for a bool, a numeric string and `None`. Each returns an error value that names the input and the reason.

**Files the learner creates or edits:** `tests/test_reorder_maths.py` (three new tests). `reorder/common.py` does not change in this stage.

**Reference:** `p16-inventory-understand-system/code/reorder/common.py:30-31` (bool branch), `:34-35` (text branch), `:40` (the last return, which covers `None` and every other type). Reference tests: `code/tests/test_reorder_maths.py:92-98` (numeric text, added 28 Nov), `:107-110` (bool). Claim: `docs/DESIGN.md:86` (N5). Rows: `docs/DESIGN.md:181` (non-numeric text) and `:182-183` (numeric text, bool).

**Concepts to look up:** `bool` is a subclass of `int`, so check it first; `isinstance`; `type(raw).__name__`; why text is never passed to `Decimal`.

**Concept questions before coding:**
1. Why is `True` a problem as an input?
   <details><summary>Answer key (tutor only)</summary>

   `bool` is an `int` subclass, so it would pass as 1 without a message (`code/reorder/common.py:30-31`).
   </details>

2. Why is `"12"` refused when `Decimal("12")` would work?
   <details><summary>Answer key (tutor only)</summary>

   The strict rule (decided 28 Nov). Text from a CSV row, a form or an agent's JSON is not a number, so a quantity cannot pass silently. Reference: `code/reorder/common.py:34-35`; `docs/DESIGN.md` section 12, item 5.
   </details>

3. What does `None` reach now, and why must the module have no `raise` statements?
   <details><summary>Answer key (tutor only)</summary>

   `None` is neither a `Decimal` nor an `int`, so it reaches the last return in `_to_decimal`, which names `NoneType` (`code/reorder/common.py:40`). The module has no `raise`, because an exception breaks the agent's loop and the contract is a value (`code/reorder/common.py:7-8`; `docs/PHASES.md:11`).
   </details>

**Pseudocode:**
1. Write `test_bool_input_is_refused`: pass `True` as `safety_stock` to `reorder_point` and expect "not bool" in the error.
2. Write `test_numeric_text_input_is_refused`: pass `"12"` as `avg_daily_demand`, expect `ok` False, `value` None, and "not text" in the error.
3. Write `test_none_input_is_refused`: pass `None` as `lead_time_days` and expect "not NoneType" in the error.
4. Run the three tests by name.
5. Run `grep -rn "^ *raise " reorder/`.

**Learner writes:**
- [ ] the three new tests
- [ ] a note with the grep result

**Review checklist (tutor):**
1. The bool test expects "not bool" (`common.py:31`).
2. The text test expects "not text" (`common.py:34-35`) and checks `ok` and `value`.
3. The None test expects "not NoneType" (`common.py:40`). The old 27 Nov wording, "must be a number", no longer applies to `None`.
4. The tests check a returned value, not `pytest.raises`.
5. The anchored grep prints nothing. The plain `grep -rn "raise"` also matches `maths.py:30`, a docstring word ("raises an error"). That is not a raised exception.

**Common mistakes:**
- `pytest.raises` for these inputs. Spot: the contract is an error value.
- Expecting "not float" for `True`. Spot: the message says "not bool".
- Expecting "must be a number" for `None`. Spot: the message says "not NoneType".

**Verify:** `pytest -q tests/test_reorder_maths.py` gives `18 passed`. `grep -rn "^ *raise " reorder/` prints nothing.

**Known reference issues:** `docs/DESIGN.md:86` (N5) says every error branch is tested. The reference now tests bool (`:107-110`) and numeric text (`:92-98`), both added on 28 Nov. It has no test for `None`, so this stage is the only test for that branch. The 27 Nov review pass said the set was complete (`code/README.md:51`), which was wrong for these branches.

**Recall questions after the stage:**
1. Why is a bool refused?
2. Why is numeric text refused, when `Decimal` would accept it?
3. What does `grep -rn "^ *raise " reorder/` prove?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: it is an `int` subclass, so it must be named and refused.
2. Points: text may come from a CSV or a form, and must not pass as a number silently (strict rule, 28 Nov).
3. Points: no raise statement in the module.
</details>

**Done when:** 18 tests in `test_reorder_maths.py` pass (the guard included) and the anchored grep is empty.

### Phase 4 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the seven error tests and the three new tests), *Read statically* (the grep and the `_to_decimal` branches) and *Untested* (any branch the learner did not run).
- **Senior interview questions:**
  1. Who reads the error string?
     <details><summary>Answer hint</summary>

     An agent reporting to a user, or a person checking a CSV row. Reference: `docs/DESIGN.md` section 13, question 2.
     </details>
  2. Why return `Result` and not `None` for errors?
     <details><summary>Answer hint</summary>

     `None` hides the reason. The error string says which input failed and why.
     </details>
  3. What is the risk of error values?
     <details><summary>Answer hint</summary>

     A caller ignores `.ok` and uses `.value`, which is `None`, and fails later. Check `.ok` first, as the README says (`code/README.md:47`).
     </details>
  4. Which input is most likely to be wrong in real data?
     <details><summary>Answer hint</summary>

     A unit mix-up, such as lead time in weeks and demand in days. The refusal catches type errors, not unit errors.
     </details>

## Phase 5: Site decision

Delivers: `Decision` and `reorder_decision(current_stock, d, L, SS)`. The function returns whether to reorder now, the reorder point, the quantity, and the days left, using the site's formulas. Done when (PHASES.md:12): `pytest tests/test_site_decision.py -q` gives 9 passed. SKU001 gives 1.0 day left, SKU002 gives quantity 55, SKU003 gives 28.0 days, and the inline example gives 1.25 days.

**Tutor note:** this phase uses the site's own table (DESIGN.md section 0, rows 5, 6, 18 to 23). The learner writes the tests from the site's numbers first. The reference test file is `code/tests/test_site_decision.py`. The site shows "about 1.2" for the inline example, and the code keeps 1.25 (DESIGN D7).

### Stage 5.1: The decision and the days left

**Goal:** `Decision` exists, and `reorder_decision` handles the stock-above-reorder-point branch. SKU001 gives 1.0 day left, SKU003 gives 28.0 days, and the inline example gives 1.25 days. The at-or-below branch is still a placeholder.

**Files the learner creates or edits:** `reorder/decision.py` (new: the `Decision` dataclass and `reorder_decision`; `reorder/maths.py` is not changed in this phase), `tests/test_site_decision.py` (new file, three tests).

**Reference:** `p16-inventory-understand-system/code/reorder/decision.py:16-23` (`Decision`), `:26-64` (`reorder_decision`: docstring 27-45; body 46-64; the above-ROP branch is 64). Tests: `code/tests/test_site_decision.py:14-20` (SKU001), `:32-37` (SKU003), `:40-46` (inline example).

**Concepts to look up:** `@dataclass(frozen=True)` with typed fields, `Decimal(0)`, `Decimal` division with `/`, `_prepare` with a dict of four names, reusing `reorder_point` inside another function, `Result(value=Decision(...))`.

**Concept questions before coding:**
1. Why does the `Decision` hold the reorder point too, not only the yes or no?
   <details><summary>Answer key (tutor only)</summary>

   The caller explains the trigger to a person or an agent, so it needs the number behind the answer (`code/reorder/decision.py:17-23`).
   </details>

2. Why is days left exact at 1.25 when the site says "about 1.2"?
   <details><summary>Answer key (tutor only)</summary>

   Display rounding is a UI choice. The function keeps the exact value, and the caller formats it (`docs/DESIGN.md:122`, D7; `code/tests/test_site_decision.py:46`).
   </details>

3. Why days left = (stock - reorder point) / demand, and not stock / demand?
   <details><summary>Answer key (tutor only)</summary>

   The stock above the trigger is the buffer. Dividing it by demand gives the days until the trigger is reached. Stock divided by demand gives the days until the stock runs out, which is a different number (`code/reorder/decision.py:64`).
   </details>

**Pseudocode:**
1. Define `Decision` as a frozen dataclass with four fields: `reorder_now` (bool), `reorder_point`, `quantity`, `days_left` (all `Decimal` except the bool).
2. In `reorder_decision`, call `_prepare` with four names: `current_stock`, `avg_daily_demand`, `lead_time_days`, `safety_stock`. Return on error.
3. Call `reorder_point` with the three demand inputs. If it fails, return its `Result` unchanged.
4. For the above-ROP branch (stock greater than ROP): return `Decision(False, rop, Decimal(0), (stock - rop) / demand)`. No zero check is needed here, because `_prepare` already refused zero demand (`positive`, 28 Nov).
5. For the at-or-below branch, leave a placeholder that returns `Result(error="quantity not written yet")`. Stage 5.2 replaces it.

**Learner writes:**
- [ ] the `Decision` dataclass with four fields
- [ ] the `_prepare` call with the four names, and the early return
- [ ] the `reorder_point` call and its early return
- [ ] the above-ROP branch: `(stock - rop) / demand`, with no second zero check
- [ ] a placeholder for the at-or-below branch
- [ ] `tests/test_site_decision.py` with the imports and three tests: SKU001, SKU003, the inline example

**Review checklist (tutor):**
1. `Decision` is a frozen dataclass with four fields (`decision.py:16-23`).
2. `_prepare` names all four inputs, and its error return comes before the `reorder_point` call (`decision.py:46-56`).
3. The `reorder_point` error is returned unchanged (`decision.py:57-59`).
4. `_prepare` refuses zero demand before the branch (`positive` at `decision.py:53`). The branch has no second zero check.
5. Days left is `(stock - rop) / demand`, not `stock / demand` (`decision.py:64`).
6. The tests check exact values: `Decimal("1.0")` (`test_site_decision.py:19`), `Decimal("28.0")` (`:37`), `Decimal("1.25")` (`:46`).

**Common mistakes:**
- A second zero check in the branch. Spot: the rule now lives in two places, and `_prepare` already refuses zero demand.
- Using stock instead of stock minus ROP. Spot: SKU001 gives 10.0 days, not 1.0 (100 / 10).
- Rounding days in the code. Spot: 1.25 becomes 1.2, and the inline test fails.

**Verify:** `pytest -q tests/test_site_decision.py -k "sku001 or sku003 or inline"`. Pass: `3 passed`.

**Known reference issues:**
- The site says "about 1.2 days" for the inline example. The reference keeps the exact 1.25 (`docs/DESIGN.md:122`, D7).
- The module split is done (27 Nov): this phase's code is in `reorder/decision.py`, and `reorder/maths.py` holds only the three formulas (`docs/DESIGN.md:123`, D8).

**Recall questions after the stage:**
1. Which four fields does `Decision` hold?
2. Why is zero demand refused before both branches, at every stock level?
3. What does the site show for 1.25, and why does the function keep 1.25?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: `reorder_now`, `reorder_point`, `quantity`, `days_left`.
2. Points: `_prepare` refuses zero demand with `positive`, before either branch. No division by zero is reached, and no order is quoted from a zero demand.
3. Points: "about 1.2" is display rounding; the value stays exact at 1.25.
</details>

**Done when:** the three above-ROP tests pass.

### Stage 5.2: Quantity, the trigger and the edge cases

**Goal:** the at-or-below branch gives `quantity = ROP + d x L - stock`, rounded up. SKU002 gives 55. Stock equal to the ROP triggers an order. The rounding case gives 62. The error cases return error values.

**Files the learner creates or edits:** `reorder/decision.py` (replace the at-or-below placeholder), `tests/test_site_decision.py` (add six tests).

**Reference:** `p16-inventory-understand-system/code/reorder/decision.py:61-63` (at-or-below branch). Tests: `code/tests/test_site_decision.py:23-30` (SKU002), `:49-53` (stock equal to ROP), `:56-60` (rounding to 62), `:63-71` (zero demand, at both stock levels), `:73-77` (negative stock), `:79-82` (float stock).

**Concepts to look up:** `<=` for the trigger, `_round_up` on a whole sum, `Decimal(0)` for a quantity that is not needed, `Decimal("10.1") * 3`.

**Concept questions before coding:**
1. Why is the quantity ROP + d x L - stock, and not ROP - stock?
   <details><summary>Answer key (tutor only)</summary>

   ROP - stock only refills to the trigger. The extra d x L covers the wait for the next delivery and one more cycle. The docstring gives the formula (`code/reorder/decision.py:32`).
   </details>

2. Why `<=` and not `<` for the trigger?
   <details><summary>Answer key (tutor only)</summary>

   The site's rule is "stock at or below the reorder point means reorder". At exactly the ROP the wait has already started (`code/reorder/decision.py:61`; `code/tests/test_site_decision.py:49-53`).
   </details>

3. Why does the quantity use the rounded ROP, not the raw value?
   <details><summary>Answer key (tutor only)</summary>

   The trigger is a whole unit by ADR-001, so the quantity starts from that whole unit (`docs/adr/ADR-001-round-up-reorder-quantities.md:11`).
   </details>

**Pseudocode:**
1. In the at-or-below branch, compute `rop + demand * lead_time - stock`.
2. Round the result up with `_round_up`.
3. Return `Decision(True, rop, quantity, Decimal(0))`.
4. Keep no zero-demand check in the branch. `_prepare` refuses zero demand first (28 Nov).
5. Add the six tests: SKU002, stock equal to the ROP, the rounding case, zero demand, negative stock, float stock.

**Learner writes:**
- [ ] the at-or-below branch of `reorder_decision`, replacing the placeholder
- [ ] six tests in `tests/test_site_decision.py`

**Review checklist (tutor):**
1. The at-or-below branch uses `<=` (`decision.py:61`).
2. The quantity adds demand times lead time, subtracts stock, and rounds up (`decision.py:62`).
3. `days_left` is `Decimal(0)` when an order is placed (`decision.py:63`).
4. Zero demand is refused by `_prepare` with `positive` (`decision.py:53`). No branch checks it again (28 Nov).
5. The rounding test expects 62, not 61 (`test_site_decision.py:60`).
6. The error tests check substrings: "avg_daily_demand must be above zero" (`:63-71`), "current_stock" (`:76`), "not float" (`:82`).

**Common mistakes:**
- Quantity = ROP - stock. Spot: SKU002 gives 15, not 55.
- Using `<` for the trigger. Spot: the stock-equal test (70) fails with `reorder_now` False.
- Truncating with `int()` or `round()`. Spot: 61.3 becomes 61, and the rounding test fails.

**Verify:** `pytest -q tests/test_site_decision.py`. Pass: `9 passed`. Then `pytest -q`: `24 passed` without Stage 4.2, or `27 passed` with it.

**Known reference issues:** zero demand is refused at both stock levels since the 28 Nov build pass (`docs/DESIGN.md` section 12, item 4, p15's rule). The site is silent on zero demand, so this is a reference default. The rounding of days is still open (DESIGN section 12, item 1).

**Teaching-tip exercise (after the tests pass):** the site asks for inputs where the answer looks wrong. Find one input with a long lead time where the reorder says yes even though stock looks high. Then find one with a short lead time and low demand where it says no. Write down one real event the formula misses (a festival demand spike, a supplier strike, a minimum order of 500 units). Keep it in your notes.

**Recall questions after the stage:**
1. Why is the trigger `<=`?
2. What does d x L add to the quantity?
3. Which SKU gives 55, and how?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: at the reorder point the wait has started.
2. Points: cover for the wait and one more delivery cycle.
3. Points: SKU002, 40 is at or below 55, so 55 + 40 - 40 = 55.
</details>

**Done when:** all nine tests in `tests/test_site_decision.py` pass.

### Phase 5 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the nine site tests), *Read statically* (the `Decision` and `reorder_decision` branches) and *Untested* (the zero-demand path with real sales data, which the code does not see).
- **Senior interview questions:**
  1. Why return a dataclass from `reorder_decision` instead of a tuple?
     <details><summary>Answer hint</summary>

     Named fields are hard to misorder. The agent reads `.reorder_now` and `.quantity` by name. Reference: `code/reorder/decision.py:16-23`.
     </details>
  2. Who decides between "1.25" and "about 1.2"?
     <details><summary>Answer hint</summary>

     The display layer. The function keeps the exact value (`docs/DESIGN.md:122`, D7).
     </details>
  3. What does `<=` against `<` cost the business?
     <details><summary>Answer hint</summary>

     One unit of timing at the trigger. Name who it affects: the buyer who orders one day later, or the shelf that goes empty. Reference: `code/tests/test_site_decision.py:49-53`.
     </details>
  4. What does the formula assume about demand over the wait, and what would you change first?
     <details><summary>Answer hint</summary>

     A flat daily demand. Forecasting is out of scope for this project (`docs/DESIGN.md` section 0, row 24, "be honest with learners"). Name the input you would change first and how you would test it.
     </details>

## Phase 6: Code tour

Delivers: `docs/TOUR.md` with one line per file in p15's app, a traced request, the site's AWS services mapped to Azure, and the site's check questions. Done when (PHASES.md:13): every file in p15 `code/app/` appears once in TOUR.md, every link resolves in the editor, Part 3 has a row for each site AWS service, and Part 4 has eight questions with answers inside `<details>`.

### Stage 6.1: Part 1, one line per file

**Goal:** the learner's `docs/TOUR.md` has 16 rows for p15's app files and 8 rows for the root files of p15's code folder (seven single-file rows, and one row for the two files in `scripts/`).

**Files the learner creates or edits:** `docs/TOUR.md` (Part 1 and Part 1b).

**Reference:** `p16-inventory-understand-system/docs/TOUR.md:7-24` (Part 1 table), `:30-39` (Part 1b). The 16 app files are `app/__init__.py`, `app/api.py`, `app/ui.py`, `app/core/__init__.py`, `app/core/config.py`, `app/core/llminfo.py`, `app/agent/__init__.py`, `app/agent/tools.py`, `app/agent/reorder.py`, `app/agent/graph.py`, `app/db/__init__.py`, `app/db/models.py`, `app/db/session.py`, `app/db/repository.py`, `app/db/seed.py`, `app/db/retention.py` (all under `p15-inventory-start-here/code/`). The last two were added in p15's 27 Nov pass, and so was the reorder row.

**Concepts to look up:** Markdown relative links, reading a codebase by its module docstring and public names, `find . -name "*.py"`.

**Concept questions before coding:**
1. Why one line per file?
   <details><summary>Answer key (tutor only)</summary>

   It forces you to name the file's job, not its contents (`docs/PHASES.md:13`).
   </details>

2. How do you avoid missing a file?
   <details><summary>Answer key (tutor only)</summary>

   List the folder, then tick each file off against the table.
   </details>

3. Why link into p15 instead of copying code?
   <details><summary>Answer key (tutor only)</summary>

   The tour must stay true when p15 changes. The reference says so in its intro (`docs/TOUR.md:3`).
   </details>

**Pseudocode:**
1. List the p15 `app/` files with `find`.
2. Write one row per file: a link and a one-sentence job.
3. Write a second table with the root files of p15's `code/` folder: the seven files and the `scripts/` folder.

**Learner writes:**
- [ ] 16 app rows
- [ ] 8 root rows

**Review checklist (tutor):**
1. 16 app rows, one per file, no duplicates (reference `docs/TOUR.md:9-24`).
2. Each job says what the file does, not what it imports.
3. Part 1b lists 8 root rows (`docs/TOUR.md:32-39`).
4. The `db/seed.py` row says it validates the fixture and loads it, as the admin login (`docs/TOUR.md:23`).
5. The learner's links go to `../../p15-inventory-start-here/app/...`, with no `code/` segment.

**Common mistakes:**
- A missing `__init__.py` row. Spot: a count of 13.
- Links with `code/` in the learner's copy. Spot: the link does not open.
- Describing imports, not the job.

**Verify:** `grep -o "../../p15" docs/TOUR.md | wc -l` gives at least 21. Open each link in the editor; each one resolves.

**Known reference issues:** the reference links point at `code/app/...`. In the learner's copy they must drop `code/`. Review pass added Part 1b, and the 27 Nov pass corrected the Part 1 rows for the four-tool file, the chat log and the routes (`code/README.md`, review-pass notes; `docs/TOUR.md:26-39`).

**Recall questions after the stage:**
1. How many app files are there?
2. Why does the root table exist?
3. What breaks if a link has `code/` in it?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: 14.
2. Points: the seven files that are not in `app/`.
3. Points: it does not resolve in the learner copy.
</details>

**Done when:** 16 app rows and 8 root rows exist, and every link resolves.

### Stage 6.2: Part 2, one request end to end

**Goal:** the learner traces "Which items are low?" through 12 steps. Each step names a file and a function, and the learner checks the write statement.

**Files the learner creates or edits:** `docs/TOUR.md` (Part 2).

**Reference:** `p16-inventory-understand-system/docs/TOUR.md:43-62` (Part 2 steps 1-12 at lines 47-58; timing at line 60; write note at line 62). Code: `p15-inventory-start-here/code/app/api.py:44-47` (require_api_key), `:76-84` (chat); `code/app/agent/graph.py:72-74` (route); `code/app/agent/tools.py:73-79` (low_stock_items); `code/app/db/repository.py:88-91` (list_stock_levels), `:53` and `:55` (the two write methods in the protocol).

**Concepts to look up:** request path across layers, LangGraph conditional routing, `ToolNode`, `ToolMessage`, `GraphRecursionError` mapped to 503.

**Concept questions before coding:**
1. Which step first rejects a bad request?
   <details><summary>Answer key (tutor only)</summary>

   Step 3, the key check in `require_api_key` (`api.py:44-47`).
   </details>

2. Where does the model's tool choice become code?
   <details><summary>Answer key (tutor only)</summary>

   In `route`, which sends a tool call to the `tools` node (`graph.py:72-74`).
   </details>

3. Where would a write happen if one existed?
   <details><summary>Answer key (tutor only)</summary>

   In a tool at step 7, or a repository method at step 8. The tools call only read methods. The two writes, `log_chat` and `upsert_product`, are called from `chat` and `POST /inventory`, not from a tool (`repository.py:53`, `:55`; `api.py:83` and `:97`).
   </details>

**Pseudocode:**
1. Follow the message through each file in order.
2. For each step, name the function and its line.
3. Note the timing: the two model calls dominate (`docs/TOUR.md:57`).
4. Check the write claim against `repository.py`.

**Learner writes:**
- [ ] 12 steps, each with a file and a function name

**Review checklist (tutor):**
1. Each step names a file and function (`docs/TOUR.md:47-58`).
2. Step 6 says the model picks the tool, not the identity (`docs/TOUR.md:52`).
3. The 503 path for `GraphRecursionError` is in `api.py:80-82`. Step 11 (`docs/TOUR.md:57`) should name it, because the TOUR does not say it yet.
4. The closing note says no tool writes (`docs/TOUR.md:62`).
5. The learner's line numbers match the files when opened.

**Common mistakes:**
- A step with no file. Spot: "the app does the thing".
- Claiming TLS without `sslmode`. Spot: step 8 must say `make_engine` refuses a URL without `sslmode=require` (`code/app/db/session.py:19-20`).
- No error path. Spot: the TOUR does not mention the `tool_failed` return (`code/app/agent/tools.py:38`) or the 503 path (`code/app/api.py:80-82`).

**Verify:** open each step's file. Every step has one file and one function.

**Known reference issues:** none listed in the README for the tour. The TOUR does not state the TLS rule at step 8 (`docs/TOUR.md:54`). The code enforces it: `make_engine` refuses a URL without `sslmode` (`p15 code/app/db/session.py:19-20`).

**Recall questions after the stage:**
1. What is step 3?
2. Where does a tool call route?
3. Why is the write claim true?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: the key check.
2. Points: `route` in `graph.py`.
3. Points: no write method in the repository protocol.
</details>

**Done when:** all 12 steps name a file and a function, and the write claim is checked against `repository.py`.

### Stage 6.3: Part 3 and Part 4, the site's AWS services and check questions

**Goal:** `docs/TOUR.md` Part 3 has one row for each AWS service on the site (13 rows), with its Azure equivalent in p15. Part 4 has the site's eight check questions, each answer inside `<details>`.

**Files the learner creates or edits:** `docs/TOUR.md` (Part 3 and Part 4).

**Reference:** `p16-inventory-understand-system/docs/TOUR.md:64-88` (Part 3: table at 68-82, concept notes at 84-88), `:90-146` (Part 4: eight questions, each with its `<details>` block). Decision: `docs/adr/ADR-002-azure-and-claude-instead-of-aws-and-openai.md`. The course mapping: `p15-inventory-start-here/docs/DESIGN.md#course-aws-to-azure-mapping`.

**Concepts to look up:** Azure Container Apps, external and internal ingress, Azure Files, Container Apps secrets and Key Vault, managed identity, Log Analytics, ARM and Bicep, `<details><summary>` in Markdown.

**Concept questions before coding:**
1. What replaces the Application Load Balancer on Container Apps?
   <details><summary>Answer key (tutor only)</summary>

   The external ingress of the Container App (`docs/TOUR.md:75`, the ALB row; the site's "Azure calls it" line).
   </details>

2. Why does p15 have no EFS-style row for the database?
   <details><summary>Answer key (tutor only)</summary>

   p15 stores data in PostgreSQL, a separate service (`p15-inventory-start-here/docs/adr/ADR-001-sqlite-efs-to-postgresql.md`). A shared disk is not needed for the database.
   </details>

3. Where does the Claude model come from in the last row?
   <details><summary>Answer key (tutor only)</summary>

   `get_llm` in `code/app/core/llminfo.py`, through LangChain (ADR-002).
   </details>

**Pseudocode:**
1. Read the 13 rows the site names: region, VPC, security groups, ECR, ECS, ALB, Cloud Map, EFS, SSM, IAM, CloudWatch, CloudFormation, and the OpenAI model.
2. For each, find the Azure name in the site's "Azure calls it" line, or in p15 DESIGN's mapping.
3. Write one row per service: the site's job, then the Azure equivalent.
4. Write the three concept notes, each with the p15 file where you can see it.
5. Write the eight Part 4 questions, each answer inside `<details>`. Check each answer against TOUR Part 2 and the p15 file it names.

**Learner writes:**
- [ ] 13 Part 3 rows
- [ ] three concept notes, each with a file name
- [ ] eight Part 4 questions, each answer inside a `<details>` block

**Review checklist (tutor):**
1. Part 3 has 13 rows, one per service on the site, no duplicates (`docs/TOUR.md:70-82`).
2. Each Azure name matches the site's "Azure calls it" line where one exists.
3. The EFS row (`docs/TOUR.md:77`) says p15 uses PostgreSQL (p15 ADR-001), and Azure Files is the equivalent it does not use.
4. Every Part 4 answer sits inside a `<details>` block (`docs/TOUR.md:96-146`).
5. The answer to question 4 says three by the site's count, names `graph.py`, and says p15 can differ.
6. Nothing in Part 3 or Part 4 tells the learner to deploy (deploys are p17 and p18).

**Common mistakes:**
- The AWS name in the Azure column. Spot: "ECS" or "ALB" in the Azure column.
- An answer outside `<details>`. Spot: the answer shows on the page without a click.
- Answer 4 given as 6. Spot: the site's 6 is a safety cap, not the count.

**Verify:** `grep -c "<details>" docs/TOUR.md` gives 8. Part 3 has 13 table rows (count the rows between the header and the concept notes).

**Known reference issues:** the site's guard-rail numbers (6 rounds, 45 s timeout) are OpenAI settings. p15 uses Claude, so the numbers do not carry over (ADR-002, Consequences). The 27 Nov pass checked the Part 3 rows against p15's code and corrected four of them: Cloud Map (p15 has no internal ingress), EFS (Azure Files is not used), SSM (Key Vault is used) and CloudFormation (p17 Azure CLI scripts, no template).

**Recall questions after the stage:**
1. What replaces the ALB on Container Apps?
2. Why is there no shared disk for p15's data?
3. What does check question 4 count, and what does the site get?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: external ingress of the Container App.
2. Points: data is in PostgreSQL (p15 ADR-001).
3. Points: the model calls per question, three by the site's count.
</details>

**Done when:** 13 Part 3 rows and 8 Part 4 questions with hidden answers exist, and every link resolves.

### Phase 6 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (nothing run), *Read statically* (the tour against the files) and *Untested* (the links, until opened).
- **Senior interview questions:**
  1. Why trace one request rather than read every file?
     <details><summary>Answer hint</summary>

     A trace shows the contracts between layers. Reading every file shows the details but not the path (`docs/PHASES.md:13`).
     </details>
  2. Which layer would you change first to add a tool?
     <details><summary>Answer hint</summary>

     `tools.py` for the logic, then `make_tools` in `graph.py` (`p15-inventory-start-here/code/app/agent/graph.py:38-61`).
     </details>
  3. Which step is most likely to be slow?
     <details><summary>Answer hint</summary>

     Steps 5 and 10, the model calls (`docs/TOUR.md:60`).
     </details>
  4. How would you keep the tour true after p15 changes?
     <details><summary>Answer hint</summary>

     Check every link, then rerun the trace on the new code. Reference: `docs/TOUR.md:3`.
     </details>

## Phase 7: Ship and retro

Delivers: a one-page wire-in plan and a retro. Done when (PHASES.md:14): the plan names the exact p15 lines that would change and why nothing in p15 was edited, and the retro answers the four questions.

### Stage 7.1: The wire-in plan (in your own notes, not the repo)

**Goal:** a page that names the p15 lines that would change if `draft_reorder` used this maths, and why p15 stays unchanged here.

**Files the learner creates or edits:** none in the repo. The plan lives in the learner's own notes.

**Reference:** current p15, after its 27 Nov pass. p15 no longer stores a reorder point. It stores the inputs (`p15-inventory-start-here/code/app/db/models.py:20-29`: `avg_daily_demand`, `lead_time_days`, `safety_stock`) and computes the point in `p15-inventory-start-here/code/app/agent/reorder.py:26-39` (`calculate`, the same formulas as this package). `code/app/agent/tools.py:82-104` (`draft_reorder`) calls it at `:90`. Decision: `p16-inventory-understand-system/docs/DESIGN.md:121` (D6). Open question: `docs/DESIGN.md` section 12, item 1. Migrations: p15 DESIGN open question 5 (Alembic).

**Concepts to look up:** change planning, blast radius, tests as the contract, when a change needs an ADR.

**Concept questions before coding:**
1. Which p15 code already does the reorder point, and who calls it?
   <details><summary>Answer key (tutor only)</summary>

   `calculate` in `app/agent/reorder.py` (line 26). `check_stock` and `draft_reorder` in `tools.py` call it. So the question is which copy the tools use, not whether to add the maths.
   </details>

2. Which inputs does the maths need that p15 does not store?
   <details><summary>Answer key (tutor only)</summary>

   None of the reorder-point inputs: p15 stores demand, lead time and safety stock (`models.py:27-29`). Sigma (for safety stock) and the order and holding costs (for EOQ) are not stored, and EOQ is not used by p15 yet. The site decision needs the current stock, which p15 has as a ledger sum, not a column.
   </details>

3. Why is this a design change and not a refactor?
   <details><summary>Answer key (tutor only)</summary>

   Two copies of the formulas would drift apart unless one is named the source of truth. Choosing the source, and the tests that keep the copies equal, is a design decision with an ADR (`docs/DESIGN.md` section 12, item 1).
   </details>

**Pseudocode:**
1. List the p15 lines that call the maths: `tools.py:87-90` (`check_stock` and `draft_reorder` through `reorder.calculate`), and the `calculate` body at `reorder.py:26-39`.
2. Compare the two copies on the same inputs: SKU001 to SKU003 from the site, and the zero-demand case. Write each result in your notes.
3. Name the source of truth (`docs/DESIGN.md` section 12, item 1), and why. Name the migration step if any: p15 stores the inputs already, and it runs `create_all`, not Alembic (p15 DESIGN open question 5).
4. Write the test plan: a cross-check test that runs both copies on the same inputs, and the p15 draft tests that would need a change, if any.
5. State why p15 is unchanged in this project (`docs/DESIGN.md:121`, D6).

**Learner writes:**
- [ ] a one-page note with the lines, the two results, the source-of-truth choice, the test plan and the reason p15 is unchanged

**Review checklist (tutor):**
1. The plan names `tools.py:87-90` and `reorder.py:26-39`, and `models.py:27-29` for the stored inputs.
2. It records what still differs: days rounding (p15 rounds to one decimal, this package keeps the exact value) and float input (p15's `calculate_reorder` tool accepts a float demand, this package refuses it). Both refuse zero demand since 28 Nov.
3. It explains that p15 stays unchanged here (`docs/DESIGN.md:121`).
4. It names one cross-check test and says which copy is the source of truth.
5. It mentions `create_all` or Alembic (p15 DESIGN open question 5).

**Common mistakes:**
- Planning edits to `reorder/maths.py` as the wire-in. Spot: the plan changes this project, not p15.
- Saying p15 stores a reorder point. Spot: p15 computes it (`reorder.py:26-39`, p15 DESIGN D14).
- No line numbers. Spot: "the draft function".

**Verify:** open each named line in p15. Each one matches the description.

**Known reference issues:** the two copies differ on the rounding of days and on float input at p15's tool edge. Both refuse zero demand since 28 Nov (`code/README.md`, Still open; `docs/DESIGN.md` section 12, item 5). Pick one source of truth before any wire-in (`docs/DESIGN.md` section 12, item 1).

**Recall questions after the stage:**
1. Which p15 line computes the reorder point, and which tool calls it?
2. Why not change p15 in this project?
3. What does a wire-in need before code?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: `reorder.py:26-39` (`calculate`), called by `draft_reorder` at `tools.py:90`.
2. Points: `docs/DESIGN.md:121` (D6).
3. Points: a data design and an ADR.
</details>

**Done when:** the plan names the lines and the missing inputs.

### Stage 7.2: Retro

**Goal:** a short retro that answers the four questions with a number from the learner's own checks, and a critique of each answer.

**Files the learner creates or edits:** the learner's own retro notes.

**Reference:** `p16-inventory-understand-system/docs/PHASES.md:18-23` (retro questions); `docs/DESIGN.md` section 13 (interview questions and hints). Numbers: `code/reorder/maths.py:15-95` (the formulas: 80, 20, 142), `code/reorder/decision.py:26-64` (the decision), `code/tests/test_reorder_maths.py:25`, `:31`, `:37` (80, 20, 142); `code/tests/test_site_decision.py:19`, `:37`, `:46` (1.0, 28.0, 1.25).

**Concepts to look up:** critique, trade-off, separating measured numbers from hand-checked numbers.

**Concept questions before coding:**
1. What is the difference between an answer and a critique?
   <details><summary>Answer key (tutor only)</summary>

   The answer states the position. The critique names what it misses (`docs/PHASES.md:18`).
   </details>

2. Why label each number as test-run or paper?
   <details><summary>Answer key (tutor only)</summary>

   So a reader knows what was executed and what was calculated (`AGENTS.md`, Evidence Ledger).
   </details>

3. Which question would an interviewer push hardest?
   <details><summary>Answer key (tutor only)</summary>

   The EOQ assumption and the proof of no write path (`docs/DESIGN.md` section 13, questions 3 and 4).
   </details>

**Pseudocode:**
1. Write the four answers to the questions in `docs/PHASES.md:20-23`.
2. Give each answer one number from a test or a hand check.
3. Write one critique line for each answer.
4. Mark each claim as run, or read statically.

**Learner writes:**
- [ ] four answers, four critiques, and an Evidence Ledger line

**Review checklist (tutor):**
1. Q1 covers rounding up and holding cost (`docs/PHASES.md:20`; `docs/DESIGN.md` section 13, question 1).
2. Q2 covers error values and who reads them (`docs/PHASES.md:21`).
3. Q3 names the first input to change for seasonal demand (`docs/PHASES.md:22`).
4. Q4 picks one of the three options and gives a reason (`docs/PHASES.md:23`).
5. Each answer has a critique and an Evidence Ledger line.

**Common mistakes:**
- An answer with no number. Spot: the claim cannot be checked.
- "All tests pass" with no run. Spot: the ledger says Read statically.
- Q4 without a reason. Spot: an option chosen without a trade-off.

**Verify:** `pytest -q` shows `24 passed`, or `27 passed` if Stage 4.2 is done. The retro has four answers and four critiques.

**Known reference issues:** the reference was never run. Anything the learner did not run must say so (`code/README.md`, Still open).

**Recall questions after the stage:**
1. Which answer names the seasonal input?
2. What does the Evidence Ledger add?
3. What makes a critique useful?
<details><summary>Answer key (tutor only)</summary>

Check each point against the learner's answer.
1. Points: demand D.
2. Points: separates run from read.
3. Points: it names a gap.
</details>

**Done when:** the retro has four answers and four critiques.

### Phase 7 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the test count), *Read statically* (the plan against p15 lines) and *Untested* (the wire-in, which was never built).
- **Senior interview questions:**
  1. Why keep the wire-in out of this project?
     <details><summary>Answer hint</summary>

     p15 is the deployed app and changes need their own tests and images. Reference: `docs/DESIGN.md:121`.
     </details>
  2. What would a stored demand column risk?
     <details><summary>Answer hint</summary>

     Drift from the real sales history, the same risk the stock ledger avoids. Reference: p15 `docs/DESIGN.md` D4 (the ledger sum) and D14 (computed, not stored).
     </details>
  3. How would you version the rounding rule if the business changes it?
     <details><summary>Answer hint</summary>

     A new ADR, and tests that pin the old and new values side by side. Reference: `docs/adr/ADR-001-round-up-reorder-quantities.md`.
     </details>
  4. What would make you stop trusting these formulas?
     <details><summary>Answer hint</summary>

     No measured stockouts to check them against. Reference: `docs/DESIGN.md` section 12, item 3.
     </details>

