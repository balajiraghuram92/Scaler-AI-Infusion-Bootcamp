"""Brown nodes: diagrams, write, review and edit. Each returns a partial state update and records one trace event.

Review comments are fed to an edit, not to a rewrite: the editor changes the draft it already has (site R2).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from app.state import BlogState, Deps
from app.tools import writing
from app.tools.diagrams import find_diagram_requests, generate_diagrams
from app.tools.editing import edit_whole
from app.tools.files import version_name, write_text

Node = Callable[[BlogState], Awaitable[dict[str, Any]]]


def _save_version(deps: Deps, edits: int, text: str) -> None:
    if deps.article_dir is not None:
        write_text(deps.article_dir, version_name(edits), text)


def brown_media_node(deps: Deps) -> Node:
    async def brown_media(state: BlogState) -> dict[str, Any]:
        requests = find_diagram_requests(state.get("brief", ""))
        media = await generate_diagrams(requests, deps.llm) if requests else []  # no requests, no LLM call
        deps.tracer.event("brown.media", {"diagrams": len(media)})
        return {"media": media}

    return brown_media


def brown_write_node(deps: Deps) -> Node:
    async def brown_write(state: BlogState) -> dict[str, Any]:
        draft = await writing.write_draft(
            state["brief"],
            deps.style_guide,
            state.get("sources", []),
            deps.llm,
            media=state.get("media", []),
            examples=deps.examples,
        )
        _save_version(deps, state.get("edits", 0), draft)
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
            {"edit": state.get("edits", 0), "passed": review.passed, "reviews": len(review.reviews)},
        )
        feedback = "\n".join(f"{item.location}: [{item.profile}] {item.comment}" for item in review.reviews)
        return {"review": review, "feedback": feedback}

    return brown_review


def brown_edit_node(deps: Deps) -> Node:
    async def brown_edit(state: BlogState) -> dict[str, Any]:
        edits = state.get("edits", 0) + 1
        draft = await edit_whole(state["draft"], state.get("feedback", ""), deps.llm)
        _save_version(deps, edits, draft)
        deps.tracer.event("brown.edit", {"edits": edits, "chars": len(draft)})
        return {"edits": edits, "draft": draft}

    return brown_edit
