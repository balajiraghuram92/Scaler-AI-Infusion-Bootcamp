# ADR-005: Self-consistency votes on the ranking and on each call, with a 0.8 review threshold

- Status: Accepted (27 Nov 2026)
- Scope: `code/app/paradigms/self_consistency.py`, `code/app/core/voting.py`, `code/tests/test_voting.py`, `code/tests/test_self_consistency.py`

## Context

The site's self-consistency lab samples five reasoning paths and votes on one closed label (BUY, HOLD or SELL) with a parser that reads the last `RECOMMENDATION:` line. Our answer has two parts: a ranking of five companies and one call per company. A vote on the whole answer as a single string would almost never repeat, so it would never win.

## Decision

- Five samples of the same prompt. Each reply is read with `parse_answer`. Unreadable paths are dropped and counted in the steps.
- The ranking is voted as a whole: each ranking is serialised with `json.dumps`, and the most common one wins.
- Each company's call is voted on its own, from the paths that gave a call for it.
- `majority` in `app/core/voting.py` returns the winner, the counts, the agreement (winner count divided by valid votes) and `needs_human_review = agreement < 0.8`. The site's 3-2 split needs review, and so does a tie.
- A review flag is written as a step (`review: ...`). It does not change the answer.

## Alternatives

- Vote on one closed label per run (for example "overall call"). It matches the site, but it throws away the ranking, which is half the score.
- Vote on the whole answer string. Almost never repeats, so it would never win.
- Average the scores. Not a vote, and the answer is not a number.

## Consequences

- Good: a 3-2 split is visible in the trace, so a reader can see when the answer is fragile.
- Good: the offline tests use the site's 5-0, 4-1 and 3-2 readings exactly.
- Bad: the ranking and the calls can come from different majorities, so the final answer can mix paths. The scorer does not mind, but a reviewer should know.
- Bad: five times the calls. The temperature must be above 0 (`harness.SAMPLING_TEMPERATURE`), or the five paths are the same answer and the vote proves nothing. Measure the spread in phase 12.
