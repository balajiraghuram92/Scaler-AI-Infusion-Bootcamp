# `assistant` (Unified LangGraph Supervisor)

Top-level supervisor routing user messages via structured output (`IntentDecision`: `bot_id`, `confidence`, `reason`) and `Command(goto=...)` to specialist subgraphs (`trip-buddy`, `nps-analyst`, `doc-rag`, `investment-committee`), reusing their existing graph builders with zero copy-paste.

- Low-confidence (`< CONFIDENCE_THRESHOLD`) or ambiguous intents route to `clarify`.
- `user_id` is read strictly from `RunnableConfig["configurable"]["user_id"]`.
- Per-user episodic memory lives in the `("assistant", user_id)` namespace of the LangGraph `BaseStore` (`AsyncPostgresStore` in live API, `InMemoryStore` in offline tests).

## Patch points
- `PATCH-POINT SA3-a`: `IntentDecision` schema (`schemas.py`) + `supervise` `Command(goto=...)` router (`graph.py`).
- `PATCH-POINT SA3-b`: `CONFIDENCE_THRESHOLD` + low-confidence → `clarify` branch (`graph.py`).
