"""Shared pieces of the KB shell guard: the error type, the usage text, option parsing and the path jail.

Split out of guard.py (27 Nov fix pass) so each file stays under 150 lines. Import GuardError and
validate from app.kbshell.guard; that module re-exports them.
"""

from pathlib import Path

USAGE = (
    "Allowed forms: rg [-n -i -S -F -w -l -c] [-m N] [-g GLOB] PATTERN [PATH...] | "
    "grep [-n -i -w -F -E -l -c -r] [-m N] PATTERN [PATH...] | "
    "find [PATH] [-maxdepth N] [-mindepth N] [-type f|d] [-name GLOB] [-iname GLOB] | "
    "ls [-1 -a -l] [PATH...] | sed -n START,ENDp FILE | head [-n N] FILE | "
    "cat FILE [FILE...] (1 to 3 files) | wc [-l -w -c] FILE"
)
FLAGS = {
    "rg": {"-n", "-i", "-S", "-F", "-w", "-l", "-c"},
    "grep": {"-n", "-i", "-w", "-F", "-E", "-l", "-c", "-r"},
    "ls": {"-1", "-a", "-l"},
    "wc": {"-l", "-w", "-c"},
}
VALUE_OPTIONS = {"rg": {"-m", "-g"}, "grep": {"-m"}}


class GuardError(ValueError):
    """A command broke a rule. The message goes back to the model as the tool result."""


def reject(message: str) -> GuardError:
    return GuardError(f"{message}. {USAGE}")


def jail_path(path: str, kb_root: Path) -> str:
    """Accept a relative path only if it stays inside the knowledge base folder."""
    if path.startswith(("/", "~")):
        raise GuardError(f"absolute paths are not allowed: {path} (use paths like raw/docs/...)")
    root = kb_root.resolve()
    if not (root / path).resolve().is_relative_to(root):
        raise GuardError(f"path escapes the knowledge base: {path}")
    return path


def expand_bundle(program: str, arg: str) -> list[str] | None:
    """Split a grouped short flag such as -rn into -r -n, only when every letter is allowed."""
    letters = ["-" + c for c in arg[1:]]
    if len(letters) < 2 or arg.startswith("--"):
        return None
    if all(letter in FLAGS.get(program, set()) for letter in letters):
        return letters
    return None


def split_options(program: str, args: list[str]) -> tuple[list[str], list[str]]:
    """Separate allowed options from positional arguments. Anything else is refused."""
    options: list[str] = []
    positional: list[str] = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--":
            positional.extend(args[i + 1:])
            break
        if arg.startswith("-"):
            if arg in FLAGS.get(program, set()):
                options.append(arg)
            elif (bundle := expand_bundle(program, arg)) is not None:
                options.extend(bundle)
            elif arg in VALUE_OPTIONS.get(program, set()) and i + 1 < len(args):
                if arg == "-m" and not args[i + 1].isdigit():
                    raise reject("-m needs a number")
                options.extend([arg, args[i + 1]])
                i += 1
            else:
                raise reject(f"option {arg} is not allowed for {program}")
        else:
            positional.append(arg)
        i += 1
    return options, positional
