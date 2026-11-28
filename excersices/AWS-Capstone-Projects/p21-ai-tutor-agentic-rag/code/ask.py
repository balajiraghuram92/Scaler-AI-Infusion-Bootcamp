"""Terminal client for the docs tutor. Prints every agent step, then the answer and the sources.

Run from the code/ folder (needs .env with the Azure and DATABASE_URL names filled in):
    python ask.py "How do I choose the LoRA rank and alpha in PEFT?" --sources peft
Several questions in one run share one thread, so follow-ups work:
    python ask.py "What is a handoff in the OpenAI Agents SDK?" "Show me a minimal example of that." --sources openai_agents
"""

import argparse
import asyncio
import sys
import uuid

from app.agent.events import stream_turn
from app.agent.site import load_site_from_env
from app.docs_config import SOURCES

PREVIEW = 100


def format_event(event: dict) -> str | None:
    """One printed line for a step event. Text deltas and finish are handled by the caller."""
    kind = event["type"]
    if kind == "tool-call":
        args = event["args"]
        shown = args.get("query") or args.get("command") or str(args)
        return f"  -> {event['name']}: {shown}"
    if kind == "tool-result":
        first = " ".join(event["preview"].split())[:PREVIEW]
        return f"  [ok] {event['name']}: {first}"
    if kind == "sources" and event["sources"]:
        lines = [f"  - {c['title']} ({c['source']}): {c['url']}" for c in event["sources"]]
        return "sources:\n" + "\n".join(lines)
    return None


async def run(questions: list[str], sources: list[str], state) -> None:
    thread_id = uuid.uuid4().hex  # one thread for the whole run, so follow-ups keep context
    for question in questions:
        print(f"\nQ: {question}")
        async for event in stream_turn(state.agent, question, thread_id, sources):
            if event["type"] == "text-delta":
                sys.stdout.write(event["delta"])
                sys.stdout.flush()
                continue
            line = format_event(event)
            if line:
                print(line)
        print()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Ask the docs tutor from the terminal.")
    parser.add_argument("questions", nargs="+", help="one or more questions, asked in order")
    parser.add_argument("--sources", nargs="+", choices=list(SOURCES), default=list(SOURCES))
    args = parser.parse_args(argv)
    asyncio.run(run(args.questions, args.sources, load_site_from_env()))


if __name__ == "__main__":
    main()
