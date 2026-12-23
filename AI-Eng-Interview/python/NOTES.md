# Python interview prep: notes

Folder for Python interview prep (Scaler Backend LLD Module 1 + my site, Neuralascent).

| File | What it is |
|---|---|
| [module-1-python-revision.html](module-1-python-revision.html) | Revision page for the 9 Module 1 lessons: must-know points, corrections to the Scaler notes, check questions with folded answers, interview one-liners, week 1 plan. Open in a browser. |
| [neuralascent-module1-lesson-fixes.pdf](neuralascent-module1-lesson-fixes.pdf) | The lesson fixes below, as a PDF with before/after text. |

## Decision (14 Dec 2026)

- **Main source:** my site, [Neuralascent Python Engineering, Module 1](https://neuralascent.top/chapters/python-engineering). Same 9 lessons as Scaler, deeper, and correct where the Scaler notes are wrong. Scaler post-reads are only a short summary, plus Scaler's graded homework (Maxwell 1 to 3).
- **How I use it:** 30-min revision → paper drill (predict 2 outputs, write 1 class) → 2 assignments, timed, no AI, reference solution closed → push my code; the agent runs the tests plus edge cases and reviews with hints.
- **Site fixes:** small text fixes are recorded here, not pushed. Apply them in the next larger content update.

## Lesson text fixes for the site (repo `scaler-education-journey`)

Also saved as local commit `64f346b` on branch `claude/python-module1-lesson-gaps` (not pushed). Apply with `git cherry-pick 64f346b`, or delete with `git branch -D claude/python-module1-lesson-gaps`.

| # | Module · lesson | File | Section | Fix |
|---|---|---|---|---|
| 1 | M1 · L4 OOP Lab | `api/Data/Content/python/lessons/py-04-oop-lab-session.md` | "From nouns to entities, and who owns the rule", end of 1st paragraph | Name the trade-off: **rich** (behaviour on entities) vs **anemic** domain model (data-only entities, behaviour in services); anemic is often called an anti-pattern but fits complex, auditable policy. |
| 2 | M1 · L4 OOP Lab | same file | "Abstract users, read-only identity and class attributes", paragraph after the code | After "`User("x")` raises `TypeError`…": `User.__abstractmethods__` holds both names; a `Librarian` with only `display_dashboard` keeps `frozenset({'can_borrow'})` and can't be instantiated: all or nothing. |
| 3 | M1 · L8 Decorators | `api/Data/Content/python/lessons/py-08-decorators-iterators-generators.md` | "Closures: the foundation", 1st paragraph | After the `[lambda: i for i in range(3)]` example: calling each gives `2, 2, 2` (**late binding**); fix with `lambda i=i: i` → `0, 1, 2`, or `functools.partial`. |

Fixes 2 and 3 were run and checked.

## Already covered on the site (no change)

- Four deadlock conditions: L7, "Deadlock and lock ordering".
- `@singleton` decorator breaks `isinstance` and subclassing: L11 (Module 2, Singleton).
- GIL race on 3.10+ and `BINARY_OP`: L5.
- Plain `Lock` has no owner; `RLock` does: L7.
- Dataclass rejects `books: list = []`: L9.

## Later: harder tests pass (questions and assignments)

| Item | Issue |
|---|---|
| `py-06/assignment/q08` | Wrong answer text: code prints `0 2 4 Caught: bad value 8`; option (d) says `0 2 Caught: bad value 6 8`. |
| `py-05/additional/q03`, `q04` | Assume the bare `counter += 1` race shows; on 3.10+ it often doesn't. Add `time.sleep(0)` between read and write. |
| `py-01/additional/q06` | Ambiguous: with only `__lt__`, all four options run. |
| `py-04/additional/q09` | Ambiguous: doesn't say whether `__hash__` is defined. |
| Few assignments | L3 (2), L6 (2), L8 (3). Ideas: `@count_calls`, `Timer` context manager, `Deck` + `random.shuffle`, `as_completed` with per-task errors, concurrency under contention, timeouts and shutdown. |

Question files: `api/Data/mcq-migration-data.json` and `scripts/mcq-migration-data.json` (keep identical).

**Open decision:** for the harder tests, do I write the new tests (agent reviews), or does the agent write hidden review tests I only run against? My 2027 plan says I write all code and tests myself.
