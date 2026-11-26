"""Settings from environment variables (names listed in .env.example) and the style guide loader.

The round count and the edit cap are constants on purpose: environment variables must not raise them.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

NOVA_ROUNDS = 3
MAX_EDITS = 2
PROJECT_ROOT = Path(__file__).resolve().parent.parent
_TRUE = {"1", "true", "yes", "on"}


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


@dataclass(frozen=True)
class Settings:
    max_source_age_days: int = 365
    max_results: int = 5
    allowlist: frozenset[str] = frozenset()
    fetch_enabled: bool = False
    search_provider: str = "tavily"
    appinsights_connection: str = field(default="", repr=False)


def style_guide_path() -> str:
    return _env("STYLE_GUIDE_PATH")


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")  # does not override variables that are already set
    domains = frozenset(
        d.strip().lower() for d in _env("TRUSTED_DOMAINS").split(",") if d.strip()
    )
    if not domains:
        raise ValueError("TRUSTED_DOMAINS is empty. Set a comma-separated allowlist in .env.")
    return Settings(
        max_source_age_days=int(_env("MAX_SOURCE_AGE_DAYS", "365")),
        max_results=int(_env("MAX_RESULTS", "5")),
        allowlist=domains,
        fetch_enabled=_env("FETCH_ENABLED", "false").lower() in _TRUE,
        search_provider=_env("SEARCH_PROVIDER", "tavily").lower(),
        appinsights_connection=_env("APPLICATIONINSIGHTS_CONNECTION_STRING"),
    )


def load_style_guide(path: str) -> str:
    if not path:
        raise ValueError("STYLE_GUIDE_PATH is not set. Point it at your style guide file.")
    file_path = Path(path)
    if not file_path.is_file():
        raise ValueError(f"Style guide not found at {path}.")
    return file_path.read_text(encoding="utf-8")
