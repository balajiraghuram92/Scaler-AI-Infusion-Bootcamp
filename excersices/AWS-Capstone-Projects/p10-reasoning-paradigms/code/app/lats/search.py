"""The LATS loop: select, expand (propose K trims, score each), simulate (stop if a child hits the target), backpropagate, reflect."""

from dataclasses import dataclass, field
from decimal import Decimal

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.lats import prompts
from app.lats.parse import parse_lesson, parse_proposals, parse_score
from app.lats.tree import Node, all_nodes, backprop, name_of, select, tree_lines
from app.lats.trim_env import TrimState, apply_trim, initial_state, reached_target

NAME = "lats"
MAX_LESSONS = 5  # long-term memory: the last five distinct lessons go into every proposal prompt


@dataclass
class LatsRun:
    best: Node | None
    root: Node
    lessons: list[str]
    llm_calls: int
    steps: list[str] = field(default_factory=list)
    tree: list[str] = field(default_factory=list)  # the site's print_tree: one line per node, indented by depth


def lats_search(
    model: BaseChatModel,
    n_iterations: int = 3,
    k_expand: int = 2,
    max_depth: int = 3,
    start: TrimState | None = None,
) -> LatsRun:
    meter = Meter(model, NAME)
    root = Node(state=start if start is not None else initial_state())
    lessons: list[str] = []
    steps: list[str] = []
    for iteration in range(1, n_iterations + 1):
        node = select(root, k_expand, max_depth)
        steps.append(f"iteration {iteration}: selected {name_of(node)} (N={node.visits}, V={node.value:.2f})")
        if node.depth >= max_depth:
            node.is_terminal = True
            steps.append("max depth reached on this branch; skipped")
            continue
        new = _expand(meter, node, k_expand, lessons, steps)
        if not new:
            steps.append("no valid proposals this round")
            continue
        winners = [child for child, _ in new if child.is_terminal]
        if winners:
            steps.append(f"target reached by {name_of(winners[0])}")
            return _finish(winners[0], root, lessons, meter, steps)
        for child, score in new:
            backprop(child, score)
        best_child = max(new, key=lambda pair: pair[1])[0]
        lesson = parse_lesson(meter.ask(_reflect_prompt(node, best_child)))
        if lesson is None:
            steps.append("reflection had no LESSON line; nothing stored")
        elif lesson not in lessons:
            lessons = (lessons + [lesson])[-MAX_LESSONS:]
            steps.append(f"lesson: {lesson}")
    leaves = [n for n in all_nodes(root) if n.parent is not None and not n.children]
    best = max(leaves, key=lambda n: (n.value, -n.state.tech_exposure_pct)) if leaves else None
    return _finish(best, root, lessons, meter, steps)


def _finish(best: Node | None, root: Node, lessons: list[str], meter: Meter, steps: list[str]) -> LatsRun:
    return LatsRun(
        best=best, root=root, lessons=lessons, llm_calls=meter.llm_calls, steps=steps, tree=tree_lines(root)
    )


def _expand(meter: Meter, node: Node, k: int, lessons: list[str], steps: list[str]) -> list[tuple[Node, float]]:
    """Propose up to k trims in one call, apply each to a copy, then score each child in its own call."""
    reply = meter.ask(f"{prompts.PROPOSE_SYSTEM}\n\n{prompts.propose_prompt(node.state, k, lessons)}")
    new: list[tuple[Node, float]] = []
    for proposal in parse_proposals(reply)[:k]:
        child_state, observation = apply_trim(
            node.state, [str(p) for p in proposal["positions"]], Decimal(str(proposal["percent_each"]))
        )
        child = Node(state=child_state, parent=node, proposal=proposal, observation=observation)
        child.is_terminal = reached_target(child_state)
        node.children.append(child)
        verdict = meter.ask(
            f"{prompts.EVAL_SYSTEM}\n\n{prompts.trajectory(node.state, proposal, child_state, observation)}"
        )
        new.append((child, parse_score(verdict) / 10))  # 1 to 10 becomes 0.1 to 1.0
        steps.append(f"added {name_of(child)}: score {parse_score(verdict)}/10, exposure {child_state.tech_exposure_pct}%")
    if not new:
        steps.append("proposal reply had no readable trims")
    return new


def _reflect_prompt(parent: Node, best: Node) -> str:
    assert best.proposal is not None and best.observation is not None  # children always carry a proposal
    body = prompts.trajectory(parent.state, best.proposal, best.state, best.observation)
    return f"{prompts.REFLECT_SYSTEM}\n\n{body}\n\nThe target was not reached. Reflect on this trajectory."
