"""P4. Quote grounding: a claim is kept only when its quote is on the cleaned page. Invented quotes are dropped and counted."""
import pytest

from app.graph.extract import ReplyError, build_claims, parse_claims, quote_is_grounded
from app.schemas import ClaimReply, FetchedPage
from datetime import date


def _page() -> FetchedPage:
    return FetchedPage(url="https://bizdaily.example/x", domain="bizdaily.example", fetched=date(2026, 11, 27), published=date(2026, 1, 8), text="x")


def test_a_quote_on_the_page_is_grounded_whatever_the_spacing_and_case():
    assert quote_is_grounded("ananya   RAO  as CEO", "BizDaily: Ananya Rao as CEO, effective January 2026.")


def test_an_invented_quote_is_not_grounded():
    assert not quote_is_grounded("Daniel Hughes is CEO", "Ananya Rao is the CEO.")


def test_build_claims_keeps_grounded_claims_and_counts_the_rest():
    reply = ClaimReply.model_validate({"claims": [
        {"value": "Ananya Rao", "quote": "Ananya Rao as CEO"},
        {"value": "Daniel Hughes", "quote": "Daniel Hughes is CEO"},
    ]})
    claims, dropped = build_claims(reply, "Ananya Rao as CEO, effective January 2026.", "c2", _page(), 2, lambda basis: ("fresh", 0.8))
    assert [c.value for c in claims] == ["ananya rao"]
    assert dropped == 1


def test_a_reply_that_is_not_json_is_a_reply_error():
    with pytest.raises(ReplyError):
        parse_claims("Sure, the CEO is Ananya Rao.")


def test_fenced_json_is_accepted():
    assert parse_claims("```json\n{\"claims\": []}\n```").claims == []
