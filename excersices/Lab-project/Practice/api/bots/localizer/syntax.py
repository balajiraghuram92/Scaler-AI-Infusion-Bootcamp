"""Markup grammar shared by masking and validators: rich-text tags, brace placeholders and ICU plural/select blocks."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

# <b>, </b>, <color=#FF0000>, </color>. Named groups let validators compare close/name separately.
TAG_RE = re.compile(r"<(?P<close>/)?(?P<name>[A-Za-z][A-Za-z0-9_-]*)(?:[=\s][^<>]*)?>")
# {count, plural, ...}, {gender, select, ...}, {n, selectordinal, ...}
ICU_HEAD_RE = re.compile(r"\{\s*[A-Za-z_]\w*\s*,\s*(?P<kind>plural|select|selectordinal)\s*,")
# one {, other {, =0 {  (a case key followed by its body)
BRANCH_RE = re.compile(r"(=\d+|[A-Za-z_]\w*)\s*\{")
NAME_RE = re.compile(r"[A-Za-z_]\w*")
KINDS = frozenset({"plural", "select", "selectordinal"})


@dataclass(frozen=True)
class IcuArg:
    """One brace argument: a simple placeholder ({name}) or an ICU block with case bodies."""

    name: str
    kind: str  # "simple", "plural", "select" or "selectordinal"
    keys: tuple[str, ...] = ()
    bodies: tuple[str, ...] = ()


def braces_balanced(text: str) -> bool:
    """True when every '{' has a matching '}' and no '}' appears before its '{'."""
    depth = 0
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def brace_spans(text: str) -> list[tuple[int, int]]:
    """Return (start, end) of each top-level balanced {...} block; stray '}' are ignored."""
    spans: list[tuple[int, int]] = []
    depth = 0
    start = 0
    for idx, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = idx
            depth += 1
        elif ch == "}" and depth > 0:
            depth -= 1
            if depth == 0:
                spans.append((start, idx + 1))
    return spans


def match_close(text: str, open_idx: int) -> int | None:
    """Index of the '}' matching the '{' at open_idx, or None when it is never closed."""
    depth = 0
    for idx in range(open_idx, len(text)):
        if text[idx] == "{":
            depth += 1
        elif text[idx] == "}":
            depth -= 1
            if depth == 0:
                return idx
    return None


def parse_icu(raw: str) -> IcuArg:
    """Parse one complete brace block. Raises ValueError with a readable reason when it is malformed."""
    if not (raw.startswith("{") and raw.endswith("}")):
        raise ValueError(f"not a brace argument: {raw!r}")
    inner = raw[1:-1]
    if "," not in inner:
        name = inner.strip()
        if not NAME_RE.fullmatch(name):
            raise ValueError(f"invalid placeholder {raw!r}")
        return IcuArg(name=name, kind="simple")

    parts = inner.split(",", 2)
    if len(parts) != 3:
        raise ValueError(f"ICU argument needs name, type and cases: {raw!r}")
    name, kind, cases = parts[0].strip(), parts[1].strip(), parts[2]
    if not NAME_RE.fullmatch(name):
        raise ValueError(f"invalid ICU argument name {name!r}")
    if kind not in KINDS:
        raise ValueError(f"unknown ICU type {kind!r}")

    keys: list[str] = []
    bodies: list[str] = []
    idx = 0
    while idx < len(cases):
        if cases[idx].isspace():
            idx += 1
            continue
        branch = BRANCH_RE.match(cases, idx)
        if branch is None:
            raise ValueError(f"expected a case key near {cases[idx:idx + 12]!r}")
        open_idx = branch.end() - 1
        close = match_close(cases, open_idx)
        if close is None:
            raise ValueError(f"unclosed case {branch.group(1)!r} in {name!r}")
        keys.append(branch.group(1))
        bodies.append(cases[open_idx + 1 : close])
        idx = close + 1
    if not keys:
        raise ValueError(f"ICU argument {name!r} has no cases")
    return IcuArg(name=name, kind=kind, keys=tuple(keys), bodies=tuple(bodies))


def check_icu(text: str) -> list[str]:
    """Return syntax problems in text (unbalanced braces, malformed ICU), recursing into case bodies."""
    if not braces_balanced(text):
        return ["unbalanced braces"]
    errors: list[str] = []
    for start, end in brace_spans(text):
        try:
            arg = parse_icu(text[start:end])
        except ValueError as exc:
            errors.append(str(exc))
            continue
        for body in arg.bodies:
            errors.extend(check_icu(body))
    return errors


def iter_args(text: str) -> Iterator[IcuArg]:
    """Yield every well-formed brace argument in text, including those nested inside ICU case bodies."""
    for start, end in brace_spans(text):
        try:
            arg = parse_icu(text[start:end])
        except ValueError:
            continue
        yield arg
        for body in arg.bodies:
            yield from iter_args(body)


def icu_depth(text: str) -> int:
    """Nesting depth of ICU blocks: 0 for plain text, 1 for one plural, 2 for a plural inside a select."""
    best = 0
    for start, end in brace_spans(text):
        try:
            arg = parse_icu(text[start:end])
        except ValueError:
            continue
        if arg.kind != "simple":
            inner = max((icu_depth(body) for body in arg.bodies), default=0)
            best = max(best, 1 + inner)
    return best


def visible_text(text: str) -> str:
    """Text a reader sees: tags and brace blocks removed."""
    pieces: list[str] = []
    last = 0
    for start, end in brace_spans(text):
        pieces.append(TAG_RE.sub("", text[last:start]))
        last = end
    pieces.append(TAG_RE.sub("", text[last:]))
    return "".join(pieces)
