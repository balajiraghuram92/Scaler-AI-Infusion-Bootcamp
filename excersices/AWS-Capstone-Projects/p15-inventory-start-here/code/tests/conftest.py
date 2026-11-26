"""Shared offline fixtures: a fake inventory repository and a scripted chat model. No network, no database.

FakeListChatModel can only return plain text, so the scripted model below uses its sibling
GenericFakeChatModel (same module), which can return AIMessage objects that carry tool calls.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from decimal import Decimal
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.db.repository import StockLevel

LEVELS = [
    StockLevel(
        sku="FX-001", name="Fictional cable reel 10m", supplier="Fictional Supplier Ltd",
        unit_cost=Decimal("12.50"), reorder_point=20, order_quantity=50, on_hand=14,
    ),
    StockLevel(
        sku="FX-002", name="Fictional mounting bracket", supplier="Fictional Supplier Ltd",
        unit_cost=Decimal("3.20"), reorder_point=100, order_quantity=300, on_hand=240,
    ),
    StockLevel(
        sku="FX-003", name="Fictional LED panel 60cm", supplier="Fictional Parts Co",
        unit_cost=Decimal("28.00"), reorder_point=15, order_quantity=40, on_hand=0,
    ),
]


class FakeRepo:
    """Stands in for SqlInventoryRepository. Same two methods, data held in a dict."""

    def __init__(self, levels: list[StockLevel] = LEVELS) -> None:
        self._levels = {level.sku: level for level in levels}

    def get_stock_level(self, sku: str) -> StockLevel | None:
        return self._levels.get(sku)

    def list_stock_levels(self) -> list[StockLevel]:
        return list(self._levels.values())


class ScriptedToolModel(GenericFakeChatModel):
    """Replays scripted AIMessages (text or tool calls). bind_tools returns self, so no provider is needed."""

    def bind_tools(self, tools: Any, **kwargs: Any) -> ScriptedToolModel:
        return self


@pytest.fixture
def fake_repo() -> FakeRepo:
    return FakeRepo()


@pytest.fixture
def make_model() -> Callable[[Iterable[AIMessage]], ScriptedToolModel]:
    def _make(script: Iterable[AIMessage]) -> ScriptedToolModel:
        return ScriptedToolModel(messages=iter(script))

    return _make
