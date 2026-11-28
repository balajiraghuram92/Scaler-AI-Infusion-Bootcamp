"""Nova nodes: one research round per pass, then compile (scrape the best sources and write research.md).

Each node returns a partial state update and records one trace event.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from app.agents.nova import plan_query
from app.config import MAX_SCRAPES
from app.core.schemas import SearchHit, TrustedSource
from app.state import BlogState, Deps
from app.tools import research as research_tools
from app.tools.files import record_round, write_text
from app.tools.links import extract_links
from app.tools.media import ingest_media
from app.tools.relevance import select_for_scrape
from app.tools.research_file import render_research
from app.tools.scrape import scrape_sources

Node = Callable[[BlogState], Awaitable[dict[str, Any]]]


def merge_sources(
    existing: list[TrustedSource], hits: list[SearchHit], query: str
) -> list[TrustedSource]:
    """Append new hits, skipping URLs already seen, and number them S1..Sn in order."""
    seen = {source.url for source in existing}
    merged = list(existing)
    for hit in hits:
        if hit.url in seen:
            continue
        seen.add(hit.url)
        merged.append(TrustedSource(id=f"S{len(merged) + 1}", query=query, **hit.model_dump()))
    return merged


def nova_round_node(deps: Deps) -> Node:
    async def nova_round(state: BlogState) -> dict[str, Any]:
        round_no = state.get("rounds_done", 0) + 1
        prior = state.get("queries", [])
        query = await plan_query(state["topic"], state["brief"], round_no, prior, deps.planner_llm)
        result = await research_tools.research_round(
            query,
            round_no,
            deps.search,
            allowlist=deps.settings.allowlist,
            max_age_days=deps.settings.max_source_age_days,
            today=deps.today,
            max_results=deps.settings.max_results,
        )
        sources = merge_sources(state.get("sources", []), result.kept, query)
        if deps.article_dir is not None:  # the round's query and kept URLs go to .nova/round_NN.json (27 Nov pass)
            record_round(deps.article_dir, round_no, query, [hit.url for hit in result.kept])
        deps.tracer.event(
            "nova.round",
            {"round": round_no, "kept": len(result.kept), "dropped": result.dropped, "total_sources": len(sources)},
        )
        return {"rounds_done": round_no, "queries": [*prior, query], "sources": sources}

    return nova_round


def nova_compile_node(deps: Deps) -> Node:
    async def nova_compile(state: BlogState) -> dict[str, Any]:
        sources = list(state.get("sources", []))
        scraped = 0
        if deps.fetcher is not None and sources:  # fetch_enabled=false skips this step
            chosen = select_for_scrape(sources, state["topic"], MAX_SCRAPES)
            report = await scrape_sources(chosen, deps.fetcher)  # raises ResearchStepFailed if all fail
            scraped = len(report.texts)
            sources = [
                source.model_copy(update={"excerpt": report.texts[source.url]})
                if source.url in report.texts
                else source
                for source in sources
            ]
        notes = []
        if deps.repos is not None or deps.videos is not None:  # GitHub and YouTube links from the brief (27 Nov pass)
            notes = await ingest_media(extract_links(state.get("brief", "")), deps.repos, deps.videos, deps.llm)
        research = render_research(sources, notes)
        if deps.article_dir is not None and sources:
            write_text(deps.article_dir, "research.md", research)
        deps.tracer.event("nova.compile", {"sources": len(sources), "scraped": scraped, "media": len(notes)})
        return {"sources": sources, "research": research}

    return nova_compile
