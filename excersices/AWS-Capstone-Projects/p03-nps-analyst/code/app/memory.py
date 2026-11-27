"""Per-user memory for follow-up questions (learner N7). A LangGraph BaseStore, keys scoped by user_id.

Namespace is ("briefs", user_id) and the key is the thread id. Every read uses the caller's user_id, so one
user's finished brief can never be loaded by another user's request. Tests use InMemoryStore; live uses Postgres.
"""

from __future__ import annotations

from typing import Any

from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

NAMESPACE = "briefs"


def build_store(postgres_url: str = "") -> BaseStore:
    """InMemoryStore when no URL is given; PostgresStore on the same database as the checkpointer otherwise."""
    if not postgres_url:
        return InMemoryStore()
    from langgraph.store.postgres import PostgresStore  # imported only for the live path

    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(conninfo=postgres_url, max_size=5, open=True,
                          kwargs={"autocommit": True, "prepare_threshold": 0})
    store = PostgresStore(pool)
    store.setup()
    return store


def save_brief(store: BaseStore, user_id: str, thread_id: str, brief: str, alert_level: str) -> None:
    if not user_id or not thread_id:
        raise ValueError("save_brief needs a user_id and a thread_id")
    store.put((NAMESPACE, user_id), thread_id, {"brief": brief, "alert_level": alert_level})


def load_brief(store: BaseStore, user_id: str, thread_id: str) -> dict[str, Any] | None:
    """The saved brief for this user and thread, or None. Another user's key simply does not match."""
    if not user_id:
        raise ValueError("load_brief needs a user_id")
    item = store.get((NAMESPACE, user_id), thread_id)
    return item.value if item is not None else None
