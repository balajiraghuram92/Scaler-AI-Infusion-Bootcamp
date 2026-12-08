"""Checkpointer selected by env: CHECKPOINTER = memory (default) or postgres (PostgreSQL only).

Lazy Postgres backend imports ensure offline/memory runs require no live DB pool at import time, while
missing CHECKPOINT_URL raises ValueError fast before any connection opens.
"""

from __future__ import annotations

import os
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver

CHOICES = ("memory", "postgres")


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
    postgres_url: str = "",
) -> BaseCheckpointSaver[Any]:
    """Build MemorySaver (tests/dev) or PostgresSaver (PostgreSQL); fail fast on missing URL."""
    kind = kind or checkpointer_kind()
    if kind == "memory":
        return MemorySaver()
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
