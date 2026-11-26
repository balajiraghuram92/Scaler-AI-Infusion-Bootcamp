# ADR-003: The citation validator fails closed to human review

**Status:** Accepted.

**Context:** The coverage LLM names the policy clauses that decide the claim. A model can invent a clause id, or cite a real clause that was never retrieved. A decision that rests on an invented clause is a wrong decision with a plausible citation.

**Decision:** `citations.py` checks that every clause id the LLM returns is in the set of clause ids retrieved for this claim. An unknown id raises `UnknownClauseError`. The graph then routes the claim to `review` with the reason recorded in the audit trail. It never auto-approves or auto-rejects on an unvalidated citation.

**Alternatives rejected:**
- Trust the model and log a warning: a wrong decision would still reach a payout.
- Retry silently until the citation is valid: hides how often the model misbehaves and costs more calls.
- Drop the unknown id and decide on the rest: the decision would rest on a partial, unvalidated basis.

**Consequences:**
- Some valid claims go to review because of a model error. That costs reviewer time, not money, which is the right trade for a payout system.
- The test `test_citation_validator_rejects_unknown_clause_id` is the proof. Measure the review rate from live evals before setting any target.
