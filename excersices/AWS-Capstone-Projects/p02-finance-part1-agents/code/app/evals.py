"""Offline eval table: ratio maths and stance rules against fixtures. No LLM, no network.

Run from code/: python -m app.evals
"""

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.finance.decision import stance_from_ratios
from app.finance.fixtures_io import load_statements
from app.finance.ratios import compute_all, to_state_form

DATA_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def _read(data_dir: Path, name: str) -> Any:
    return json.loads((data_dir / name).read_text(encoding="utf-8"))


def ratio_check(data_dir: Path) -> tuple[int, int]:
    expected = _read(data_dir, "expected_ratios.json")
    got = to_state_form(compute_all(load_statements(data_dir)))
    pairs = [(got[year][name], value) for year, values in expected.items() for name, value in values.items()]
    return sum(Decimal(actual) == Decimal(want) for actual, want in pairs), len(pairs)


def stance_check(data_dir: Path) -> tuple[int, int]:
    cases = _read(data_dir, "stance_cases.json")
    passed = sum(
        stance_from_ratios({name: Decimal(value) for name, value in case["ratios"].items()}) == case["expected"]
        for case in cases
    )
    return passed, len(cases)


def main() -> int:
    rows = [
        ("ratio maths (exact Decimal)", *ratio_check(DATA_DIR)),
        ("stance rules (threshold cases)", *stance_check(DATA_DIR)),
    ]
    print(f"{'check':<32}| pass | total | rate")
    all_ok = True
    for name, passed, total in rows:
        all_ok = all_ok and passed == total
        print(f"{name:<32}| {passed:>4} | {total:>5} | {passed / total:.0%}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
