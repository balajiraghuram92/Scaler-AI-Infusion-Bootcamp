# ADR-003: Token counts are estimates; prices are reference assumptions in a config file

- Status: Accepted (26 Nov 2026), to be revisited in phase 12
- Scope: `code/app/core/meter.py`, `code/app/config.py`, `code/config/prices.json`

## Context

The brief asks each run to report input and output tokens and a cost per run. Provider usage metadata differs between providers and is absent from the fakes, so the offline tests cannot use it. The learner also does not yet have a current rate card for the deployed model, and a made-up price must never look like a real one.

## Decision

- Token counts are estimates: `ceil(characters / 4)` on each prompt and on each reply. The same estimator runs for every paradigm, so the comparison between paradigms is consistent.
- Cost is `Decimal`: input tokens divided by 1000, times `input_per_1k`, plus the output side. It is rounded to six places.
- Prices come from `config/prices.json`. The shipped values are reference assumptions, and the `label` field says so. The harness prints that label under the table. The token columns are named `in_est` and `out_est`, and a footer says they are estimates.

## Alternatives

- Provider usage metadata from each live reply. More accurate, but missing from fakes, so the offline path would differ from the live path.
- A tokenizer library per provider. More accurate, but adds a dependency and still does not match the offline fakes.
- Prices in code. Harder to change, and harder to keep clearly labelled as reference assumptions.

## Consequences

- The estimate can be off, most of all for JSON with many digits, which tokenizes differently from prose. Because the same rule applies to every paradigm, the ordering is still informative. Absolute numbers are not.
- Cost numbers are not a bill. Do not quote them without replacing the reference assumptions with the current rate card.
- Phase 12 should compare the estimate with real usage from a few live runs. If the gap is large, add a new ADR that switches to provider usage when it is available, and keep the estimate for the offline path.
