"""Original files, kept so a document can be re-processed later (course Module 3).

A local folder stands in for object storage. Azure Blob Storage replaces it in production (ADR-005).
"""

from pathlib import Path


class LocalBlobStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def save(self, tenant_id: str, sha256: str, filename: str, data: bytes) -> Path:
        safe_name = Path(filename).name  # drops any directory part, so a name cannot escape the root
        if not safe_name or safe_name in {".", ".."}:
            raise ValueError("filename is not usable")
        folder = self._root / tenant_id / sha256[:16]
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / safe_name
        path.write_bytes(data)
        return path
