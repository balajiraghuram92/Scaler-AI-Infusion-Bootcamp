"""Checkpointer chosen by env (28 Nov build pass). CHECKPOINTER is memory (default), sqlite or postgres.

- memory: MemorySaver. A restart loses open approvals. Used by tests and the demo.
- sqlite: SqliteSaver on CHECKPOINT_PATH. Survives a restart on one machine.
- postgres: PostgresSaver on CHECKPOINT_URL. Fails fast when the URL is missing, before any import or connection.
Only the chosen backend is imported, so the offline suite needs no Postgres driver to run the memory path.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver

CHOICES = ("memory", "sqlite", "postgres")


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def checkpointer_kind() -> str:
    kind = _env("CHECKPOINTER").lower() or "memory"
    if kind not in CHOICES:
        raise ValueError(f"CHECKPOINTER must be one of {', '.join(CHOICES)}; got '{kind}'.")
    return kind


def build_checkpointer(kind: str | None = None, *, sqlite_path: str = "",
                       postgres_url: str = "") -> BaseCheckpointSaver[Any]:
    """Return the saver for `kind` (default: read from CHECKPOINTER). Raises ValueError on missing config."""
    kind = kind or checkpointer_kind()
    if kind == "memory":
        return MemorySaver()
    if kind == "sqlite":
        path = sqlite_path or _env("CHECKPOINT_PATH")
        if not path:
            raise ValueError("CHECKPOINT_PATH is not set; it is needed when CHECKPOINTER=sqlite.")
        from langgraph.checkpoint.sqlite import SqliteSaver  # imported only when this backend is chosen

        return SqliteSaver(sqlite3.connect(path, check_same_thread=False))
    url = postgres_url or _env("CHECKPOINT_URL")
    if not url:
        raise ValueError("CHECKPOINT_URL is not set; it is needed when CHECKPOINTER=postgres.")
    from langgraph.checkpoint.postgres import PostgresSaver  # imported only when this backend is chosen
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(conninfo=url, max_size=5, open=True,
                          kwargs={"autocommit": True, "prepare_threshold": 0})
    saver = PostgresSaver(pool)
    saver.setup()  # creates the checkpoint tables once; safe to run again
    return saver
