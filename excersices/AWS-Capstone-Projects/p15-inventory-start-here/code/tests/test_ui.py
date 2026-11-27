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
