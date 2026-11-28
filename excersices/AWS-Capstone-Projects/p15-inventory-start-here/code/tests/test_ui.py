"""Chat UI tests (offline). httpx.post is replaced by a fake, so no API or network is needed.

The Gradio screen itself is not tested. These tests cover make_ask: the key goes in a header, and each failure
becomes a gr.Error that shows the status code and never the response body.
"""

from __future__ import annotations

import gradio as gr
import httpx
import pytest

from app import ui

API_KEY = "test-key-not-a-real-secret"


def test_the_key_goes_in_a_header_and_never_in_the_url(monkeypatch):
    seen = {}

    def fake_post(url, **kwargs):
        seen["url"] = url
        seen["headers"] = kwargs["headers"]
        return httpx.Response(200, json={"reply": "ok", "tools_called": []}, request=httpx.Request("POST", url))

    monkeypatch.setattr(ui.httpx, "post", fake_post)
    ask = ui.make_ask("http://api.test/", API_KEY)

    assert ask("hello", []) == "ok"
    assert seen["url"] == "http://api.test/chat"  # rstrip('/') applied, no double slash
    assert seen["headers"]["X-API-Key"] == API_KEY
    assert API_KEY not in seen["url"]


def test_an_http_error_shows_the_status_code_and_not_the_body(monkeypatch):
    def fake_post(url, **kwargs):
        return httpx.Response(401, text="invalid key body-secret", request=httpx.Request("POST", url))

    monkeypatch.setattr(ui.httpx, "post", fake_post)
    ask = ui.make_ask("http://api.test", API_KEY)

    with pytest.raises(gr.Error, match="401") as info:
        ask("hello", [])
    assert "body-secret" not in str(info.value)


def test_an_api_that_is_down_becomes_a_gradio_error(monkeypatch):
    def fake_post(url, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(ui.httpx, "post", fake_post)
    ask = ui.make_ask("http://api.test", API_KEY)

    with pytest.raises(gr.Error, match="Could not reach the agent API"):
        ask("hello", [])


def test_lookup_shows_the_numbers_and_sends_the_key_in_a_header(monkeypatch):
    seen = {}
    payload = {
        "ok": True, "sku": "SKU002", "name": "Fictional Widget B", "on_hand": 40, "reorder_point": "55.0",
        "reorder_now": True, "order_quantity": 55, "days_to_reorder": None,
    }

    def fake_get(url, **kwargs):
        seen["url"] = url
        seen["headers"] = kwargs["headers"]
        return httpx.Response(200, json=payload, request=httpx.Request("GET", url))

    monkeypatch.setattr(ui.httpx, "get", fake_get)
    text = ui.make_lookup("http://api.test/", API_KEY)(" sku002 ")

    assert seen["url"] == "http://api.test/inventory/SKU002"  # trimmed, upper-cased, no double slash
    assert seen["headers"]["X-API-Key"] == API_KEY
    assert "40 on hand" in text and "reorder point 55.0" in text and "reorder now: yes" in text
    assert "days to reorder: none due" in text


def test_a_failed_lookup_shows_the_status_and_not_the_body(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(404, text="no product body-secret", request=httpx.Request("GET", url))

    monkeypatch.setattr(ui.httpx, "get", fake_get)
    lookup = ui.make_lookup("http://api.test", API_KEY)

    assert lookup("NOPE-9") == "Lookup failed: HTTP 404."
    assert lookup("   ") == "Type a SKU first, for example SKU001."
