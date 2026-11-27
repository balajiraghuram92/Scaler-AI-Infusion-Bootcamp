"""File tools: list_files, read_file, find_files, write_file. Every path goes through Workspace.resolve() first."""

from __future__ import annotations

import difflib
import os
from itertools import islice
from pathlib import Path
from typing import Iterator

from app.errors import GuardError, ToolError
from app.guards import Workspace
from app.state import ToolContext
from app.tools.common import cap
from app.tools.newlines import LF, detect_newline, from_lf, to_lf

MAX_LISTED = 200


def _allowed(ws: Workspace, full: Path) -> bool:
    try:
        ws.resolve(ws.rel(full))
    except GuardError:
        return False
    return True


def _walk(ws: Workspace, base: Path) -> Iterator[str]:
    # os.walk does not descend into symlinked folders. Denied names are pruned before descending.
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if _allowed(ws, Path(dirpath, d)))
        for name in sorted(filenames):
            full = Path(dirpath, name)
            if _allowed(ws, full):
                yield ws.rel(full)


def list_files(ws: Workspace, path: str = ".") -> str:
    base = ws.resolve(path)
    if not base.is_dir():
        raise ToolError(f"not a folder: {path}")
    found = list(islice(_walk(ws, base), MAX_LISTED + 1))
    if not found:
        return "(no visible files)"
    note = f"\n[more than {MAX_LISTED} files; list a sub-folder]" if len(found) > MAX_LISTED else ""
    return "\n".join(found[:MAX_LISTED]) + note


def find_files(ws: Workspace, pattern: str) -> str:
    """Glob inside the workspace. Patterns that start at the root or climb out are refused before the glob runs."""
    if not pattern.strip() or pattern.startswith(("/", "\\")) or ".." in Path(pattern).parts:
        raise GuardError("patterns must stay inside the workspace (no leading '/', no '..')")
    try:
        hits = [p for p in ws.root.glob(pattern) if p.is_file() and _allowed(ws, p)]
    except (ValueError, NotImplementedError) as exc:
        raise ToolError(f"bad pattern: {exc}") from exc
    names = [ws.rel(p) for p in sorted(hits)][:MAX_LISTED]
    return "\n".join(names) or "(no matches)"


def read_file(ctx: ToolContext, path: str) -> str:
    full = ctx.ws.resolve(path)
    if not full.is_file():
        raise ToolError(f"not a file: {path}")
    text = to_lf(full.read_bytes().decode("utf-8", errors="replace"))  # the model always sees LF text
    limit = ctx.limits.max_read_chars
    if len(text) <= limit:
        ctx.log.read_paths.add(ctx.ws.rel(full))  # only a complete read allows a later write
    return cap(text, limit)


def write_file(ctx: ToolContext, path: str, content: str) -> str:
    """Replace a file's text. Guards run first, then the human approves the diff, then the bytes are written."""
    full = ctx.ws.resolve(path)
    rel = ctx.ws.rel(full)
    if full.is_dir():
        raise ToolError(f"is a folder, not a file: {path}")
    if ctx.log.writes >= ctx.limits.max_writes:
        raise GuardError(f"write limit reached ({ctx.limits.max_writes} per question)")
    old = _read_old(full, rel)
    if old is not None and rel not in ctx.log.read_paths:
        raise GuardError(f"read {rel} with read_file before writing it")
    content = to_lf(content)
    if old == content:
        return f"no change: {rel} already has this content"
    diff = make_diff(rel, old or "", content)
    if not ctx.approve(f"write {rel}\n{diff}"):
        return f"The user REJECTED the change to {rel}. Ask what they want instead."
    full.parent.mkdir(parents=True, exist_ok=True)
    newline = detect_newline(full.read_bytes()) if full.exists() else LF
    _atomic_write(full, from_lf(content, newline))
    ctx.log.writes += 1
    ctx.log.diffs.append(diff)
    ctx.log.read_paths.add(rel)
    ctx.log.tests_stale = True
    return f"applied diff to {rel}:\n{cap(diff, ctx.limits.max_output_chars)}"


def _atomic_write(full: Path, content: str) -> None:
    """Write a temp file beside the target, then rename it over the target.
    The temp name is fixed, so a link planted at that name is removed first (unlink never follows a link),
    and O_EXCL makes the create fail rather than follow anything. No write can land outside the workspace.
    The bytes are written as they are (binary mode), so Windows text mode cannot add a second CR."""
    tmp = full.with_name(full.name + ".mini-cursor.tmp")
    tmp.unlink(missing_ok=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
    with os.fdopen(fd, "wb") as handle:
        handle.write(content.encode("utf-8"))
    os.replace(tmp, full)  # one rename on the same disk: no half-written file if we crash


def make_diff(rel: str, old: str, new: str) -> str:
    return "".join(
        difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=f"a/{rel}",
            tofile=f"b/{rel}",
        )
    )


def _read_old(full: Path, rel: str) -> str | None:
    if not full.exists():
        return None
    try:
        return to_lf(full.read_bytes().decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise ToolError(f"{rel} is not UTF-8 text; the agent will not overwrite it") from exc
