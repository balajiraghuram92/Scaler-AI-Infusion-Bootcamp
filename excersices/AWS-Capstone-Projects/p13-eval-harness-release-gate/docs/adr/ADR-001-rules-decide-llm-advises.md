# ADR-001: Rules decide; the LLM can only add a referral

Status: Accepted (design only, not run). Project: P13 KYC eval harness.

## Context

The KYC agent must approve, refer or reject applicants. An LLM can write a fluent rationale, but its decisions vary between runs and it can be steered by applicant text. A reject or an approval must be explainable to an auditor and testable offline.

## Decision

- `app/kyc/decision.py::decide` is pure Python. It reads the rule findings and the LLM suggestion.
- A `fail` finding gives `reject`. A `review` finding gives `refer`.
- The LLM suggestion can only move an otherwise clean case to `refer`. It can never give `reject`, and it can never give `approve` on its own.
- `KycDecision` enforces the invariants in the schema: reject needs a `fail` finding, and approve cannot coexist with a `fail` finding.

## Consequences

- Positive: every reject cites a rule. Tests run offline. The false-approve rate measures rule coverage, which is the thing a reviewer can improve.
- Negative: a rule set can miss a case that a human would catch. Coverage gaps become the main risk, so the dataset must include cases for each rule.
- Negative: an LLM that is too cautious creates extra referrals. The scorecard counts these through accuracy by class.

## Alternatives considered

- LLM decides with rules as hints. Rejected: decisions would vary between runs, and the reject would have no fixed evidence.
- Majority vote across several LLM calls. Rejected for now: it multiplies cost and still gives no evidence for a reject.
