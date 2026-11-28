"""Checkpointer factory for the KYC graph. 'memory' is the offline default. 'sqlite' keeps a refer paused at
interrupt() across a restart, so a new process can resume it. Postgres (Trip Buddy's choice) is still design only."""
import sqlite3
from pathlib import Path

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver

CHECKPOINTER_KINDS = ("memory", "sqlite")


def make_checkpointer(kind: str, path: Path | None = None) -> BaseCheckpointSaver:
    if kind == "memory":
        return MemorySaver()
    if kind == "sqlite":
        if path is None:
            raise ValueError("the sqlite checkpointer needs a file path")
        # Extra package: langgraph-checkpoint-sqlite (listed in requirements.txt). Imported here so memory runs need it not.
        from langgraph.checkpoint.sqlite import SqliteSaver

        return SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))
    raise ValueError(f"unknown checkpointer {kind!r}; choose from {CHECKPOINTER_KINDS}")
