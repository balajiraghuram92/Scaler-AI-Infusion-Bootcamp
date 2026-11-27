# ADR-003: Page fetch through httpx behind PageFetcher, run once at the end (replaces Firecrawl)

**Status:** Accepted (26 Nov 2026, amended 27 Nov fix pass). On by default, capped at five pages. Not run.

## Context
The site uses Firecrawl to turn pages into clean text. Firecrawl is a paid hosted crawler. Full-page text makes Brown's sources much stronger, but fetching adds latency and an extra attack surface (untrusted pages).

## Decision
`app/fetch.py` defines a `PageFetcher` protocol (`async fetch_text(url) -> str`) and `HttpxPageFetcher`, which uses `httpx.AsyncClient` with a 10 s timeout, does not follow redirects, and accepts only text responses. This is a plain REST call to a non-LLM target, so the LangChain-only rule does not apply (`AGENTS.md`).

Changed in the fix pass: the scrape runs once, in `nova_compile`, after the three rounds, and only for the best five sources chosen by `select_for_scrape` (`app/tools/relevance.py`). Before, `research_round` fetched every kept hit in every round, so the same URL was fetched again. `scrape_sources` (`app/tools/scrape.py`) runs with a concurrency limit of 4 and the 10 s timeout, and raises `ResearchStepFailed` when every page fails.

`FETCH_ENABLED` defaults to `true` (the site's behaviour). Set it to `false` to skip the scrape step; then Brown writes from search snippets only.

## Alternatives
- Firecrawl: cleaner text, but paid and another vendor (ADR-008).
- Playwright: handles JavaScript pages, but heavy for an offline-first project.
- Fetch every hit in every round: rejected because of latency, repeated URLs and untrusted input.

## Consequences
- Latency budget in DESIGN section 11 now includes the scrape: five pages, four at a time, at most about 20 s with a 10 s timeout.
- Tests use fake fetchers, so no network is needed.
- The httpx adapter has never run against a real site. Live check is Phase 6 (not run).

## Evidence
Offline: `test_scrape.py` covers success, partial failure, all-failed stop, timeout, the concurrency limit, and that `research_round` no longer takes a fetcher. The real httpx adapter is untested.

## Update, 27 Nov 2026 (open-items pass)

- The GitHub reader (`app/tools/media_clients.py`) is also plain REST to a non-LLM service, so it uses `httpx.AsyncClient` in the same way. It is closed after each run (`app/graph.py::run_blog`, with `close_fetcher` in `app/fetch.py`). The page fetcher is closed the same way.
