"""research.md: one collapsible block per Nova query, with each source's id, URL and text. Pure function."""

from __future__ import annotations

from app.core.schemas import TrustedSource


def render_research(sources: list[TrustedSource]) -> str:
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
    return "\n".join(lines)
