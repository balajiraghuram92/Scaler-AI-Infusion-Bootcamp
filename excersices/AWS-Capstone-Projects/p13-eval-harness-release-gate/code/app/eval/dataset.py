"""Load FICTIONAL fixtures. Validation runs at load time, so bad data fails before any LLM call."""
import json
from pathlib import Path
from typing import Any

from app.eval.models import KycCase, LabelledRationale

SANCTIONS_KEYS = {"entry_id", "name"}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_cases(path: Path) -> list[KycCase]:
    cases = [KycCase.model_validate(row) for row in _read_json(path)]
    ids = [case.case_id for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError(f"duplicate case_id values in {path.name}")
    return cases


def load_all_cases(paths: list[Path]) -> list[KycCase]:
    """Several fixture files as one run. A case_id may appear only once across all of them."""
    cases = [case for path in paths for case in load_cases(path)]
    ids = [case.case_id for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate case_id values across the dataset files")
    return cases


def load_sanctions(path: Path) -> list[dict[str, Any]]:
    rows = _read_json(path)
    if not rows:
        # An empty list would let every name pass the sanctions rule. Fail closed instead.
        raise ValueError("sanctions list is empty; refusing to run without a sanctions list")
    for row in rows:
        missing = SANCTIONS_KEYS - row.keys()
        if missing:
            raise ValueError(f"sanctions entry is missing {sorted(missing)}")
    return rows


def load_labelled(path: Path) -> list[LabelledRationale]:
    return [LabelledRationale.model_validate(row) for row in _read_json(path)]
