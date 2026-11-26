"""Orchestrator: Nova (3 rounds) -> Brown write -> review -> edit (max 2) -> citation check.

Routing rules live here, not in prompts, so the limits hold even when the model misbehaves.
"""

from __future__ import annotations

from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.config import MAX_EDITS, NOVA_ROUNDS, load_settings, load_style_guide, style_guide_path
from app.core.llminfo import get_llm
from app.core.schemas import ArticleResult
from app.core.tracing import build_tracer
from app.fetch import HttpxPageFetcher
from app.nodes import (
    brown_edit_node,
    brown_review_node,
    brown_write_node,
    citation_check_node,
    nova_round_node,
)
from app.search.factory import get_search_client
from app.state import BlogState, Deps


def route_after_nova(state: BlogState) -> Literal["nova_round", "brown_write", "citation_check"]:
    if state.get("rounds_done", 0) < NOVA_ROUNDS:
        return "nova_round"
    if not state.get("sources"):
        return "citation_check"  # nothing to cite: status becomes no_sources
    return "brown_write"


def route_after_review(state: BlogState) -> Literal["brown_edit", "citation_check"]:
    review = state["review"]
    if review.passed or state.get("edits", 0) >= MAX_EDITS:
        return "citation_check"
    return "brown_edit"


def build_blog_graph(deps: Deps):
    builder = StateGraph(BlogState)
    builder.add_node("nova_round", nova_round_node(deps))
    builder.add_node("brown_write", brown_write_node(deps))
    builder.add_node("brown_review", brown_review_node(deps))
    builder.add_node("brown_edit", brown_edit_node(deps))
    builder.add_node("citation_check", citation_check_node(deps))

    builder.add_edge(START, "nova_round")
    builder.add_conditional_edges("nova_round", route_after_nova)
    builder.add_edge("brown_write", "brown_review")
    builder.add_conditional_edges("brown_review", route_after_review)
    builder.add_edge("brown_edit", "brown_write")
    builder.add_edge("citation_check", END)
    return builder.compile()


async def run_blog(deps: Deps, topic: str, brief: str) -> ArticleResult:
    graph = build_blog_graph(deps)
    state = await graph.ainvoke(
        {
            "topic": topic,
            "brief": brief,
            "rounds_done": 0,
            "queries": [],
            "sources": [],
            "edits": 0,
            "feedback": "",
        }
    )
    return ArticleResult(
        status=state["status"],
        draft=state.get("draft", ""),
        edits=state.get("edits", 0),
        review=state.get("review"),
        citations=state.get("citations"),
        sources=state.get("sources", []),
        rounds=state.get("rounds_done", 0),
        queries=state.get("queries", []),
    )


def build_live_deps() -> Deps:
    """Real adapters from the environment. Fails fast on any missing setting."""
    settings = load_settings()
    return Deps(
        search=get_search_client(),
        llm=get_llm(max_tokens=1600),
        settings=settings,
        style_guide=load_style_guide(style_guide_path()),
        tracer=build_tracer(settings.appinsights_connection),
        fetcher=HttpxPageFetcher() if settings.fetch_enabled else None,
    )
