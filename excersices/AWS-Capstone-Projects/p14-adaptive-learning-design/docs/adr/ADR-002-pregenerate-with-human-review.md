# ADR-002: Pre-generate variants, human review before serving, capped on-miss fallback

**Status:** accepted (design). Code in `code/app/generator.py`, `code/app/batch.py`, `code/app/reviews.py`.

## Context

Learners need fast answers, so the LLM cannot run on the read path. The product also requires that no unreviewed text is ever shown. An LLM cost cap is required (F7).

## Options

1. **Generate on every request:** too slow and too expensive at 10M reads a day. Output could be served unreviewed.
2. **Batch only:** cheap and reviewed, but a new concept with no content returns nothing until the next batch.
3. **Batch plus on-miss fallback behind the cap (chosen):** the batch job fills the catalogue. A miss with no approved version triggers at most one generation per key, only if the daily cap allows it.
4. **Auto-approve by a second LLM judge:** cheaper than humans, but there is no offline evidence yet that it is accurate. Use as a live eval later (DESIGN section 10).

## Decision

Option 3. Both paths call one function, `VariantGenerator.generate(lesson_id, level)`. It writes a `pending_review` row. Only a reviewer's approval makes a variant servable.

- Miss with no approved version: the outcome cache and the generation lock make one generation per process (DESIGN section 12, item 7). The reply is 202 `pending_review`, or 503 when the cap is reached or generation fails.
- Reject: the variant stays rejected. The next miss generates a new version (version 2, 3, ...).
- Approve: pointer and outcome caches are invalidated. The next read is 200.

## Consequences

- Served text is always approved. Enforced by the SQL filter `status = 'approved'`, not by the cache (test: `test_lessons_api.py::test_unapproved_variant_is_never_served`).
- Read traffic can cause spend, so the cap is part of the read path's failure handling.
- Human review is the bottleneck: about 300 reviewer hours per catalogue version (DESIGN section 11). A judge model could sample-check later, but it does not replace first-version review.
- The LLM provider is injected (`llm` argument to `build_container`), so tests use `CountingFakeLLM` and production uses `get_llm`.
