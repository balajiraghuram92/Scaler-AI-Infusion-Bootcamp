# STAGES.md template: micro-stages for tutoring

Written 26 Nov 2026. Each project's `docs/STAGES.md` follows this template exactly. It is the script a tutor model (for example a fast Gemini model) follows when it teaches one project, so it must hold everything the tutor needs. A tutor that only reads this file and the reference files it points to should teach at the same quality as a strong model.

The learner writes all code in `excersices/Capstone-Practice/pNN-<slug>/`. The reference code in `excersices/AWS-Capstone-Projects/pNN-<slug>/code/` is an answer key. It is never pasted as the answer, and it was never run, so it can be wrong.

## File layout

```markdown
# pNN <project name>: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/pNN-<slug>/`. Reference: `excersices/AWS-Capstone-Projects/pNN-<slug>/code/`.

## Module warm-up (once, before Phase 1)
3 to 4 concept questions for the whole project, each with an answer key in a <details> block.

## Phase N: <name from PHASES.md>
One line: what this phase delivers, and its "done when" from PHASES.md.

### Stage N.1: <short name>
(the stage block below)

### Stage N.2: ...
```

## The stage block (every stage has all of these, in this order)

1. **Goal:** one sentence, what exists after this stage.
2. **Files the learner creates or edits:** paths under the learner folder.
3. **Reference:** reference file paths with line ranges, for example `code/app/policy/answer.py:12-48`. Read the real file and use the real line numbers. This is what the tutor quotes from in the "Reference fix" dropdown. The tutor does not generate a new solution.
4. **Concepts to look up:** the exact names (imports, classes, functions, flags), for example `langgraph.types.interrupt`, `Decimal.quantize`, `hmac.compare_digest`.
5. **Concept questions before coding:** 2 or 3 questions. Each has an answer key inside `<details><summary>Answer key (tutor only)</summary>...</details>`.
6. **Pseudocode:** numbered plain steps with the names to look up. No finished code.
7. **Learner writes:** a micro-checklist of what to type, in order. Each item is small, for example "a function `chunk_markdown(text, max_words, overlap)` that returns a list of `Chunk`".
8. **Review checklist (tutor):** 4 to 8 specific checks on the learner's code for this stage. Each check must be concrete and checkable by reading, for example "`ValueError` message names the missing variables but never prints values" or "the user_id filter is applied before ranking, not after".
9. **Common mistakes:** 2 to 4 mistakes a learner is likely to make here, and how to spot each one.
10. **Verify:** the exact command, run from the learner folder, for example `pytest tests/test_chunk.py -q`, plus what a pass looks like. If the stage has no test yet, say what to check by hand.
11. **Known reference issues:** anything from the reference `code/README.md` "Review pass" or "Verify on first install" lists, or the README open-items table, that touches this stage. Write "none" if there are none.
12. **Recall questions after the stage:** 3 questions, each with the points a good answer must contain, inside a `<details>` block.
13. **Done when:** the condition that moves the learner to the next stage.

## Phase end (after the last stage of each phase)

- **Evidence Ledger prompt:** remind the tutor to report *Ran & Passed*, *Read statically* and *Untested*.
- **Four senior interview questions** grounded in the code just written, each with a short answer hint in a `<details>` block. Reuse or extend the questions in PHASES.md and DESIGN.md section 13. Do not repeat the same four in every phase.

## Rules for writing STAGES.md

- **2 or 3 stages per phase**, as AGENTS.md says. Group files that share a data flow, so each stage can be written and tested together.
- Every line number must come from reading the real reference file. If a file is long, give the function's line range.
- Keep pseudocode free of finished code. Answer keys go in `<details>` blocks.
- Fold in the reference's known issues, so the tutor warns the learner before the learner hits them.
- Write for a tutor model that is fast but literal: be specific, name things exactly, and avoid "etc." or "as needed".
- Pronouns: write about the learner as "you" or "the learner". Never assign a gender.
- Length: about 40 to 80 lines per phase. The whole file is usually 400 to 800 lines.
