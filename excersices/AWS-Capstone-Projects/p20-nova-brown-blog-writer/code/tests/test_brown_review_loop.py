"""Brown's review loop: review, then edit (not rewrite), up to the edit cap. Phase 4 tests.

The cap is 2 here (make_deps defaults to max_edits=2 through make_settings), so the scripted replies stay short.
"""

from __future__ import annotations

import asyncio

from app.graph import run_blog
from tests.fakes import (
    DRAFT_CITED,
    PLAN_1,
    PLAN_2,
    PLAN_3,
    REVIEW_FAIL,
    REVIEW_PASS,
    TOPIC,
    load_brief,
    make_deps,
)


def test_review_passing_first_time_makes_no_edits():
    deps, _, tracer = make_deps([PLAN_1, PLAN_2, PLAN_3, DRAFT_CITED, REVIEW_PASS])

    result = asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert tracer.count("brown.write") == 1
    assert tracer.count("brown.edit") == 0
    assert result.edits == 0
    assert result.status == "passed"


def test_review_loop_stops_at_the_edit_cap_when_review_keeps_failing():
    # Write once. Each failed review is followed by one edit, and the edit replaces the draft.
    replies = [
        PLAN_1, PLAN_2, PLAN_3,
        DRAFT_CITED, REVIEW_FAIL,   # write, review 1: fail, edit 1
        DRAFT_CITED, REVIEW_FAIL,   # edit 1 output, review 2: fail, edit 2
        DRAFT_CITED, REVIEW_FAIL,   # edit 2 output, review 3: fail, but the cap is reached
    ]
    deps, _, tracer = make_deps(replies)

    result = asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert tracer.count("brown.write") == 1
    assert tracer.count("brown.review") == 3
    assert tracer.count("brown.edit") == 2
    assert result.edits == 2
    assert result.status == "needs_work"
    assert result.citations is not None and result.citations.ok is True  # citations still checked
