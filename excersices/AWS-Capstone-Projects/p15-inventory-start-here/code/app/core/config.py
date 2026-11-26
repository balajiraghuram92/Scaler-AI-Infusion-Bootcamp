"""Environment settings. Loads .env once, then fails fast when a required value is missing.

override=True means a value in .env wins over a stale shell value (the same choice as Trip Buddy).
In Container Apps there is no .env file, so the platform-supplied values are used.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


def load_env() -> None:
    load_dotenv(override=True)


def require_env(name: str) -> str:
    value = (os.getenv(name) or "").strip()
    if not value:
        raise ValueError(f"{name} is not set. Copy code/.env.example to .env and fill it in.")
    return value


@dataclass(frozen=True)
class Settings:
    database_url: str
    api_key: str


def load_settings() -> Settings:
    load_env()
    return Settings(
        database_url=require_env("DATABASE_URL"),
        api_key=require_env("INVENTORY_API_KEY"),
    )
