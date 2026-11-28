"""Write-once JSON stores: the settlement ledger and the human review queue, one folder per user_id.

Layout: <root>/<user_id>/<claim_id>.json. Every read takes the owner and looks only in that owner's folder, so one user
never sees another user's outcome or queue item, even for the same claim_id. A double click or a retry finds the
owner's first file and returns it, so no second record appears.
Known gap: a crash in the middle of a write leaves a partial file (open question in DESIGN.md).
"""

import json
import re
from pathlib import Path
from typing import Any

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _safe(value: str, label: str) -> str:
    if not SAFE_ID.fullmatch(value):
        raise ValueError(f"unsafe {label} {value!r}")
    return value


def _path(root: Path, owner: str, claim_id: str) -> Path:
    return root / _safe(owner, "user_id") / f"{_safe(claim_id, 'claim_id')}.json"


def write_once(path: Path, record: dict[str, Any]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False)
    try:
        with path.open("x", encoding="utf-8") as handle:  # "x" fails if the file already exists
            handle.write(body)
        return record
    except FileExistsError:
        return json.loads(path.read_text(encoding="utf-8"))


def read_one(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


class Ledger:
    def __init__(self, root: Path) -> None:
        self.root = root

    def settle(self, owner: str, claim_id: str, record: dict[str, Any]) -> dict[str, Any]:
        return write_once(_path(self.root, owner, claim_id), record)

    def get(self, owner: str, claim_id: str) -> dict[str, Any] | None:
        """The owner's own settlement, or None. Another user's record is never returned."""
        return read_one(_path(self.root, owner, claim_id))


class HumanQueue:
    def __init__(self, root: Path) -> None:
        self.root = root

    def enqueue(self, owner: str, claim_id: str, item: dict[str, Any]) -> Path:
        path = _path(self.root, owner, claim_id)
        write_once(path, item)
        return path

    def get(self, owner: str, claim_id: str) -> dict[str, Any] | None:
        return read_one(_path(self.root, owner, claim_id))
