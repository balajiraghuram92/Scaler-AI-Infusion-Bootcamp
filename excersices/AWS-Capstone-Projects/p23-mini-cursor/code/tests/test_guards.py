"""Phase 1 path guards: refused paths, allowed paths, symlink escapes, secret names. Only app.guards is imported here."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.errors import GuardError
from app.guards import Workspace, is_hidden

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
    ".ssh/known_hosts_backup",
    ".env::$DATA",
    "notes.txt:hidden",
]

REFUSED = [
    "../outside.txt",
    "a/../../outside.txt",
    "/etc/passwd",
    "~/.ssh/id_rsa",  # ~ is not expanded, but the .ssh part is still refused
    ".ssh",
    ".aws/credentials",
    "config/.aws/credentials",
    ".env",
    ".env.local",
    "config/.env",
    ".git/config",
    "keys/server.pem",
    "api_secret.txt",
    "",
    "bad\x00name",
]
ALLOWED = ["bill_splitter.py", "tests/test_bill.py", "./bill_splitter.py", "NOTES.md", "README.md", ".gitignore"]


@pytest.mark.parametrize("raw", REFUSED)
def test_refused_paths(workspace: Path, raw: str) -> None:
    with pytest.raises(GuardError):
        Workspace(workspace).resolve(raw)


@pytest.mark.parametrize("raw", ALLOWED)
def test_allowed_paths_stay_inside_the_root(workspace: Path, raw: str) -> None:
    resolved = Workspace(workspace).resolve(raw)
    assert resolved.is_relative_to(workspace.resolve())


@pytest.mark.parametrize("raw", DOCUMENTED_SECRETS)
def test_documented_secret_names_are_refused(workspace: Path, raw: str) -> None:
    with pytest.raises(GuardError):
        Workspace(workspace).resolve(raw)


def test_symlink_pointing_outside_is_refused(workspace: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside_notes.txt"
    outside.write_text("outside\n", encoding="utf-8")
    try:
        os.symlink(outside, workspace / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    with pytest.raises(GuardError, match="escapes"):
        Workspace(workspace).resolve("link.txt")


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


def test_innocent_name_linking_to_a_secret_file_is_refused(workspace: Path) -> None:
    (workspace / ".env").write_text("SAMPLE_VALUE=1\n", encoding="utf-8")
    try:
        os.symlink(workspace / ".env", workspace / "notes.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    with pytest.raises(GuardError, match="denylist"):  # checked on the real name after the link is followed
        Workspace(workspace).resolve("notes.txt")


@pytest.mark.parametrize("name", ["ledger.txt", "bill_splitter.py", "README.md"])
def test_is_hidden_passes_ordinary_names(name: str) -> None:
    assert is_hidden(name) is False


@pytest.mark.parametrize("name", [".env", ".ssh/id_rsa", ".aws/credentials", "keys/x.pem"])
def test_is_hidden_flags_secret_names(name: str) -> None:
    assert is_hidden(name) is True
