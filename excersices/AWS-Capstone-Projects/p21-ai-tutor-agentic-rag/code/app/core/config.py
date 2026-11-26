"""Settings from environment variables. Read when called, never at import time.

Policy limits (2 searches, 0.5 coverage, 1 regeneration) live in graph/state.py,
because they are part of the design and the tests assert them.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    corpus_dir: Path
    embed_dim: int
    llm_timeout_s: float


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Read settings. Raises ValueError naming any missing variable (never its value)."""
    source = os.environ if env is None else env
    database_url = (source.get("DATABASE_URL") or "").strip()
    corpus_dir = (source.get("TUTOR_CORPUS_DIR") or "").strip()
    if not database_url:
        raise ValueError("DATABASE_URL is missing: set it in .env")
    if not corpus_dir:
        raise ValueError("TUTOR_CORPUS_DIR is missing: set it in .env")
    embed_dim = int((source.get("TUTOR_EMBED_DIM") or "768").strip())
    timeout = float((source.get("TUTOR_LLM_TIMEOUT_S") or "30").strip())
    return Settings(
        database_url=database_url,
        corpus_dir=Path(corpus_dir),
        embed_dim=embed_dim,
        llm_timeout_s=timeout,
    )
