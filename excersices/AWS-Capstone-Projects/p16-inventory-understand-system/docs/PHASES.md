# p16: Understand the system, build phases

Course build text: "A code tour of every file, and one request followed end to end." Phases 1 to 7 are **(extra)**: Trip Buddy has no reorder maths and no code tour. Phase 5 builds the site's own decision numbers (reorder or not, quantity, days left). The scope table that maps every site item to a phase is in [DESIGN.md section 0](DESIGN.md). Every phase ends with offline tests or a checked document.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| 0. Scaffold | `reorder/` package, `pytest.ini`, `requirements.txt`, `.env.example` | `pytest` runs and collects the tests in `test_reorder_maths.py` (15: the 14 formula and edge-case tests, and the 150-line guard). They fail until the functions exist | Package layout, pytest `pythonpath`, a project that needs no secrets | 1 h |
| 1. Reorder point **(extra)** | `reorder_point(d, L, SS)` with ceiling rounding and the docstring worked example | `test_reorder_point_worked_example` and `test_zero_demand_is_refused_like_p15` pass (28 Nov: zero demand is refused, as in p15; Stage 1.3) | `Decimal` arithmetic, `ROUND_CEILING`, the meaning of a reorder trigger | 1.5 h |
| 2. Safety stock **(extra)** | `safety_stock(z, sigma, L)` using `Decimal.sqrt()` | `test_safety_stock_worked_example` and `test_zero_sigma_gives_zero_safety_stock` pass | Service level and z-scores, square roots on `Decimal`, why lead time is in the formula | 2 h |
| 3. EOQ **(extra)** | `economic_order_quantity(D, S, H)` | `test_eoq_worked_example` passes (142). Zero demand gives 0 | Trade-off between ordering and holding cost, derivation of the square root | 2 h |
| 4. Input rules **(extra)** | `_prepare`: refuse floats, NaN and negatives as `Result` errors | The 7 error tests pass. `grep -rn "raise" code/reorder/` shows no raised exceptions | Result-value pattern, why floats are refused for money-like values | 1.5 h |
| 5. Site decision **(extra)** | `Decision` dataclass and `reorder_decision(current_stock, d, L, SS)` in `reorder/decision.py`: reorder now or not, reorder point, quantity, days left, with the site's formulas. Zero demand is an error value at every stock level (DESIGN section 12, item 4, decided 28 Nov) | `pytest tests/test_site_decision.py -q` gives 9 passed. SKU001 gives 1.0 day left, SKU002 gives quantity 55, SKU003 gives 28.0 days left, and the inline example gives 1.25 days | Composite result type, ceiling on a quantity, exact `Decimal` division, a site table used as the test fixture | 2.5 h |
| 6. Code tour **(extra)** | Fill `docs/TOUR.md`: Part 1 (one line per p15 file), Part 2 (one traced request), Part 3 (each site AWS service to its Azure equivalent), Part 4 (the site's 8 check questions, answers hidden) | Every file in `p15 .../code/app/` appears once in TOUR.md. Every link resolves when you open it in your editor. Part 3 has a row for each AWS service the site names. Part 4 has 8 questions, each answer inside `<details>` | Reading a codebase by its contracts, tracing one request across layers, mapping one cloud to another | 3 h |
| 7. Ship and retro **(extra: wire-in plan)** | Write a one-page plan (in your own notes, not in the repo) for choosing one source of truth between this package and p15's `app/agent/reorder.py`, which `draft_reorder` already uses through `check_stock` and `draft_reorder`. Write a retro | The plan names the exact p15 lines that would change, the two zero-demand and rounding differences, and why nothing in p15 was edited here. The retro answers the questions below | Change planning, trade-offs, tests as the contract | 1.5 h |

**Total:** about 15 hours (1 + 1.5 + 2 + 2 + 1.5 + 2.5 + 3 + 1.5).

## Retro questions (answer in your own words, then critique)

1. Why round up for the reorder point, and what does rounding down cost you on the shelf?
2. Why does a bad input return an error value instead of raising? Who reads that value?
3. The EOQ formula assumes constant demand. Which input would you change first if demand is seasonal?
4. What would you test next: a supplier pack size, a service-level target, or the wiring into p15?
