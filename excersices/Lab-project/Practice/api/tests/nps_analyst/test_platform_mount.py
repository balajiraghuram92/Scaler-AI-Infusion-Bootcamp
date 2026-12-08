"""Offline tests verifying P3 NPS Analyst mounted cleanly in Practice/api via S2/S3 streaming + bot_router."""

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from bots.nps_analyst.graph import build_graph
from bots.nps_analyst.router import router as nps_router
from bots.nps_analyst.tools import survey
from core.users import User, get_current_user
from tests.nps_analyst.fakes import InMemoryRunStore, RoutedFakeChat, standard_rules

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "nps_survey_fictional.csv"


def _parse_sse(text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:].strip()))
    return events


def _make_mounted_client(monkeypatch: Any) -> tuple[TestClient, InMemoryRunStore]:
    monkeypatch.setenv("NPS_SURVEY_PATH", str(FIXTURE))
    survey._read.cache_clear()

    run_store = InMemoryRunStore()
    graph = build_graph(RoutedFakeChat(rules=standard_rules()), run_store)

    user = User(user_id=uuid.uuid4(), display_name="Demo CX Lead", has_prefs=True, prefs={})
    app = FastAPI()
    app.state.nps_graph = graph
    app.include_router(nps_router, prefix="/api/bots/nps-analyst")
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app), run_store


def test_nps_platform_mount_full_sse_round_trip(monkeypatch: Any) -> None:
    client, run_store = _make_mounted_client(monkeypatch)

    r1 = client.post("/api/bots/nps-analyst/chat", json={"thread_id": "t1", "message": "Why did NPS drop?"})
    assert r1.status_code == 200
    ev1 = _parse_sse(r1.text)
    assert ev1[-1]["type"] == "done"
    intr1 = next(e["interrupt"] for e in ev1 if e["type"] == "interrupt")
    assert intr1["kind"] == "input"

    r2 = client.post(
        "/api/bots/nps-analyst/resume",
        json={
            "thread_id": "t1",
            "interrupt_id": intr1["id"],
            "resume": {"action": "submit", "values": {"scenario": "house", "focus": "wealth"}},
        },
    )
    assert r2.status_code == 200
    ev2 = _parse_sse(r2.text)
    assert ev2[-1]["type"] == "done"
    intr2 = next(e["interrupt"] for e in ev2 if e["type"] == "interrupt")
    assert intr2["kind"] == "approval"
    assert intr2["id"] == intr2["payload"]["payload_hash"]
    assert all(isinstance(row, dict) and "label" in row and "value" in row for row in intr2["details"])
    tokens2 = "".join(e["text"] for e in ev2 if e["type"] == "token")
    assert "+7.5" in tokens2

    r3 = client.post(
        "/api/bots/nps-analyst/resume",
        json={
            "thread_id": "t1",
            "interrupt_id": intr2["id"],
            "resume": {"action": "approve"},
        },
    )
    assert r3.status_code == 200
    ev3 = _parse_sse(r3.text)
    assert ev3[-1]["type"] == "done"
    tokens3 = "".join(e["text"] for e in ev3 if e["type"] == "token")
    assert "Queued 10 callbacks" in tokens3
    assert len(run_store.runs) == 1


def test_nps_platform_mount_rejects_tampered_interrupt_id(monkeypatch: Any) -> None:
    client, run_store = _make_mounted_client(monkeypatch)

    ev1 = _parse_sse(
        client.post("/api/bots/nps-analyst/chat", json={"thread_id": "t2", "message": "Why?"}).text
    )
    intr1 = next(e["interrupt"] for e in ev1 if e["type"] == "interrupt")

    client.post(
        "/api/bots/nps-analyst/resume",
        json={"thread_id": "t2", "interrupt_id": intr1["id"], "resume": {"action": "skip"}},
    )
    r3 = client.post(
        "/api/bots/nps-analyst/resume",
        json={"thread_id": "t2", "interrupt_id": "tampered-hash", "resume": {"action": "approve"}},
    )
    assert r3.status_code == 200
    tokens3 = "".join(e["text"] for e in _parse_sse(r3.text) if e["type"] == "token")
    assert "changed after review" in tokens3
    assert len(run_store.runs) == 0
