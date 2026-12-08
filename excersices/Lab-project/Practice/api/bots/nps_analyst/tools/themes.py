"""Keyword themes over comments. Plain Python, no LLM."""

from typing import Any

from bots.nps_analyst import config
from bots.nps_analyst.tools.guard import never_raise
from bots.nps_analyst.tools.survey import load_survey


def tag_themes(comment: str) -> list[str]:
    """Return matching theme names for a comment via lowercase substring checks."""
    text = comment.lower()
    return [
        theme
        for theme, keywords in config.THEMES.items()
        if any(keyword in text for keyword in keywords)
    ]


@never_raise
def get_comment_themes(
    group: str = "detractor",
    top_n: int = 5,
    path: str | None = None,
) -> dict[str, Any]:
    """Count complaint/praise themes and attach up to 2 real snippets per theme."""
    if group not in ("promoter", "passive", "detractor"):
        return {"error": "group must be promoter, passive or detractor"}
    if not isinstance(top_n, int) or top_n < 1:
        return {"error": "top_n must be a positive integer"}
    df = load_survey(path)
    subset = df[df["group"] == group].sort_values("response_id")
    total = int(len(subset))
    if total == 0:
        return {"group": group, "n": 0, "themes": []}

    counts: dict[str, int] = {}
    quotes: dict[str, list[str]] = {}
    for comment in subset["comment"]:
        for theme in tag_themes(comment):
            counts[theme] = counts.get(theme, 0) + 1
            quotes.setdefault(theme, [])
            if len(quotes[theme]) < 2:
                quotes[theme].append(comment[:120])

    themes = [
        {
            "theme": name,
            "count": count,
            "share_pct": round(count / total * 100, 1),
            "quotes": quotes[name],
        }
        for name, count in counts.items()
    ]
    themes.sort(key=lambda t: (-t["count"], t["theme"]))
    return {"group": group, "n": total, "themes": themes[:top_n]}
