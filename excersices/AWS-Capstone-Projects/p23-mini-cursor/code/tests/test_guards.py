"""Path guards and the file listing: refused paths, allowed paths, symlinks, hidden secret names."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.config import DEFAULT_LIMITS
from app.errors import GuardError
from app.guards import Workspace
from app.state import RunLog, ToolContext
from app.tools.files import list_files, read_file, write_file

# Names the README says are refused, plus Windows tricks: a trailing dot or space, and a colon (alternate streams).
DOCUMENTED_SECRETS = [
    "private.key",
    "cert.p12",
    "cert.pfx",
    "id_rsa",
    "id_ed25519",
    "db_password.txt",
    "session_token.json",
    "credentials.json",
    "my api key.txt",
    "api-key.txt",
    "secret_notes.md",
    ".env.",
    ".env ",
    ".git.",
    ".env::$DATA",
    "notes.txt:hidden",
]

REFUSED = [
    "../outside.txt",
    "a/../../outside.txt",
    "/etc/passwd",
    ".env",
    ".env.local",
    "config/.env",
    ".git/config",
    "keys/server.pem",
    "api_secret.txt",
    "",
    "bad\x00name",
]
ALLOWED = ["calc.py", "tests/test_calc.py", "./calc.py", "README.md", ".gitignore"]


@pytest.mark.parametrize("raw", REFUSED)
def test_refused_paths(workspace: Path, raw: str) -> None:
    with pytest.raises(GuardError):
        Workspace(workspace).resolve(raw)


@pytest.mark.parametrize("raw", ALLOWED)
def test_allowed_paths_stay_inside_the_root(workspace: Path, raw: str) -> None:
    resolved = Workspace(workspace).resolve(raw)
    assert resolved.is_relative_to(workspace.resolve())


def test_symlink_pointing_outside_is_refused(workspace: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside_notes.txt"
    outside.write_text("outside\n", encoding="utf-8")
    try:
        os.symlink(outside, workspace / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    with pytest.raises(GuardError, match="escapes"):
        Workspace(workspace).resolve("link.txt")


def test_listing_hides_secret_names(workspace: Path) -> None:
    (workspace / ".env").write_text("SAMPLE_VALUE=1\n", encoding="utf-8")
    (workspace / ".git").mkdir()
    (workspace / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    listing = list_files(Workspace(workspace))
    assert "calc.py" in listing
    assert ".env" not in listing
    assert ".git" not in listing


def test_symlinked_folder_pointing_outside_is_refused(workspace: Path, tmp_path: Path) -> None:
    outside_dir = tmp_path / "outside_folder"
    outside_dir.mkdir()
    (outside_dir / "leak.txt").write_text("outside\n", encoding="utf-8")
    try:
        os.symlink(outside_dir, workspace / "linked", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    with pytest.raises(GuardError, match="escapes"):
        Workspace(workspace).resolve("linked/leak.txt")
    assert "leak.txt" not in list_files(Workspace(workspace))  # the listing does not walk through the link


def test_innocent_name_linking_to_a_secret_file_is_refused(workspace: Path) -> None:
    (workspace / ".env").write_text("SAMPLE_VALUE=1\n", encoding="utf-8")
    try:
        os.symlink(workspace / ".env", workspace / "notes.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    with pytest.raises(GuardError, match="denylist"):  # checked on the real name after the link is followed
        Workspace(workspace).resolve("notes.txt")
    assert "notes.txt" not in list_files(Workspace(workspace)).splitlines()


@pytest.mark.parametrize("raw", DOCUMENTED_SECRETS)
def test_documented_secret_names_are_refused(workspace: Path, raw: str) -> None:
    with pytest.raises(GuardError):
        Workspace(workspace).resolve(raw)


def test_planted_temp_name_link_cannot_redirect_a_write(workspace: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside_target.txt"
    outside.write_text("untouched\n", encoding="utf-8")
    try:
        os.symlink(outside, workspace / "calc.py.mini-cursor.tmp")
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    ctx = ToolContext(ws=Workspace(workspace), log=RunLog(), limits=DEFAULT_LIMITS)
    read_file(ctx, "calc.py")  # a complete read, so the write is allowed
    write_file(ctx, "calc.py", "def add(a, b):\n    return a + b\n")
    assert outside.read_text(encoding="utf-8") == "untouched\n"  # the link was not followed
    assert "return a + b" in (workspace / "calc.py").read_text(encoding="utf-8")
