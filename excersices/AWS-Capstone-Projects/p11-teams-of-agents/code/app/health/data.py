"""Load the fictional company ratios. Values stay as text in state (JSON-safe); bands parse them to Decimal."""

import json
from pathlib import Path
from typing import Any


def load_health(path: Path) -> dict[str, dict[str, Any]]:
    """Keyed by upper-case ticker. Each row: name, sector and ratios (text or null)."""
    rows = json.loads(path.read_text(encoding="utf-8"))["companies"]
    return {row["ticker"].upper(): row for row in rows}
