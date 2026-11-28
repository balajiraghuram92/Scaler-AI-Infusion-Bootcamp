# ADR-007: Deterministic checks run before the LLM evaluator, and the evaluator only sees drafts that pass them

**Status:** accepted, 27 Nov 2026

## Context
Lab 2E puts a second agent in charge of checking the news digest. The evaluator is an LLM, so it can miss a stale date or a missing source, and it costs a model call every round. The desk's three rules (allowed source, two-day window, a cited id for each item) are mechanical.

## Options
1. LLM evaluator only (the course design).
2. Code checks only.
3. Code checks first; the LLM rubric judges what code cannot judge (accuracy, guidance coverage, invented numbers).

## Decision
Option 3. In `agents/news_loop.py`, `evaluate_news` calls `finance/news_rules.check_news_draft` first. Any problem fails the round with the first three messages as feedback, and the model is not called. Only a draft that passes reaches the rubric evaluator. The loop limit (3 writer rounds) is unchanged.

## Consequences
- A stale or unsourced bullet costs no evaluator call. Test: `test_news_loop.py::test_a_stale_source_fails_the_round_without_asking_the_evaluator`.
- The rubric can still pass a wrong claim that cites a real, in-window item. That is a live-eval question (DESIGN section 10).
- The window and allow-list are configuration in code. A reviewer can read them; a prompt cannot change them.
