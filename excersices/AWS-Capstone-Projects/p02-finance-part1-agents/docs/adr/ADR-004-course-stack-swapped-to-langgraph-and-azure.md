# ADR-004: The course's OpenAI Agents SDK, Gemini, Llama and SQLite stack is replaced by LangGraph and Azure-hosted ChatAnthropic

**Status:** accepted, 27 Nov 2026

## Context
The course labs (Labs 1A to 2F) use the OpenAI Agents SDK (`Agent`, `Runner`, `SQLiteSession`, `function_tool`), OpenAI models, Google Gemini, Llama 3.1 run locally, LlamaIndex ReAct (Lab 2D) and ChromaDB. The repository rule in AGENTS.md says every LLM call goes through LangChain or LangGraph integrations, with provider-agnostic helpers that fail fast. The learner's model endpoint is Azure AI Foundry.

## Options
1. Port each lab as written, one framework per lab.
2. Keep the course's framework for each lab and add a shim.
3. One stack for the whole project: LangGraph `StateGraph`, `ChatAnthropic` on Azure through `get_llm`, and the store interface from ADR-002.

## Decision
Option 3. Map the course pieces as follows.

| Course piece | Here |
|---|---|
| `Agent` plus `Runner.run` | a LangGraph node that calls `ask_json` or `ask_text` |
| `function_tool` | `langchain_core.tools.tool` (`make_ratio_tool`) |
| `SQLiteSession` (Lab 2B notepad) | the `history` list the caller passes into `rebalance_turn` |
| `output_type` dataclass | a Pydantic model parsed from JSON text (ADR-001) |
| ChromaDB episodic cabinet (Lab 2C) | `InMemoryEpisodicStore`; vector search is designed, not built (see the code README) |
| LlamaIndex ReAct (Lab 2D) | the JSON action loop in `agents/ratio_lookup.py` |
| Gemini and Llama comparisons (Lab 1A) | not built: one provider path; the local Llama run needs a GPU and a Hugging Face token, which this build does not set up |
| OpenAI key in `.env` | `AZURE_HAIKU_ENDPOINT`, `AZURE_API_KEY`, `AZURE_HAIKU_MODEL_NAME` |

Model choice follows the course's rule (Section 1.2): data sensitivity first, then reasoning depth. The fictional data here is not confidential, so a hosted Haiku-class model is used.

## Consequences
- One code path for offline tests and live runs. The tests use `GenericFakeChatModel`, so no OpenAI or Gemini fake is needed.
- The Lab 1A model comparison and the Lab 2D streaming Thought lines are not reproduced. They are framework and provider comparisons, not finance skills.
- A reader who knows the course code must relearn the names in the table above. The table is the translation.
