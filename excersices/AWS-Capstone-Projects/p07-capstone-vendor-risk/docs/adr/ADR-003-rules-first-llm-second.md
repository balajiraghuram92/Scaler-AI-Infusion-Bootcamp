# ADR-003: Rules first, LLM second, for the requirement match

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** Each must-have requirement can be answered two ways. The requester answers yes or no to a control list (rules). The vendor's policy clauses can be searched and read by a model (policy). The two can disagree, and either can be missing. A risk assessor must not let a weak answer hide a strong one.
- **Options:**
  - (a) Model first, rules as a check. The model decides and rules only confirm.
  - (b) Rules first, model second. A rule that is decided is final, and the model fills only what the rules leave unknown.
  - (c) Average the two. Hard to explain and easy to game.
- **Decision:** (b), with one fixed merge rule in `combine_findings` (`app/graph/nodes.py`):
  1. Rule unknown: take the policy finding (the model answer, after its grader).
  2. Rule `not_met`, or policy `not_met`: `not_met`. A "no" from either side wins.
  3. Otherwise (rule `met`): `met`. Policy citations are attached only when the policy also says `met`.
- **Why:**
  - A requester's "no" is a fact about their own control. It must not be overruled by a clause the model found.
  - A requester's "yes" is a self-declaration with no citation (B's matcher says so). It stands when the rule is decided, because the rule is the requester's answer. The questionnaire step then marks it `needs_evidence`, so the gap is visible.
  - A policy `not_met` is evidence against the vendor, so it wins over a requester's "yes". This is the conservative side for a risk assessor.
- **Call order (a known gap):** CONTRACT.md lists `policy_answers` before `rule_match`, and `policy_answers` calls the model for every must-have requirement. So the model runs even when the rules already decide. The rule still wins in the merge. Skipping the model call when the rule is decided would save cost, but it changes the node contract. That change needs the lead's agreement; it is listed in DESIGN section 12.
- **Consequences:**
  - A `met` can come from a self-declaration alone. A reviewer sees the rationale ("rules: All controls answered yes") and the `needs_evidence` draft. Whether that should be enough for a low-risk result is an open question (DESIGN section 12).
  - The merge rule is short enough to test by hand, which is the point.
- **Tests:** `tests/test_graph_flow.py::test_met_policy_answer_stands_when_grader_supports_it` and `..._becomes_unknown_when_grader_refuses` (the policy path); the low-risk run in `test_low_risk_review_runs_in_order_and_finishes` (rule met, policy unknown, result met). A `combine_findings` unit test for the `not_met` cases is a P1 item for the learner.
- **Revisit when:** a rule can be checked against evidence (for example, a certificate date), or the model call starts costing enough to justify skipping it when the rule is decided.
