"""Run one FICTIONAL gold case end to end and write the run folder: runs/<timestamp>-assess/ (report.md, trace.jsonl).

Run from code/:  python -m app.site.run_assessor --case ledgerlens-t3-security
Run folders are git-ignored. The API keeps nothing on disk (DESIGN section 7).
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from app.site.data import load_corpus, load_gold, load_requirements, load_vendors
from app.site.report import render
from app.site.scorecard import run_case

RUNS_DIR = Path(__file__).resolve().parents[2] / "runs"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="One FICTIONAL vendor review from the gold set.")
    parser.add_argument("--case", required=True, help="case_id from data/gold_set.json")
    args = parser.parse_args(argv)
    cases = {c["case_id"]: c for c in load_gold()["assessments"]}
    if args.case not in cases:
        raise SystemExit(f"unknown case {args.case!r}; choose one of: {', '.join(cases)}")
    case = cases[args.case]
    result = run_case(case, load_requirements())
    vendor = load_vendors(load_corpus())[case["vendor_id"]]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    out = RUNS_DIR / f"{stamp}-assess"
    out.mkdir(parents=True, exist_ok=False)
    (out / "report.md").write_text(render(result, vendor), encoding="utf-8")
    (out / "trace.jsonl").write_text("\n".join(json.dumps(row) for row in result.trace) + "\n", encoding="utf-8")
    print(f"Outcome: {result.outcome}. Report: {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
