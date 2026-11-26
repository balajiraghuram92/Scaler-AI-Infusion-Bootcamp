"""HTTP layer: the X-User-Id gate, the interrupt round trip, and runs listed per user. Offline."""

from fastapi.testclient import TestClient

from app.main import create_app
from app.store import list_runs, make_engine, make_session_factory
from tests.fakes import RoutedFakeChat, standard_rules


def make_client(sqlite_url: str) -> TestClient:
    app = create_app(model=RoutedFakeChat(rules=standard_rules()), database_url=sqlite_url)
    return TestClient(app)


def test_health_is_open(sqlite_url):
    assert make_client(sqlite_url).get("/health").json() == {"status": "ok"}


def test_missing_user_header_is_rejected(sqlite_url):
    response = make_client(sqlite_url).post("/nps/chat", json={"message": "Why?", "thread_id": "a"})
    assert response.status_code == 401


def test_round_trip_saves_only_after_approve_and_lists_per_user(sqlite_url):
    client = make_client(sqlite_url)
    alice = {"X-User-Id": "user-a"}
    sessions = make_session_factory(make_engine(sqlite_url))

    first = client.post("/nps/chat", json={"message": "Why did NPS drop?", "thread_id": "t1"},
                        headers=alice).json()
    assert first["status"] == "interrupted"
    assert first["card"]["kind"] == "input"

    second = client.post("/nps/resume", json={"thread_id": "t1", "value": {"scenario": "house"}},
                         headers=alice).json()
    assert second["card"]["kind"] == "approval"
    assert list_runs(sessions, "user-a") == []

    digest = second["card"]["payload"]["payload_hash"]
    done = client.post("/nps/resume",
                       json={"thread_id": "t1", "value": {"decision": "approve", "payload_hash": digest}},
                       headers=alice).json()
    assert done["status"] == "done"
    assert "Queued 10 callbacks" in done["reply"]
    assert len(list_runs(sessions, "user-a")) == 1
    assert list_runs(sessions, "user-b") == []  # another user sees none of it


def test_unusable_model_output_is_a_502_and_saves_nothing(sqlite_url):
    rules = standard_rules()
    rules[0] = ("ROLE:score_analyst", "not json at all")
    client = TestClient(create_app(model=RoutedFakeChat(rules=rules), database_url=sqlite_url))
    alice = {"X-User-Id": "user-a"}
    client.post("/nps/chat", json={"message": "Why?", "thread_id": "t9"}, headers=alice)
    response = client.post("/nps/resume", json={"thread_id": "t9", "value": {"scenario": "house"}},
                           headers=alice)
    assert response.status_code == 502
    sessions = make_session_factory(make_engine(sqlite_url))
    assert list_runs(sessions, "user-a") == []
