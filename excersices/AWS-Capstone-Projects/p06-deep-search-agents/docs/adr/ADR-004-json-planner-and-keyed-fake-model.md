# ADR-004: JSON text for the planner and claim extraction, with a keyed fake model in tests

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** The planner returns checks, and the extractor returns claims. Both are structured. The brief requires JSON parsed into a Pydantic model. The tests must run offline, with no network and no keys.
- **Options:**
  - (a) Tool calling or `with_structured_output`, which LangChain offers on chat models.
  - (b) JSON in the reply text, parsed with `model_validate_json` after stripping code fences.
  - (c) Free text, with regular expressions to find the values.
- **Decision:** (b). The fake for tests is `KeyedFakeChatModel`, a `BaseChatModel` that returns the scripted reply whose marker appears in the prompt. The marker is the first line of each prompt (`[PLAN]`, `[EXTRACT]`, `[NARRATE]`).
- **Why:** `FakeListChatModel` cannot bind tools and cannot run `with_structured_output`, so (a) cannot run offline with the standard fakes. (c) is fragile. With (b), the production path and the test path are the same function. A keyed reply also does not depend on the order in which parallel workers call the model. The same code runs with any chat model that returns text.
- **Consequences:**
  - A reply that is not valid JSON, or that has extra fields, is an error. The planner returns `failed`; an extractor reply is recorded as `invalid reply` for that page.
  - Each test that needs a different reply passes a `replies` override by marker key.
  - The recorded prompts let tests check what the model was shown.
- **Tests:** `tests/test_planner.py` (valid, fenced, prose and duplicate-id replies); `tests/fakes.py` (keyed model and clock); every end-to-end test.
- **Revisit when:** the provider's tool-calling or structured-output path is needed for a feature that text parsing cannot do, or when the offline fake can bind tools.
