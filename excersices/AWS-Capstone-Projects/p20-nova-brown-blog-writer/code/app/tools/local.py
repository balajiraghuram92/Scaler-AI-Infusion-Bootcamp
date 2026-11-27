"""Local files named in the guideline: .py and .md are read as text, .ipynb as its code and markdown cells."""

from __future__ import annotations

import json
from pathlib import Path

from app.tools.files import safe_child

ALLOWED_SUFFIXES = {".py", ".md", ".ipynb"}


def read_local_file(folder: Path, rel: str) -> str:
    path = safe_child(folder, rel)
    if path.suffix not in ALLOWED_SUFFIXES:
        raise ValueError(f"Unsupported local file type: '{path.suffix or 'none'}'.")
    if not path.is_file():
        raise ValueError(f"Local file not found: {rel}")
    text = path.read_text(encoding="utf-8")
    if path.suffix != ".ipynb":
        return text
    notebook = json.loads(text)  # malformed JSON raises ValueError
    cells = [
        "".join(cell.get("source", []))
        for cell in notebook.get("cells", [])
        if cell.get("cell_type") in ("code", "markdown")
    ]
    return "\n\n".join(cells)
