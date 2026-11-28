# ADR-009: Committee flags, field-level scoping, and PM caps (28 Nov)

Status: accepted as a reference default (decided 28 Nov; the learner may change it).

## Context
The optional committee modules (contract-net, negotiation, sizing, devil and judge, retention, span export) existed but were not in the graph (DESIGN open question 14). The PM caps in code (5% and 45%) did not match the site (3% and 60%) (open question 15).

## Decision
1. Each optional module is a node added by `build_committee_graph` only when its `CommitteeFlags` field is on. All flags default to off, so the default graph is unchanged. `negotiation` requires `sizing`.
2. Each node reads only the state fields in `READS` (`app/committee/graph.py`). The run config, and so `user_id`, is passed through unchanged.
3. Caps: 3% single-name, 60% volatility ceiling (site), 60% total exposure (owner decision). Sizing uses the lower of the single-name cap and the book headroom.
4. The judge can only downgrade a chair decision.
5. Decision records are stored under `records/<user_id>/`.

## Consequences
- Tests that hardcoded the old 5% and 45% values were updated (sizing, debate, single-prompt). Named in `code/README.md`.
- The extra calls (devil and judge) cost two LLM calls per run when on.
- The total-exposure cap needs the caller to pass `current_exposure_pct`; the default is 0, so a single-case run ignores it.
