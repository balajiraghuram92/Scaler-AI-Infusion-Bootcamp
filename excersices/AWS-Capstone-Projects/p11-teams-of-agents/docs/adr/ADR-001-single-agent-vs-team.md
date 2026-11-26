# ADR-001: One agent or a team?

- **Status:** Proposed. The committee numbers are filled in at Phase 6. The single-prompt arm is written (`app/baseline/single_prompt.py`, review pass 26 Nov 2026); its numbers are not measured yet.
- **Date:** 26 Nov 2026
- **Scope:** `app/committee/` (team candidate) and `app/claims/` (pipeline)

## Context

The brief says: start with one agent, and add a team only when the numbers justify it. Two places here look like a team:

1. The **committee**: a bull analyst and a bear analyst argue, and a chair decides.
2. The **claims pipeline**: seven named "agents".

A team adds LLM calls, latency and failure points. It has to earn them.

## Decision

- **Committee.** Build the team (bull, bear, chair) as the candidate. Keep a **single-prompt arm** as the baseline: one LLM call, the same output schema, and the same Python risk gate. The team becomes the default only if it passes the rule below on the same 20 cases.
- **Claims.** Build a **pipeline, not a team**. The order is fixed, so no node chooses the next node; the graph does. The LLM is used in three steps (intake, extractor, matcher) and once more for a fraud opinion. Everything else is rules or Decimal code. No measurement is needed to reject an agent team here, because no step has a routing decision an LLM should make.

## Reasons

What a team might buy:
- Adversarial framing can surface a fact the single prompt skips.
- Each argument is separate, so an auditor can see who said what.
- Disagreement is visible in the transcript.

What a team costs:
- 5 LLM calls per decision, against 1: roughly 4 to 5 times the tokens.
- Sequential calls, so latency adds up.
- More failure points: each speaker can fail, and each failure is a retry.
- More prompts to keep in step.

For claims, the extra "agents" would add nondeterministic routing and no decision value. Each LLM step reads text and returns a schema. That is a tool, not an agent.

## Pre-registered decision rule

The team stays as the committee default only if **all three** hold on the same 20 cases, with 3 repeats per arm:

1. **Accuracy gain:** team accuracy minus single-prompt accuracy is at least **10 percentage points**. Each case is 5 points, so this means at least 2 more correct cases.
2. **Cost:** team cost per decision is at most **3x** the single-prompt cost.
3. **Latency:** team p95 is at most **2x** the single-prompt p95.

If any one fails, the single-prompt arm becomes the default. The debate code stays behind a flag, and this ADR is updated with the numbers.

The risk gate stays in Python in both arms. The rule does not weaken it.

## Measurement plan

**Dataset.** The 20 fictional cases in `code/tests/fixtures/committee_cases.json`. Gold labels follow the rubric in that file's `_note`. The gold is the authors' rubric, not market truth. The metric is agreement with the rubric.

**Arms.**
- A: single prompt. One call that returns a `points` argument plus a `ChairVerdict`, with the same risk gate.
- B: the current team graph. Five calls: bull, bear, bull, bear, chair.

**Runs.** Three repeats per case per arm, temperature 0. Report the spread across repeats, not one run.

| Metric | How it is measured | Expected | Rule |
|---|---|---|---|
| Accuracy | final `final_decision` equals gold, out of 20 | B minus A >= 10 points | decision rule 1 |
| LLM calls | count of `invoke` calls per case, through a counting wrapper around the model | A = 1, B = 5 | must match; a retry adds a call and is reported |
| Tokens and cost | sum of input and output `usage_metadata` per case, times the price sheet on the day | B at most 3x A | decision rule 2 |
| Latency | wall-clock per case; p50 and p95 over 60 runs per arm | B p95 at most 2x A p95 | decision rule 3 |
| Changed by debate | cases where B's final decision differs from A's | reported, not a rule | shows whether the debate changes answers at all |
| Risk overrides | cases where the risk gate turned a BUY into a PASS | equal in both arms | checks that the gate is not arm-dependent |

**Noise.** With 20 cases, a gap of one or two cases is noise. Report every disagreeing case by its id, so you can read them and judge.

**Offline check (Phase 6 test).** `test_single_arm_makes_one_call` uses `RecordingFakeChat` to show that arm A makes one call per case. That verifies the harness; it says nothing about quality. The arm is `answer_case` in `app/baseline/single_prompt.py`, written in the review pass.

## Consequences

- If the team passes: the cost and latency budget in `docs/DESIGN.md` section 11 applies, and the team stays the default.
- If the team fails: the single-prompt arm becomes the default. The team code stays behind a flag. This ADR records the numbers.
- Either way the claims pipeline is unchanged, and the risk gate stays in Python.

## What this ADR does not decide

- Whether a **future** LLM router between claim steps needs a team. It would need the same measurement, and this ADR would be revisited.
- Whether 20 cases are enough for a production decision. They are enough to choose between these two designs for a learning project, and not more.
