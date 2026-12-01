from concurrent.futures import ThreadPoolExecutor
import os
from types import SimpleNamespace
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from bots.trip_buddy import router as tb_router
from bots.trip_buddy import store
from bots.trip_buddy.store import computer_payload_hash
from core.users import get_current_user


def _build_test_client(monkeypatch: pytest.MonkeyPatch, pending_kind: str = "approval") -> TestClient:
    user_id = uuid.uuid4()
    other_id = uuid.uuid4()
    owners: dict[str, uuid.UUID] = {"thr-owned": user_id, "thr-other": other_id}

    monkeypatch.setattr(tb_router, "claim_thread", lambda tid, uid: owners.setdefault(tid, uid) == uid)
    monkeypatch.setattr(tb_router, "thread_owner", lambda tid: owners.get(tid))

    interrupts = (
        [SimpleNamespace(interrupts=[SimpleNamespace(value={"id": "int-1", "kind": pending_kind})])]
        if pending_kind != "none"
        else []
    )

    class _FakeGraph:
        async def aget_state(self, config: dict) -> SimpleNamespace:
            return SimpleNamespace(values={}, tasks=interrupts)

        async def astream(self, *args, **kwargs):
            if False:
                yield ("updates", {})

    app = FastAPI()
    app.include_router(tb_router.router, prefix="/api/bots/trip-buddy")
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        user_id=user_id, display_name="Asha"
    )
    app.state.trip_graph = _FakeGraph()
    return TestClient(app)


def test_resume_rejects_unknown_action_and_kind_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    """R9: Typed ResumePayload rejects typos (422) and wrong action for pending interrupt kind (422)."""
    client = _build_test_client(monkeypatch, pending_kind="approval")

    typo = client.post(
        "/api/bots/trip-buddy/resume",
        json={"thread_id": "thr-owned", "interrupt_id": "int-1", "resume": {"action": "aprove"}},
    )
    assert typo.status_code == 422

    wrong_kind = client.post(
        "/api/bots/trip-buddy/resume",
        json={"thread_id": "thr-owned", "interrupt_id": "int-1", "resume": {"action": "submit", "values": {}}},
    )
    assert wrong_kind.status_code == 422


def test_resume_rejects_no_pending_and_wrong_interrupt_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """R9: Return 409 when nothing is pending or interrupt_id does not match."""
    client_none = _build_test_client(monkeypatch, pending_kind="none")
    no_pending = client_none.post(
        "/api/bots/trip-buddy/resume",
        json={"thread_id": "thr-owned", "interrupt_id": "int-1", "resume": {"action": "approve"}},
    )
    assert no_pending.status_code == 409

    client_app = _build_test_client(monkeypatch, pending_kind="approval")
    stale = client_app.post(
        "/api/bots/trip-buddy/resume",
        json={"thread_id": "thr-owned", "interrupt_id": "int-stale", "resume": {"action": "approve"}},
    )
    assert stale.status_code == 409


def test_resume_enforces_thread_ownership_403_and_404(monkeypatch: pytest.MonkeyPatch) -> None:
    """R3: Returning /resume on unknown thread gives 404 and another user's thread gives 403."""
    client = _build_test_client(monkeypatch, pending_kind="approval")

    unknown = client.post(
        "/api/bots/trip-buddy/resume",
        json={"thread_id": "thr-missing", "interrupt_id": "int-1", "resume": {"action": "approve"}},
    )
    assert unknown.status_code == 404

    hijack = client.post(
        "/api/bots/trip-buddy/resume",
        json={"thread_id": "thr-other", "interrupt_id": "int-1", "resume": {"action": "approve"}},
    )
    assert hijack.status_code == 403


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Set TEST_DATABASE_URL to a throwaway test DB to run concurrency/idempotency DB integration tests",
)
def test_db_idempotent_booking_and_concurrent_thread_claim(monkeypatch: pytest.MonkeyPatch) -> None:
    """R3/R4 integration: Verify concurrent claim_thread and save_booking_idempotent against a real Postgres DB."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(os.environ["TEST_DATABASE_URL"], pool_pre_ping=True)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(store, "SessionLocal", TestSession)

    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    thr = f"thr-{uuid.uuid4().hex[:8]}"
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO users (user_id, display_name) VALUES (:a, 'TestA'), (:b, 'TestB')"),
            {"a": user_a, "b": user_b},
        )

    payload = {
        "place_id": "GOA",
        "stay_id": 1,
        "stay_name": "Palm Grove",
        "nights": 2,
        "people": 2,
        "total_per_person": 4000,
    }
    payload["payload_hash"] = computer_payload_hash(payload)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: store.save_booking_idempotent(user_a, payload), range(8)))
    codes = {code for code, _ in results}
    created_flags = [replayed for _, replayed in results if not replayed]
    assert len(codes) == 1
    assert len(created_flags) == 1

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(lambda uid: store.claim_thread(thr, uid), [user_a, user_b]))
    assert claims.count(True) == 1
