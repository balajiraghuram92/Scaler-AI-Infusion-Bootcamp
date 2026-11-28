"""Access groups. The groups for a request come from the authenticated caller, never from the LLM.

v1 reads them from the X-Groups header, which a gateway must set (ADR-003). Anything that is not a
simple group name is rejected. "public" is always included, so an empty header is public-only.
"""

import re

PUBLIC = "public"
_GROUP_RE = re.compile(r"[a-z][a-z0-9-]{1,31}")


def _names(value: str | None) -> set[str]:
    names: set[str] = set()
    for raw in (value or "").split(","):
        name = raw.strip()
        if not name:
            continue
        if not _GROUP_RE.fullmatch(name):
            raise ValueError(f"invalid group name: {name!r}")
        names.add(name)
    return names


def parse_groups(header: str | None) -> frozenset[str]:
    """Groups a caller holds. 'public' is always added, because every caller may read public pages."""
    return frozenset(_names(header) | {PUBLIC})


def parse_access(value: str | None) -> frozenset[str]:
    """Groups allowed to read a document. Not implicit: an HR-only page stays HR-only. Empty means public."""
    names = _names(value)
    return frozenset(names or {PUBLIC})


def check_groups(groups: frozenset[str]) -> frozenset[str]:
    """Stores call this: an empty set would match nothing, so it is rejected rather than guessed."""
    if not groups:
        raise ValueError("groups must be a non-empty set")
    return groups
