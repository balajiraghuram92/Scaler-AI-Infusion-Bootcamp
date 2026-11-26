# ADR-002: LLM returns JSON text parsed into Pydantic, not with_structured_output

**Status:** Accepted.

**Context:** The coverage check needs a typed verdict (`covered`, `not_covered`, `unclear`, plus clause ids). LangChain offers `with_structured_output`, but `FakeListChatModel` cannot run it, and tests must run offline with the same code path as production (`AGENTS.md`, offline testing rules).

**Decision:** The prompt asks for a JSON object. `coverage.py` parses the text with `json.loads` and validates it with `CoverageVerdict` (Pydantic v2). A parse or validation failure gets one retry with a stricter prompt, then routes the claim to review. Tests use `GenericFakeChatModel` to return scripted JSON text.

**Alternatives rejected:**
- `with_structured_output`: cleaner in production, but it needs a model that supports tool or JSON modes and cannot be faked by `FakeListChatModel`. The offline tests would then test a different code path.
- Regex on free text: brittle and hides the clause ids the validator needs.

**Consequences:**
- One extra line of parsing code. The same parse runs offline and against a live provider.
- The retry costs an extra LLM call in rare cases. It is counted in the cost budget (DESIGN.md section 11).
- Recorded so a later move to `with_structured_output` is a deliberate change, not drift.
