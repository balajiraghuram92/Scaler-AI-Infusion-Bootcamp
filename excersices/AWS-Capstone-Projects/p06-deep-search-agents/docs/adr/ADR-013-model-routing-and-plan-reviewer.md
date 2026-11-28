# ADR-013: Model routing and the plan reviewer

- **Status:** Accepted, 28 Nov 2026 (build pass, reference default; learner may change). Tested offline with fakes, not run live.
- **Context:** Extraction runs once per page and is the largest cost. The plan decides which pages are read, so a bad plan wastes the whole run. The course's workflow chain is Plan Creator then Plan Reviewer, and extraction goes to a cheaper model (`LLM.small()`).
- **Options:**
  - (a) One model for every call.
  - (b) Route extraction and plan review to a small model; planner and narrative stay on the strong one.
  - (c) A reviewer that can block a run when it fails.
- **Decision:** (b). `get_small_llm` reads `AZURE_HAIKU_SMALL_MODEL_NAME` and falls back to the strong model's name, so routing is off until a second deployment exists. The reviewer reads the brief and the checks only, and may accept or ask for one change with a reason. The loop is bounded: at most three planner calls in all. After the third objection the last plan is used, with a note. A reviewer failure (provider error or two invalid replies) accepts the plan with a note, because the structural rules in `graph/plan.py` still apply. This is fail-open, chosen on purpose.
- **Why:** Option (c) makes a model outage stop every run. A reviewer's objection that repeats is a sign to stop, not to loop.
- **Consequences:**
  - Each run makes one more call (the plan review, 600 tokens in the fixture). `tests/test_run.py` and `tests/test_scorecard.py` expect 10,200 tokens for the fixture (was 9,600).
  - The reviewer can be wrong. Its reason goes to the planner as a note, never as a verdict.
- **Tests:** `tests/test_routing.py`, `tests/test_review.py`.
- **Revisit when:** the small model's extraction misses are measured against the strong model on the gold set (P8).
