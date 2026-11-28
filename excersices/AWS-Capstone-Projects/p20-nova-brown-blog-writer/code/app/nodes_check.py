"""Citation check node: the last gate before the result. Writes article.md when there is a draft and sources."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from app.core.schemas import CitationReport
from app.state import BlogState, Deps
from app.tools.citations import check_citations
from app.tools.files import write_text
from app.tools.references import number_citations

Node = Callable[[BlogState], Awaitable[dict[str, Any]]]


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
        if deps.article_dir is not None and draft and sources:
            write_text(deps.article_dir, "article.md", number_citations(draft, sources))  # [n] markers + References
        deps.tracer.event("citation.check", {"ok": report.ok, "status": status, "sources": len(sources)})
        return {"citations": report, "status": status}

    return citation_check
