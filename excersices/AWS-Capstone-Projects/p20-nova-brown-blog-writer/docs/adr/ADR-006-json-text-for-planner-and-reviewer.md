# ADR-006: JSON text parsed into Pydantic for the planner and the reviewer

**Status:** Accepted (26 Nov 2026). Not run.

## Context
Nova's query planner and Brown's reviewer must return structured data. The course uses `with_structured_output`. `FakeListChatModel` cannot run `with_structured_output` or bind tools, so the offline path would need a different class.

## Decision
The model returns JSON text. `parse_json_model(text, model_cls)` in `app/core/llminfo.py` validates it with Pydantic v2 and raises `ValueError` on bad JSON or a bad shape. The prompt asks for JSON only. Tests script the reply as a JSON string in `FakeListChatModel`.

Writing (`write_draft`) returns plain text, so it needs no parsing.

## Alternatives
- `with_structured_output`: cleaner, but not runnable offline with the fake model.
- `GenericFakeChatModel` with tool calls: works offline, but this project has no tools bound to the model.
- Regex on free text: fragile.

## Consequences
- The same parse path runs offline and live. One code path.
- No automatic retry in v1. A bad reply fails the run. A retry policy is an open question for Phase 8.

## Evidence
Offline: `test_nova_rounds.py` includes a bad planner reply that raises. `test_brown_review_loop.py` scripts reviewer JSON. Live: not run.

## Update, 27 Nov 2026 (open-items pass)

- The reviewer's reply is `{"reviews": [...]}`, parsed into `Review` (`app/core/schemas.py`). `Review.passed` is true when the list is empty. The cap of five reviews is enforced in code (`app/tools/writing.py`), not only in the prompt.
- Judges (`app/evals/judge.py`) use the same parse path. Each section of an article gets its own `Verdict` (`{"passed", "reason"}`), so the judge reply shape did not change.
- The Verdict and Review shapes are tested offline with scripted replies: `tests/test_writing.py`, `tests/test_judge_sections.py`.
