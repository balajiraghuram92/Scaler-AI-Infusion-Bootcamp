"""research.md: one collapsible block per Nova query, with each source's id, URL and text. Pure function."""

from __future__ import annotations

from collections.abc import Sequence

from app.core.schemas import MediaNote, TrustedSource


def render_research(sources: list[TrustedSource], notes: Sequence[MediaNote] = ()) -> str:
    """Web sources first, then one collapsible block per GitHub or YouTube note (27 Nov pass)."""
    groups: dict[str, list[TrustedSource]] = {}
    for source in sources:
        groups.setdefault(source.query or "(no query)", []).append(source)
    lines = ["# Research", "", "## Research Results", ""]
    for query, items in groups.items():
        lines += ["<details>", f"<summary>{query}</summary>", ""]
        for source in items:
            lines += [
                f"### [{source.id}] {source.title or source.url}",
                f"Source: {source.url}",
                f"Published: {source.published}",
                "",
                source.snippet,
                "",
            ]
            if source.excerpt:
                lines += [source.excerpt, ""]
        lines += ["</details>", ""]
    if notes:
        lines += ["## Media Notes", ""]
    for note in notes:
        lines += [
            "<details>",
            f"<summary>{note.kind}: {note.url}</summary>",
            "",
            note.text or f"Not read: {note.error}",
            "",
            "</details>",
            "",
        ]
    return "\n".join(lines)
