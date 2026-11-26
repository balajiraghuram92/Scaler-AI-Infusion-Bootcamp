"""Nova stops after three rounds, merges duplicates, and fails loudly on a bad planner reply."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.graph import run_blog
from app.tools.research import research_round
from tests.fakes import (
    ALLOWLIST,
    DRAFT_CITED,
    PLAN_1,
    PLAN_2,
    PLAN_3,
    REVIEW_PASS,
    TODAY,
    TOPIC,
    FakeFetcher,
    FakeSearch,
    load_brief,
    load_hits,
    make_deps,
)


def test_nova_stops_after_three_rounds_and_dedupes_sources():
    deps, search, tracer = make_deps([PLAN_1, PLAN_2, PLAN_3, DRAFT_CITED, REVIEW_PASS])

    result = asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert len(search.calls) == 3
    assert tracer.count("nova.round") == 3
    assert result.rounds == 3
    expected_queries = [json.loads(plan)["query"] for plan in (PLAN_1, PLAN_2, PLAN_3)]
    assert result.queries == expected_queries
    assert [source.id for source in result.sources] == ["S1", "S2"]  # same hits in rounds 2 and 3 add nothing
    assert result.status == "passed"


def test_nova_keeps_going_when_a_round_finds_no_trusted_hits():
    untrusted_only = FakeSearch(load_hits()[3:5])  # undated, and a domain not on the allowlist
    deps, search, tracer = make_deps([PLAN_1, PLAN_2, PLAN_3], search=untrusted_only)

    result = asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert len(search.calls) == 3
    assert result.rounds == 3
    assert result.sources == []
    assert result.status == "no_sources"
    assert tracer.count("brown.write") == 0  # nothing to cite, so Brown never writes


def test_bad_planner_reply_fails_the_run():
    # Expected behaviour: parse_json_model raises a plain ValueError whose message says
    # "not valid QueryPlan JSON" (pydantic's ValidationError is itself a ValueError).
    # nova_round sets no retry policy, so LangGraph re-raises that ValueError from
    # graph.ainvoke. The run stops in round 1, before any search is made.
    deps, search, _ = make_deps(["this is not json"])

    with pytest.raises(ValueError, match="not valid QueryPlan JSON"):
        asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert search.calls == []


def test_research_round_fetches_only_kept_hits():
    fetcher = FakeFetcher()
    result = asyncio.run(
        research_round(
            "basin rainfall",
            1,
            FakeSearch(load_hits()),
            allowlist=ALLOWLIST,
            max_age_days=365,
            today=TODAY,
            max_results=10,
            fetcher=fetcher,
        )
    )

    assert sorted(fetcher.urls) == sorted(hit.url for hit in result.kept)
    assert len(fetcher.urls) == 2  # the five dropped hits are never fetched
    assert all(hit.excerpt.startswith("Excerpt for") for hit in result.kept)
