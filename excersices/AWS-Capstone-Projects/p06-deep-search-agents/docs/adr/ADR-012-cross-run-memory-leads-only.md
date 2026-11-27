# ADR-012: Cross-run memory holds leads, never evidence

- **Status:** Accepted, 28 Nov 2026 (build pass, reference default; learner may change). Tested offline, not run live.
- **Context:** The course lists context and memory as a layer. A user who runs the same partner file again should not start from nothing. But a stored source is not a fact about today, and a store that can change a verdict would let an old page decide a new one.
- **Options:**
  - (a) No memory.
  - (b) Memory that feeds the verdict rules (a remembered source counts as a claim).
  - (c) Memory as leads: remembered sources are listed in the report, and a run must fetch and read them again before any claim can use them.
- **Decision:** (c). `app/memory.py` keeps a SQLite table of (user_id, url, domain, check key, score, date). Only sources that were `used` in a complete run, with a score of at least 0.6, are kept. A row expires after 365 days. Every query filters on `user_id`, which the caller passes in and a model never chooses. The table has no page text.
- **Why:** With (b), a look-alike remembered once would keep affecting verdicts. With (c), memory can only suggest where to look.
- **Consequences:**
  - A user with no memory gets the same report as before.
  - Leads from an earlier run are listed under "Leads from your earlier runs (not evidence)". `test_memory.py` shows a planted look-alike lead leaves every verdict unchanged.
  - Sharing one SQLite file between users is safe only because of the filter. A multi-tenant deployment needs real access control in front of it (not built).
- **Tests:** `tests/test_memory.py`.
- **Revisit when:** users ask for remembered sources to be re-read automatically, or the store grows past one user's file.
