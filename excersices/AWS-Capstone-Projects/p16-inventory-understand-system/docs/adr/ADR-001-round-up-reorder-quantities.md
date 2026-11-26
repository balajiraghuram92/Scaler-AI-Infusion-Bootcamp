# ADR-001: Round every reorder unit quantity up

**Status:** accepted for this project. **Date:** 26 Nov 2026.

## Context

Reorder point, safety stock and EOQ are computed from decimals (demand × lead time, z × sigma × sqrt(L), sqrt(2DS/H)). Units on a shelf are whole numbers, so every result needs a rounding rule. The rule changes the stock you hold, so it is a business decision as well as a maths one.

## Decision

Round every unit quantity up to the next whole unit with `ROUND_CEILING`. Example: a reorder point of 30.3 becomes 31, and an EOQ of 141.42 becomes 142. Use `Decimal` throughout, refuse floats, and return errors as values.

## Alternatives

| Option | Why not |
|---|---|
| Round to nearest (`ROUND_HALF_UP`) | 30.3 becomes 30, which is one unit short of the trigger. Short by a fraction is still short |
| Round down (`ROUND_FLOOR`) | Can under-stock. The ordering maths would promise a buffer it does not hold |
| Floats with `round()` | Binary floats drift. Decimal keeps the arithmetic exact at the input precision |
| Raise exceptions for bad input | An agent calling this as a tool should get a value it can explain, not a stack trace |

## Consequences

- Safety stock and reorder point are slightly higher than the textbook value. That is the intended bias. The cost is holding a few extra units.
- EOQ rounds up, so the order size can be one unit larger than the exact optimum. A supplier pack size is a later refinement, not part of this rule.
- The tests that prove the rule name inputs that round differently under nearest rounding: 30.3 (`test_rounds_up_not_to_nearest`) and 141.42 (`test_eoq_worked_example`). Review pass: the safety-stock example (19.8 becomes 20 under both rules) does not prove the rule, so the old claim that every rounding test does was wrong.
