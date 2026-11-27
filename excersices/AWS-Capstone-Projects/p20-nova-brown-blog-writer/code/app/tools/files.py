"""Files on disk: the hand-off between Nova, Brown and the human. Every path must stay inside the article folder."""

from __future__ import annotations

from pathlib import Path

NOVA_DIR = ".nova"


def safe_child(folder: Path, name: str) -> Path:
    """Resolve a name inside the folder. Absolute paths and '..' escapes raise ValueError."""
    root = folder.resolve()
    target = (root / name).resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"Path '{name}' leaves the article folder. Refused.")
    return target


def write_text(folder: Path, name: str, text: str) -> Path:
    target = safe_child(folder, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def read_text(folder: Path, name: str) -> str:
    return safe_child(folder, name).read_text(encoding="utf-8")


def version_name(n: int) -> str:
    """Draft and edit versions: article_000.md is the first draft, article_001.md after edit 1, and so on."""
    if n < 0:
        raise ValueError("Version number must be 0 or more.")
    return f"article_{n:03d}.md"
