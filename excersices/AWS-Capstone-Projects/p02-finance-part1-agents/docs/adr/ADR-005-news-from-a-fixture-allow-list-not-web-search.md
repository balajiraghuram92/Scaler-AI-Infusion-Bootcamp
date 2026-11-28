# ADR-005: News comes from a fictional fixture with a source allow-list, not from a hosted web search tool

**Status:** accepted, 27 Nov 2026

## Context
Lab 2E uses the OpenAI hosted `WebSearchTool` and restricts it to Reuters with an instruction in the prompt. The desk's rules are one trusted source, a two-day window and a link for every item. Live search results change every day, so the offline tests cannot be repeatable, and a prompt-only source rule is not enforceable.

## Options
1. Hosted web search with a prompt that says "Reuters only".
2. A web search tool in code, with the source and date checked after the reply.
3. A fictional news fixture (`tests/fixtures/blue_harbor_news.json`) with each item's source, date and https link, and a code check (`finance/news_rules.py`) with an allow-list.

## Decision
Option 3 for this build. The allow-list is `ALLOWED_SOURCES`, which names the fictional source "Harbor Wire (fictional)". It stands in for "Reuters only". The window is `WINDOW_DAYS = 2` ending on the run's `as_of` date. Links are `https://harbor-wire.example/...`, which is a reserved example domain, so no link points at a real site. A live build would replace the fixture loader with a search adapter behind the same `NewsItem` contract, and the same checks would run on its results.

## Consequences
- Tests are repeatable and offline. The window check is exact (dates in the fixture are chosen against the as-of date).
- The fixture does not prove that a live search finds Reuters items. That is a live eval, not run here.
- The learner must not publish the fictional links as real sources. The fixture says so in its name.
