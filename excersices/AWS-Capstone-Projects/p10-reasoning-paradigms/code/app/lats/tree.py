"""The LATS tree: nodes, the UCT formula, selection and backpropagation. Pure Python, no model calls."""

import math
from collections.abc import Iterator

from app.lats.trim_env import TrimState

EXPLORATION_WEIGHT = 1.41  # about sqrt(2), as in site 6.8


class Node:
    """One node = the portfolio AFTER this node's trade. The root is the starting portfolio."""

    def __init__(self, state: TrimState, parent: "Node | None" = None, proposal: dict | None = None,
                 observation: str | None = None) -> None:
        self.state = state
        self.parent = parent
        self.proposal = proposal
        self.observation = observation
        self.children: list[Node] = []
        self.depth = 0 if parent is None else parent.depth + 1
        self.visits = 0  # N(s): how many scores have flowed through this node
        self.value = 0.0  # V(s): running average of those scores, between 0 and 1
        self.is_terminal = False

    def update(self, score: float) -> None:
        """V_new = (V_old * (N - 1) + score) / N, the running average, after N grows by one."""
        self.visits += 1
        self.value = (self.value * (self.visits - 1) + score) / self.visits


def uct(child: Node, parent_visits: int, weight: float = EXPLORATION_WEIGHT) -> float:
    """Average so far plus a bonus for being visited rarely compared with the parent. Never tried means infinity."""
    if child.visits == 0:
        return math.inf
    return child.value + weight * math.sqrt(math.log(max(parent_visits, 1)) / child.visits)


def select(root: Node, k_expand: int, max_depth: int) -> Node:
    """Walk down by the best UCT until a node that is terminal, too deep, or not yet fully expanded."""
    node = root
    while not node.is_terminal and node.depth < max_depth and len(node.children) >= k_expand:
        node = max(node.children, key=lambda child: uct(child, node.visits))
    return node


def backprop(leaf: Node, score: float) -> None:
    node: Node | None = leaf
    while node is not None:
        node.update(score)
        node = node.parent


def all_nodes(node: Node) -> Iterator[Node]:
    yield node
    for child in node.children:
        yield from all_nodes(child)


def name_of(node: Node) -> str:
    if node.parent is None:
        return "root"
    return f"{name_of(node.parent)}/c{node.parent.children.index(node) + 1}"


def tree_lines(root: Node) -> list[str]:
    return [
        f"{'  ' * n.depth}{name_of(n)}: N={n.visits} V={n.value:.2f} exposure={n.state.tech_exposure_pct}%"
        for n in all_nodes(root)
    ]
