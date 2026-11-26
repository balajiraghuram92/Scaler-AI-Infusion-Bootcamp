"""Summariser: good replies pass through, invented quotes are dropped with a warning, bad JSON is retried once."""

import json

from app.agents.summariser import summarise_call
from tests.helpers import FIXTURES, SUMMARY_REPLY, scripted

TRANSCRIPT = (FIXTURES / "blue_harbor_call.txt").read_text(encoding="utf-8")


def test_good_reply_is_kept_with_no_warnings():
    update = summarise_call({"transcript": TRANSCRIPT}, llm=scripted(SUMMARY_REPLY))
    assert len(update["summary"]["key_points"]) == 3
    assert len(update["summary"]["quotes"]) == 2
    assert update["warnings"] == []


def test_invented_quote_is_dropped_with_a_warning():
    bad = json.loads(SUMMARY_REPLY)
    bad["quotes"].append("Blue Harbor will double its dividend next year.")
    update = summarise_call({"transcript": TRANSCRIPT}, llm=scripted(json.dumps(bad)))
    assert all("double its dividend" not in quote for quote in update["summary"]["quotes"])
    assert len(update["summary"]["quotes"]) == 2
    assert len(update["warnings"]) == 1


def test_bad_json_is_retried_once_then_warns():
    update = summarise_call({"transcript": TRANSCRIPT}, llm=scripted("not json", "still not json"))
    assert update["summary"] == {}
    assert update["warnings"][0].startswith("summary skipped")


def test_bad_json_then_good_json_succeeds_on_the_retry():
    update = summarise_call({"transcript": TRANSCRIPT}, llm=scripted("oops", SUMMARY_REPLY))
    assert update["summary"]["guidance"].startswith("Fiscal 2026")
    assert update["warnings"] == []
