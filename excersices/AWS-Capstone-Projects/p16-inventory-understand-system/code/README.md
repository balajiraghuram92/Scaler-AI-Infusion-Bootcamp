# Understand the system (p16): code

Pure reorder maths for the inventory app in p15, plus the tour in `docs/TOUR.md`. No database, no LLM, no network.

**Status:** written, not run. Fix pass of 27 Nov 2026 read statically, nothing run.

## Layout

```
code/
  reorder/maths.py                 reorder_point, safety_stock, economic_order_quantity, Decision, reorder_decision
  tests/test_reorder_maths.py      worked examples from the docstrings, plus edge cases (14 tests)
  tests/test_site_decision.py      the site's SKU001, SKU002, SKU003 numbers, plus edge cases (9 tests)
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
from reorder.maths import economic_order_quantity, reorder_decision, reorder_point, safety_stock

result = reorder_point(12, 5, 20)
if result.ok:
    print(result.value)      # 80
else:
    print(result.error)

site = reorder_decision(40, 8, 5, 15)   # the site's SKU002: stock 40, 8 a day, 5 days, safety 15
if site.ok:
    print(site.value.reorder_now, site.value.quantity)   # True 55
```

Every function returns `Result(value, error)`. Check `.ok` first. Floats are refused, so pass `Decimal` or `int`.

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
2. `pytest -q`: expect 23 passed (14 in `test_reorder_maths.py`, 9 in `test_site_decision.py`).
3. `pytest -q tests/test_site_decision.py`: expect 9 passed.
4. Hand check on paper: SKU001 gives 1.0 day left, SKU003 gives 28.0 days, and the inline example gives 1.25 days (the site shows "about 1.2").
5. Open each link in `docs/TOUR.md` and `docs/DESIGN.md` in your editor. Each one must open.

## Remaining open items

- Nothing in this folder has been run.
- The site's display rounding ("about 1.2 days") is UI. It is not built here.
- The site's tool reply text ("Reorder point: 90.0 units ...") belongs to p15's tool layer. Not built here.
- Wiring `reorder_decision` into p15's `draft_reorder` is the Phase 7 plan only. p15 is not edited.
- `reorder/maths.py` is above the 150-line guide. Split when it grows.
