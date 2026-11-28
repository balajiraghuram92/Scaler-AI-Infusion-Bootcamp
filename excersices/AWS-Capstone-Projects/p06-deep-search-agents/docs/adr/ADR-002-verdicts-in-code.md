# ADR-002: Verdicts and supersession are computed in code, by date and tier

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** The brief asks for one verdict per check (verified, contradicted or unknown), with the sources behind it. It also asks that facts which change are handled: when two sources disagree, the newer dated source supersedes the older one, and the older claim stays on record.
- **Options:**
  - (a) An LLM judge reads all claims and writes the verdict.
  - (b) Code applies rules to claims that carry a tier, a date and a quote.
  - (c) Keep both claims as "disputed" and never choose.
- **Decision:** (b). The rules, in order:
  1. Only claims that are fresh and not superseded can support a verdict.
  2. Supersession: the newest dated claim with a different value supersedes older claims with other values. A tie on the newest date supersedes nothing.
  3. If the newest fresh values disagree, the verdict is unknown.
  4. The value is corroborated when a tier 1 source states it, or when two distinct tier 1 or 2 domains do. A tier 3 source never corroborates alone.
  5. A corroborated value that matches the asserted value is verified; one that differs is contradicted; anything else is unknown, with a reason.
- **Why:** The rules can be read in one screen and tested with fixed inputs. An LLM judge can be wrong in ways the tests cannot reproduce. Option (c) gives no verdict, which fails the brief. Tier affects only corroboration, because the brief asks for ordering by date.
- **Consequences:**
  - A newer weak source can override an older strong one. This is the brief's rule, and it is listed as a question in DESIGN section 13.
  - Superseded and stale claims stay in `RunResult.claims`, so the analyst can see them.
  - The narrator writes prose from these verdicts, and it cannot change them.
- **Tests:** `tests/test_conflicts.py`, `tests/test_verdicts.py` (fixture hand labels: c1 verified, c2 verified, c3 contradicted, c4 unknown).
- **Revisit when:** labelled live data shows that date-only supersession picks the wrong value often. Then test a rule that needs a tier 1 source to supersede a tier 1 source.

## Amendment, 27 Nov 2026 (fix pass)

- Supersession now uses a 30-day window, as the course does. A different value dated within 30 days of the newest claim leaves every claim in place and makes the verdict unknown ("unresolved"). Ties go to the lowest source id, so reruns agree.
- Corroboration counts distinct origins, not domains. A copy of another page carries that page's origin (ADR-006).
- Each verdict has a noisy-OR confidence over its origins, with tier reliabilities 0.85, 0.7 and 0.3 (`app/checks/verdicts.py`). The course's four resolution outcomes map as: accepted one = verified or contradicted; historical = superseded; unresolved = unknown with conflicting sources; rejected weak = a tier 3 value that cannot corroborate.
- Tests: `tests/test_conflicts.py`, `tests/test_verdicts.py`, `tests/test_run.py` (hand labels: c1 verified, c2 contradicted, c3 contradicted, c4 unknown, c5 contradicted).
