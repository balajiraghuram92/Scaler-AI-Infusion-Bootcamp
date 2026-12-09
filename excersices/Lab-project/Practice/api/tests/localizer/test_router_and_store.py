"""Tests for CA6: localizer FastAPI router SSE /chat + /resume round-trip and ItemResult repository."""

from __future__ import annotations

import json
import os
import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import MemorySaver

from bots.localizer.batching import SimulatedBatchQueue
from bots.localizer.graph import build_async_localizer_graph
from bots.localizer.models import Glossary, ItemState, SourceString
from bots.localizer.pipeline import run_pipeline
from bots.localizer.router import router as localizer_router
from bots.localizer.scoring import FakeBatchScorer, FakeDraftScanner
from bots.localizer.store import InMemoryLocalizerStore, PostgresLocalizerStore, create_schema
from bots.localizer.translator_client import FakeTranslator
from core.users import User, get_current_user


def _parse_sse(raw: str) -> list[dict]:
    return [json.loads(line.removeprefix("data: ")) for line in raw.splitlines() if line.startswith("data: ")]


def test_localizer_router_sse_chat_resume_and_store_isolation(
    catalog: list[SourceString],
    glossary: Glossary,
) -> None:
    subset = [
        next(s for s in catalog if s.key == "menu.start"),
        next(s for s in catalog if s.key == "menu.quit"),
    ]
    item_store = InMemoryLocalizerStore()
    queue = SimulatedBatchQueue(FakeBatchScorer(overrides={"menu.start": 5, "menu.quit": 3}), polls_to_complete=2)
    graph = build_async_localizer_graph(
        FakeTranslator(),
        FakeDraftScanner(default_score=4),
        queue,
        glossary,
        default_catalog=subset,
        checkpointer=MemorySaver(),
        item_store=item_store,
    )

    user = User(user_id=uuid.uuid4(), display_name="LocMgr", has_prefs=True, prefs={})
    other_user = User(user_id=uuid.uuid4(), display_name="OtherUser", has_prefs=True, prefs={})

    app = FastAPI()
    app.state.localizer_graph = graph
    app.state.localizer_store = item_store
    app.include_router(localizer_router, prefix="/api/bots/localizer")
    app.dependency_overrides[get_current_user] = lambda: user

    client = TestClient(app)
    r1 = client.post(
        "/api/bots/localizer/chat",
        json={"thread_id": "lz-sse-1", "message": "Localize catalog to ja-JP"},
    )
    assert r1.status_code == 200
    ev1 = _parse_sse(r1.text)
    intr = next(e["interrupt"] for e in ev1 if e["type"] == "interrupt")
    assert intr["kind"] == "approval"
    assert intr["queue"] == {"3": ["menu.quit"], "5": ["menu.start"]}
    assert item_store.rows == []  # nothing persisted above interrupt()

    r2 = client.post(
        "/api/bots/localizer/resume",
        json={
            "thread_id": "lz-sse-1",
            "interrupt_id": intr["id"],
            "resume": {"approve": ["menu.start"], "return": {"menu.quit": "Wrong register"}},
        },
    )
    assert r2.status_code == 200
    ev2 = _parse_sse(r2.text)
    assert ev2[-1]["type"] == "done"
    assert "1 approved, 1 returned" in "".join(e["text"] for e in ev2 if e["type"] == "token")

    me_resp = client.get("/api/bots/localizer/items/me")
    assert me_resp.status_code == 200
    persisted = {row["source"]["key"]: row["state"] for row in me_resp.json()["items"]}
    assert persisted == {"menu.start": ItemState.APPROVED.value, "menu.quit": ItemState.RETURNED.value}

    # Cross-user isolation check
    app.dependency_overrides[get_current_user] = lambda: other_user
    other_resp = client.get("/api/bots/localizer/items/me")
    assert other_resp.json()["items"] == []


def test_postgres_localizer_store_live_roundtrip(glossary: Glossary) -> None:
    db_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if not db_url:
        pytest.skip("TEST_DATABASE_URL is not set; skipping live Postgres localizer test")

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(db_url, pool_pre_ping=True)
    create_schema(engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    store = PostgresLocalizerStore(SessionFactory)

    src = SourceString(key="menu.start", text="Start")
    queue = SimulatedBatchQueue(FakeBatchScorer(), polls_to_complete=2)
    items = run_pipeline([src], "ja-JP", FakeTranslator(), FakeDraftScanner(), queue, glossary)
    saved = store.save_items(user_id="pg-test-user", thread_id="pg-thr-1", items=items)
    assert saved == 1
    listed = store.list_items("pg-test-user", locale="ja-JP")
    assert len(listed) >= 1
    assert listed[0].source.key == "menu.start"
