# ADR-002: Pairwise ranking score, call accuracy, and how ties are handled

- Status: Accepted (26 Nov 2026)
- Scope: `code/app/core/scoring.py`, `code/tests/test_scoring.py`

## Context

Each paradigm must get one number that compares its ranking and its five calls with the answer key. The key can contain ties: two companies with the same surprise percentage. A model's answer is a flat list, so it cannot express a tie.

## Decision

- **Ranking score.** Take every pair of companies that the key orders strictly (different tie groups). A pair scores 1 if the answer puts the better company first, otherwise 0. Pairs tied in the key are left out. The score is correct pairs divided by strict pairs. If the answer is not a permutation of the company ids, the ranking score is 0. If the key has no strict pairs, the score is 1.
- **Call score.** Share of companies whose call equals the key's call.
- **Total.** `0.5 * ranking + 0.5 * calls`. Both constants live in `scoring.py`.

Because a tied pair is ignored, either order inside a key tie scores the same.

## Alternatives

- Exact match on the whole ranking. Simple, but one neighbour swap scores zero.
- Kendall tau-b. Handles ties, but is harder to explain in an interview and gives no obvious per-pair view.
- Spearman footrule or rank correlation. Sensitive to distance in a way that is hard to justify for five companies.

## Consequences

- One neighbour swap costs one pair, which is 1/9 of the ranking score here. Five companies are coarse: each pair is about 11 points of ranking.
- Equal weights are a judgement. Change the two constants and every result changes with them, so state the weights whenever you quote a total.
- Ignoring key ties means the scorer cannot tell a deliberate tie from a lucky order. That is acceptable because the key only declares ties where the facts are equal.
- Tests cover: perfect answer 1.0, either order in a key tie 1.0, one swap of untied companies 8/9, missing company 0, all-tied key 1.0, one wrong call 0.8.
