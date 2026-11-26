# Understand the system (p16): code

Pure reorder maths for the inventory app in p15, plus the tour in `docs/TOUR.md`. No database, no LLM, no network.

**Status:** written, not run.

## Layout

```
code/
  reorder/maths.py                 reorder_point, safety_stock, economic_order_quantity
  tests/test_reorder_maths.py      worked examples from the docstrings, plus edge cases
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
from reorder.maths import economic_order_quantity, reorder_point, safety_stock

result = reorder_point(12, 5, 20)
if result.ok:
    print(result.value)      # 80
else:
    print(result.error)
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
