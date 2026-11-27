"""Settings from environment variables (names listed in .env.example), profile loaders and fixed limits.

NOVA_ROUNDS, MAX_SCRAPES, RELEVANCE_MIN and REVIEW_CAP are constants on purpose: environment variables must not
raise them. MAX_EDITS is configurable within 1 to 5 (the site asks for a configurable review loop, default 3).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

NOVA_ROUNDS = 3
MAX_SCRAPES = 5
RELEVANCE_MIN = 0.15
REVIEW_CAP = 5
REQUIRED_PROFILES = ("character", "article", "structure", "mechanics", "terminology", "tonality")
PROJECT_ROOT = Path(__file__).resolve().parent.parent
_TRUE = {"1", "true", "yes", "on"}


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


@dataclass(frozen=True)
class Settings:
    max_source_age_days: int = 365
    max_results: int = 5
    max_edits: int = 3
    allowlist: frozenset[str] = frozenset()
    fetch_enabled: bool = True
    search_provider: str = "tavily"
    appinsights_connection: str = field(default="", repr=False)
    trace_file: str = ""
    examples_dir: str = ""


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")  # does not override variables that are already set
    domains = frozenset(
        d.strip().lower() for d in _env("TRUSTED_DOMAINS").split(",") if d.strip()
    )
    if not domains:
        raise ValueError("TRUSTED_DOMAINS is empty. Set a comma-separated allowlist in .env.")
    max_edits = int(_env("MAX_EDITS", "3"))
    if not 1 <= max_edits <= 5:
        raise ValueError("MAX_EDITS must be between 1 and 5.")
    return Settings(
        max_source_age_days=int(_env("MAX_SOURCE_AGE_DAYS", "365")),
        max_results=int(_env("MAX_RESULTS", "5")),
        max_edits=max_edits,
        allowlist=domains,
        fetch_enabled=_env("FETCH_ENABLED", "true").lower() in _TRUE,
        search_provider=_env("SEARCH_PROVIDER", "tavily").lower(),
        appinsights_connection=_env("APPLICATIONINSIGHTS_CONNECTION_STRING"),
        trace_file=_env("TRACE_FILE"),
        examples_dir=_env("EXAMPLES_DIR"),
    )


def profiles_path() -> str:
    return _env("PROFILES_DIR")


def load_profiles(path: str) -> dict[str, str]:
    """Read the six required profiles (<name>.md) from a folder. Fails fast on a missing folder or file.

    27 Nov pass: an optional style_guide.md in the same folder is read too, as a seventh profile named
    "style_guide". Writer and reviewer then check the house style against the same rules as the others.
    """
    if not path:
        raise ValueError("PROFILES_DIR is not set. Point it at the folder with the six profile files.")
    folder = Path(path)
    if not folder.is_dir():
        raise ValueError(f"Profiles folder not found at {path}.")
    missing = [name for name in REQUIRED_PROFILES if not (folder / f"{name}.md").is_file()]
    if missing:
        raise ValueError(f"Missing profile file(s): {', '.join(missing)}.")
    profiles = {name: (folder / f"{name}.md").read_text(encoding="utf-8") for name in REQUIRED_PROFILES}
    style_guide = folder / "style_guide.md"
    if style_guide.is_file():
        profiles["style_guide"] = style_guide.read_text(encoding="utf-8")
    return profiles


def profiles_block(profiles: dict[str, str]) -> str:
    """Wrap each profile in a named tag so the writer and the reviewer cite the same rule names."""
    return "\n\n".join(
        f'<profile name="{name}">\n{text.strip()}\n</profile>' for name, text in profiles.items()
    )


def load_examples(path: str) -> list[str]:
    """Example articles for style. An empty path means no examples (optional)."""
    if not path:
        return []
    folder = Path(path)
    if not folder.is_dir():
        raise ValueError(f"Examples folder not found at {path}.")
    return [item.read_text(encoding="utf-8") for item in sorted(folder.glob("*.md"))]
