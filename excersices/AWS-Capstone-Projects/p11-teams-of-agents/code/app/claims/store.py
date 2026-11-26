"""Write-once JSON stores: the settlement ledger and the human review queue.

The file name is the claim_id. A double click or a retry finds the first file and returns it, so no second record appears.
Known gap: a crash in the middle of a write leaves a partial file (open question in DESIGN.md).
"""

import json
import re
from pathlib import Path
from typing import Any

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _path(root: Path, claim_id: str) -> Path:
    if not SAFE_ID.fullmatch(claim_id):
        raise ValueError(f"unsafe claim_id {claim_id!r}")
    return root / f"{claim_id}.json"


def write_once(path: Path, record: dict[str, Any]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False)
    try:
        with path.open("x", encoding="utf-8") as handle:  # "x" fails if the file already exists
            handle.write(body)
        return record
    except FileExistsError:
        return json.loads(path.read_text(encoding="utf-8"))


class Ledger:
    def __init__(self, root: Path) -> None:
        self.root = root

    def settle(self, claim_id: str, record: dict[str, Any]) -> dict[str, Any]:
        return write_once(_path(self.root, claim_id), record)


class HumanQueue:
    def __init__(self, root: Path) -> None:
        self.root = root

    def enqueue(self, claim_id: str, item: dict[str, Any]) -> Path:
        path = _path(self.root, claim_id)
        write_once(path, item)
        return path
