# ADR-007: Human-review gates and fraud thresholds live in config, one set per product

- **Status:** Accepted for the code as written. Not yet run.
- **Date:** 27 Nov 2026
- **Code:** `app/claims/gates.py`, `tests/fixtures/gates.json`, `app/claims/auto_example.py`

## Context

The site sets one set of numbers for auto claims: a 100,000 high-value gate, a fraud threshold of 40, and three fraud weights (25, 20, 15). Our claims product is health insurance, in INR, with its own policy. The two should not share constants.

## Decision

1. Gates (high value, partial coverage, regulated categories) are read from a JSON file by `load_gates`. `build_claims_graph` takes a `Gates` object. A threshold change is a config edit.
2. The code default is 200,000 for high value, so the existing fixture approval (150,000) still settles without a pause. The example file sets 100,000 to show a gate firing. The default is a placeholder for the business to set.
3. The site's auto rules stay in `auto_example.py`, separate from the health rules. They are a worked example, not the health product.

## Alternatives considered

- **Copy the site's 100,000.** Would pause the existing approved fixture and change the audit test expectations, with no product reason.
- **Constants in `gates.py`.** Quicker, but then every gate change is a code change and a new test run.

## Consequences

- The business owns the numbers (DESIGN open question 9). Nothing in the code implies a regulatory value.
- A gated approval uses the existing `human_approval` interrupt. Its payload still says `rejection_review`. Renaming that kind is an open item.
