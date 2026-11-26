# ADR-001: Numbers come from code; the LLM writes narrative only

- **Status:** accepted (changes learner design N3 for this build)
- **Date:** 26 Nov 2026

## Context
The learner's design makes each analyst a tool-calling agent. The LLM calls `get_nps_overview` and `get_nps_by_segment`, then copies the numbers into a `ScoreReport`. The brief needs exact figures with signs, and the fact check can only catch errors after the writer has run. Copy errors are the most likely failure, and a model that copies numbers cannot be unit-tested offline.

## Decision
Each analyst node runs its tools in Python first and builds a `facts` dict. The LLM gets the facts and returns a small JSON narrative (`ScoreNarrative`, `VocNarrative`, `ChurnNarrative`, `PlanNarrative`). The node merges facts and narrative into a typed report (`ScoreReport` and the others). The LLM never sets a number, a rate or a rank.

## Alternatives
1. **Keep tool-calling analysts (learner N3).** Keeps the LLM in control of drill-downs. Numbers are copied by the model and can only be checked after the fact.
2. **Tool-calling with a structured output schema that holds numbers.** Same copy risk, plus a richer test fake is needed.
3. **Facts in code, narrative from the LLM (chosen).**

## Consequences
- Good: every figure is reproducible from pandas and covered by a hand-count test. Offline tests need no tool-calling support in the fake.
- Good: the fact check guards the writer's copy of the figures, not the analysts'.
- Cost: the analysts are less agentic. The LLM cannot choose which segment to drill into. Drill-downs are fixed (channel and product, in the worst month).
- Revisit: if the learner wants the LLM to choose drill-downs, bring back `bind_tools` for the score analyst only, and keep the numbers in code.

## Verify
- `test_nps_maths.py::test_monthly_nps_matches_hand_values` checks the numbers the score analyst reports.
- `test_graph_flow.py::test_nothing_is_saved_before_the_approval_decision` shows the whole chain runs offline.
