"""Step 2b helpers: split a section into units and pack units into chunks. Pure Python.

A unit is a whole fenced code block, or a prose paragraph. Code units are never cut, even when
they are bigger than the target. Prose units that are still too big are cut at line boundaries.
Split out of chunking.py (27 Nov fix pass) to keep both files under 150 lines.
"""

from app.pipeline.clean import is_fence


def count_tokens(text: str) -> int:
    """Rough token count: about 4 characters per token for English text and code."""
    return len(text) // 4 + 1


def _flush(units: list[str], buf: list[str]) -> None:
    text = "\n".join(buf).strip()
    if text:
        units.append(text)


def split_units(text: str) -> list[str]:
    """Split a section into units. A fenced block is one unit; prose splits at blank lines."""
    units: list[str] = []
    buf: list[str] = []
    in_fence = False
    for line in text.split("\n"):
        if is_fence(line):
            if in_fence:  # closing fence: the code block is complete
                buf.append(line)
                _flush(units, buf)
                buf, in_fence = [], False
            else:         # opening fence: close the prose unit first
                _flush(units, buf)
                buf, in_fence = [line], True
        elif in_fence or line.strip():
            buf.append(line)
        else:             # blank line outside a fence ends a paragraph
            _flush(units, buf)
            buf = []
    _flush(units, buf)
    return units


def split_big(units: list[str], target: int) -> list[str]:
    """Cut a prose unit that is still too big at line boundaries. Code units are never cut."""
    out: list[str] = []
    for unit in units:
        if count_tokens(unit) <= target or is_fence(unit.split("\n", 1)[0]):
            out.append(unit)
            continue
        current: list[str] = []
        for line in unit.split("\n"):
            if current and count_tokens("\n".join(current + [line])) > target:
                out.append("\n".join(current))
                current = []
            current.append(line)
        if current:
            out.append("\n".join(current))
    return out


def pack_units(units: list[str], target: int) -> list[str]:
    """Join units with a blank line while the total stays within the target; then start a new chunk."""
    chunks: list[str] = []
    current: list[str] = []
    size = 0
    for unit in units:
        cost = count_tokens(unit)
        if current and size + cost > target:
            chunks.append("\n\n".join(current))
            current, size = [], 0
        current.append(unit)
        size += cost
    if current:
        chunks.append("\n\n".join(current))
    return chunks
