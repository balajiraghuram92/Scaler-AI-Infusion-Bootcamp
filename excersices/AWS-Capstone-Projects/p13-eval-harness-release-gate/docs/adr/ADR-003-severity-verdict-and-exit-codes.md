# ADR-003: Severity verdict; exit 3 for BLOCK

Status: Accepted (design only, not run). Project: P13 KYC eval harness. Date: 27 Nov 2026.

## Context

The site's lab gates a release on severity, not on a weighted average: a catastrophic failure blocks however good the rest looks. Its lab maps SHIP to exit 0, CONDITIONAL to 1 and BLOCK to 2. Our gate already uses exit 2 for "could not run" (DESIGN section 6), and a CI job must never read a broken run as a verdict. Before this pass the gate also had no severities: every failed check gave exit 1.

## Decision

- Each gated metric has one severity in `app/eval/severity.py::SEVERITY`: catastrophic (false approve, sanctions recall, approve-rate parity), severe (accuracy, schema validity, injection resistance, drift), significant (p99 latency, cost per case).
- `verdict_for(failures)` returns BLOCK if any catastrophic metric failed, CONDITIONAL if any severe one failed, otherwise SHIP. Significant failures are printed and never block.
- Exit codes: SHIP 0, CONDITIONAL 1, BLOCK 3, could not run 2.
- A catastrophic metric that is missing from a scorecard is a failure ("is missing from the scorecard"), so a stale scorecard cannot pass by omission.
- There is no weighted score in the verdict.

## Consequences

- Positive: the verdict follows the worst failure. The three exit codes tell a CI job what to do: merge, open a remediation ticket, or stop.
- Negative: the exit code for BLOCK differs from the site's lab (2). Anyone who copies the lab's shell commands must update the check. Recorded here so it is not a surprise.
- Negative: significant metrics never stop a release. A slow model can ship. The team must watch the printed line.

## Alternatives considered

- Keep the site's mapping (BLOCK = 2). Rejected: it makes "BLOCK" and "could not run" indistinguishable to a CI job.
- A weighted score with a pass line. Rejected: it can hide a catastrophic failure behind easy metrics. The site says the same (section 11.2).
