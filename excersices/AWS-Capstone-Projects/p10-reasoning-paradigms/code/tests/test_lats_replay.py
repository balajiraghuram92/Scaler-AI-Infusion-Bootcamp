"""LATS replay: scripted replies reproduce the site's tree (6.8), with 12 calls for 3 rounds."""

import json
from decimal import Decimal
from pathlib import Path

from app.lats.search import lats_search
from app.lats.tree import all_nodes, name_of
from app.lats.trim_env import TrimState, initial_state
from tests.fakes import scripted

SITE = Path(__file__).resolve().parent / "fixtures" / "site_worked_examples.json"


def _replies() -> list[str]:
    return json.loads(SITE.read_text(encoding="utf-8"))["lats_replay"]


def test_replay_reproduces_the_site_tree_and_best_leaf() -> None:
    run = lats_search(scripted(_replies()), n_iterations=3, k_expand=2, max_depth=3)
    assert run.llm_calls == 12
    nodes = {name_of(n): n for n in all_nodes(run.root)}
    assert run.root.visits == 6
    assert round(run.root.value, 2) == 0.40
    assert (nodes["root/c1"].visits, round(nodes["root/c1"].value, 2)) == (3, 0.43)
    assert (nodes["root/c2"].visits, round(nodes["root/c2"].value, 2)) == (3, 0.37)
    assert nodes["root/c2"].state.tech_exposure_pct == Decimal("36.0")
    assert nodes["root/c1/c1"].value == 0.5 and nodes["root/c1/c1"].state.tech_exposure_pct == Decimal("32.2")
    assert nodes["root/c1/c2"].value == 0.4
    assert nodes["root/c2/c1"].value == 0.4 and nodes["root/c2/c2"].value == 0.2
    assert name_of(run.best) == "root/c1/c1"  # the best leaf has the highest V
    assert run.tree[0] == "root: N=6 V=0.40 exposure=40.0%"  # the print_tree lines come from the search itself
    assert run.tree[1].startswith("  root/c1: N=3 V=0.43")  # indented one level, with the visits and value from above


def test_lessons_are_stored_one_per_round() -> None:
    run = lats_search(scripted(_replies()), n_iterations=3, k_expand=2, max_depth=3)
    assert len(run.lessons) == 3
    assert all(lesson.startswith("When ") for lesson in run.lessons)


def test_a_child_that_reaches_the_target_ends_the_search_early() -> None:
    start = TrimState(tech_exposure_pct=Decimal("40.0"), target_pct=Decimal("33.6"))
    run = lats_search(scripted(_replies()[:3]), n_iterations=3, k_expand=2, max_depth=3, start=start)
    assert run.llm_calls == 3  # one proposal and two scores, no reflection
    assert name_of(run.best) == "root/c1"


def test_unreadable_proposals_do_not_crash_and_give_no_best() -> None:
    run = lats_search(scripted(["no json"] * 3), n_iterations=3, k_expand=2, max_depth=3)
    assert run.llm_calls == 3
    assert run.best is None
    assert "proposal reply had no readable trims" in run.steps


def test_default_start_is_forty_percent_against_a_thirty_target() -> None:
    state = initial_state()
    assert state.tech_exposure_pct == Decimal("40.0") and state.target_pct == Decimal("30.0")
