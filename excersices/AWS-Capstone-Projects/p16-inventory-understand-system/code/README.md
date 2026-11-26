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
