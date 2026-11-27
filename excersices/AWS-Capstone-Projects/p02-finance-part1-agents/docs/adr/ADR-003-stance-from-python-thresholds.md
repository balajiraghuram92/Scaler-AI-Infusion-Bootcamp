# ADR-003: Buy / Hold / Sell stance comes from Python thresholds; the LLM writes the rationale

**Status:** accepted, 26 Nov 2026

## Context
The trade call needs a stance (BUY, HOLD, SELL). A model can write a convincing stance that does not follow from the ratios, and the same ratios can get different answers on different runs. The course design used a prompt-based decision.

## Options
1. The PM model chooses the stance from the ratios and the bull and bear cases.
2. Python thresholds on the ratios choose the stance; the PM model explains it.
3. Python chooses the stance and the model also votes (self-consistency). Costs more and still needs a tie-break rule.

## Decision
Option 2. `finance/decision.py` holds a threshold table. SELL if return on equity is below 0, debt to equity is above 1.5, or current ratio is below 1.0. BUY if return on equity is at least 0.10, gross margin at least 0.30, debt to equity at most 1.0 and current ratio at least 1.2. Anything else is HOLD. `stance_from_ratios(ratios)` returns one stance. The PM node receives the stance as an input fact and writes only `rationale` and `key_risk`. The `TradeCall.stance` field is set from Python, so a scripted model that names a different stance is overruled, and the test checks it.

## Consequences
- Deterministic and unit-tested with boundary cases (exact-equal values fall on a stated side).
- The thresholds are a business choice, not a model choice. They are illustrative for a fictional company and are not investment advice.
- The model can still write a wrong number or a wrong reason in the rationale. `finance/guards.py` (`unsupported_numbers`) reports every number in the PM text that no fact supports, offline and in code. It checks numbers only, not meaning, so the reasoning check stays a live eval (DESIGN.md section 10).
