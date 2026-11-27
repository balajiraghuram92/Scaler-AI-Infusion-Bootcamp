# ADR-007: LATS runs on the tech-trim task, outside the desk registry

- Status: Accepted (27 Nov 2026)
- Scope: `code/app/lats/` (`trim_env.py`, `tree.py`, `prompts.py`, `parse.py`, `search.py`), `code/tests/test_lats_*.py`, `code/tests/test_trim_env.py`

## Context

The desk registry (`PARADIGMS`) is `run(task, model) -> Result` with a `DeskAnswer` (ranking and calls), and the harness scores that answer against the key. LATS, as the site builds it, plans a sequence of trims on a portfolio and returns the best trim plan, which is not a desk answer.

## Decision

- LATS has its own entry point, `lats_search(model, ...) -> LatsRun`. It is not in `PARADIGMS`, so the desk harness does not score it.
- The environment is a toy: tech exposure starts at 40 percent, the target is 30 percent, and each trim changes exposure by `pct x names x 0.4`. Slippage is `5 + 2 x names + 1.5 x pct` bps. These are the site's formulas, so the site's numbers can be checked by hand.
- The tree is a plain `Node` class. `uct` uses w = 1.41, and an unvisited child has infinite UCT. `select`, `backprop` and `update` are pure Python with no model calls.
- Each round: propose K trims in one call, then score each child in its own call, then reflect once on the best child. That is 4 calls per round with K = 2, so 12 for 3 rounds, as the site says.
- Early stop: if any child reaches the target, return it without backprop or reflection.
- The replay test feeds the site's proposals and scores (in the fixture) and checks the tree numbers the site prints.

## Alternatives

- Add a trim task to the desk harness and score it against a key. The task is a plan, not a ranking, so the scorer would need a second contract.
- LangGraph for the loop. Hides the selection and backprop steps (ADR-004).

## Consequences

- Good: the tree maths, the replay and the early stop are offline and exact.
- Good: the design is the one the site shows, so the learner can compare the two.
- Bad: LATS has no score on the desk harness, so its quality is not compared with the other nine. It is measured only on the replay and on the toy environment.
- Bad: the environment is a toy. It says nothing about real execution. The site says the same.
- Not built: real exposures and real execution (Phase 11 design row). Reference code not written.
