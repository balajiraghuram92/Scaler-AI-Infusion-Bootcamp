from fastapi.testclient import TestClient

from bots.nps_analyst.main import create_app
from tests.nps_analyst.fakes import InMemoryRunStore, RoutedFakeChat, standard_rules


def test_create_app_exposes_health_and_attaches_graph(run_store: InMemoryRunStore) -> None:
    """Verify create_app() serves GET /health and attaches the compiled NPS graph."""
    app = create_app(
        model=RoutedFakeChat(rules=standard_rules()),
        run_store=run_store,
    )
    resp = TestClient(app).get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}

    first = app.state.graph.invoke(
        {"message": "hello"},
        config={"configurable": {"thread_id": "p0-2", "user_id": "u1"}},
    )
    assert first["__interrupt__"][0].value["kind"] == "input"
