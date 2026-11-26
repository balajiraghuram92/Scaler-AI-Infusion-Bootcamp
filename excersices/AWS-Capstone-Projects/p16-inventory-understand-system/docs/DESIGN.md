# p16: Understand the system before you deploy it (system design)

**Status:** designed and written, not run. Course: "Understand the system before you deploy it". Cloud target is Azure, per `TRIP_BUDDY_HANDOFF.md`.
**Architecture:** not repeated here. Read [p15's DESIGN](../../p15-inventory-start-here/docs/DESIGN.md) first. This project covers two things: the reorder maths in `code/reorder/maths.py`, and a tour of p15's code in [`TOUR.md`](TOUR.md).

## 1. Problem framing

Before you deploy an app, you need to know what each file does and what one request really passes through. Separately, the warehouse team needs three numbers computed the same way every time: the reorder point, the safety stock and the economic order quantity. This project does both, as a tour and as tested pure Python.

A good result: every file in p15 has a one-line job. One request can be traced from the browser to the database and back. The three formulas return the worked numbers in their docstrings, and bad input comes back as an error value.

Who asks: the learner, before p17 and p18 deploy the app.

## 2. Requirements

**Functional**
- R1. Reorder point from average daily demand, lead time and safety stock.
- R2. Safety stock from a service factor z, the standard deviation of daily demand and lead time.
- R3. Economic order quantity from annual demand, order cost and holding cost.
- R4. Every unit result rounds up to a whole unit.
- R5. Bad input (negative, float, NaN, zero where a divisor is needed) returns an error value. Nothing raises.
- R6. Every worked example in a docstring appears as a test with the same numbers.
- R7. `TOUR.md` lists one line per p15 app file and traces one request across every layer.

**Non-functional**
- N1. Pure: no database, no network, no LLM. Each call runs in well under 1 ms.
- N2. Money-like values use `Decimal`. No floats enter the maths.
- N3. Offline pytest only. Run time under 2 seconds.
- N4. No cost: nothing is billed.
- N5. Every function is covered by at least one test, including each error branch.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| Money in `Decimal`, quantized | `Decimal` for all inputs and results | reused |
| Offline pytest rule | Same rule, no fakes needed | reused |
| Reorder maths | Does not exist in Trip Buddy | new here |
| Code tour | Trip Buddy has no tour | new here |

### Course (AWS) to Azure mapping (the parts this project touches)

| Course part (AWS) | Here (Azure) | Where |
|---|---|---|
| ECS Fargate and ALB | Container Apps with built-in ingress | p15 DESIGN section 3 and ADR-003 |
| EFS with a SQLite file | PostgreSQL Flexible Server | p15 ADR-001 |
| CloudWatch Logs | Log Analytics | p17 phase 4 |

The full mapping is in [p15's DESIGN](../../p15-inventory-start-here/docs/DESIGN.md#course-aws-to-azure-mapping).

**p15 decisions this tour relies on (review pass, 26 Nov 2026):**
- PostgreSQL instead of SQLite: [p15 ADR-001](../../p15-inventory-start-here/docs/adr/ADR-001-sqlite-efs-to-postgresql.md). Tour step 8 depends on it.
- Draft-only reorder, no write tool: [p15 ADR-002](../../p15-inventory-start-here/docs/adr/ADR-002-draft-only-reorder.md). Tour steps 7 and 10 depend on it.
- Shared `X-API-Key` header: [p15 ADR-004](../../p15-inventory-start-here/docs/adr/ADR-004-shared-api-key-header.md). Tour steps 2 and 3 depend on it.

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Rounding | Nearest, floor | Ceiling for every unit result | Errs toward holding stock. ADR-001 |
| D2 | Number type | `float` | `Decimal` | Exact at the input precision |
| D3 | Errors | Raise exceptions | `Result(value, error)` | A tool or an agent can report the error. Nothing crashes |
| D4 | Safety stock input | Empirical quantile of history | z-score formula | Matches the textbook formula the learner will see in interviews. Quantiles are a later refinement |
| D5 | EOQ rounding | Round to a supplier pack size | Ceiling to a whole unit | Pack sizes need supplier data we do not have |
| D6 | Where it lives | Inside p15 | A separate pure package | p15 stays unchanged. Wiring in is a later phase |

## 5. Architecture

```mermaid
flowchart LR
  tour[TOUR.md: files and one request] -. describes .-> p15[p15 app: UI, API, agent, tools, DB]
  maths[reorder/maths.py: pure functions] -. future call from draft_reorder .-> p15
  tests[tests/test_reorder_maths.py] --> maths
```

**Components**
- `code/reorder/maths.py`: three public functions, one `Result` type, three private helpers (`_to_decimal`, `_prepare`, `_round_up`). Review pass: the old text said two helpers.
- `code/tests/test_reorder_maths.py`: 14 tests. Three are worked examples. Eleven cover edge cases and error values. Review pass: one non-numeric-text test was added (13 before), because N5 claims every error branch is tested.

Review pass, hand check (26 Nov 2026): the three worked examples were recomputed. ROP: 12 x 5 = 60, +20 = 80. SS: 1.65 x 4 = 6.6, x sqrt(9) = 3, so 19.8, ceiling 20. EOQ: 2 x 1200 x 50 / 6 = 20000, sqrt = 141.42..., ceiling 142. Every docstring and test value matches. No number needed changing.
- `docs/TOUR.md`: the map of p15 and one traced request.
- `docs/adr/ADR-001`: the rounding rule.
- Review pass: the TOUR (`docs/TOUR.md`) lists the p15 app files and the root files of p15's `code/` folder.

## 6. State and contracts

Each function takes plain values and returns `Result`:

```python
@dataclass(frozen=True)
class Result:
    value: Decimal | None = None
    error: str | None = None
    @property
    def ok(self) -> bool: ...
```

Input rules, applied in this order: must be a `Decimal` or `int` (not `bool` or `float`), must be finite, must be zero or more, and must be above zero for the named divisors (`order_cost`, `holding_cost_per_unit_year`).

## 7. Data and memory

None. The module keeps no state and reads no files. Inputs come in as arguments. p15 owns all data.

## 8. Security and isolation

- The maths has no input that reaches a shell, SQL or a model. The only risk is a wrong number, which the tests guard.
- Error text names the input. Only the non-numeric branch echoes the bad value (with `repr`). Review pass: the old text said every error echoes the value, which was wrong. It is safe to show to a model or a user because it contains no secret.
- Nothing is written. The module cannot change stock or create an order.

## 9. Failure modes

| Failure | What happens | Handling | Test that proves it |
|---|---|---|---|
| Negative demand | `Result(error=...)` | Name in the message | `test_negative_demand_returns_an_error_value_not_an_exception` |
| Negative lead time | `Result(error=...)` | Name in the message | `test_negative_lead_time_is_an_error_value` |
| Float passed | `Result(error=...)` with "not float" | Refused on purpose | `test_float_input_is_refused` |
| NaN passed | `Result(error=...)` with "finite" | Checked before comparison | `test_nan_input_is_refused` |
| Non-numeric text, for example "twelve" | `Result(error=...)` with "must be a number" | Checked in `_to_decimal`. Review pass: this row was missing | `test_non_numeric_text_is_refused` |
| Zero holding cost (division) | `Result(error=...)` | Checked before dividing | `test_zero_holding_cost_is_refused` |
| Zero order cost | `Result(error=...)` | Checked before the square root | `test_zero_order_cost_is_refused` |
| Zero demand | Value 0, not an error | Valid input | `test_zero_demand_gives_zero_eoq` and the reorder-point test |
| Value rounds the wrong way | Result one unit too low | Ceiling everywhere | `test_rounds_up_not_to_nearest` |
| Very large input | Decimal precision is 28 digits by default | Fine for unit counts. Note it, do not change it | Not tested. Add a case if you use money-scale values |

## 10. Evaluation plan

- Offline pytest: 14 tests (13 before the review pass). The worked examples prove the formulas. The edge cases prove the error values.
- Hand check: you recompute the three worked examples on paper, then compare with the test output. A mismatch means the docstring or the code is wrong.
- No live eval: nothing here calls a model.

## 11. Cost and latency budget

- Cost: zero. No model, no cloud, no network.
- Latency: sub-millisecond per call. The tour's latency estimate comes from p15, not from this module.

## 12. Open questions

1. Should `draft_reorder` in p15 call `reorder_point` and `economic_order_quantity` instead of reading a stored reorder point? That is a real design change with its own tests and an ADR.
2. Supplier pack sizes: round EOQ to a multiple of the pack size. Where does the pack size live: the products table or the supplier?
3. Demand variation: replace the z-score with the empirical quantile of daily sales once there is history.

## 13. Four senior interview questions

1. **Why round up to a whole unit, and what is the cost of that choice?**
   Hint: an under-order means a stockout, which costs sales. An over-order costs holding money. Rounding up biases toward a small, known holding cost.
2. **Why is a bad input an error value rather than an exception here?**
   Hint: the caller may be an agent. An error value is data the agent can report. An exception ends the run, and a float slipping through can create a number that looks right and is not.
3. **EOQ assumes constant demand and a fixed order cost. Which assumption breaks first in a real warehouse?**
   Hint: seasonal demand and volume discounts. Name the one you would test first and how you would test it.
4. **Your tour says p15 has no write path. How would you prove that, not just assert it?**
   Hint: list the tools the model is given (a test can read that list), and check for any module that imports a write method. Then a live eval checks behaviour.
