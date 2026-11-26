"""Node factories. Each factory closes over Deps; nodes return partial state updates and record one trace event."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from app.agents.nova import plan_query
from app.core.schemas import CitationReport, SearchHit, TrustedSource
from app.state import BlogState, Deps
from app.tools import research as research_tools
from app.tools import writing
from app.tools.citations import check_citations

Node = Callable[[BlogState], Awaitable[dict[str, Any]]]


def merge_sources(existing: list[TrustedSource], hits: list[SearchHit]) -> list[TrustedSource]:
    """Append new hits, skipping URLs already seen, and number them S1..Sn in order."""
    seen = {source.url for source in existing}
    merged = list(existing)
    for hit in hits:
        if hit.url in seen:
            continue
        seen.add(hit.url)
        merged.append(TrustedSource(id=f"S{len(merged) + 1}", **hit.model_dump()))
    return merged


def nova_round_node(deps: Deps) -> Node:
    async def nova_round(state: BlogState) -> dict[str, Any]:
        round_no = state.get("rounds_done", 0) + 1
        prior = state.get("queries", [])
        query = await plan_query(state["topic"], state["brief"], round_no, prior, deps.llm)
        result = await research_tools.research_round(
            query,
            round_no,
            deps.search,
            allowlist=deps.settings.allowlist,
            max_age_days=deps.settings.max_source_age_days,
            today=deps.today,
            max_results=deps.settings.max_results,
            fetcher=deps.fetcher,
        )
        sources = merge_sources(state.get("sources", []), result.kept)
        deps.tracer.event(
            "nova.round",
            {"round": round_no, "kept": len(result.kept), "dropped": result.dropped, "total_sources": len(sources)},
        )
        return {"rounds_done": round_no, "queries": [*prior, query], "sources": sources}

    return nova_round


def brown_write_node(deps: Deps) -> Node:
    async def brown_write(state: BlogState) -> dict[str, Any]:
        draft = await writing.write_draft(
            state["brief"], deps.style_guide, state.get("sources", []), deps.llm,
            feedback=state.get("feedback", ""),
        )
        deps.tracer.event("brown.write", {"edit": state.get("edits", 0), "chars": len(draft)})
        return {"draft": draft}

    return brown_write


def brown_review_node(deps: Deps) -> Node:
    async def brown_review(state: BlogState) -> dict[str, Any]:
        review = await writing.review_draft(
            state["draft"], deps.style_guide, state.get("sources", []), deps.llm
        )
        deps.tracer.event(
            "brown.review",
            {"edit": state.get("edits", 0), "passed": review.passed, "issues": len(review.issues)},
        )
        return {"review": review, "feedback": "\n".join(review.issues)}

    return brown_review


def brown_edit_node(deps: Deps) -> Node:
    async def brown_edit(state: BlogState) -> dict[str, Any]:
        edits = state.get("edits", 0) + 1
        deps.tracer.event("brown.edit", {"edits": edits})
        return {"edits": edits}

    return brown_edit


def citation_check_node(deps: Deps) -> Node:
    async def citation_check(state: BlogState) -> dict[str, Any]:
        sources = state.get("sources", [])
        draft = state.get("draft", "")
        if not sources:
            status, report = "no_sources", CitationReport(ok=False)
        else:
            report = check_citations(draft, {s.id for s in sources})
            review = state.get("review")
            if not report.ok:
                status = "citation_failed"
            elif review is not None and review.passed:
                status = "passed"
            else:
                status = "needs_work"
        deps.tracer.event("citation.check", {"ok": report.ok, "status": status, "sources": len(sources)})
        return {"citations": report, "status": status}

    return citation_check
