"""Eval dataset contracts and fail-fast JSON loader."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

SuiteName = Literal["doc-rag", "assistant"]


class EvalCase(BaseModel):
    case_id: str = Field(min_length=3, max_length=64)
    suite: SuiteName
    question: str = Field(min_length=2, max_length=500)
    expected: str = Field(min_length=1, max_length=300)
    should_refuse: bool = False
    segment: str = "core"
    gold_facts: str = ""


class CaseResult(BaseModel):
    case_id: str
    suite: SuiteName
    expected: str
    predicted: str | None = None
    passed: bool = False
    grounded: bool = False
    should_refuse: bool = False
    judge_passes: bool = False
    judge_score: int = 0
    latency_s: float | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    error: str | None = None


def load_cases(path: Path) -> list[EvalCase]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    cases = [EvalCase.model_validate(row) for row in raw]
    if not cases:
        raise ValueError(f"dataset {path.name} is empty")
    ids = [c.case_id for c in cases]
    if len(set(ids)) != len(ids):
        raise ValueError(f"duplicate case_id values in {path.name}")
    return cases


def load_all_cases(paths: list[Path]) -> list[EvalCase]:
    cases = [c for p in paths for c in load_cases(p)]
    ids = [c.case_id for c in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate case_id values across datasets")
    return cases
