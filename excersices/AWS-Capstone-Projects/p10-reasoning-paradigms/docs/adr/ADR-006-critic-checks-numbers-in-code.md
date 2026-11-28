# ADR-006: CRITIC checks the numbers in code and asks the model only to correct

- Status: Accepted (27 Nov 2026)
- Scope: `code/app/core/numbers_check.py`, `code/app/paradigms/critic.py`, `code/tests/test_numbers_check.py`, `code/tests/test_critic.py`

## Context

The site's CRITIC sends the draft to tools, asks the model to critique it, then asks the model to correct it. Its own sketch (6.5) lets plain Python compare numbers and lets the model write only the words. The desk task has a source the code can compute (surprise % from the fixture), so the comparison does not need a model.

## Decision

- The draft must claim a `surprise_pct` value per company, as well as the ranking and calls.
- `verify_numbers` in `numbers_check.py` compares each claim with the Python value from `surprise_decimal`. A claim is wrong when its distance from the source is more than 0.05 percent of the source value (`Decimal`, relative, `DEFAULT_TOLERANCE`).
- The paradigm also checks that the ranking is sorted by the source surprise %, highest first. The check uses the source, never the answer key.
- A correction call sends the issue list and asks for a fix to those issues only. At most two corrections, so at most three calls in total.
- No model critique call. The site's LLM critique is replaced by the code check. That saves one call per round, and it cannot disagree with the arithmetic.

## Alternatives

- An LLM critique after each draft, as the site shows. It can be wrong about arithmetic, and it doubles the calls.
- A fixed gap instead of a relative tolerance. Too strict for a large price and too loose for a small one (site 6.5 says this).

## Consequences

- Good: the same numbers and tolerance as the site's sketch. Offline tests use the site's Coca-Cola numbers: 78.29 against 78.37, 45.0 against 46.0 and 1.80 against 1.84.
- Good: a wrong number is caught even when the ranking and calls are right.
- Bad: a claim that is right but in a different format (for example "8%" instead of "8.00") counts as missing. The instruction asks for two decimals.
- Bad: CRITIC cannot check the calls, because that would mean reading the policy in Python, which is the answer key's job. The scorer still checks the calls.
- Bad: no memory across tasks. The same mistake is caught every day and never learned (site 6.5). Reflexion (6.6) covers that.
