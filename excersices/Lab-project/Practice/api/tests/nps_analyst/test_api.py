"""HTTP layer: X-User-Id gate, interrupt round trip, per-user run isolation, and 502 on unusable model output."""

from fastapi.testclient import TestClient

from bots.nps_analyst.main import create_app
from tests.nps_analyst.fakes import InMemoryRunStore, RoutedFakeChat, standard_rules


def make_client(run_store: InMemoryRunStore, rules: list[tuple[str, str]] | None = None) -> TestClient:
    app = create_app(
        model=RoutedFakeChat(rules=rules if rules is not None else standard_rules()),
        run_store=run_store,
    )
    return TestClient(app)


def test_health_is_open(run_store: InMemoryRunStore) -> None:
    assert make_client(run_store).get("/health").json() == {"status": "ok"}


def test_missing_user_header_is_rejected(run_store: InMemoryRunStore) -> None:
    response = make_client(run_store).post("/nps/chat", json={"message": "Why?", "thread_id": "a"})
    assert response.status_code == 401


def test_round_trip_saves_only_after_approve_and_lists_per_user(run_store: InMemoryRunStore) -> None:
    client = make_client(run_store)
    alice = {"X-User-Id": "user-a"}

    first = client.post(
        "/nps/chat",
        json={"message": "Why did NPS drop?", "thread_id": "t1"},
        headers=alice,
    ).json()
    assert first["status"] == "interrupted"
    assert first["card"]["kind"] == "input"

    second = client.post(
        "/nps/resume",
        json={"thread_id": "t1", "value": {"scenario": "house"}},
        headers=alice,
    ).json()
    assert second["card"]["kind"] == "approval"
    assert run_store.list_runs("user-a") == []

    digest = second["card"]["payload"]["payload_hash"]
    done = client.post(
        "/nps/resume",
        json={"thread_id": "t1", "value": {"decision": "approve", "payload_hash": digest}},
        headers=alice,
    ).json()
    assert done["status"] == "done"
    assert "Queued 10 callbacks" in done["reply"]
    assert len(run_store.list_runs("user-a")) == 1
    assert run_store.list_runs("user-b") == []


def test_unusable_model_output_is_a_502_and_saves_nothing(run_store: InMemoryRunStore) -> None:
    rules = standard_rules()
    rules[0] = ("ROLE:score_analyst", "not json at all")
    client = make_client(run_store, rules=rules)
    alice = {"X-User-Id": "user-a"}
    client.post("/nps/chat", json={"message": "Why?", "thread_id": "t9"}, headers=alice)
    response = client.post(
        "/nps/resume",
        json={"thread_id": "t9", "value": {"scenario": "house"}},
        headers=alice,
    )
    assert response.status_code == 502
    assert run_store.list_runs("user-a") == []
