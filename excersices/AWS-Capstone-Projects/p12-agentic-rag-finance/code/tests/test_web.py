"""Tavily reply parsing and the request shape. Offline: httpx.MockTransport answers in place of the network."""

import json

import httpx
import pytest

from app.web.search import TavilyWebSearch, parse_tavily_results


def test_expected_shape_becomes_numbered_web_chunks():
    payload = {"results": [{"title": "Fictional note", "url": "https://example.com/a", "content": "A fictional note."}]}
    chunks = parse_tavily_results(payload, k=3)
    assert [c.chunk_id for c in chunks] == ["web:1"]
    assert chunks[0].doc_id == "web-1"
    assert chunks[0].url == "https://example.com/a"
    assert chunks[0].title == "Fictional note"
    assert chunks[0].domain == "web"
    assert chunks[0].text == "A fictional note."


def test_null_and_missing_fields_are_tolerated_and_unusable_items_skipped():
    payload = {
        "results": [
            {"title": None, "url": None, "content": "Fictional text one."},
            {"content": "Fictional text two."},
            {"title": "No text", "url": "https://example.com/c", "content": None},
            "not an object",
            {"title": "Last", "url": "https://example.com/d", "content": "Fictional text three."},
        ]
    }
    chunks = parse_tavily_results(payload, k=5)
    assert [c.chunk_id for c in chunks] == ["web:1", "web:2", "web:3"]
    assert [c.text for c in chunks] == ["Fictional text one.", "Fictional text two.", "Fictional text three."]
    assert [c.doc_id for c in chunks] == ["web-1", "web-2", "web-3"]
    assert [c.url for c in chunks] == ["", "", "https://example.com/d"]
    assert chunks[0].title == ""


def test_hits_are_capped_at_k():
    payload = {"results": [{"content": f"Fictional text {n}."} for n in range(5)]}
    assert len(parse_tavily_results(payload, k=2)) == 2


def test_empty_results_list_means_no_web_hits():
    assert parse_tavily_results({"results": []}, k=3) == []


@pytest.mark.parametrize("payload", [{"error": "bad key"}, {"results": "not a list"}, ["results"], "oops"])
def test_unexpected_shape_raises_so_the_caller_can_abstain(payload):
    with pytest.raises(ValueError, match="Tavily"):
        parse_tavily_results(payload, k=3)


def test_search_sends_the_documented_request_and_reads_the_reply():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["Authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200, json={"results": [{"title": "T", "url": "https://example.com/x", "content": "Fictional."}]}
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    chunks = TavilyWebSearch("test-key", client=client).search("wash trade alert", k=2)
    assert seen["url"] == "https://api.tavily.com/search"
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"] == {"query": "wash trade alert", "max_results": 2}
    assert [c.chunk_id for c in chunks] == ["web:1"]


def test_missing_key_fails_fast():
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        TavilyWebSearch("")
