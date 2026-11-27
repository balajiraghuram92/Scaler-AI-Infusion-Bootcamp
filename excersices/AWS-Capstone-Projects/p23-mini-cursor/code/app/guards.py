"""Path guards. Every path the agent touches goes through Workspace.resolve() first."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from app.errors import GuardError

# Names the agent may never read, list, grep or write. Checked on every part of a path.
# 28 Nov 2026: a keyword followed by another letter (tokenizer.py, passwordless) is no longer refused.
# A plural (tokens.txt) or a separator (session_token.json) still is. Decided as a reference default.
DENY_NAME = re.compile(
    r"^(\.env(\..+)?|\.git|\.ssh|\.aws|.*\.(pem|key|p12|pfx)|id_(rsa|ed25519)(\.pub)?"
    r"|.*(secret|credential|password|token|api[ _-]?key)(?![a-rt-z]).*)$",
    re.IGNORECASE,
)


def check_denied(parts: tuple[str, ...]) -> None:
    for part in parts:
        # A colon starts an NTFS stream (".env::$DATA") or a drive. Refused on every OS.
        if ":" in part:
            raise GuardError(f"colon in a name is refused: {part}")
        # Windows drops trailing dots and spaces, so ".env." is written as ".env". Match without them.
        if DENY_NAME.match(part.rstrip(" .")):
            raise GuardError(f"name is on the denylist: {part}")


def is_hidden(rel: str) -> bool:
    """True when a relative path has a denied name in any part. Used to filter command output."""
    try:
        check_denied(PurePosixPath(rel).parts)
    except GuardError:
        return True
    return False


class Workspace:
    """The one folder the agent may use. Every path is checked against this root."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise GuardError(f"workspace is not a folder: {root}")

    def resolve(self, raw: str) -> Path:
        """Return the real absolute path for a relative path, or raise GuardError."""
        if not isinstance(raw, str) or not raw.strip():
            raise GuardError("empty path")
        if "\x00" in raw:
            raise GuardError("path contains a NUL byte")
        given = Path(raw)
        if given.is_absolute() or raw.startswith(("/", "\\")):
            raise GuardError("absolute paths are refused")
        check_denied(given.parts)  # the spelling the model used
        full = (self.root / given).resolve()  # follows symlinks, so a link out is caught here
        if not full.is_relative_to(self.root):
            raise GuardError("path escapes the workspace (.. or symlink)")
        check_denied(full.relative_to(self.root).parts)  # the real names after symlinks
        return full

    def rel(self, full: Path) -> str:
        """Relative, POSIX-style path of a resolved path inside the root."""
        return full.relative_to(self.root).as_posix()
