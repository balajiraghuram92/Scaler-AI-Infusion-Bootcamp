"""Per-user long-term memory for finished briefs. Backed by LangGraph BaseStore keyed on (briefs, user_id)."""

from __future__ import annotations

from typing import Any

from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

NAMESPACE = "briefs"


def build_store(postgres_url: str = "") -> BaseStore:
    """Return InMemoryStore when no URL is given, or PostgresStore sharing the checkpoint database."""
    if not postgres_url:
        return InMemoryStore()
    from langgraph.store.postgres import PostgresStore
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(
        conninfo=postgres_url,
        max_size=5,
        open=True,
        kwargs={"autocommit": True, "prepare_threshold": 0},
    )
    store = PostgresStore(pool)
    store.setup()
    return store


def save_brief(store: BaseStore, user_id: str, thread_id: str, brief: str, alert_level: str) -> None:
    """Store an approved brief strictly under (briefs, user_id) -> thread_id."""
    if not user_id or not thread_id:
        raise ValueError("save_brief needs a user_id and a thread_id")
    store.put((NAMESPACE, user_id), thread_id, {"brief": brief, "alert_level": alert_level})


def load_brief(store: BaseStore, user_id: str, thread_id: str) -> dict[str, Any] | None:
    """Load the saved brief for (user_id, thread_id), or None. Cross-user keys simply miss."""
    if not user_id:
        raise ValueError("load_brief needs a user_id")
    item = store.get((NAMESPACE, user_id), thread_id)
    return item.value if item is not None else None
