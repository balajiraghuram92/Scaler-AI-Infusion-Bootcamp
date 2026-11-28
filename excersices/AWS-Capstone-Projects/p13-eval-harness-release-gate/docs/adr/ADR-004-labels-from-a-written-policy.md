# ADR-004: Labels come from a written policy, not from the rules code

Status: Accepted (design only, not run). Project: P13 KYC eval harness. Date: 27 Nov 2026.

## Context

The site's lab labels every case with `reference_tier()`, which is the same rule code the system under test runs. Its accuracy of about 96% therefore measures agreement with itself. The fix pass brief calls this circular. Our first fixture had the same problem: its expected decisions were chosen to match `rules.py`.

## Decision

- Every case has `label_basis`, a comma-separated list of clauses from the written labelling policy in DESIGN section 10a (P0 to P7). The label is what the policy says, applied to the case's facts.
- The policy is plain English in DESIGN. It names the clauses, not the code thresholds (for example "one spelling difference", not "ratio 0.88").
- A test (`tests/test_dataset.py::test_every_case_states_its_label_basis`) checks that each case cites a clause. It does not check the label against the code, because that check would be circular again.
- Honest limit: the author wrote the policy and the labels and also read `rules.py`. This is not a blind labelling. A second labeller who has not read the code must label a sample and report agreement before any accuracy number is trusted (DESIGN open question 1).
- The gate includes adversarial and accent cases whose policy label differs from what the old code produced. Those cases are the regression tests for the accent bug and the notes-injection path.

## Consequences

- Positive: a fixture can now fail the code. The accent cases failed before the fix and pass after it.
- Negative: labelling is manual and does not scale to the site's 810 cases without more labellers.
- Negative: the policy and the code can still drift together if one author edits both. The label_basis column and the policy text make that visible in review.

## Alternatives considered

- Generate labels from the rules (the site's approach). Rejected: circular.
- Two independent labellers before any code is written. Preferred eventually; not possible in this pass, so recorded as an open item.
