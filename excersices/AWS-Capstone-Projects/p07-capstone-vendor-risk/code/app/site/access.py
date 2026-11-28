"""Groups come from the server, never from the request body (S23).

The caller's user id comes from the authenticated identity (the X-User-Id header in v1, a gateway in production). The
groups for that id come from a roster the server holds (config.user_groups_from_env). A user id the roster does not list
gets no groups, so it sees only the chunks and rows open to 'all'. Nothing in a request body is read here.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping


def groups_for(user_id: str, roster: Mapping[str, Iterable[str]]) -> list[str]:
    """Sorted groups for one authenticated user id. Unknown users get an empty list, never a default group."""
    key = user_id.strip()
    if not key:
        raise ValueError("an authenticated user_id is required to derive groups")
    return sorted(set(roster.get(key, ())))
