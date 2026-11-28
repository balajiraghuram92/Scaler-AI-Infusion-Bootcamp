"""Shared offline fixtures: a fake inventory repository and a scripted chat model. No network, no database.

FakeListChatModel can only return plain text, so the scripted model below uses its sibling
GenericFakeChatModel (same module), which can return AIMessage objects that carry tool calls.

The app imports happen inside functions, so a Phase 0 test can be collected before later phases exist.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from decimal import Decimal
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


def make_levels() -> list[Any]:
    """The site's three worked SKUs (fictional names and suppliers), as StockLevel rows."""
    from app.db.repository import StockLevel

    return [
        StockLevel(
            sku="SKU001", name="Fictional Widget A", supplier="Fictional Supplier Ltd", unit_cost=Decimal("4.80"),
            avg_daily_demand=Decimal("10"), lead_time_days=7, safety_stock=20, on_hand=100,
        ),
        StockLevel(
            sku="SKU002", name="Fictional Widget B", supplier="Fictional Supplier Ltd", unit_cost=Decimal("3.20"),
            avg_daily_demand=Decimal("8"), lead_time_days=5, safety_stock=15, on_hand=40,
        ),
        StockLevel(
            sku="SKU003", name="Fictional Gadget X", supplier="Fictional Parts Co", unit_cost=Decimal("28.00"),
            avg_daily_demand=Decimal("5"), lead_time_days=10, safety_stock=10, on_hand=200,
        ),
    ]


class FakeRepo:
    """Stands in for SqlInventoryRepository. Same methods, data held in memory.

    `reads` counts stock reads, so a test can count tool calls. `chats` records log_chat calls.
    """

    def __init__(self, levels: list[Any] | None = None) -> None:
        self._levels = {level.sku: level for level in (make_levels() if levels is None else levels)}
        self.reads = 0
        self.chats: list[tuple[str, str, list[str]]] = []

    def get_stock_level(self, sku: str) -> Any:
        self.reads += 1
        return self._levels.get(sku)

    def list_stock_levels(self) -> list[Any]:
        self.reads += 1
        return list(self._levels.values())

    def log_chat(self, message: str, reply: str, tools_called: list[str]) -> None:
        self.chats.append((message, reply, list(tools_called)))

    def upsert_product(self, product: Any) -> None:
        """Reference data only, as the SQL class does. The on-hand count is kept, because stock is never written here."""
        from app.db.repository import StockLevel

        previous = self._levels.get(product.sku)
        on_hand = previous.on_hand if previous is not None else 0
        self._levels[product.sku] = StockLevel(**product.model_dump(), on_hand=on_hand)

    def snapshot(self) -> list[tuple[str, int]]:
        """(sku, on_hand) pairs. Compare before and after a call to prove nothing was written."""
        return sorted((level.sku, level.on_hand) for level in self._levels.values())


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
