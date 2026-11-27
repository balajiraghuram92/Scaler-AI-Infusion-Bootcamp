"""Phase S7 API tests (M6): /api/tools, /api/chat validation and SSE framing, and ask.py's formatter.

Offline. The app is built here with only the site router, so the lesson lifespan (which needs
DATABASE_URL and Azure) never runs. TestClient is used without `with`, so no lifespan either.
"""

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.site_api import router
from tests.helpers_docs import build_fixture_site, text


def _client(tmp_path, replies):
    state, _ = build_fixture_site(tmp_path / "kb", replies)
    app = FastAPI()
    app.include_router(router)
    app.state.site = state
    return TestClient(app)


def _events(body: str) -> list[dict]:
    return [json.loads(line[len("data: "):]) for line in body.splitlines() if line.startswith("data: ")]


def test_tools_endpoint_lists_model_tools_and_page_counts(tmp_path):
    client = _client(tmp_path, [])
    body = client.get("/api/tools").json()
    assert {t["name"] for t in body["tools"]} == {"retrieve_tutor_context", "run_kb_command"}
    assert [s["key"] for s in body["sources"]] == ["peft", "trl", "openai_agents"]
    assert all(s["pages"] >= 1 for s in body["sources"])


def test_empty_message_is_422(tmp_path):
    client = _client(tmp_path, [])
    assert client.post("/api/chat", json={"message": "   "}).status_code == 422


def test_unknown_source_is_422(tmp_path):
    client = _client(tmp_path, [])
    response = client.post("/api/chat", json={"message": "hi", "sources": ["nope"]})
    assert response.status_code == 422


def test_empty_source_list_is_422(tmp_path):
    client = _client(tmp_path, [])
    response = client.post("/api/chat", json={"message": "hi", "sources": []})
    assert response.status_code == 422


def test_chat_streams_thread_first_and_finish_last(tmp_path):
    client = _client(tmp_path, [text("Hello from the tutor.")])
    response = client.post("/api/chat", json={"message": "hi", "sources": ["peft"]})
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _events(response.text)
    assert events[0]["type"] == "thread" and events[0]["threadId"]
    assert events[-1]["type"] == "finish"
    assert any(e["type"] == "text-delta" for e in events)


def test_chat_keeps_a_client_thread_id(tmp_path):
    client = _client(tmp_path, [text("ok")])
    response = client.post("/api/chat", json={"message": "hi", "threadId": "abc", "sources": ["trl"]})
    assert _events(response.text)[0]["threadId"] == "abc"


def test_ask_formatter_prints_tool_steps_and_sources():
    import ask

    assert ask.format_event({"type": "tool-call", "id": "1", "name": "retrieve_tutor_context",
                             "args": {"query": "LoRA rank"}}) == "  -> retrieve_tutor_context: LoRA rank"
    assert ask.format_event({"type": "tool-result", "id": "1", "name": "run_kb_command",
                             "preview": "$ ls\nraw"}).startswith("  [ok] run_kb_command: $ ls raw")
    line = ask.format_event({"type": "sources", "sources": [
        {"title": "LoRA", "source": "peft", "url": "https://huggingface.co/docs/peft/x"}]})
    assert "https://huggingface.co/docs/peft/x" in line
    assert ask.format_event({"type": "sources", "sources": []}) is None
