"""Offline tests verifying P3 NPS Analyst mounted via shared S2/S3 streaming + bot_router factory."""

import importlib.util
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from bots.nps_analyst.router import P3_ROOT, router as nps_router
from core.users import User, get_current_user

if str(P3_ROOT) not in sys.path:
    sys.path.append(str(P3_ROOT))

_FAKES_SPEC = importlib.util.spec_from_file_location("p3_fakes", P3_ROOT / "tests" / "fakes.py")
assert _FAKES_SPEC and _FAKES_SPEC.loader
_p3_fakes = importlib.util.module_from_spec(_FAKES_SPEC)
_FAKES_SPEC.loader.exec_module(_p3_fakes)
RoutedFakeChat = _p3_fakes.RoutedFakeChat
standard_rules = _p3_fakes.standard_rules

from app.graph import build_graph  # noqa: E402
from app.store import NpsRun, create_schema, make_engine, make_session_factory  # noqa: E402
from app.tools import survey  # noqa: E402


def _parse_sse(text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:].strip()))
    return events


def _make_mounted_client(monkeypatch: Any, tmp_path: Path) -> tuple[TestClient, Any]:
    monkeypatch.setenv("NPS_SURVEY_PATH", str(P3_ROOT / "tests" / "fixtures" / "nps_survey_fictional.csv"))
    survey._read.cache_clear()

    engine = make_engine(f"sqlite:///{tmp_path / 'nps_mount.db'}")
    create_schema(engine)
    sessions = make_session_factory(engine)
    graph = build_graph(RoutedFakeChat(rules=standard_rules()), sessions)

    user = User(user_id=uuid.uuid4(), display_name="Demo CX Lead", has_prefs=True, prefs={})
    app = FastAPI()
    app.state.nps_graph = graph
    app.include_router(nps_router, prefix="/api/bots/nps-analyst")
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app), sessions


def test_nps_platform_mount_full_sse_round_trip(monkeypatch: Any, tmp_path: Path) -> None:
    client, sessions = _make_mounted_client(monkeypatch, tmp_path)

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
    with sessions() as session:
        assert int(session.scalar(select(func.count()).select_from(NpsRun))) == 1


def test_nps_platform_mount_rejects_tampered_interrupt_id(monkeypatch: Any, tmp_path: Path) -> None:
    client, sessions = _make_mounted_client(monkeypatch, tmp_path)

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
    with sessions() as session:
        assert int(session.scalar(select(func.count()).select_from(NpsRun))) == 0
