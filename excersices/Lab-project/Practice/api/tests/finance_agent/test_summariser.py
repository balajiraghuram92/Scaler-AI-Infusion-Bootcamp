"""Summariser: good replies pass through, invented quotes are dropped with a warning, bad JSON is retried once.

Lab 1A: the figures must arrive as numbers. A text figure such as "$1.5B" is not valid for the contract.
"""

import json

from bots.finance_agent.agents.summariser import summarise_call
from tests.finance_agent.helpers import FIXTURES, SUMMARY_REPLY, scripted

TRANSCRIPT = (FIXTURES / "blue_harbor_call.txt").read_text(encoding="utf-8")
STATE = {"transcript": TRANSCRIPT, "as_of": "2026-11-20"}


def test_good_reply_is_kept_with_no_warnings():
    update = summarise_call(dict(STATE), llm=scripted(SUMMARY_REPLY))
    assert len(update["summary"]["key_points"]) == 3
    assert len(update["summary"]["quotes"]) == 2
    assert update["summary"]["figures"]["revenue_usd_millions"] == 1500
    assert update["warnings"] == []


def test_invented_quote_is_dropped_with_a_warning():
    bad = json.loads(SUMMARY_REPLY)
    bad["quotes"].append("Blue Harbor will double its dividend next year.")
    update = summarise_call(dict(STATE), llm=scripted(json.dumps(bad)))
    assert all("double its dividend" not in quote for quote in update["summary"]["quotes"])
    assert len(update["summary"]["quotes"]) == 2
    assert len(update["warnings"]) == 1


def test_bad_json_is_retried_once_then_warns():
    update = summarise_call(dict(STATE), llm=scripted("not json", "still not json"))
    assert update["summary"] == {}
    assert update["warnings"][0].startswith("summary skipped")


def test_bad_json_then_good_json_succeeds_on_the_retry():
    update = summarise_call(dict(STATE), llm=scripted("oops", SUMMARY_REPLY))
    assert update["summary"]["guidance"].startswith("Fiscal 2026")
    assert update["warnings"] == []


def test_a_figure_written_as_text_is_rejected_even_though_the_json_is_valid():
    bad = json.loads(SUMMARY_REPLY)
    bad["figures"]["revenue_usd_millions"] = "$1.5B"  # valid JSON, not usable numbers
    update = summarise_call(dict(STATE), llm=scripted(json.dumps(bad), json.dumps(bad)))
    assert update["summary"] == {}
    assert update["warnings"][0].startswith("summary skipped")
