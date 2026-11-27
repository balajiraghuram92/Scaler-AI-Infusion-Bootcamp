"""Command line: a chat with Mini Cursor, or questions passed as arguments for one-off runs. One conversation either way."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.agent import ChatSession, RunOutcome
from app.core.llminfo import get_llm
from app.errors import GuardError
from app.terminal import BOLD, DIM, RESET, ask_approval, show_step


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mini Cursor: a coding agent in your terminal.")
    parser.add_argument("questions", nargs="*", help="questions to ask in order, then exit")
    parser.add_argument("--workspace", type=Path, default=Path("."), help="the folder the agent may work in")
    parser.add_argument("--max-tokens", type=int, default=1024, help="reply size limit per model call")
    args = parser.parse_args(argv)

    load_dotenv()  # reads .env if one is found; values are never printed
    try:
        session = ChatSession(get_llm(max_tokens=args.max_tokens), args.workspace, approve=ask_approval, emit=show_step)
    except (ValueError, GuardError) as exc:
        print(f"setup error: {exc}", file=sys.stderr)
        return 2
    print(f"{BOLD}Mini Cursor{RESET} · workspace {session.ws.root}")
    if args.questions:
        return _ask_all(session, args.questions)
    return _chat(session)


def _ask_all(session: ChatSession, questions: list[str]) -> int:
    codes = [_handle(session, question).stop_reason == "finished" for question in questions]
    return 0 if all(codes) else 1


def _chat(session: ChatSession) -> int:
    print(f"{DIM}Type 'new' for a fresh conversation, 'exit' to quit.{RESET}")
    while True:
        try:
            question = input(f"\n{BOLD}you>{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            return 0
        if question.lower() in ("exit", "quit"):
            return 0
        if question.lower() == "new":
            session.new()
            print(f"{DIM}(new conversation){RESET}")
        elif question:
            _handle(session, question)


def _handle(session: ChatSession, question: str) -> RunOutcome:
    print(f"\n{BOLD}you>{RESET} {question}")
    outcome = session.ask(question)
    print(f"\n{BOLD}agent>{RESET} {outcome.report}")
    return outcome


if __name__ == "__main__":
    sys.exit(main())
