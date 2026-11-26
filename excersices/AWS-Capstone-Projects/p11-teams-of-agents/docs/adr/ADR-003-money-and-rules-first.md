# ADR-003: Money in Decimal, rules before the LLM, and the LLM never does arithmetic

- **Status:** Accepted for the code as written. Not yet run.
- **Date:** 26 Nov 2026
- **Code:** `app/claims/money.py`, `app/claims/fraud_rules.py`, `app/claims/nodes_intake.py`, `app/claims/nodes_money.py`

## Context

Claims need an exact payable amount that a reviewer can check by hand. Fraud checks need reasons that can be tested and that cost little per claim.

## Decision

1. **Money is Decimal.** Amounts are parsed from text, rejected if they have more than two decimals or are negative, and quantized to paise with `ROUND_HALF_UP`.
2. **Payable order is fixed:** deductible first, then the co-pay percentage on what remains, then the per-claim cap. The order lives in `compute_payable`, where a test can check it.
3. **The LLM copies numbers; Python adds them.** The extractor returns each amount as text. Python sums the items and compares the sum with the printed total. A mismatch raises and is retried.
4. **Fraud is rules first.** Three rules (`EARLY_CLAIM`, `FREQUENT_CLAIMS`, `HIGH_VS_TYPICAL`) run without a model. The LLM second opinion runs **only** when no rule hit **and** the claim would be paid.
5. **The LLM can refer, never clear.** A `suspicious` opinion adds `LLM_SUSPICIOUS` and turns the claim into a rejection for human review. A rule hit cannot be cleared by the LLM.

## Alternatives considered

- **float.** `0.1 + 0.2` is not `0.3`, and a co-pay on a value like 1005.55 can round differently. Rejected.
- **Integer paise.** Also exact. Decimal was chosen because the reviewer reads rupees, and `quantize` with an explicit rounding rule makes the policy visible in the code.
- **The LLM computes the payable.** A retry can return a different number, and a reviewer cannot re-run the model to check it. Rejected.
- **LLM-first fraud.** Costs a call on every claim, and its reasons are hard to test. Rejected.

## Test evidence

- `test_payable.py`: six exact cases, including the HALF_UP case (100.555 becomes 100.56, so the payer share is 904.99).
- `test_sum_is_exact_where_float_is_not`
- `test_amount_with_sub_paise_precision_is_rejected`
- `test_cap_applies_end_to_end` (C-1004: 320000.00 with a 10% co-pay is capped at 150000.00)
- `test_overturn_settles_the_computed_amount` (C-1003: 25000.00 less 5000.00 deductible, 10% co-pay, gives 18000.00)

## Consequences

- The thresholds in `fraud_rules.py` (30 days, 3 claims, 3x typical) are not tuned and are not evidence of fraud. They are a starting point to measure against real referrals.
- Fraud referrals show their codes in the proposal reasons, prefixed `FRAUD:`, so a reviewer sees why.
- Deductible carry-over across policy years, tax, currency conversion and partial-month policy periods are out of scope.
- Each LLM step that returns an amount needs the sum check. A new step without one would reopen the drift problem.
