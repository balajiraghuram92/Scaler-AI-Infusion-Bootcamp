# ADR-004: LangChain chat model and a message list, not the OpenAI Responses API

- **Status:** Accepted for v1. Revisit in P9 when the hosted web search (P8) is built.
- **Date:** 27 Nov 2026

## Context

The site's reference uses the OpenAI Responses API directly: `responses.create`, `previous_response_id` for memory, and the hosted `web_search` tool. The repo rule says every LLM call goes through LangChain or LangGraph (AGENTS.md, "Coding & architecture rules"), and the provider is set by environment (Anthropic or an OpenAI-compatible endpoint). Two things in the site's design conflict with that rule: the vendor SDK, and the server-side conversation id.

## Decision

- Model calls go through `get_llm()` (`core/llminfo.py`), which returns a LangChain `BaseChatModel`. No vendor SDK in `app/`.
- Conversation memory is `ChatSession.messages`, a list of LangChain messages. Each call sends the whole list, with the system prompt first. `new()` clears it. Nothing is stored on a server.
- The site's "instructions on every call" hint is met by construction: the system prompt is the first message of every call.

## Alternatives

1. **OpenAI Responses API with `previous_response_id`.** Matches the site line for line. Breaks the repo rule and ties the project to one vendor. The server keeps the history, which we cannot inspect or trim.
2. **LangGraph checkpointer for memory.** Durable and inspectable. Adds a graph and a store for one terminal session. Trip Buddy already shows that cost (ADR-003).
3. **A message list with a size cap.** Chosen with the cap left open (DESIGN open question 3).

## Trade-offs

- **Cost:** the whole history is resent on every call, so each follow-up costs more than the server-side id would. Measured in P7 as input tokens per run.
- **Consecutive human messages:** after a step limit or a model error, the next question adds a second human message in a row. Some providers merge them; the offline tests use a fake model that does not care. Check on the first live run.
- **Web search:** the hosted search is a provider-specific tool. v1 wires a Tavily `web_search` tool through LangChain (`app/tools/search.py`, injectable, offline-tested). The provider-hosted search tool through `get_llm()` is still not built; revisit this ADR if it is.

## Evidence (offline)

- `test_loop.py`: `test_chat_memory_carries_the_first_question_into_the_second` and `test_new_clears_the_conversation`.
- `test_llminfo.py`: the provider switch builds a LangChain model with no network call.
