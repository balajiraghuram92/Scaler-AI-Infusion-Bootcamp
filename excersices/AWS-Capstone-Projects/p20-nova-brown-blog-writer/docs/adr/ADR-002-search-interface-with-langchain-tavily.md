# ADR-002: Web search behind a SearchClient interface (langchain-tavily)

**Status:** Accepted (26 Nov 2026). Adapter written, not run.

## Context
The course uses the Tavily SDK. Nova needs web search results it can test offline. Azure AI Search is planned for Project A and should not be used here without need.

## Decision
`app/search/base.py` defines a `SearchClient` protocol with `async search(query, max_results) -> list[SearchHit]`. `app/search/tavily.py` implements it with `langchain_tavily.TavilySearch`, which is a LangChain tool. `app/search/factory.py` builds it from `SEARCH_PROVIDER` (default `tavily`) and raises `ValueError` if `TAVILY_API_KEY` is missing. Tests pass a `FakeSearch` from `tests/fakes.py`.

The adapter accepts three result shapes: a dict with `results`, a bare list, or a JSON string. Anything else raises `ValueError`. This is because the exact return shape of `TavilySearch` when called with a dict is unverified (DESIGN open question 1).

## Alternatives
- Tavily SDK directly: fewer layers, but a different interface from the LangChain stack.
- Azure AI Search: managed and enterprise-grade, but reserved for Project A.
- Calling Tavily over httpx: rejected. The LLM rule says LangChain for models, and a search tool is better used through its LangChain integration.

## Consequences
- Nova depends on an interface. The network is never touched in pytest.
- A new provider is one adapter file.
- The shape check is strict. An unexpected shape fails loudly instead of returning empty sources.

## Evidence
Offline: wrapper parity tests use the fake client. Live: `test_tavily_shape` in Phase 6 (not run yet).
