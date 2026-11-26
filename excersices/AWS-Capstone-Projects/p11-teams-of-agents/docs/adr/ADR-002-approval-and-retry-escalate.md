# ADR-002: Approval interrupt and retry-then-escalate

- **Status:** Accepted for the code as written. Not yet run.
- **Date:** 26 Nov 2026
- **Code:** `app/claims/nodes_final.py`, `app/core/resilience.py`, `app/claims/graph.py`

## Context

Two rules from the brief collide with each other in practice:

- Every rejection needs a human before it finishes.
- A node failure must not crash a run or silently drop a claim.

Both must hold, and nothing above a human pause may write to money.

## Decision

1. **Interrupt only at `human_approval`, and only for rejections.** A rejection is a coverage refusal or a fraud referral. Approved claims settle without a human, so the queue is not the default path.
2. **Approval binds to the proposal.** The proposal (outcome, amount, reasons) gets a SHA-256 hash. The reviewer's resume must echo that hash. The comparison uses `hmac.compare_digest`. A wrong action or hash **escalates** and does not settle.
3. **Reviewer identity comes from config**, not from the resume body. The reviewer is the authenticated `user_id` in the run config.
4. **Retry-then-escalate.** Each guarded node gets one try and two retries. After the third failure, the run routes to `escalate`, which writes a write-once record to the human queue. The graph then ends with status `escalated`.
5. **Which nodes are guarded.** A node is guarded only if it has no side effect before its last failure point. `settle` is guarded because its write is write-once, so a retry cannot duplicate it. `human_approval` is **not** guarded, because `interrupt()` is a pause and wrapping it would treat a pause as an error.

## Alternatives considered

- **LangGraph `RetryPolicy`.** It retries, then re-raises, which ends the run with an exception. There is no clean route from there to a queue without extra wiring. It stays an option for short network blips inside one call.
- **Human approval for every claim.** Safe, but it turns the pipeline into a queue. The brief asks only for rejections.
- **A separate review service that polls a table.** More moving parts. The checkpointer already holds the paused state, so the graph keeps the state and the reviewer answers with a resume.
- **Escalate by raising an exception.** Loses the claim and the queue entry. Writing the queue record is what makes the escalation visible.

## Consequences

- **Pauses live in memory in v1.** `InMemorySaver` is lost on restart, so a waiting rejection is lost too. The Postgres checkpointer (Phase 8) closes this. Until then, the code README says so.
- **Retries are immediate.** `backoff_s` exists for provider rate limits, and the live phase should set it.
- **A stale reviewer screen cannot approve a changed proposal.** The hash no longer matches, so the claim escalates for a fresh review.
- **Money is never written above the interrupt.** `settle` is after `human_approval`, and the ledger write is the only money write.
- **Escalation is a write.** It goes to a file keyed by claim id, so a double escalation is harmless.
- **A guard can hide a bug.** A `TypeError` looks like a model failure and is retried. The audit trail shows the error text on each attempt, which is why every attempt writes an event.

## Evidence in the tests

- `test_rejection_pauses_and_cannot_settle_without_resume` (both reject paths)
- `test_wrong_payload_hash_escalates_instead_of_settling`
- `test_double_settle_writes_one_record`
- `test_extractor_escalates_after_two_retries`
- `test_node_recovers_on_second_retry_and_the_claim_completes`
