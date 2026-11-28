# p16: Understand the system before you deploy it (system design)

**Status:** designed and written, not run. Build pass 28 Nov 2026: zero demand refused to match p15 (section 12, items 1 and 4), with tests. Fix pass 27 Nov 2026: scope table added (section 0), site decision maths added (Phase 5). Open-items pass 27 Nov 2026 (read statically): the reorder package split into three modules under 150 lines, the zero-demand choice stated (section 12, item 4), TOUR Part 1 and Part 3 re-checked against p15's code. Course: "Understand the system before you deploy it". Cloud target is Azure, per [`TRIP_BUDDY_HANDOFF.md`](../../../../TRIP_BUDDY_HANDOFF.md).
**Architecture:** not repeated here. Read [p15's DESIGN](../../p15-inventory-start-here/docs/DESIGN.md) first. This project covers three things: the reorder maths in `code/reorder/maths.py` (including the site's decision, quantity and days-left formulas), a tour of p15's code in [`TOUR.md`](TOUR.md), and the site's AWS-to-Azure mapping (TOUR Part 3).

## 0. Scope from the site page

Source: the full "Understand the system before you deploy it" page (Project 16, part 1 of 3, Nov 2026). Status: **Covered** means this project already had it. **Added** means the fix pass of 27 Nov 2026 added it. **Out of scope** means we do not build it, with the reason. Out of scope is allowed only for UI, paid services we cannot fake, and learner decisions in `AGENTS.md`. The Azure and OpenAI-to-Claude swaps are recorded in [ADR-002](adr/ADR-002-azure-and-claude-instead-of-aws-and-openai.md).

| # | Site section and item | Where we cover it | Status |
|---|---|---|---|
| 1 | Learning outcome: explain every box in the architecture and why it is there | TOUR Part 1 (every p15 file), Part 2 (one request), Part 3 (each site service to its Azure equivalent) | Added (Part 3) |
| 2 | Time (75 minutes) and prerequisites (Python, HTTP) | Reading time, not a deliverable. PHASES.md gives the build time | Out of scope (reading time) |
| 3 | Problem: the stock-out and overstock trade-off, and the reorder point rule | Phase 1 `reorder_point`; Phase 5 `reorder_decision` | Covered |
| 4 | Real-world examples: quick-commerce, supermarket replenishment, Amazon restock | Prose examples | Out of scope (prose) |
| 5 | Sample data: SKU001 Widget A, SKU002 Widget B, SKU003 Gadget X (stock, sales per day, supplier days, safety cushion) | The numbers are the fixtures of `code/tests/test_site_decision.py`. The database rows are p15's seed (`app/db/seed.py`) | Added (tests) |
| 6 | Three chat conversations: "Should I reorder SKU001?", "How much for SKU002?", and the inline 50 / 8 / 5 question | Numbers: `test_site_sku001_*`, `test_site_sku002_*`, `test_site_inline_example_*`. The reply wording comes from a language model and varies, so it is not tested | Added (numbers) |
| 7 | Screen layout: product lookup panel and chat box | UI | Out of scope (UI) |
| 8 | Four parts: frontend (Gradio, port 7860), backend (FastAPI, port 8000), agent (LangChain), database (SQLite) | TOUR Part 1 (files) and Part 3 (site part to p15 part) | Covered |
| 9 | Restaurant analogy for the four parts | Teaching prose | Out of scope (prose) |
| 10 | Why split frontend from backend: security, replaceable front doors, independent sizing | TOUR Part 3, concept note | Added |
| 11 | Tool calling: the model asks for a tool, our code runs it, the result goes back | TOUR Part 2 steps 5 to 10 | Covered |
| 12 | Agent loop: question, model, tool, final answer. Three OpenAI calls for one question | TOUR Part 2 steps 5 to 11, with the p15 call count | Covered |
| 13 | Round-by-round table for SKU001 (lookup, calculator, final answer) | Numbers: Phase 5 tests. The tool names differ: p15 uses `low_stock_items` and `draft_reorder` | Added (numbers) |
| 14 | The `@tool` docstring is part of the prompt | TOUR Part 3, concept note | Added |
| 15 | Four guard rails: temperature 0, max iterations 6, timeout 45 s with 2 retries, model name from an environment variable | p15's `code/app/core/llminfo.py` (Claude, not OpenAI). The OpenAI values are not ours to match | Out of scope (provider settings, ADR-002) |
| 16 | Stateless backend: the client sends the whole history each time | TOUR Part 3, concept note | Added |
| 17 | Reorder point = demand x lead time + safety stock, rounded up | `reorder_point` (Phase 1), tests in `test_reorder_maths.py` | Covered |
| 18 | Should I reorder? Yes when stock is at or below the reorder point | `Decision.reorder_now` (Phase 5) | Added |
| 19 | Quantity = reorder point + demand x lead time - stock | `Decision.quantity`, rounded up per ADR-001 (Phase 5) | Added |
| 20 | Days left = (stock - reorder point) / demand when no order is needed | `Decision.days_left`, exact value (Phase 5). The site rounds for display ("about 1.2"); display is UI | Added |
| 21 | Worked table: SKU001 reorder point 90, 1.0 day; SKU002 55, quantity 55; SKU003 60, 28.0 days | `code/tests/test_site_decision.py`: `test_site_sku001_*`, `test_site_sku002_*`, `test_site_sku003_*` | Added |
| 22 | "Try the calculator tool yourself" widget and the tool's text reply | Interactive widget: UI. The text reply belongs to the tool layer, and p15's tools return dicts | Out of scope (UI) |
| 23 | Teaching tip: find inputs where the answer looks wrong (long lead time, short lead time) and name the real events the formula misses | Phase 5, Stage 5.2 exercise | Added |
| 24 | "Be honest with learners": forecasting, seasonality, minimum order quantities, economic order quantity, many warehouses | Open questions in section 12 cover quantiles, pack sizes and demand. Forecasting is a later project | Covered (open questions) |
| 25 | Code tour file tree: backend, frontend, schema, compose, infra, workflows | TOUR Part 1 and 1b for p15's files | Covered (p15 files) |
| 26 | Backend's four doors: GET /health, POST /chat, GET /inventory/SKU001, POST /inventory; 403 and 502 errors | All four routes are in p15's `api.py` (POST /inventory added in p15's 27 Nov pass). TOUR Part 1 and Part 2 describe them. The 403 and 502 differences are in p15 DESIGN section 0 (401 and a generic 500) | Covered (all four doors) |
| 27 | Settings table (OPENAI_API_KEY, API_KEY, OPENAI_MODEL, DB_PATH, BACKEND_URL) and the rule that `.env` is never committed | TOUR Part 1b (`.env.example`, `.dockerignore`). The variable names are p15's and differ | Covered |
| 28 | Why containers; the "works on my machine" problem | p17 (deploy by hand) | Out of scope (p17) |
| 29 | The eight needs and their AWS services (ECR, Fargate, VPC, ALB, Cloud Map, EFS, SSM, CloudWatch), plus IAM and CloudFormation | TOUR Part 3 mapping table | Added (mapping) |
| 30 | AWS building blocks one by one: regions and AZs, VPC and subnets, internet gateway and route table, security groups, ECR, ECS and Fargate, ALB, Cloud Map, EFS and access point, SSM, IAM roles, CloudWatch, CloudFormation | TOUR Part 3, one row each, to the Azure equivalent. Building them is p17 and p18 | Added (mapping) |
| 31 | CIDR arithmetic: 10.0.0.0/16 gives 65,536 addresses, /24 gives 256, AWS reserves 5 per subnet | AWS VPC sizing. Azure network sizing is p17's | Out of scope (AWS networking) |
| 32 | Architecture diagram with the request path | TOUR Part 2 (the path, in text) | Covered (text) |
| 33 | Seven design decisions: public subnets without NAT, SQLite on EFS, one stack per version, backend without a public door, health check in Python, linux/amd64 images, HTTP only | Backend without a public door: TOUR Part 2 step 3 and p15 ADR-004. SQLite versus a database server: p15 ADR-001. The other four are deploy topology (p17) | Covered (two decisions) |
| 34 | Azure to AWS: what changed, and four differences that are not just names | The reverse direction. We keep Azure. The provider swap (one line of LangChain) is ADR-002 | Out of scope (reverse direction) |
| 35 | Security layers table: public entrance, staff-only doors, boarding-pass key, safe, ID cards, sealed luggage, CCTV | TOUR Part 3 maps each row to p15 or p17. The key check is TOUR Part 2 step 3 | Added (mapping) |
| 36 | The gap: the chat page has no login, and every question spends money | Named as a risk in section 8. A login is p15 or p17 scope | Out of scope (p15 and p17) |
| 37 | Read-only tools limit prompt-injection damage; write tools need confirmation | Section 8, and the closing note in TOUR Part 2 | Covered |
| 38 | Cost meters table (Fargate, load balancer, public IPs, DNS, EFS, OpenAI) and the rate x time rule | AWS list prices. Our stack is Azure. p15 DESIGN section 11 has the cost budget | Out of scope (AWS prices) |
| 39 | Worked cost examples: backend 3 days $3.55, frontend 3 days $1.78, $0.0005 per question, 1,000 questions about 50 cents | Same reason as row 38. The learner redoes the arithmetic with Azure prices | Out of scope (AWS prices) |
| 40 | Cost calculator with sliders | UI | Out of scope (UI) |
| 41 | Three ways to stop paying (stop tasks, delete the stack, budget alert) | p17 (teardown and budgets) | Out of scope (p17) |
| 42 | Demo-to-production table (8 rows: HTTPS, login, private subnets, RDS, scaling, CI/CD, observability, session IDs) | Each row is a p15 open item or p17 and p18 work. Named in section 12 | Out of scope (p15, p17, p18) |
| 43 | Where the same pattern shows up (5 example products) | Prose examples | Out of scope (prose) |
| 44 | Check your understanding: 8 questions with answers | TOUR Part 4 (8 questions, answers inside details) | Added |
| 45 | Glossary (about 50 terms) | Reference list. Each term is defined where a stage uses it | Out of scope (reference) |

**Count (fix pass):** 45 rows. Covered 12, Added 16, Out of scope 17. Counts are by the leading word in the Status column.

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
- R5. Bad input (negative, float, bool, numeric text such as "12", NaN, zero where a divisor is needed) returns an error value. Nothing raises. Strict: only a real `int` or `Decimal` is a number (decided 28 Nov).
- R6. Every worked example in a docstring appears as a test with the same numbers.
- R7. `TOUR.md` lists one line per p15 app file and traces one request across every layer.
- R8. `reorder_decision` returns whether to reorder, the reorder point, the quantity and the days left, with the site's three worked SKUs as tests.
- R9. `TOUR.md` Part 3 maps each AWS service on the site to its Azure equivalent. Part 4 holds the site's eight check-your-understanding questions, with answers hidden.

**Non-functional**
- N1. Pure: no database, no network, no LLM. Each call runs in well under 1 ms.
- N2. Money-like values use `Decimal`. No floats enter the maths.
- N3. Offline pytest only. Run time under 2 seconds.
- N4. No cost: nothing is billed.
- N5. Every public function is covered by at least one test, including each error branch and the site's three worked SKUs.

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
| D7 | Days left | Rounded to 1 decimal place | Exact `Decimal` | The site shows "about 1.2" for 1.25. The number stays exact and the display rounds, so an agent can format it either way |
| D8 | Where the site decision lives | A new module | `reorder/decision.py`, with its own test file. The shared pieces moved to `reorder/common.py` | The first draft put it in `maths.py`, which reached 188 lines. The 27 Nov pass split the package into three modules, each under 150 lines. `test_each_reorder_module_is_under_the_150_line_guide` checks the counts |

## 5. Architecture

```mermaid
flowchart LR
  tour[TOUR.md: files and one request] -. describes .-> p15[p15 app: UI, API, agent, tools, DB]
  maths[reorder/maths.py: pure functions] -. future call from draft_reorder .-> p15
  tests[tests/test_reorder_maths.py] --> maths
```

**Components**
- `code/reorder/common.py` (27 Nov split): the `Result` type and the private helpers `_to_decimal`, `_prepare`, `_round_up`.
- `code/reorder/maths.py`: the three formula functions `reorder_point`, `safety_stock`, `economic_order_quantity`.
- `code/reorder/decision.py` (27 Nov split): the `Decision` type and `reorder_decision` (the site's decision).
- `code/tests/test_reorder_maths.py`: 15 tests. Three are worked examples. Eleven cover edge cases and error values. One is the 150-line guard (27 Nov). Review pass: one non-numeric-text test was added (13 before), because N5 claims every error branch is tested.
- Fix pass (27 Nov 2026): `Decision` and `reorder_decision` (the site's formulas) were added, then moved to `reorder/decision.py` in the open-items pass.
- `code/tests/test_site_decision.py`: 9 tests for `reorder_decision`, using the site's numbers. It is a separate file so the Phase 1 to 4 tests collect before Phase 5 exists.
- `code/tests/test_reorder_maths.py`: 14 tests, plus one line-count guard (15 in the file).

Review pass, hand check (26 Nov 2026): the three worked examples were recomputed. ROP: 12 x 5 = 60, +20 = 80. SS: 1.65 x 4 = 6.6, x sqrt(9) = 3, so 19.8, ceiling 20. EOQ: 2 x 1200 x 50 / 6 = 20000, sqrt = 141.42..., ceiling 142. Every docstring and test value matches. No number needed changing.
- `docs/TOUR.md`: the map of p15 and one traced request.
- `docs/adr/ADR-001`: the rounding rule.
- Review pass: the TOUR (`docs/TOUR.md`) lists the p15 app files and the root files of p15's `code/` folder.

## 6. State and contracts

Each function takes plain values and returns `Result`:

```python
@dataclass(frozen=True)  # reorder/common.py
class Result:
    value: Any = None  # a Decimal, or a Decision for reorder_decision
    error: str | None = None
    @property
    def ok(self) -> bool: ...
```

Input rules, applied in this order: must be a `Decimal` or an `int` (strict, decided 28 Nov: a numeric string such as `"12"`, a `float` and a `bool` are refused), must be finite, must be zero or more, and must be above zero for the named divisors (`avg_daily_demand` in the reorder point and the site decision, `order_cost` and `holding_cost_per_unit_year` in EOQ).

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
| Numeric text, for example "12" (strict, 28 Nov) | `Result(error=...)` with "must be a number, not text", and the message shows the value as `'12'` | Refused on purpose, even though `Decimal("12")` would work | `test_numeric_string_is_refused_strict_rule`, `test_numeric_string_for_lead_time_is_refused`, `test_numeric_string_current_stock_is_refused_strict_rule` |
| Bool, for example `True` (28 Nov) | `Result(error=...)` with "not bool" | Checked before the `int` branch, because bool is an int subclass | `test_bool_is_refused_even_though_it_is_an_int`, `test_bool_is_refused_for_eoq_input`, `test_bool_current_stock_is_refused` |
| Zero holding cost (division) | `Result(error=...)` | Checked before dividing | `test_zero_holding_cost_is_refused` |
| Zero order cost | `Result(error=...)` | Checked before the square root | `test_zero_order_cost_is_refused` |
| Zero demand in the reorder point and the site decision | `Result(error=...)` with "avg_daily_demand must be above zero" (decided 28 Nov, p15's rule) | `_prepare(..., positive=...)` in `maths.py` and `decision.py` | `test_zero_demand_is_refused_like_p15`, `test_zero_demand_is_refused_whatever_the_stock_level` |
| Zero demand in EOQ | Value 0, not an error. EOQ is not in p15, so p15's rule does not apply | Valid input | `test_zero_demand_gives_zero_eoq` |
| Value rounds the wrong way | Result one unit too low | Ceiling everywhere | `test_rounds_up_not_to_nearest` |
| Very large input | Decimal precision is 28 digits by default | Fine for unit counts. Note it, do not change it | Not tested. Add a case if you use money-scale values |
| Stock equal to the reorder point | Reorder now, with quantity = ROP + d x L - stock | `<=` on purpose, as the site says | `test_stock_equal_to_reorder_point_triggers_an_order` |
| Zero demand with stock above the reorder point | `Result(error=...)`: refused before any division (28 Nov) | `positive` set on `_prepare` | `test_zero_demand_is_refused_whatever_the_stock_level` |
| Negative current stock | `Result(error=...)` | Name in the message | `test_negative_current_stock_is_an_error_value` |
| Float current stock | `Result(error=...)` with "not float" | Refused, as for every input | `test_float_current_stock_is_refused` |

## 10. Evaluation plan

- Offline pytest: 22 tests in `test_reorder_maths.py` (formula, edge-case, strict-input and rounding tests, and the 150-line guard) and 11 in `test_site_decision.py`, 33 in total. The worked examples prove the formulas. The edge cases prove the error values. The site's three SKUs prove the decision numbers.
- Hand check: you recompute the three worked examples on paper, then compare with the test output. A mismatch means the docstring or the code is wrong.
- No live eval: nothing here calls a model.

## 11. Cost and latency budget

- Cost: zero. No model, no cloud, no network.
- Latency: sub-millisecond per call. The tour's latency estimate comes from p15, not from this module.

## 12. Open questions

1. **Decided 28 Nov 2026: reference default; learner may change.** p15's `app/agent/reorder.py` (its ADR-006) is the source of truth for the reorder maths. This package mirrors it on zero demand: a demand of zero is refused with an error value, in `reorder_point` and `reorder_decision` (`test_zero_demand_is_refused_like_p15`, `test_zero_demand_is_refused_whatever_the_stock_level`). **Still open:** the rounding of days. p15 rounds days to one decimal place (half to even, so 1.25 gives 1.2); this package keeps the exact value (1.25), and the site shows "about 1.2". No test compares the two copies yet. Choosing whether days are rounded, and adding cross-check tests with p15's numbers, is a design change with its own tests. Adding EOQ to `draft_reorder` is a further change, and it needs the order and holding costs, which p15 does not store.
2. Supplier pack sizes: round EOQ to a multiple of the pack size. Where does the pack size live: the products table or the supplier?
3. Demand variation: replace the z-score with the empirical quantile of daily sales once there is history.
4. **Decided 28 Nov 2026: reference default; learner may change (replaces the 27 Nov choice).** Zero demand is refused before any division, for every stock level, because p15 refuses it. The 27 Nov choice was an error value only when stock was above the reorder point, and a zero-demand case with stock at or below the reorder point returned a quantity. Both now return `Result(error="avg_daily_demand must be above zero")`. Reason: one rule in both packages, so an agent cannot get a reorder from p16 that p15 refuses. Tests: `test_zero_demand_is_refused_like_p15` (`tests/test_reorder_maths.py`), `test_zero_demand_is_refused_whatever_the_stock_level` (`tests/test_site_decision.py`). Zero demand in EOQ is still a value of 0, because EOQ does not exist in p15. Revisit both if a live caller needs a number for zero demand.
5. **Decided 28 Nov 2026: strict, numeric strings rejected (learner may change).** Only a real `int` or `Decimal` is a number. A numeric string such as `"5"` (from a CSV row, a form or an agent's JSON) returns `Result(error="<name> must be a number, not text ...")`, and `bool` is refused before the `int` branch. Reason: a string quantity that passes silently is a wrong number that looks right, and p15's reorder maths takes typed `int` and `Decimal` only. Tests: `test_numeric_string_is_refused_strict_rule`, `test_numeric_string_for_lead_time_is_refused`, `test_bool_is_refused_even_though_it_is_an_int`, `test_numeric_string_current_stock_is_refused_strict_rule` (`tests/test_reorder_maths.py`, `tests/test_site_decision.py`). Rounding is unchanged and matches p15 where p15 rounds units: quantities and ROP use `ROUND_CEILING` in both. Remaining differences with p15, not changed by this decision: (a) days left is exact in p16 (1.25) and rounded half-even to 1.2 in p15, which is item 1 above; (b) p15's `calculate_reorder` tool turns a float demand into `Decimal(str(x))`, so p15 accepts a float at its tool edge while p16 refuses floats. Decide whether p16 should accept floats through a converter at the tool edge, as p15 does, before any tool calls this package.

## 13. Four senior interview questions

1. **Why round up to a whole unit, and what is the cost of that choice?**
   Hint: an under-order means a stockout, which costs sales. An over-order costs holding money. Rounding up biases toward a small, known holding cost.
2. **Why is a bad input an error value rather than an exception here?**
   Hint: the caller may be an agent. An error value is data the agent can report. An exception ends the run, and a float slipping through can create a number that looks right and is not.
3. **EOQ assumes constant demand and a fixed order cost. Which assumption breaks first in a real warehouse?**
   Hint: seasonal demand and volume discounts. Name the one you would test first and how you would test it.
4. **Your tour says p15 has no write path. How would you prove that, not just assert it?**
   Hint: list the tools the model is given (a test can read that list), and check for any module that imports a write method. Then a live eval checks behaviour.
