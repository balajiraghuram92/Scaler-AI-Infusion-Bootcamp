# ADR-008: Vendor swaps and out-of-scope items from the site page

**Status:** Accepted (27 Nov 2026, fix pass). Not run.

## Context
The site names Gemini, Perplexity, Firecrawl and Opik. The learner's stack is Azure AI Foundry with LangChain (`AGENTS.md`, ADR-001). Some site items are paid hosted services that cannot be run offline or faked honestly.

## Decision
| Site item | What we do | Why |
|---|---|---|
| Gemini models | Azure OpenAI through `get_llm` (ADR-001). Planner and writer use separate deployment variables | Learner's stack (`AGENTS.md`) |
| Perplexity search (default) | Tavily through `SearchClient` (ADR-002). Out of scope for Perplexity | A second paid search provider is not needed; the protocol lets one be added |
| Firecrawl scraping | `httpx` through `PageFetcher` (ADR-003) | Paid hosted crawler; plain REST is enough for text pages |
| Opik tracing and evals | `Tracer` protocol with a local JSONL sink and a logged App Insights stub (Phase 7). Opik is out of scope | Hosted service with an account; the JSONL file keeps every LLM call traceable offline |
| Gemini 2.5 Pro as judge | Judge uses the planner or writer deployment in a live run. Out of scope for a separate judge model | Same stack rule as above |

## Alternatives
- Keep the site's vendors and mock them: rejected, because a mock tells us nothing about the vendor's behaviour.

## Consequences
- The architecture diagram and the scope table in `docs/DESIGN.md` name these swaps.
- A reader comparing with the site sees the same steps with different vendors.

## Evidence
Read statically: `app/core/llminfo.py`, `app/search/`, `app/fetch.py`, `app/core/tracing.py`. Untested live.
