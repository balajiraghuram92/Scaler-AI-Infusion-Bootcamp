"""Load the fictional policy and claim fixtures. Paths are arguments; nothing is hard-coded here."""

import json
from pathlib import Path
from typing import Any

from app.claims.schemas import Policy


def load_policy(path: Path) -> Policy:
    return Policy.model_validate(json.loads(path.read_text(encoding="utf-8")))


def load_claims(path: Path) -> list[dict[str, Any]]:
    """Raw rows, so each row keeps its fixture-only 'expected' block for the live check."""
    return json.loads(path.read_text(encoding="utf-8"))["claims"]
