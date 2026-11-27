"""LATS tree maths: running average, UCT, selection and backpropagation. No model calls."""

import math
from decimal import Decimal

import pytest

from app.lats.tree import Node, backprop, name_of, select, uct
from app.lats.trim_env import TrimState


def _state(exposure: str = "40.0") -> TrimState:
    return TrimState(tech_exposure_pct=Decimal(exposure), target_pct=Decimal("30.0"))


def test_running_average_matches_the_site_example() -> None:
    node = Node(_state())
    node.visits, node.value = 1, 0.5  # one score of 0.5, as in the site's example
    node.update(0.4)
    node.update(0.2)
    assert node.visits == 3
    assert node.value == pytest.approx(0.3667, abs=1e-4)  # the site rounds this to 0.367


def test_an_unvisited_child_has_infinite_uct() -> None:
    assert uct(Node(_state()), parent_visits=5) == math.inf


def test_uct_adds_the_exploration_bonus() -> None:
    root = Node(_state())
    child = Node(_state(), parent=root)
    child.visits, child.value = 1, 0.5
    expected = 0.5 + 1.41 * math.sqrt(math.log(2) / 1)
    assert uct(child, parent_visits=2) == pytest.approx(expected)


def test_select_prefers_the_higher_uct_child_when_fully_expanded() -> None:
    root = Node(_state())
    root.visits = 2
    low = Node(_state("36.0"), parent=root)
    high = Node(_state("36.0"), parent=root)
    low.visits, low.value = 1, 0.4
    high.visits, high.value = 1, 0.5
    root.children = [low, high]
    assert select(root, k_expand=2, max_depth=3) is high


def test_select_stops_at_a_node_that_is_not_fully_expanded() -> None:
    root = Node(_state())
    assert select(root, k_expand=2, max_depth=3) is root  # no children yet, so expand the root


def test_backprop_updates_every_ancestor() -> None:
    root = Node(_state())
    child = Node(_state("36.0"), parent=root)
    leaf = Node(_state("33.6"), parent=child)
    backprop(leaf, 0.2)
    assert (root.visits, child.visits, leaf.visits) == (1, 1, 1)
    assert root.value == pytest.approx(0.2)


def test_names_follow_the_site_convention() -> None:
    root = Node(_state())
    first = Node(_state(), parent=root)
    root.children = [first, Node(_state(), parent=root)]
    second_child = Node(_state(), parent=first)
    first.children = [second_child]
    assert name_of(root) == "root"
    assert name_of(second_child) == "root/c1/c1"
