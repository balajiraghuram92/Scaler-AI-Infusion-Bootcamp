# ADR-002: The human approval gate binds to a payload hash

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** A reviewer signs off a review. Between the moment the reviewer reads it and the moment they decide, the review could change: a re-run, a fixed check, a changed answer. The decision must apply to exactly the content the reviewer saw. A requester must not be able to approve their own review.
- **Options:**
  - (a) Approve by review id only. Simple, but a decision can outlive the content it was made on.
  - (b) Approve by a hash of the whole review, including timestamps. Any re-run changes the hash, so a valid approval breaks.
  - (c) Approve by a hash of the decision-relevant content (findings, checks, risk level). The reviewer must send back the hash shown in the pause.
- **Decision:** (c). `app/gate.py` computes `payload_hash_of(review)`: SHA-256 over canonical JSON of findings (sorted by requirement), checks (sorted by check id) and `risk_level`. The pause payload carries that hash. `decide()` refuses:
  1. a decision that is not `approved` or `rejected`;
  2. a review that does not need a decision;
  3. a review already decided;
  4. a reviewer who is the requester;
  5. a hash that does not match, compared with `hmac.compare_digest`.
- **Why:** The hash ties the decision to what was shown. `generated_at` is left out, so a graph re-run does not change it. The requester check is a plain equality on `user_id`, which the API takes from the header, never from the body.
- **Consequences:**
  - Any change to findings, checks or risk after the pause invalidates the decision. The reviewer must decide again. That is intended.
  - A refused decision does not raise out of the graph. `approval` records the reason in `approval_error`, and the edge returns to `approval`, which pauses again. Raising would leave the checkpoint holding the bad answer as its resume value, so every retry would replay it. Re-pausing avoids that. LangGraph's multi-interrupt behaviour is untested here; this is the first thing to check in P5.
  - The hash does not cover the vendor name or the requirement text. Those are inputs to the findings, and a change to them would change the findings.
- **Tests:** `tests/test_gate.py` (requester refused, wrong hash refused, valid reviewer approves, hash ignores timestamp, decided once); `tests/test_graph_flow.py::test_refusals_keep_review_paused_until_a_valid_reviewer` (the pause loop).
- **Revisit when:** reviews are stored outside process memory (the hash then needs a stored copy to compare against), or reviewers need to approve parts of a review rather than the whole.
