"""Evaluation dataset: six samples split into 2 few-shot examples for the judges, 1 validation and 3 test."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

SPLIT_SIZES = {"few_shot": 2, "val": 1, "test": 3}


@dataclass(frozen=True)
class Sample:
    id: str
    brief: str
    research: str
    reference: str  # a human-written ground-truth article


def load_samples(path: str) -> list[Sample]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))  # malformed JSON raises ValueError
    return [Sample(**item) for item in raw]


def split_samples(samples: list[Sample]) -> dict[str, list[Sample]]:
    """Sort by id, then cut in the fixed sizes. The same input always gives the same split."""
    total = sum(SPLIT_SIZES.values())
    if len(samples) != total:
        raise ValueError(f"Expected {total} samples, got {len(samples)}.")
    ordered = sorted(samples, key=lambda sample: sample.id)
    split: dict[str, list[Sample]] = {}
    start = 0
    for name, size in SPLIT_SIZES.items():
        split[name] = ordered[start : start + size]
        start += size
    return split
