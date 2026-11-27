"""Files on disk: the hand-off between Nova, Brown and the human. Every path must stay inside the article folder."""

from __future__ import annotations

import json
from pathlib import Path

NOVA_DIR = ".nova"  # hidden run folder inside the article folder (27 Nov pass; site milestone M4)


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


def nova_folder(article_dir: Path) -> Path:
    """The .nova/ folder inside the article folder. Created on first use; the name cannot escape the folder."""
    target = safe_child(article_dir, NOVA_DIR)
    target.mkdir(parents=True, exist_ok=True)
    return target


def record_round(article_dir: Path, round_no: int, query: str, urls: list[str]) -> Path:
    """Write .nova/round_NN.json: the query Nova ran and the URLs it kept, so a run can be read after it ends."""
    if round_no < 1:
        raise ValueError("Round numbers start at 1.")
    payload = json.dumps({"round": round_no, "query": query, "kept": urls}, indent=2)
    return write_text(nova_folder(article_dir), f"round_{round_no:02d}.json", payload)
