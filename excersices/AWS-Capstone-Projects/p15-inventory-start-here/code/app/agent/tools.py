"""Inventory tools as plain functions. Each returns a dict and never raises.

A failure comes back as {"ok": False, "error": {"code": ..., "message": ...}} so the agent can explain it.
The real exception is logged on the server. Its text (hosts, SQL) is never returned to the model.
draft_reorder only builds a draft dict. Nothing in this module writes an order or a stock movement.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from functools import wraps
from typing import Any

from app.db.repository import InventoryRepository, StockLevel

log = logging.getLogger(__name__)
MAX_LIMIT = 100
ToolResult = dict[str, Any]


def _error(code: str, message: str) -> ToolResult:
    return {"ok": False, "error": {"code": code, "message": message}}


def _never_raise(fn: Callable[..., ToolResult]) -> Callable[..., ToolResult]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> ToolResult:
        try:
            return fn(*args, **kwargs)
        except Exception:  # any failure becomes data for the agent, never an exception in the graph
            log.exception("tool %s failed", fn.__name__)
            return _error("tool_failed", "The inventory database could not answer. Try again later.")

    return wrapper


def _clean_sku(sku: str) -> str:
    return sku.strip().upper()


def _level_view(level: StockLevel) -> ToolResult:
    return {
        "sku": level.sku,
        "name": level.name,
        "on_hand": level.on_hand,
        "reorder_point": level.reorder_point,
        "below_reorder_point": level.on_hand <= level.reorder_point,
    }


@_never_raise
def check_stock(repo: InventoryRepository, sku: str) -> ToolResult:
    clean = _clean_sku(sku)
    if not clean:
        return _error("invalid_input", "sku must not be empty")
    level = repo.get_stock_level(clean)
    if level is None:
        return _error("not_found", f"no product with sku {clean}")
    return {"ok": True, **_level_view(level)}


@_never_raise
def low_stock_items(repo: InventoryRepository, limit: int = 20) -> ToolResult:
    if not 1 <= limit <= MAX_LIMIT:
        return _error("invalid_input", f"limit must be between 1 and {MAX_LIMIT}")
    low = [lvl for lvl in repo.list_stock_levels() if lvl.on_hand <= lvl.reorder_point]
    low.sort(key=lambda lvl: lvl.reorder_point - lvl.on_hand, reverse=True)  # biggest shortfall first
    return {"ok": True, "count": len(low), "items": [_level_view(lvl) for lvl in low[:limit]]}


@_never_raise
def draft_reorder(repo: InventoryRepository, sku: str) -> ToolResult:
    clean = _clean_sku(sku)
    if not clean:
        return _error("invalid_input", "sku must not be empty")
    level = repo.get_stock_level(clean)
    if level is None:
        return _error("not_found", f"no product with sku {clean}")
    if level.on_hand > level.reorder_point:
        return {"ok": True, "draft": None, "reason": "stock is above the reorder point; no draft made"}
    total = (level.unit_cost * level.order_quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "ok": True,
        "draft": {
            "sku": level.sku,
            "supplier": level.supplier,
            "quantity": level.order_quantity,
            "unit_cost": str(level.unit_cost),
            "estimated_total": str(total),
            "status": "draft_not_sent",
        },
    }
