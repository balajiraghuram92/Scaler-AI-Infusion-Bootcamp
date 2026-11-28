"""Lab 2C journal: a valid journal page is kept; a bad reply is skipped with a warning and the run goes on."""

import json

from app.agents.journal import write_journal
from tests.helpers import JOURNAL_REPLY, scripted

STATE = {
    "ticker": "BHLX",
    "as_of": "2026-11-20",
    "trade_call": {"stance": "HOLD", "key_risk": "current ratio 1.1"},
    "bull_case": "bull", "bear_case": "bear", "warnings": [],
}


def test_valid_journal_page_is_returned_as_a_dict():
    update = write_journal(dict(STATE), llm=scripted(JOURNAL_REPLY))
    assert update["journal"]["key_points"] == ["Watch the current ratio against the 1.2 buy line."]
    assert "warnings" not in update


def test_bad_journal_reply_is_skipped_with_a_warning():
    update = write_journal(dict(STATE), llm=scripted("not json", "still not json"))
    assert update["journal"] == {}
    assert update["warnings"][0].startswith("journal skipped")


def test_journal_key_points_are_limited_to_three():
    too_many = json.loads(JOURNAL_REPLY)
    too_many["key_points"] = ["a", "b", "c", "d"]
    update = write_journal(dict(STATE), llm=scripted(json.dumps(too_many), json.dumps(too_many)))
    assert update["journal"] == {} and update["warnings"]

