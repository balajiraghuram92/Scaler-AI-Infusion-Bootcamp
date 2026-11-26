"""Paradigm 6: tree of thoughts. Breadth-first search with beam width 2 and depth 2, scored by the model."""

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.parsing import find_json_object, parse_answer
from app.core.prompts import ANSWER_FORMAT, render_task
from app.core.schemas import Result, Task

NAME = "tree_of_thoughts"
BEAM_WIDTH = 2  # the tree is two levels deep: propose and score, then expand and score (see run)
BRANCH = 3


def run(task: Task, model: BaseChatModel) -> Result:
    meter = Meter(model, NAME)
    steps: list[str] = []
    # Depth 1: propose BRANCH first-pass thoughts from the root, score them, keep the beam.
    thoughts = _propose_thoughts(meter, task, steps)
    beam = top_k(thoughts, _score(meter, task, thoughts), BEAM_WIDTH)
    steps.append(f"depth 1: kept {len(beam)} of {len(thoughts)} thoughts")
    # Depth 2: expand each beam state into a full answer, score the leaves, keep the best one.
    leaves = [meter.ask(_expand_prompt(task, thought)) for thought in beam]
    steps.append(f"depth 2: expanded {len(leaves)} states")
    best = top_k(leaves, _score(meter, task, leaves), 1)[0]
    answer = parse_answer(best)
    if answer is None:
        steps.append("error: best leaf was not a valid answer")
    return meter.finish(answer, steps)


def top_k(items: list[str], scores: list[float], k: int) -> list[str]:
    """Highest score first. Ties keep the original order, so the result is deterministic."""
    order = sorted(range(len(items)), key=lambda i: (-scores[i], i))
    return [items[i] for i in order[:k]]


def _propose_thoughts(meter: Meter, task: Task, steps: list[str]) -> list[str]:
    reply = meter.ask(
        f"{render_task(task)}\n\n"
        f"Propose {BRANCH} different first-pass analyses. Each takes a different angle "
        "(for example: surprise % first, guidance first, boundary cases first). "
        'Reply with one JSON object only: {"thoughts": ["...", "...", "..."]}.'
    )
    obj = find_json_object(reply, ("thoughts",))
    raw = obj["thoughts"] if obj is not None else None
    if not isinstance(raw, list) or not raw:
        steps.append("thoughts unreadable; using the raw reply as one thought")
        return [reply.strip()]
    return [str(item) for item in raw][:BRANCH]


def _score(meter: Meter, task: Task, options: list[str]) -> list[float]:
    listing = "\n".join(f"[{index}] {text}" for index, text in enumerate(options))
    reply = meter.ask(
        f"{render_task(task)}\n\nOptions:\n{listing}\n\n"
        "Score each option from 0 (wrong) to 10 (correct under the policy). "
        'Reply with one JSON object only: {"scores": [one number per option, in order]}.'
    )
    obj = find_json_object(reply, ("scores",))
    raw = obj["scores"] if obj is not None else None
    if not isinstance(raw, list) or len(raw) != len(options):
        return [0.0] * len(options)
    try:
        return [float(value) for value in raw]
    except (TypeError, ValueError):
        return [0.0] * len(options)


def _expand_prompt(task: Task, thought: str) -> str:
    return (
        f"{render_task(task)}\n\nStart from this first-pass analysis:\n{thought}\n\n"
        f"Finish the full answer, applying the policy to every company. {ANSWER_FORMAT}"
    )
