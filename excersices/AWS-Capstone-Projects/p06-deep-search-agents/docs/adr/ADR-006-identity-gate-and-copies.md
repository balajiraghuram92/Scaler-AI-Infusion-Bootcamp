# ADR-006: Identity is a gate, and copies share one origin

- **Status:** Accepted, 27 Nov 2026 (fix pass). Not yet run.
- **Context:** The site's course makes two points that the 26 Nov design missed. First, a page about a look-alike company (the UK "Nimbus Pay Ltd") can be authoritative, fresh and complete, and still be about the wrong company. Second, a press release copied word for word on five sites is one source, not five.
- **Options:**
  - (a) Identity as a weight in a score.
  - (b) Identity as a gate: below the threshold the page is rejected, whatever its other scores.
  - (c) Copy detection by URL or domain only.
  - (d) Copy detection by text overlap (5-word shingles and Jaccard similarity).
- **Decision:** (b) and (d). The identity score is the share of four anchors found in the text (name, city, country, industry), with the official domain as a full match and a listed look-alike as zero. The gate is 0.5, the course's threshold. A page at or above the gate is used; below it, the page is recorded as `identity_rejected`. Copies: two used pages with 5-word Jaccard similarity of at least 0.8 share an origin. The better page (lower tier, then earlier date, then URL) is the origin, and a copy carries the origin's domain into corroboration.
- **Why:** With (a), the UK page scores 0.82 in the course's own example, so its CEO would reach the report. With (c), a syndicated wire story on two domains would look like two confirmations.
- **Consequences:**
  - A page that names the company but no other anchor (for example "NimbusPay said on Monday") scores 0.25 and is rejected. We accept that; the report lists the rejected page under security notes so the analyst can see it.
  - The ablation (`validate=False`) turns both off. The scorecard then shows the leak (`tests/test_scorecard.py`).
- **Tests:** `tests/test_identity.py` (official domain, look-alike, gate boundary); `tests/test_copies.py` (copy takes origin domain); `tests/test_run.py` (a copy of one article does not corroborate; the look-alike is rejected end to end).
- **28 Nov amendment (owner decision, reference default):** a page that names another city from the profile (`other_cities`, whole-word match) scores 0.0 whatever its other anchors. Same name and industry in another city is another company. Trade-off: a page about a real branch in another city is rejected. Test: `tests/test_identity.py` (the strict xfail is now a passing test).
- **Revisit when:** live pages show many false rejections on the four anchors, or on a city.
