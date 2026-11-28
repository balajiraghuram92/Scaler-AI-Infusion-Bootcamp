"""POST /inventory tests (offline): the key, the upsert, stock kept on update, bad input, and the table rule.

The agent is the real graph with a scripted model and the fake repository. The upsert changes reference data only.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.agent.graph import build_agent
from app.api import create_app
from app.core.config import Settings

API_KEY = "test-key-not-a-real-secret"
KEY_HEADER = {"X-API-Key": API_KEY}
NEW_PRODUCT = {
    "sku": " sku004 ", "name": "Fictional Cable Z", "supplier": "Fictional Parts Co",
    "unit_cost": "1.50", "avg_daily_demand": "4", "lead_time_days": 3, "safety_stock": 5,
}


def _client(fake_repo, make_model) -> TestClient:
    settings = Settings(database_url="postgresql+psycopg://user:pass@localhost:5432/test", api_key=API_KEY)
    agent = build_agent(make_model([]), fake_repo)
    return TestClient(create_app(settings=settings, agent=agent, repo=fake_repo))


def test_the_app_never_creates_tables(monkeypatch):
    from app import api
    from app.db.models import Base

    created = []
    monkeypatch.setattr(api, "make_engine", lambda url: object())  # no database is touched
    monkeypatch.setattr(Base.metadata, "create_all", lambda *args, **kwargs: created.append(args))
    settings = Settings(database_url="postgresql+psycopg://u:p@localhost:5432/db?sslmode=require", api_key=API_KEY)

    api.build_default_repo(settings)

    assert created == []  # the app role cannot create tables; the admin seed script does


def test_upsert_needs_the_key_and_moves_no_stock(fake_repo, make_model):
    before = fake_repo.snapshot()
    with _client(fake_repo, make_model) as client:
        response = client.post("/inventory", json=NEW_PRODUCT)

    assert response.status_code == 401
    assert fake_repo.snapshot() == before


def test_upsert_creates_a_product_that_the_lookup_then_sees(fake_repo, make_model):
    with _client(fake_repo, make_model) as client:
        created = client.post("/inventory", json=NEW_PRODUCT, headers=KEY_HEADER)
        found = client.get("/inventory/SKU004", headers=KEY_HEADER)

    assert created.status_code == 200
    assert created.json() == {"ok": True, "sku": "SKU004"}  # the sku is trimmed and upper-cased
    assert found.json()["name"] == "Fictional Cable Z"
    assert found.json()["on_hand"] == 0  # a new product has no stock movement


def test_upsert_on_an_existing_sku_keeps_its_stock(fake_repo, make_model):
    update = {**NEW_PRODUCT, "sku": "SKU002", "name": "Fictional Widget B v2"}
    with _client(fake_repo, make_model) as client:
        response = client.post("/inventory", json=update, headers=KEY_HEADER)
        found = client.get("/inventory/SKU002", headers=KEY_HEADER)

    assert response.status_code == 200
    assert found.json()["name"] == "Fictional Widget B v2"
    assert found.json()["on_hand"] == 40


def test_upsert_refuses_a_non_positive_price_and_writes_nothing(fake_repo, make_model):
    before = fake_repo.snapshot()
    bad = {**NEW_PRODUCT, "unit_cost": "-1"}
    with _client(fake_repo, make_model) as client:
        response = client.post("/inventory", json=bad, headers=KEY_HEADER)

    assert response.status_code == 422
    assert fake_repo.snapshot() == before
