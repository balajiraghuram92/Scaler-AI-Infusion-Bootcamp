# ADR-005: Freshness by field half-life, with a two-half-life window

- **Status:** Accepted, 27 Nov 2026 (fix pass). Not yet run. Replaces the single 365-day window in the 26 Nov version.
- **Context:** One window for every field is wrong. A price list goes stale in months, a security incident stays relevant for years. The site's course gives a half-life per fact (Module 5): uptime 90 days, pricing and sentiment 180, CEO, funding and licence 1 year, security incident 2 years, headquarters 5 years, founding year about 100 years.
- **Options:**
  - (a) One window for every field (the 26 Nov design).
  - (b) Exponential decay only, with the verdict using the score.
  - (c) Per-field half-life, a score of 0.5 ** (age / half-life), and a hard window of two half-lives for the verdict.
- **Decision:** (c). `config/fields.json` holds the half-lives. A claim is `fresh` while it is at most two half-lives old, `stale` beyond that, `future` or `undated` otherwise. Only fresh claims can support a verdict. The score is stored on each claim and shown in the evidence file.
- **Why:** The licence claim in the fixture is dated 14 Aug 2025, which is 470 days before the as-of date. Under (a) it is stale, and the verdict is unknown even though a regulator states it. Under (c) it is fresh, with a score of 0.41. Two half-lives is our own threshold, not the site's: the site uses the score only and does not say where the cut-off is. We record that as a choice.
- **Consequences:**
  - A check key the planner invents gets the default half-life of 365 days. The planner is asked to use the known keys.
  - The score is a number to show, not a weight in the verdict. Weighting by score is an open question (DESIGN section 12).
- **Tests:** `tests/test_sources.py` (window inclusive at two half-lives; score halves each half-life; per-field lookup); `tests/test_config.py` (bad half-life rejected).
- **Revisit when:** labelled live data shows that the two-half-life cut-off is too strict or too loose for a field.
