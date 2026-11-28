# Understand the system (p16): code

Pure reorder maths for the inventory app in p15, plus the tour in `docs/TOUR.md`. No database, no LLM, no network.

**Status:** written, not run. Fix pass of 27 Nov 2026 read statically, nothing run.

## Layout

```
code/
  reorder/common.py                Result, input rules (_prepare), unit rounding (_round_up)
  reorder/maths.py                 reorder_point, safety_stock, economic_order_quantity
  reorder/decision.py              Decision, reorder_decision (the site's decision)
  tests/test_reorder_maths.py      worked examples from the docstrings, edge cases, strict input, rounding, and the 150-line guard (22 tests)
  tests/test_site_decision.py      the site's SKU001, SKU002, SKU003 numbers, plus edge cases and strict input (11 tests)
  requirements.txt  pytest.ini  .env.example
```

## Run the offline tests

```bash
cd code
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

## Use it from Python

```python
from decimal import Decimal
from reorder.decision import reorder_decision
from reorder.maths import economic_order_quantity, reorder_point, safety_stock

result = reorder_point(12, 5, 20)
if result.ok:
    print(result.value)      # 80
else:
    print(result.error)

site = reorder_decision(40, 8, 5, 15)   # the site's SKU002: stock 40, 8 a day, 5 days, safety 15
if site.ok:
    print(site.value.reorder_now, site.value.quantity)   # True 55
```

Every function returns `Result(value, error)`. Check `.ok` first. Floats, bools and numeric strings are refused (strict, decided 28 Nov), so pass a `Decimal` or an `int`, for example `12` and not `"12"`.

## Review pass (26 Nov 2026, read statically, nothing run)

- Added `test_non_numeric_text_is_refused`. The suite now has 14 tests.
- Worked examples (ROP 80, safety stock 20, EOQ 142) rechecked by hand against the docstrings and tests. No number was wrong.
- DESIGN section 5 said two private helpers. There are three (`_round_up` was missing). Fixed.
- ADR-001: the claim that every rounding test distinguishes nearest from ceiling was false for the safety-stock example. Corrected.
- TOUR: added Part 1b for the root files of p15's `code/` folder. Corrected the TLS claim in step 8.
- PHASES: Phase 5 marked (extra). Counts updated.
- DESIGN section 3 now links p15 ADR-001, ADR-002 and ADR-004.
- Open: nothing run. The tests and links are read-checked only.

## Fix pass (27 Nov 2026, read statically, nothing run)

- DESIGN section 0: scope table for every item on the site page (45 rows: 12 covered, 16 added, 17 out of scope, each with a reason).
- `reorder/maths.py`: added `Decision` and `reorder_decision` for the site's reorder decision, quantity and days left. The validation and rounding rules are the same as the other functions.
- `tests/test_site_decision.py` (new, 9 tests): SKU001 (1.0 day left), SKU002 (quantity 55), SKU003 (28.0 days), the inline 50 / 8 / 5 example (1.25 days exact), and edge cases. The site tests moved out of `test_reorder_maths.py`, so the Phase 1 to 4 file no longer imports a later function and collects on its own.
- `tests/test_reorder_maths.py`: unchanged apart from the removed site tests. Line numbers of the 14 tests are unchanged.
- `docs/adr/ADR-002`: the site's AWS and OpenAI stack is read as a map to Azure and Claude.
- `docs/TOUR.md`: Part 3 (each site AWS service to its Azure equivalent, with concept notes) and Part 4 (the site's 8 check questions, answers inside `<details>`).
- `docs/PHASES.md`: Phase 5 (site decision) added. Old Phases 5 and 6 are now 6 and 7. Total about 15 hours.
- `docs/STAGES.md`: stages renumbered, recall points moved inside `<details>`, Phase 5 stages added, line references rechecked.
- `docs/DESIGN.md`: link to `TRIP_BUDDY_HANDOFF.md` at the repo root fixed. Decisions D7 and D8, requirements R8 and R9 added.
- Open: `reorder/maths.py` is about 190 lines, above the 150-line guide. Split it into `reorder/decision.py` when it grows (DESIGN D8).

## Verify on first install

1. `cd code && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. `pytest -q`: expect 24 passed (15 in `test_reorder_maths.py`, 9 in `test_site_decision.py`).
3. `pytest -q tests/test_site_decision.py`: expect 9 passed.
4. Hand check on paper: SKU001 gives 1.0 day left, SKU003 gives 28.0 days, and the inline example gives 1.25 days (the site shows "about 1.2").
5. Open each link in `docs/TOUR.md` and `docs/DESIGN.md` in your editor. Each one must open.

## Closed in the 27 Nov open-items pass

Read statically and offline-tested, not run. Each line names the change and the test that would fail without it.

- **Module size**: `reorder/maths.py` (188 lines) is split into `common.py` (Result, input rules, rounding), `maths.py` (the three formulas) and `decision.py` (the site decision). Test: `test_reorder_maths.py::test_each_reorder_module_is_under_the_150_line_guide` (fails on the old file, and fails if a module passes 150 lines). `test_site_decision.py` now imports from `reorder.decision`.
- **Zero-demand error**: stated as a choice in DESIGN section 12, item 4, with the alternatives and the reasons. The behaviour is unchanged. Test: `test_site_decision.py::test_zero_demand_is_refused_whatever_the_stock_level`.
- **TOUR Part 1**: added `app/agent/reorder.py`, `app/db/retention.py` and the `scripts/` folder of p15. Corrected the tool count (four), the `chat_log` table, the repository and session descriptions, and the routes in `api.py` and `ui.py`.
- **TOUR Part 2**: four bound tools, the 13-step limit (`RECURSION_LIMIT`), TLS enforced in `make_engine`, and the one write on the path (`chat_log`).
- **TOUR Part 3**: Cloud Map row (p15 uses external ingress, not internal), EFS row (Azure Files is not used), SSM row (Key Vault), CloudFormation row (p17 Azure CLI scripts, no template), and the concept note now points to the `@tool` wrappers in `graph.py`.
- **DESIGN**: scope row 26 (all four routes in p15), D8 (the split), section 12 item 4 (the zero-demand choice), and test counts (24).

## Still open (needs a live run or a decision)

- Nothing in this folder has been run.
- The site's display rounding ("about 1.2 days") is UI. It is not built here.
- The site's tool reply text ("Reorder point: 90.0 units ...") belongs to p15's tool layer. Not built here.
- Wiring `reorder_decision` into p15's `draft_reorder` is the Phase 7 plan only. p15 is not edited.
- Whether p15's `reorder.py` matches `reorder/decision.py` on every case is not checked. Two copies of the same formulas exist (p15's `app/agent/reorder.py` and this package), and they differ: p15 refuses a demand of zero (`avg_daily_demand must be greater than zero`), while this package returns a reorder point of 0. p15 also rounds days to one decimal place, and this package keeps them exact. A live or cross-check test is needed before one replaces the other (DESIGN section 12, item 1).

## Closed in the 28 Nov build pass

Run with pytest: 24 passed (the same 24 tests; two of them now expect a refusal, not a zero). Each line names the change and the test that fails without it.

- **Zero demand refused, as in p15** (owner decision, 28 Nov 2026; DESIGN section 12, items 1 and 4). `reorder_point` and `reorder_decision` pass `positive={"avg_daily_demand"}` to `_prepare`, so a demand of zero gives `Result(error="avg_daily_demand must be above zero")` at every stock level. Tests: `test_reorder_maths.py::test_zero_demand_is_refused_like_p15` (replaces the old "zero demand gives zero reorder point" test), `test_site_decision.py::test_zero_demand_is_refused_whatever_the_stock_level` (replaces the 27 Nov "error only above the ROP" test). EOQ still gives 0 for zero demand, because EOQ is not in p15.
- **Mirror stated in code**: the docstrings of `reorder_point` and `reorder_decision` name p15's rule as the source of truth.
- **Stage 1.3** in `docs/STAGES.md` teaches the change, with line numbers read after this pass.

## Still open after the 28 Nov build pass

- **Days rounding** (DESIGN section 12, item 1): p15 rounds days to one decimal place (half to even, so 1.25 gives 1.2). This package keeps the exact value (1.25). The owner's decision named only zero demand, so this is not changed. A decision is needed, and then the test `test_site_inline_example_gives_1_25_days_exact` would change.
- **No cross-check test with p15**: the two copies share no test. A cross-check needs p15's numbers to be copied into this package's tests or run from p15, and that is a design choice.
- **Nothing has been run on a live database or in p15.** The verify list above is unchanged.
