"""Nova stops after three rounds, merges duplicates, and fails loudly on a bad planner reply. Phase 3 tests.

Note: app.graph imports Phase 4 to 6 modules at the top in the final code. During Phase 3, stage 3.2 says which
import lines to leave out until their phase. The reference file shows the final state.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from app.graph import run_blog
from tests.fakes import (
    DRAFT_CITED,
    PLAN_1,
    PLAN_2,
    PLAN_3,
    REVIEW_PASS,
    TOPIC,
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
    assert all(source.query == PLAN_1_QUERY for source in result.sources)  # kept from round 1
    assert result.status == "passed"


PLAN_1_QUERY = json.loads(PLAN_1)["query"]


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
    # parse_json_model raises a ValueError whose message says "not valid QueryPlan JSON". nova_round has no
    # retry policy, so LangGraph re-raises it from graph.ainvoke. The run stops before any search is made.
    deps, search, _ = make_deps(["this is not json"])

    with pytest.raises(ValueError, match="not valid QueryPlan JSON"):
        asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert search.calls == []
