"""Judge calibration (28 Nov): compare each triad judge with hand labels on a small fixed set. Offline harness.

A label is true when the item passes that judge's threshold. The judge agrees when its score lands on the same side.
This measures the harness and the judges on this set only; it is not a live human study (DESIGN section 12, item 1).
"""

import json
from dataclasses import dataclass
from pathlib import Path

from langchain_core.language_models import BaseChatModel

from app.evaluation.triad import JUDGES, TriadThresholds, evaluate_triad

MIN_ITEMS = 10  # the set size the 28 Nov decision fixes


@dataclass(frozen=True)
class CalibrationItem:
    item_id: str
    question: str
    contexts: list[str]
    answer: str
    human: dict[str, bool]  # judge name -> pass at its threshold


def load_calibration(path: Path) -> list[CalibrationItem]:
    raw = json.loads(path.read_text(encoding="utf-8"))["items"]
    if len(raw) < MIN_ITEMS:
        raise ValueError(f"the calibration set needs at least {MIN_ITEMS} items, found {len(raw)}")
    items = [
        CalibrationItem(r["id"], r["question"], list(r["contexts"]), r["answer"], dict(r["human"])) for r in raw
    ]
    for item in items:
        if set(item.human) != set(JUDGES):
            raise ValueError(f"{item.item_id}: a label is needed for each of {sorted(JUDGES)}")
    return items


def judge_agreement(items: list[CalibrationItem], model: BaseChatModel) -> dict[str, float]:
    """Per judge, the share of items where the judge's pass or fail matches the human label."""
    thresholds = TriadThresholds()
    hits = {name: 0 for name in JUDGES}
    for item in items:
        scores = evaluate_triad(item.question, item.contexts, item.answer, model)
        for name in JUDGES:
            judged_pass = getattr(scores, name) >= getattr(thresholds, name)
            hits[name] += judged_pass == item.human[name]
    return {name: hits[name] / len(items) for name in JUDGES}
