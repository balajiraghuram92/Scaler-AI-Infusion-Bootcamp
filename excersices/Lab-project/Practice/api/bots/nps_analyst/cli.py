"""Command line: one run in a terminal. Answers the settings card and the approval card on stdin.

Run from p03-nps-analyst/: python -m app.cli --trace --log-dir logs
Flags: --question, --survey (sets NPS_SURVEY_PATH for this run), --trace, --verbose, --log-dir, --user.
"""

import argparse
import os
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from langgraph.types import Command

from bots.nps_analyst import config
from bots.nps_analyst.core.llminfo import get_llm
from bots.nps_analyst.graph import build_graph
from bots.nps_analyst.store import PostgresRunStore, RunStore, create_schema, make_engine, make_session_factory
from bots.nps_analyst.trace import TraceHandler


def parse_args(argv: list[str]) -> argparse.Namespace:
    """Parse CLI arguments for a single terminal NPS run."""
    parser = argparse.ArgumentParser(prog="nps-analyst", description="Run the NPS analyst once.")
    parser.add_argument("--question", default="Why did NPS drop this quarter?")
    parser.add_argument("--survey", help="survey CSV path; overrides NPS_SURVEY_PATH for this run")
    parser.add_argument("--trace", action="store_true", help="print CALL and OUTPUT lines per model call")
    parser.add_argument("--verbose", action="store_true", help="print the final alert, fact check and attempts")
    parser.add_argument("--log-dir", help="also write the trace lines to a new file in this folder")
    parser.add_argument("--user", default="cli-user", help="user id put in the run's config")
    return parser.parse_args(argv)


def answer_card(
    card: dict[str, Any],
    input_fn: Callable[[str], str],
    out: Callable[[str], None],
) -> dict[str, Any]:
    """Turn one interrupt card into the resume payload expected by the graph."""
    if card["kind"] == "input":
        out(card["title"])
        out(card["prompt"])
        scenario = input_fn("Churn scenario [house/pessimistic, Enter = house]: ").strip() or "house"
        focus = input_fn("Anything leadership asked about? (Enter for none): ").strip()
        return {"scenario": scenario, "focus": focus}
    if card["kind"] == "approval":
        out(card["title"])
        for line in card["details"]:
            out(f"  {line}")
        out(card["total"])
        decision = input_fn("Send these callbacks? [y/N]: ").strip().lower()
        if decision in ("y", "yes"):  # echo card payload_hash so callback_approval verifies it
            return {"decision": "approve", "payload_hash": card["payload"]["payload_hash"]}
        return {"decision": "reject"}
    raise ValueError(f"unknown card kind: {card['kind']}")


def run_cli(
    args: argparse.Namespace,
    *,
    model: Any = None,
    writer_model: Any = None,
    run_store: RunStore | None = None,
    input_fn: Callable[[str], str] = input,
    out: Callable[[str], None] = print,
) -> str:
    """Run the graph through interrupts on stdin and return the final reply."""
    if args.survey:
        os.environ["NPS_SURVEY_PATH"] = args.survey
    if model is None:
        model = get_llm(max_tokens=500)
        writer_model = writer_model or get_llm(max_tokens=1500)
    if run_store is None:
        engine = make_engine(config.database_url())
        create_schema(engine)
        run_store = PostgresRunStore(make_session_factory(engine))

    log_file = None
    handlers: list[Any] = []
    if args.trace or args.log_dir:
        def emit(line: str) -> None:
            if args.trace:
                out(line)
            if log_file is not None:
                log_file.write(line + "\n")

        if args.log_dir:
            folder = Path(args.log_dir)
            folder.mkdir(parents=True, exist_ok=True)
            log_file = (folder / f"trace-{datetime.now():%Y%m%d-%H%M%S}.log").open("w", encoding="utf-8")
        handlers.append(TraceHandler(emit))

    graph = build_graph(model, run_store, writer_model=writer_model)
    run_config = {
        "configurable": {"thread_id": f"{args.user}:{uuid4().hex[:8]}", "user_id": args.user},
        "callbacks": handlers,
    }
    try:
        result = graph.invoke({"message": args.question}, run_config)
        while "__interrupt__" in result:
            card = result["__interrupt__"][0].value
            result = graph.invoke(Command(resume=answer_card(card, input_fn, out)), run_config)
    finally:
        if log_file is not None:
            log_file.close()

    if args.verbose:
        out(f"alert: {result.get('alert')}")
        out(f"fact check: {result.get('fact_check')}, writer attempts: {result.get('writer_attempts')}")
    reply = str(result.get("reply", ""))
    out(reply)
    return reply


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    args = parse_args(sys.argv[1:] if argv is None else argv)
    run_cli(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
