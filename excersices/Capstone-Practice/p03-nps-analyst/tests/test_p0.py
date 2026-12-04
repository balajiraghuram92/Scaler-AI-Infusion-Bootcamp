from fastapi.testclient import TestClient

from app.graph import build_graph
from app.main import create_app


def test_hello_graph_returns_ready_reply() -> None:
    """Verify the Stage 0.2 one-node graph compiles with MemorySaver and sets reply."""
    graph = build_graph()
    out = graph.invoke(
        {"message": "hi"},
        config={"configurable": {"thread_id": "p0-1"}},
    )
    assert out["reply"] == "NPS analyst ready"


def test_create_app_exposes_health_and_attaches_graph() -> None:
    """Verify create_app() serves GET /health and stores compiled graph on app.state."""
    app = create_app()
    resp = TestClient(app).get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}

    out = app.state.graph.invoke(
        {"message": "hello"},
        config={"configurable": {"thread_id": "p0-2"}},
    )
    assert out["reply"] == "NPS analyst ready"
