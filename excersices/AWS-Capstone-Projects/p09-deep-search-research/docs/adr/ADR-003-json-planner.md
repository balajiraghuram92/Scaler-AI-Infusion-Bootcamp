# ADR-003: Planner output as JSON text, parsed into Pydantic

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** The plan must become a typed object, and it must run offline in tests. `FakeListChatModel` cannot bind tools or run `with_structured_output`. `GenericFakeChatModel` could return tool calls, but that ties the test to one provider's tool-call shape.
- **Options:**
  - (a) Tool calling or `with_structured_output`.
  - (b) JSON in plain text, parsed with `ResearchPlan.model_validate_json`.
  - (c) Free text, split into lines.
- **Decision:** (b). The prompt asks for JSON only. Code strips a Markdown code fence if the model adds one, then validates. Invalid JSON, prose, empty items or more than five items raise `PlanError`.
- **Consequences:**
  - The same code path runs offline and against any chat model.
  - The model may ignore the format. The run then ends as `failed` with no searches. There is no retry in v1, and the error text holds only the count of validation errors, not the model's reply.
  - The five-item limit is enforced twice: by the schema, and by the budget cut.
- **Tests:** `tests/test_planner.py`.
- **Revisit when:** a provider's structured-output mode is reliable enough to drop the parser, or when we want one retry that sends the parse error back to the model.
