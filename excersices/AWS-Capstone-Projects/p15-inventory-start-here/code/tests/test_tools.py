"""Tool tests (offline): tools return dicts, a failure is a structured error, and no tool writes stock.

The numbers are the site's worked examples: SKU001 reorder point 90.0, SKU002 reorder point 55.0 and order 55.
"""

from __future__ import annotations

from app.agent import tools


class BrokenRepo:
    """Simulates a database outage. The host name must never reach the model."""

    def get_stock_level(self, sku: str):
        raise RuntimeError("connection refused to db.internal:5432")

    def list_stock_levels(self):
        raise RuntimeError("connection refused to db.internal:5432")


def test_db_error_comes_back_as_structured_error_without_internals():
    result = tools.check_stock(BrokenRepo(), "SKU001")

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


def test_check_stock_shows_reorder_point_and_days_left(fake_repo):
    above = tools.check_stock(fake_repo, " sku001 ")  # the cleaned SKU is matched
    below = tools.check_stock(fake_repo, "SKU002")

    assert above["reorder_point"] == "90.0"
    assert above["reorder_now"] is False
    assert above["days_to_reorder"] == "1.0"
    assert below["reorder_point"] == "55.0"
    assert below["reorder_now"] is True
    assert below["days_to_reorder"] is None


def test_low_stock_lists_only_skus_at_or_below_their_reorder_point(fake_repo):
    result = tools.low_stock_items(fake_repo)

    assert result["count"] == 1
    assert [item["sku"] for item in result["items"]] == ["SKU002"]


def test_draft_reorder_builds_a_draft_with_decimal_total(fake_repo):
    result = tools.draft_reorder(fake_repo, "SKU002")

    assert result["ok"] is True
    assert result["draft"]["quantity"] == 55
    assert result["draft"]["estimated_total"] == "176.00"  # 55 x 3.20, quantized to cents
    assert result["draft"]["status"] == "draft_not_sent"


def test_draft_reorder_makes_no_draft_when_stock_is_above_reorder_point(fake_repo):
    result = tools.draft_reorder(fake_repo, "SKU001")

    assert result["ok"] is True
    assert result["draft"] is None


def test_draft_reorder_writes_nothing(fake_repo):
    before = fake_repo.snapshot()

    tools.draft_reorder(fake_repo, "SKU002")

    assert fake_repo.snapshot() == before


def test_calculate_reorder_matches_the_site_worked_numbers():
    above = tools.calculate_reorder(100, 10, 7, 20)  # SKU001: 100 units, 10 a day, 7 days, cushion 20
    no_cushion = tools.calculate_reorder(50, 8, 5, 0)  # 50 units, 8 a day, 5 days, no cushion
    due = tools.calculate_reorder(40, 8, 5, 15)  # SKU002

    assert above["reorder_point"] == "90.0" and above["days_to_reorder"] == "1.0"
    assert no_cushion["reorder_point"] == "40.0" and no_cushion["days_to_reorder"] == "1.2"
    assert due["reorder_now"] is True and due["order_quantity"] == 55


def test_calculate_reorder_rejects_zero_demand_as_invalid_input():
    result = tools.calculate_reorder(40, 0, 5, 15)

    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_input"
