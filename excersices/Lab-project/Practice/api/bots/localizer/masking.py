"""Mask placeholders, ICU structure and tags as notranslate spans before MT, and restore them after."""

import html
import re
from collections import Counter
from collections.abc import Mapping

from bots.localizer.syntax import BRANCH_RE, ICU_HEAD_RE, TAG_RE, match_close


class MaskParityError(ValueError):
    """The translator lost, duplicated or invented a masked span id."""


_SPAN_RE = re.compile(r'<span\b[^>]*\bid="(m\d+)"[^>]*>.*?</span>', re.DOTALL)


def _tokenize(text: str) -> list[tuple[bool, str]]:
    """Split text into (is_token, raw) pieces. Joining the raw pieces always restores the input exactly.

    Tokens: tags, simple placeholders, the head of an ICU block ("{count, plural,"), branch keys
    ("one {"), the closing brace of a branch, and '#' inside plural bodies. Plain branch text stays
    as plain text so machine translation can still translate it.
    """
    pieces: list[tuple[bool, str]] = []
    buf: list[str] = []
    # ("icu", is_plural) while between branches; ("body", in_plural) inside a case body
    stack: list[tuple[str, bool]] = []

    def emit_token(raw: str) -> None:
        if buf:
            pieces.append((False, "".join(buf)))
            buf.clear()
        pieces.append((True, raw))

    idx, n = 0, len(text)
    while idx < n:
        ch = text[idx]
        ctx = stack[-1] if stack else None

        if ctx is not None and ctx[0] == "icu":
            branch = BRANCH_RE.match(text, idx)
            if branch:
                emit_token(branch.group(0))
                stack.append(("body", ctx[1]))
                idx = branch.end()
                continue
            if ch == "}":
                emit_token("}")
                stack.pop()
                idx += 1
                continue
            buf.append(ch)
            idx += 1
            continue

        if ctx is not None and ch == "}":  # closing brace of a case body
            emit_token("}")
            stack.pop()
            idx += 1
            continue
        if ctx is not None and ch == "#" and ctx[1]:
            emit_token("#")
            idx += 1
            continue
        if ch == "<":
            tag = TAG_RE.match(text, idx)
            if tag:
                emit_token(tag.group(0))
                idx = tag.end()
                continue
        if ch == "{":
            head = ICU_HEAD_RE.match(text, idx)
            if head:
                emit_token(head.group(0))
                stack.append(("icu", head.group("kind") == "plural"))
                idx = head.end()
                continue
            close = match_close(text, idx)
            if close is not None:
                emit_token(text[idx : close + 1])
                idx = close + 1
                continue
        buf.append(ch)
        idx += 1

    if buf:
        pieces.append((False, "".join(buf)))
    return pieces


def mask(text: str) -> tuple[str, dict[str, str]]:
    """Return (masked_html, mapping) where mapping is {'m0': raw token, ...} in document order."""
    mapping: dict[str, str] = {}
    parts: list[str] = []
    for is_token, raw in _tokenize(text):
        if is_token:
            span_id = f"m{len(mapping)}"
            mapping[span_id] = raw
            parts.append(f'<span class="notranslate" id="{span_id}">{html.escape(raw, quote=False)}</span>')
        else:
            parts.append(html.escape(raw, quote=False))
    return "".join(parts), mapping


def unmask(translated_html: str, mapping: Mapping[str, str]) -> str:
    """Restore plain text from translated HTML. Raises MaskParityError unless every id appears exactly once."""
    # PATCH-POINT LZ1-a: mask/unmask ID parity
    found = [m.group(1) for m in _SPAN_RE.finditer(translated_html)]
    counts = Counter(found)
    duplicated = sorted(k for k, c in counts.items() if c > 1)
    missing = sorted(set(mapping) - set(found))
    unknown = sorted(set(found) - set(mapping))
    if duplicated or missing or unknown:
        raise MaskParityError(
            f"span id parity broken: missing={missing} duplicated={duplicated} unknown={unknown}"
        )

    out: list[str] = []
    last = 0
    for m in _SPAN_RE.finditer(translated_html):
        out.append(html.unescape(translated_html[last : m.start()]))
        out.append(mapping[m.group(1)])
        last = m.end()
    out.append(html.unescape(translated_html[last:]))
    return "".join(out)
