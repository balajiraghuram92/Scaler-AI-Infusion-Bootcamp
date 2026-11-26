# ADR-003: The callback approval binds to a hash of the exact response ids

- **Status:** accepted
- **Date:** 26 Nov 2026

## Context
The bank does not contact customers without sign-off (learner D6). The approval card shows a list of customers. What the human approved must equal what gets queued. A resume that carries only "approve" could queue a different list if the data changed between the card and the answer, or if a client edited the request.

## Decision
- `callback_approval` builds the list from the survey (top detractors by revenue) and computes `payload_hash = sha256(json.dumps(sorted(response_ids)))`.
- The interrupt card carries `payload.response_ids` and `payload.payload_hash`.
- On resume, the node recomputes the list and hash from the data. It accepts only `decision == "approve"` **and** `hmac.compare_digest(resume.payload_hash, digest)`.
- Reject gives `rejected`. A hash mismatch gives `stale`. Neither writes to the database.
- `save_run` writes the callback rows from the list the node computed, which equals the card, not from the resume body.

## Alternatives
1. Trust the resume body's list. Simple, but a client could queue customers the human never saw.
2. Store the list in the checkpoint at card time and reuse it at resume. Stronger, but the stored list can drift from the file on disk without any signal.
3. Recompute and compare the hash (chosen). Mismatch is a visible `stale` state.

## Consequences
- Good: the hash is over sorted ids, so order does not matter. A change to the data is caught.
- Good: `hmac.compare_digest` avoids a timing side channel on the comparison, the same rule as Trip Buddy's booking check.
- Cost: if the survey file changes, the human must review the new card. That is the intent, but the UI must show the new card, not a stale one.
- Gap: the card does not show a file version or a checksum of the survey. Open question for the learner.
- Gap: a double click on approve is not idempotent (DESIGN section 9).

## Verify
- `test_graph_flow.py::test_save_happens_only_after_approve_and_rows_equal_the_card`: 10 rows equal the card's ids.
- `test_graph_flow.py::test_approval_with_a_different_payload_hash_is_not_saved`: zero rows.
- `test_api.py::test_round_trip_saves_only_after_approve_and_lists_per_user`: nothing saved before approve.
