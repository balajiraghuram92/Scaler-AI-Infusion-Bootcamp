"""Guard for run_kb_command: validate one command before anything runs. Decision: ADR-005.

The model's command is untrusted input. Rules, in order:
1. No pipes, redirects, chaining, substitution or newlines. One command per call.
2. shlex splits the command; bad quoting is refused.
3. The program is on the allow-list: rg grep find ls sed head cat wc (all read-only).
4. Each program takes only its own options. sed -i, find -exec, find -delete, rg --pre are refused.
5. Every path resolves inside the knowledge base. Absolute paths and ~ are refused.
6. Broad searches need -m N, and find over a folder needs -maxdepth N.
Every error names the allowed forms, so the model can fix its own command on the next try.

Option parsing, the error type and the path jail live in options.py (split 27 Nov).
"""

import re
import shlex
from collections.abc import Callable
from pathlib import Path

from app.kbshell.options import GuardError, jail_path, reject, split_options

__all__ = ["GuardError", "validate"]

FORBIDDEN_CHARS = set("|;&<>`$\n")
PROGRAMS = {"rg", "grep", "find", "ls", "sed", "head", "cat", "wc"}
FIND_OPTIONS = {"-maxdepth", "-mindepth", "-type", "-name", "-iname"}
SED_RANGE = re.compile(r"(\d+),(\d+)p")
SED_MAX_LINES = 400


def _search(program: str, args: list[str], kb_root: Path) -> tuple[list[str], list[str]]:
    options, positional = split_options(program, args)
    if not positional:
        raise reject(f"{program} needs a PATTERN")
    pattern = positional[0]
    paths = [jail_path(p, kb_root) for p in positional[1:]]
    broad = not paths or any((kb_root / p).is_dir() for p in paths)
    if broad and "-m" not in options:
        raise reject(f"broad {program} searches must limit matches with -m N (e.g. -m 20)")
    if program == "grep":
        if not paths:
            paths = ["."]  # grep with no path reads stdin, which would hang
        options.append("-r")
    return [program, *options, "--", pattern, *paths], []


def _find(args: list[str], kb_root: Path) -> tuple[list[str], list[str]]:
    argv = ["find"]
    i = 0
    if args and not args[0].startswith("-"):
        start = jail_path(args[0], kb_root)
        argv.append(start)
        i = 1
    else:
        start = "."
        argv.append(".")
    while i < len(args):
        option = args[i]
        if option not in FIND_OPTIONS or i + 1 >= len(args):
            raise reject("find only accepts -maxdepth, -mindepth, -type, -name and -iname")
        value = args[i + 1]
        if option == "-type" and value not in ("f", "d"):
            raise reject("find -type must be f or d")
        if option in ("-maxdepth", "-mindepth") and not value.isdigit():
            raise reject(f"find {option} needs a number")
        argv.extend([option, value])
        i += 2
    if (kb_root / start).is_dir() and "-maxdepth" not in argv:
        raise reject("find over a folder needs -maxdepth N")
    return argv, []


def _ls(args: list[str], kb_root: Path) -> tuple[list[str], list[str]]:
    options, positional = split_options("ls", args)
    return ["ls", *options, *[jail_path(p, kb_root) for p in positional]], []


def _sed(args: list[str], kb_root: Path) -> tuple[list[str], list[str]]:
    if len(args) != 3 or args[0] != "-n":
        raise reject("sed is only allowed as: sed -n START,ENDp FILE")
    match = SED_RANGE.fullmatch(args[1])
    if not match or int(match.group(2)) < int(match.group(1)):
        raise reject("sed range must look like 120,160p with the end not before the start")
    if int(match.group(2)) - int(match.group(1)) > SED_MAX_LINES:
        raise reject(f"sed reads at most {SED_MAX_LINES} lines at a time")
    path = jail_path(args[2], kb_root)
    return ["sed", "-n", args[1], path], [path]


def _head(args: list[str], kb_root: Path) -> tuple[list[str], list[str]]:
    lines, files = "40", list(args)
    if len(files) >= 2 and files[0] == "-n":
        lines, files = files[1], files[2:]
    if not lines.isdigit() or len(files) != 1:
        raise reject("head is only allowed as: head [-n N] FILE")
    path = jail_path(files[0], kb_root)
    return ["head", "-n", lines, path], [path]


def _cat(args: list[str], kb_root: Path) -> tuple[list[str], list[str]]:
    if not 1 <= len(args) <= 3 or any(a.startswith("-") for a in args):
        raise reject("cat takes 1 to 3 files and no options")
    paths = [jail_path(a, kb_root) for a in args]
    return ["cat", *paths], paths


def _wc(args: list[str], kb_root: Path) -> tuple[list[str], list[str]]:
    options, positional = split_options("wc", args)
    if not positional:
        raise reject("wc needs a FILE")
    return ["wc", *options, *[jail_path(p, kb_root) for p in positional]], []


HANDLERS: dict[str, Callable[[list[str], Path], tuple[list[str], list[str]]]] = {
    "rg": lambda args, root: _search("rg", args, root),
    "grep": lambda args, root: _search("grep", args, root),
    "find": _find,
    "ls": _ls,
    "sed": _sed,
    "head": _head,
    "cat": _cat,
    "wc": _wc,
}


def validate(command: str, kb_root: Path) -> tuple[list[str], list[str]]:
    """Return (argv to run, KB paths the command reads). Raises GuardError or ValueError."""
    if not command.strip():
        raise reject("empty command")
    if any(ch in FORBIDDEN_CHARS for ch in command):
        raise reject("pipes, redirects, chaining and $ are not allowed. One command per call")
    tokens = shlex.split(command)  # ValueError on unbalanced quotes
    program, args = tokens[0], tokens[1:]
    if program not in PROGRAMS:
        raise reject(f"'{program}' is not allowed")
    return HANDLERS[program](args, kb_root)
