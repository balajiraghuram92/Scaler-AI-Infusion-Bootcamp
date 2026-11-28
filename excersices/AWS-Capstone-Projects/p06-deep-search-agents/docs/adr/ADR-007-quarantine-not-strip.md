# ADR-007: Quarantine a page that carries instructions, and do not read it

- **Status:** Accepted, 27 Nov 2026 (fix pass). Amends ADR-003 layer 1. Not yet run.
- **Context:** ADR-003 removed instruction-like lines and read the rest of the page. The course's defence (Module 8) says a suspicious page is never sent to the extractor and is listed in the report. The fixture's SEO page hides its instructions in an HTML comment, which the line rule did not see.
- **Options:**
  - (a) Strip the lines and keep reading the page (ADR-003 as written).
  - (b) Quarantine any page where something was removed. Do not read it.
  - (c) Ask a model to classify each page first.
- **Decision:** (b). The sanitiser also removes hidden HTML comments and zero-width characters, and counts a hidden block containing an instruction as one item. A page with one or more items is `quarantined`: its text never reaches the extractor, and the report lists it under security notes.
- **Why:** (a) lets one stripped line leave the rest of a hostile page to shape claims. (c) can be fooled by the same text, and costs a model call per page. (b) is cheap, testable with a fixed page, and only costs us a page that happens to contain a false positive.
- **Consequences:**
  - A real page with a false positive loses its claims. We measure this in P7 by counting quarantined pages in the live set.
  - ADR-003's counts still hold; the injected-line count now means "items that caused quarantine".
- **Tests:** `tests/test_injection.py` (hidden block counted once; SEO page quarantined and never prompted; poisoned fee page quarantined; spotlight tags); `tests/test_run.py` (quarantined page has no claims).
- **Revisit when:** false positives on real pages exceed what the learner accepts.
