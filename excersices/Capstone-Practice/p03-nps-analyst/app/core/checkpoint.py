"""Checkpointer selected by env: CHECKPOINTER = memory (default), sqlite, or postgres.

Lazy backend imports ensure offline/memory runs require no Postgres driver at import time, while
missing CHECKPOINT_PATH or CHECKPOINT_URL raises ValueError fast before any connection opens.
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
    """Return validated checkpointer backend from CHECKPOINTER (default 'memory')."""
    kind = _env("CHECKPOINTER").lower() or "memory"
    if kind not in CHOICES:
        raise ValueError(f"CHECKPOINTER must be one of {', '.join(CHOICES)}; got '{kind}'.")
    return kind


def build_checkpointer(
    kind: str | None = None,
    *,
    sqlite_path: str = "",
    postgres_url: str = "",
) -> BaseCheckpointSaver[Any]:
    """Build MemorySaver, SqliteSaver, or PostgresSaver; fail fast on missing path/URL."""
    kind = kind or checkpointer_kind()
    if kind == "memory":
        return MemorySaver()
    if kind == "sqlite":
        path = sqlite_path or _env("CHECKPOINT_PATH")
        if not path:
            raise ValueError("CHECKPOINT_PATH is not set; it is needed when CHECKPOINTER=sqlite.")
        from langgraph.checkpoint.sqlite import SqliteSaver

        return SqliteSaver(sqlite3.connect(path, check_same_thread=False))
    url = postgres_url or _env("CHECKPOINT_URL")
    if not url:
        raise ValueError("CHECKPOINT_URL is not set; it is needed when CHECKPOINTER=postgres.")
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(
        conninfo=url,
        max_size=5,
        open=True,
        kwargs={"autocommit": True, "prepare_threshold": 0},
    )
    saver = PostgresSaver(pool)
    saver.setup()
    return saver
