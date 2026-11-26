"""Command line: python -m app.cli --workspace PATH --task "...". Prints diffs, refusals and the verified report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.agent import run_agent
from app.core.llminfo import get_llm
from app.errors import GuardError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mini Cursor: a small coding agent for one project folder.")
    parser.add_argument("--workspace", type=Path, required=True, help="the project folder the agent may use")
    parser.add_argument("--task", required=True, help="what to change, in plain words")
    parser.add_argument("--max-tokens", type=int, default=1024, help="reply size limit per model call")
    args = parser.parse_args(argv)

    load_dotenv()  # reads .env if one is found; values are never printed
    try:
        outcome = run_agent(args.task, args.workspace, get_llm(max_tokens=args.max_tokens))
    except (ValueError, GuardError) as exc:
        print(f"setup error: {exc}", file=sys.stderr)
        return 2

    for number, diff in enumerate(outcome.log.diffs, start=1):
        print(f"--- diff {number} ---")
        print(diff.rstrip("\n"))
    for refusal in outcome.log.refusals:
        print(f"refused: {refusal}")
    print(outcome.report)
    return 0 if outcome.stop_reason == "finished" and outcome.tests_status == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
