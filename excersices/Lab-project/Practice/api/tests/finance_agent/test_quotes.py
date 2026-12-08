"""Grounding: a quote is kept only if it appears in the transcript (whitespace-insensitive)."""

from bots.finance_agent.finance.quotes import split_quotes
from tests.finance_agent.helpers import FIXTURES

TRANSCRIPT = (FIXTURES / "blue_harbor_call.txt").read_text(encoding="utf-8")


def test_exact_quote_is_kept():
    quote = "Revenue for fiscal 2025 reached 1,500 million dollars, up 25 percent."
    kept, rejected = split_quotes([quote], TRANSCRIPT)
    assert kept == [quote]
    assert rejected == []


def test_invented_quote_is_flagged():
    invented = "Blue Harbor will double its dividend next year."
    kept, rejected = split_quotes([invented], TRANSCRIPT)
    assert kept == []
    assert rejected == [invented]


def test_extra_whitespace_does_not_matter():
    kept, rejected = split_quotes(["Current assets   were 330 million dollars"], TRANSCRIPT)
    assert len(kept) == 1
    assert rejected == []
