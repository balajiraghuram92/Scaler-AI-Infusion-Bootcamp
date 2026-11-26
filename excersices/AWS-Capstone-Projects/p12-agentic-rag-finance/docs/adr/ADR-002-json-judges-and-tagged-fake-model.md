# ADR-002: JSON for every judge and grader, and a tag-routed fake model for tests

**Status:** Accepted (design). Untested.

## Context

Patterns 2, 3, 4, 5, 6, 8 and the triad each need a structured answer from the model: a route, a list of queries, a grade, a verdict or a score. Code must act on that answer. The offline tests need a model double that gives the same results every run.

## Decision

1. Every structured answer is JSON, parsed into a Pydantic model in `app/llm/outputs.py`. Bad output returns `None`, and the caller fails closed: the router searches every domain, a grader counts as insufficient, a chunk counts as irrelevant, a judge scores 0.0, and a checker counts as not approved.
2. Tests use `ScriptedChatModel`. It reads the `[[TASK: name]]` tag at the start of each prompt and returns the scripted reply for that task. A list of replies is served in call order, and its last item repeats. An unknown task raises an error.

## Alternatives

- **`FakeListChatModel`** (the template's default). It returns replies in order and wraps around silently. These patterns call the model a different number of times, depending on retries, hops and revisions. A wrong count would then get the wrong reply without any error.
- **`GenericFakeChatModel`.** Fits tool calls. This project does not use tool calls, so it adds nothing.
- **Regex over free text.** Brittle, and it hides format drift.

## Consequences

- The tag is visible text in the live prompt. It also labels each call in logs, which helps when reading traces. It is part of the prompt, not a test-only branch: the live model receives the same prompts.
- `ScriptedChatModel` depends on `TASK_PATTERN` from the prompts module. If a tag is renamed, the tests fail at once with a clear message.
- A bad reply from a live model does not raise. It shows up as a `steps` entry such as `model output was not valid ChunkGrade JSON`.

## Evidence

- `tests/test_json_and_citations.py` covers fenced JSON, prose, and out-of-range values.
- `tests/test_triad.py::test_unreadable_judge_output_scores_zero_and_fails` covers a judge with unreadable output.
- Read statically. Untested.
