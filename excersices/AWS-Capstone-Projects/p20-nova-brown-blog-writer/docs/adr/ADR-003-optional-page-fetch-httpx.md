# ADR-003: Optional page fetch through httpx behind PageFetcher (replaces Firecrawl)

**Status:** Accepted (26 Nov 2026). Off by default. Not run.

## Context
The course uses Firecrawl to turn pages into clean text. Firecrawl is a paid hosted crawler. Full-page text would help Nova's excerpts, but it adds latency and an extra attack surface (untrusted pages).

## Decision
`app/fetch.py` defines a `PageFetcher` protocol (`async fetch_text(url) -> str`) and `HttpxPageFetcher`, which uses `httpx.AsyncClient` with a 10 s timeout, does not follow redirects, and accepts only text responses. This is a plain REST call to a non-LLM target, so the LangChain-only rule does not apply (`AGENTS.md`).

`FETCH_ENABLED` defaults to `false`. When it is off, `research_round` never calls a fetcher. Fetch runs only for hits that already passed `filter_trusted`.

## Alternatives
- Firecrawl: cleaner text, but paid and another vendor.
- Playwright: handles JavaScript pages, but heavy for an offline-first project.
- Always fetch: rejected because of latency and untrusted input.

## Consequences
- Latency budget in DESIGN section 11 excludes fetch. Turning it on adds up to 150 s worst case (15 fetches at 10 s, because repeated URLs are fetched again in each round; DESIGN section 11).
- Tests use a fake fetcher, so no network is needed.

## Evidence
Offline: `test_research_round_fetches_only_kept_hits` in `test_nova_rounds.py` uses `FakeFetcher` and checks that only kept URLs are fetched. The graph tests run with `fetcher=None`. The real httpx adapter is untested; live check is part of Phase 6 (not run).
