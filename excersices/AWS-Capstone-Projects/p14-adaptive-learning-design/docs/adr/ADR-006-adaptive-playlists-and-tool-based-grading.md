# ADR-006: Adaptive playlists with validated LLM ordering, and tool-based grading

**Status:** accepted (fix pass, 27 Nov 2026). Code in `code/app/playlist.py`, `code/app/sequencer.py`, `code/app/adaptive.py`, `code/app/grading.py`, `code/app/feedback.py`, `code/app/quiz.py`.

## Context

Personalisation needs an LLM, but a 500 ms P99 and the cost budget rule out an LLM call per request (DESIGN section 1). The site's answer is to prepare a playlist in the background and serve from it. Grading must be exact, because marking a correct answer wrong is the worst outcome for a learner, and the LLM must not decide it.

## Options for playlists

1. **LLM on the request path:** breaks the latency budget and the cost budget.
2. **Playlist popped on the request path, refilled in the background (chosen):** the request does one atomic pop, or one SQL query on the cold path.
3. **Precomputed next lesson per learner in the database:** simpler, but less adaptive, and it still needs the refill.

## Options for ordering

1. **Rule-based only:** no personalisation.
2. **LLM orders a pool, and the reply is validated (chosen):** the reply must be JSON with `lesson_ids`, 20 to 30 entries (1 to 3 in tests), no duplicates, and every id from the pool. Any failure falls back to rule-based order (unseen lessons first).
3. **LLM invents lessons:** rejected outright. The LLM only orders what exists.

## Options for grading

1. **LLM judges the answer:** a probabilistic verdict on a closed question.
2. **Deterministic check, LLM writes the words (chosen):** `grading.is_correct` decides. The LLM may call a `check_answer` tool with no arguments to read the verdict, and writes one line. If it skips the tool, errors, or its line would reveal the answer key, a fixed line is used.

## Decision

- Playlist keys are `(learner_id, level)`, which is `playlist:{learner_id}:{level}` in the Redis form. Pop is atomic (LPOP). A playlist expires as a whole after `PLAYLIST_TTL_SECONDS`.
- Refill runs as a background task after a `completed` event, or when a session starts with the playlist below `PLAYLIST_REFILL_BELOW`. A per-learner lock stops two refills at once. A five-minute scan (`adaptive.scan`) is the safety net; its scheduler is outside this build.
- Session start: warm path pops until it finds a lesson that is still approved; cold path runs one rule-based query (random among approved, not completed, not in the last 20 events).
- Quizzes are served only for lessons approved at the learner's level. Every graded answer writes `quiz_passed` or `quiz_failed` with score 100 or 0.

## Consequences

- At site scale the sequencing cost is large (DESIGN section 11). The rule-based order is the default in practice; the LLM order is a measured option (DESIGN section 12, item 12).
- A refill that fails leaves the playlist short and the cold path serves the learner. Nothing waits on the LLM.
- The feedback model sees the learner's answer as data. The verdict does not depend on it, so the worst a prompt injection can do is change a line of wording, and the answer-key check catches a line that gives the answer.
- Tests: `test_playlist.py`, `test_adaptive.py`, `test_sessions_api.py`, `test_grading.py`.
