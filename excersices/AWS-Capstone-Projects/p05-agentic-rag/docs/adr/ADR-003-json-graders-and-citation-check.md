# ADR-003: JSON text graders parsed into Pydantic, plus a deterministic citation check first

Status: accepted (26 Nov 2026).

## Context

The router and the three checks (document grader, grounding grader, answer grader) must return a small, typed answer. Two rules apply. Offline tests must run with scripted replies, and the repo rule prefers JSON text parsed into a Pydantic model. The `FakeListChatModel` used for offline tests cannot bind tools or run `with_structured_output`. Ollama and Azure also differ in what structured output they support.

Separately, the citation check has to catch a claim that cites the wrong passage or an id that was never retrieved. A model judge can do that, but it costs a call and cannot prove that an id exists.

## Decision

**Structured output.** Each router and grader returns JSON text. `parse_model` strips `<think>` blocks and code fences, takes the outer `{...}` object, and validates it with Pydantic. Each caller chooses the failure:

| Caller | Unreadable output becomes |
|---|---|
| `parse_route` | `pdf` (the handbook is the default source) |
| `parse_grade` | `no` (fail closed: an unreadable grader never lets a passage or a claim through) |
| `generate` | `draft = None`, which the citation check reports, so the loop retries |

**Citation check.** `find_citation_problems` runs before the LLM graders and flags four things: no draft, a claim with no citation, a citation to an id outside the evidence, and a claim whose content terms have less than `min_coverage` (default 0.6) overlap with the cited text. A flagged draft skips both LLM graders and goes straight to the loop. Only drafts that pass go to the grounding grader for a semantic check.

## Alternatives

| Option | Why not |
|---|---|
| `with_structured_output` | Needs a tool-calling or JSON-mode model. Not testable offline with `FakeListChatModel`. Differs between Ollama and Azure. |
| Tool calling for the graders | Needs `GenericFakeChatModel` and tool-call scripting for every role, which is noisy. Adds a second code path. |
| LLM-only citation check | Costs a model call per claim set and cannot prove an id exists. |
| Regex-only check | Cannot judge a paraphrase that goes beyond the cited text. That job belongs to the grounding grader. |
| Fail open (unreadable grader means `yes`) | Lets unchecked claims through. The opposite of the goal. |

## Consequences

- Good: every model output has one parser, one failure rule and one test file (`test_parsing.py`, `test_graders.py`).
- Good: unknown or invented citation ids never reach the reply, because the check is code.
- Cost: term overlap has no synonyms, and word-form matching only strips a plural `s`, then `ing` or `ed` (review pass). "charged" does not match "charge", so a correct claim can still be flagged as unsupported. The loop then retries or widens, which costs a call. The grounding grader is the semantic check that could overrule it, but the design keeps the deterministic check as a hard gate. Phase 8 measures how often this happens (the false-flag rate).
- Cost: JSON that is valid but wrong in content still passes the parser. Only the graders and the eval catch that.

## When to revisit

- The store moves to embeddings (phase 9). Then the citation check may compare embedding similarity as well, and the coverage threshold must be re-measured.
- Suffix stripping is in place (review pass). If the false-flag rate from phase 8 is still high, accept the grounding grader's verdict when the claim matches the cited text semantically, or move to embeddings.
