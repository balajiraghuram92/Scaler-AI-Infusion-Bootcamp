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

from app.agent import reorder
from app.agent.reorder import ReorderResult
from app.db.repository import InventoryRepository, StockLevel

log = logging.getLogger(__name__)
MAX_LIMIT = 100
CENT = Decimal("0.01")
UNIT_PLACES = Decimal("0.1")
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


def _result_view(result: ReorderResult) -> ToolResult:
    return {
        "reorder_point": str(result.reorder_point.quantize(UNIT_PLACES)),
        "reorder_now": result.reorder_now,
        "order_quantity": result.order_quantity,
        "days_to_reorder": None if result.days_to_reorder is None else str(result.days_to_reorder),
    }


def _level_view(level: StockLevel) -> ToolResult:
    result = reorder.calculate(level.on_hand, level.avg_daily_demand, level.lead_time_days, level.safety_stock)
    return {"sku": level.sku, "name": level.name, "on_hand": level.on_hand, **_result_view(result)}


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
    views = [_level_view(lvl) for lvl in repo.list_stock_levels()]
    low = [view for view in views if view["reorder_now"]]
    low.sort(key=lambda view: Decimal(view["reorder_point"]) - view["on_hand"], reverse=True)  # biggest shortfall first
    return {"ok": True, "count": len(low), "items": low[:limit]}


@_never_raise
def draft_reorder(repo: InventoryRepository, sku: str) -> ToolResult:
    clean = _clean_sku(sku)
    if not clean:
        return _error("invalid_input", "sku must not be empty")
    level = repo.get_stock_level(clean)
    if level is None:
        return _error("not_found", f"no product with sku {clean}")
    result = reorder.calculate(level.on_hand, level.avg_daily_demand, level.lead_time_days, level.safety_stock)
    if not result.reorder_now:
        return {"ok": True, "draft": None, "reason": "stock is above the reorder point; no draft made"}
    total = (level.unit_cost * result.order_quantity).quantize(CENT, rounding=ROUND_HALF_UP)
    return {
        "ok": True,
        "draft": {
            "sku": level.sku,
            "supplier": level.supplier,
            "quantity": result.order_quantity,
            "unit_cost": str(level.unit_cost),
            "estimated_total": str(total),
            "status": "draft_not_sent",
        },
    }


@_never_raise
def calculate_reorder(current_inventory: int, avg_demand: float, lead_time: int, safety_stock: int = 0) -> ToolResult:
    """Reorder maths for numbers the user gives, with no SKU and no database read."""
    try:
        result = reorder.calculate(current_inventory, Decimal(str(avg_demand)), lead_time, safety_stock)
    except (ValueError, ArithmeticError) as exc:
        return _error("invalid_input", str(exc) or "the numbers must be valid")
    return {"ok": True, **_result_view(result)}
