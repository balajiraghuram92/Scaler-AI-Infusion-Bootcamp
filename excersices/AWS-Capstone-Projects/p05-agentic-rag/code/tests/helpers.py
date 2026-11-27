"""Shared test constants and reply builders. Phase 1 and 2 safe: imports only the ingest modules.

Graph-level helpers live in scripted.py (model), stubs.py (web search) and world.py (the full graph), so a
test file imports only the phase it needs and collects before later phases exist.
"""

import json
from pathlib import Path

from app.ingest.chunker import chunk_pages
from app.ingest.readers import MarkdownPageReader
from app.retrieval.store import Passage

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE = FIXTURES / "ardenvale_handbook.md"
OVERTIME_Q = "How much is overtime for a Mark II bike?"
REFUND_Q = "What is the refund window for a membership?"
CHESS_Q = "Who won the 1998 chess championship?"
CLAIM_OVERTIME = "Overtime on a Mark II bike costs 5 credits per 15 minutes."
CLAIM_CHESS = "Ada Vance won the 1998 chess championship."


def fixture_passages() -> list[Passage]:
    return chunk_pages(MarkdownPageReader().read_pages(FIXTURE), source=FIXTURE.name)


def route_json(route: str) -> str:
    return json.dumps({"route": route, "reason": "scripted"})


def grade_json(verdict: str) -> str:
    return json.dumps({"verdict": verdict, "reason": "scripted"})


def draft_json(claims: list[tuple[str, list[str]]]) -> str:
    return json.dumps({"claims": [{"text": text, "cites": cites} for text, cites in claims]})


GOOD_OVERTIME_DRAFT = draft_json([(CLAIM_OVERTIME, ["p2-c1"])])
GOOD_CHESS_DRAFT = draft_json([(CLAIM_CHESS, ["w1"])])
