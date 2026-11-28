# ADR-004: Explicit loop limits in config, and abstention at the cap

**Status:** Accepted (design). Untested.

## Context

Several patterns loop: pattern 5 retries a search, pattern 6 grades every chunk, and pattern 8 revises a draft. Left unbounded, a loop can cost money, add latency, and never end when the model keeps refusing. A compliance answer that keeps retrying and then guesses is also worse than one that says it could not find the answer.

## Decision

1. Every cap is a named constant in `app/config.py`: `MAX_QUERIES = 3`, `MAX_HOPS = 3`, `MAX_ATTEMPTS = 3` (first try plus two retries), `MIN_RELEVANT = 1`, `WEB_K = 3`, `MAX_REVISIONS = 1`.
2. Each loop uses a bounded `for` (or slices a list to the cap). None uses `while True`.
3. When a loop reaches its cap without success, the pattern returns `INSUFFICIENT_EVIDENCE`, except for the agent (pattern 9). The site's rule (`finance-part-6-agentic-rag`, "Cap the steps": on the cap, write the best answer so far and say it is incomplete) is applied with the figure gate: the agent makes one answer call from the evidence it has, labelled `INCOMPLETE:`, and only if every figure in that draft appears in the evidence. A draft with an unsupported figure, or no evidence at all, becomes `INSUFFICIENT_EVIDENCE`. The worst case for pattern 9 is therefore `MAX_STEPS + 1` model calls.
4. Tests assert the cap by counting calls: searches for patterns 3 and 8 (query lists), retrieval calls for pattern 5, sub-searches for pattern 4, checks and revisions for pattern 8, and grades and web calls for pattern 6.

## Alternatives

- **Let the model decide when to stop.** Unbounded in principle, and it depends on the model's judgment about its own evidence.
- **A time budget.** Latency varies by provider, so a time budget gives unstable results between runs.
- **Best-effort answer at the cap.** Gives the analyst an answer that may not be supported. Rejected for compliance use.

## Consequences

- Worst-case model calls are known in advance (design §11). Cost and latency can be budgeted.
- Some answerable questions will abstain because the cap was reached before the evidence was found. This is the false-abstention rate, and P8 measures it on the labelled set.
- Caps are tunable, so the trade-off between false abstention and cost can be adjusted with data, not guesswork.

## Evidence

- `tests/test_self_reflective.py` checks the attempt cap and the early stop.
- `tests/test_patterns.py` checks the hop cap, the query-list cap for patterns 3 and 8, and the checker cap.
- Read statically. Untested.
