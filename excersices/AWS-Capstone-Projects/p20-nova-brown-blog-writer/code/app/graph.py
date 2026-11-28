"""Orchestrator: Nova (3 rounds) -> compile -> Brown (diagrams, write, review and edit up to the cap) -> check.

Routing rules live here, not in prompts, so the limits hold even when the model misbehaves.
"""

from __future__ import annotations

import os
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from app.config import NOVA_ROUNDS, load_examples, load_profiles, load_settings, profiles_block, profiles_path
from app.core.callbacks import TraceCallback
from app.core.llminfo import get_llm
from app.core.schemas import ArticleResult
from app.core.tracing import build_tracer
from app.fetch import HttpxPageFetcher, close_fetcher
from app.nodes import nova_compile_node, nova_round_node
from app.nodes_brown import brown_edit_node, brown_media_node, brown_review_node, brown_write_node
from app.nodes_check import citation_check_node
from app.search.factory import get_search_client
from app.tools.media_clients import HttpxRepoReader, UnwiredTranscriptReader
from app.state import BlogState, Deps


def route_after_nova(state: BlogState) -> str:
    return "nova_round" if state.get("rounds_done", 0) < NOVA_ROUNDS else "nova_compile"


def route_after_compile(state: BlogState) -> str:
    return "brown_media" if state.get("sources") else "citation_check"  # never write on empty research


def review_router(max_edits: int):
    """The edit cap is read from settings and enforced here, not in a prompt."""

    def route_after_review(state: BlogState) -> str:
        review = state["review"]
        if review.passed or state.get("edits", 0) >= max_edits:
            return "citation_check"
        return "brown_edit"

    return route_after_review


def build_blog_graph(deps: Deps):
    builder = StateGraph(BlogState)
    builder.add_node("nova_round", nova_round_node(deps))
    builder.add_node("nova_compile", nova_compile_node(deps))
    builder.add_node("brown_media", brown_media_node(deps))
    builder.add_node("brown_write", brown_write_node(deps))
    builder.add_node("brown_review", brown_review_node(deps))
    builder.add_node("brown_edit", brown_edit_node(deps))
    builder.add_node("citation_check", citation_check_node(deps))

    builder.add_edge(START, "nova_round")
    builder.add_conditional_edges("nova_round", route_after_nova, ["nova_round", "nova_compile"])
    builder.add_conditional_edges("nova_compile", route_after_compile, ["brown_media", "citation_check"])
    builder.add_edge("brown_media", "brown_write")
    builder.add_edge("brown_write", "brown_review")
    builder.add_conditional_edges(
        "brown_review", review_router(deps.settings.max_edits), ["brown_edit", "citation_check"]
    )
    builder.add_edge("brown_edit", "brown_review")
    builder.add_edge("citation_check", END)
    return builder.compile()


async def run_blog(deps: Deps, topic: str, brief: str) -> ArticleResult:
    try:
        return await _run(deps, topic, brief)
    finally:
        await close_fetcher(deps.fetcher)  # the page fetcher holds a connection pool; close it on every path
        await close_fetcher(deps.repos)    # the GitHub reader holds one too


async def _run(deps: Deps, topic: str, brief: str) -> ArticleResult:
    graph = build_blog_graph(deps)
    state = await graph.ainvoke(
        {
            "topic": topic,
            "brief": brief,
            "rounds_done": 0,
            "queries": [],
            "sources": [],
            "media": [],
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


def build_live_deps(article_dir: Path | None = None) -> Deps:
    """Real adapters from the environment. Fails fast on any missing setting."""
    settings = load_settings()
    tracer = build_tracer(settings.appinsights_connection, settings.trace_file)
    callbacks = [TraceCallback(tracer)]  # one event per LLM call
    writer = get_llm(max_tokens=1600).with_config(callbacks=callbacks)
    planner = get_llm(max_tokens=200, deployment_var="AZURE_OPENAI_PLANNER_DEPLOYMENT").with_config(
        callbacks=callbacks
    )
    return Deps(
        search=get_search_client(),
        llm=writer,
        planner_llm=planner,
        settings=settings,
        style_guide=profiles_block(load_profiles(profiles_path())),
        examples=load_examples(settings.examples_dir),
        tracer=tracer,
        fetcher=HttpxPageFetcher() if settings.fetch_enabled else None,
        article_dir=article_dir,
        repos=HttpxRepoReader(os.getenv("GITHUB_TOKEN") or None),  # public repos work without a token
        videos=UnwiredTranscriptReader(),  # YouTube links are listed as "not read" until a client is chosen
    )
