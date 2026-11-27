"""Tree of thoughts for the hedge task, the site's 13-call variant (6.7). Each candidate is scored in its own call.
Level 1: 1 call proposes 4 hedges, 4 calls score them, the beam keeps 2. Level 2: for each kept hedge, 1 call proposes
3 sizings and 3 calls score them. Total 1 + 4 + 2 x (1 + 3) = 13 calls when every reply is readable."""

from dataclasses import dataclass, field

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.parsing import find_json_object
from app.hedge.task import HedgeTask

NAME = "hedge_tree_of_thoughts"
HEDGE_BRANCH = 4
SIZING_BRANCH = 3
BEAM_WIDTH = 2


@dataclass
class HedgeRun:
    kept: list[dict]  # name, rationale, score, reasoning and best_sizing for each kept hedge, best first
    llm_calls: int
    steps: list[str] = field(default_factory=list)


def run_hedge_tree(task: HedgeTask, model: BaseChatModel) -> HedgeRun:
    meter = Meter(model, NAME)
    steps: list[str] = []
    hedges = _propose(meter, _hedge_prompt(task), "candidates", HEDGE_BRANCH, steps, "hedge")  # 1 call
    scored = [_score(meter, _score_prompt(task, h), h) for h in hedges]  # 4 calls
    kept = top_k(scored, BEAM_WIDTH)
    steps.append(f"level 1: kept {len(kept)} of {len(scored)} hedges")
    for hedge in kept:
        sizings = _propose(meter, _sizing_prompt(task, hedge), "candidates", SIZING_BRANCH, steps, "sizing")  # 1 call
        scored_sizings = [_score(meter, _sizing_score_prompt(task, hedge, s), s) for s in sizings]  # 3 calls
        hedge["best_sizing"] = top_k(scored_sizings, 1)[0] if scored_sizings else None
    return HedgeRun(kept=kept, llm_calls=meter.llm_calls, steps=steps)


def top_k(items: list[dict], k: int) -> list[dict]:
    """Highest score first. Ties keep the original order, so the beam is deterministic."""
    order = sorted(range(len(items)), key=lambda i: (-items[i]["score"], i))
    return [items[i] for i in order[:k]]


def _propose(meter: Meter, prompt: str, key: str, limit: int, steps: list[str], label: str) -> list[dict]:
    obj = find_json_object(meter.ask(prompt), (key,))
    raw = obj[key] if obj is not None else None
    if not isinstance(raw, list):
        steps.append(f"{label} list unreadable; this level has no options")
        return []
    options = [{"name": str(item["name"]), "rationale": str(item.get("rationale", ""))}
               for item in raw if isinstance(item, dict) and "name" in item]
    return options[:limit]


def _score(meter: Meter, prompt: str, option: dict) -> dict:
    obj = find_json_object(meter.ask(prompt), ("score",))
    try:
        score = float(obj["score"]) if obj is not None else 0.0
    except (TypeError, ValueError):
        score = 0.0  # an unreadable score counts as zero, so the option is pruned rather than crashing the run
    reasoning = str(obj.get("reasoning", "")) if obj is not None else "score reply unreadable; scored 0"
    return {**option, "score": score, "reasoning": reasoning}


def _hedge_prompt(task: HedgeTask) -> str:
    return (
        f"Portfolio: {task.portfolio}\nStress scenario: {task.scenario}\n"
        f"Propose {HEDGE_BRANCH} distinct hedge candidates, each with a short rationale. "
        'Reply with one JSON object only: {"candidates": [{"name": "...", "rationale": "..."}]}.'
    )


def _score_prompt(task: HedgeTask, hedge: dict) -> str:
    return (
        f"Portfolio: {task.portfolio}\nStress scenario: {task.scenario}\n"
        f"Candidate hedge: {hedge['name']} ({hedge['rationale']})\n"
        "Score this hedge from 0 to 10 on protection, cost and basis risk. "
        'Reply with one JSON object only: {"score": number, "reasoning": "short text"}.'
    )


def _sizing_prompt(task: HedgeTask, hedge: dict) -> str:
    return (
        f"Portfolio: {task.portfolio}\nScenario: {task.scenario}\n"
        f"Parent hedge: {hedge['name']} ({hedge['rationale']})\n"
        f"Propose {SIZING_BRANCH} distinct sizings or structures for this hedge (strike, notional, expiry, "
        'spread width), each with a short rationale. Reply with one JSON object only: {"candidates": [{"name": "...", '
        '"rationale": "..."}]}.'
    )


def _sizing_score_prompt(task: HedgeTask, hedge: dict, sizing: dict) -> str:
    return (
        f"Portfolio: {task.portfolio}\nScenario: {task.scenario}\n"
        f"Parent hedge: {hedge['name']} ({hedge['rationale']})\n"
        f"Candidate sizing: {sizing['name']} ({sizing['rationale']})\n"
        "Score this sizing from 0 to 10 on residual exposure to the catalyst, premium cost and how cleanly it "
        'complements the parent hedge. Reply with one JSON object only: {"score": number, "reasoning": "short text"}.'
    )
