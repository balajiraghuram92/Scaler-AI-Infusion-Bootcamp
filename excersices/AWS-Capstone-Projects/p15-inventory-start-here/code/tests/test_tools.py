"""Tool tests (offline): tools return dicts, a failure is a structured error, and draft_reorder never writes."""

from __future__ import annotations

from decimal import Decimal

from app.agent import tools


class BrokenRepo:
    """Simulates a database outage. The host name must never reach the model."""

    def get_stock_level(self, sku: str):
        raise RuntimeError("connection refused to db.internal:5432")

    def list_stock_levels(self):
        raise RuntimeError("connection refused to db.internal:5432")


def test_db_error_comes_back_as_structured_error_without_internals():
    result = tools.check_stock(BrokenRepo(), "FX-001")

    assert result["ok"] is False
    assert result["error"]["code"] == "tool_failed"
    assert "db.internal" not in str(result)


def test_unknown_sku_is_a_not_found_error(fake_repo):
    result = tools.check_stock(fake_repo, "NOPE-9")

    assert result == {"ok": False, "error": {"code": "not_found", "message": "no product with sku NOPE-9"}}


def test_low_stock_items_rejects_a_bad_limit(fake_repo):
    result = tools.low_stock_items(fake_repo, limit=0)

    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_input"


def test_draft_reorder_builds_a_draft_with_decimal_total(fake_repo):
    result = tools.draft_reorder(fake_repo, "FX-001")

    assert result["ok"] is True
    assert result["draft"]["quantity"] == 50
    assert result["draft"]["estimated_total"] == str(Decimal("625.00"))
    assert result["draft"]["status"] == "draft_not_sent"


def test_draft_reorder_makes_no_draft_when_stock_is_above_reorder_point(fake_repo):
    result = tools.draft_reorder(fake_repo, "FX-002")

    assert result["ok"] is True
    assert result["draft"] is None
