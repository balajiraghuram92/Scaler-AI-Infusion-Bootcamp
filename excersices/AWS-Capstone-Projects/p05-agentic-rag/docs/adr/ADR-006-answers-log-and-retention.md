# ADR-006: Every question and reply is written to a local answers log, on by default

Status: accepted (27 Nov 2026). Amends the data-retention rule in `docs/DESIGN.md` (sections 2, 7 and 8), which said no question text is logged.

## Context

The site keeps a diary: every question, reply and journey is appended to `answers_log.md`, so the learner can compare runs. This is the learning tool the site asks for, and the phase 8 timing run reads it.

The original design said question text is not stored or logged. That rule protects users of a handbook service in production. This project is a learning build run on the learner's own machine, with one fictional handbook and the learner's own questions.

## Decision

- `Settings.answers_log` defaults to `answers_log.md` (env `ANSWERS_LOG`). `app/core/answers_log.py` appends one entry per question: a time stamp, the question, the reply and the journey line.
- An empty `ANSWERS_LOG` turns logging off. It writes nothing and does not create the file.
- The file is listed in `code/.gitignore`, so it is not committed.
- Nothing is sent anywhere. The log is a local file on the learner's machine.
- For a production service built from this design, the rule goes back to "not logged" (set `ANSWERS_LOG` to empty and do not add the write).

## Alternatives

| Option | Why not |
|---|---|
| Keep "question text is never logged" and skip the diary | Drops the site's compare-runs step and the phase 8 evidence trail. |
| Log to stdout only | Lost when the terminal closes; no comparison across runs. |
| Log to a database table | Adds a store and a schema to a learning step. A later option. |

## Consequences

- Good: runs can be compared; the timing run has a record.
- Good: off with one setting, and the gitignore keeps the file out of the repo.
- Cost: questions may contain personal text if the learner types it. The README says the log is local, and the file should be deleted before sharing a folder.
- Cost: the design's retention row changes for this project only.

## When to revisit

- The project is used with real users or real documents. Then turn logging off by default and add a retention period.
