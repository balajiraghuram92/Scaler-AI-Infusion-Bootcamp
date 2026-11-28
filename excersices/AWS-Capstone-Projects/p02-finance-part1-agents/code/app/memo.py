"""Builds the printed memo in code. The disclaimer is added here, never by a model."""

import re
from typing import Any

DISCLAIMER = "Educational demo with fictional data (Blue Harbor Logistics Ltd). Not investment advice."
CITED = re.compile(r"\[(N\d+)\]")


def _bullet_with_links(bullet: str, news: list[dict[str, Any]]) -> str:
    """Lab 2E rule: every cited item shows its link next to the bullet."""
    urls = [item["url"] for item in news if item["id"] in CITED.findall(bullet)]
    return f"- {bullet}" + (f" ({'; '.join(urls)})" if urls else "")


def build_memo(state: dict[str, Any]) -> str:
    call = state.get("trade_call", {})
    summary = state.get("summary", {})
    news = state.get("news", [])
    lines = [
        f"# Trade call: {state.get('ticker', 'n/a')} as of {state.get('as_of', 'n/a')}",
        f"Stance: {call.get('stance', 'n/a')}",
        f"Rationale: {call.get('rationale', 'n/a')}",
        f"Key risk: {call.get('key_risk', 'n/a')}",
        "Watchlist:",
    ]
    lines += [f"- {line}" for line in call.get("watchlist", [])]
    price = state.get("price")
    if price:
        lines.append(f"Price: {price['price']} {price['currency']} as of {price['as_of']} (source: {price['source']})")
    lines += ["", "## Ratios"]
    lines += [
        f"- {year}: " + ", ".join(f"{name} {value}" for name, value in values.items())
        for year, values in sorted(state.get("ratios", {}).items())
    ]
    lines += ["", "## Call summary"] + [f"- {point}" for point in summary.get("key_points", [])]
    if summary.get("guidance"):
        lines.append(f"Guidance: {summary['guidance']}")
    lines += ["", "## News digest"]
    lines += [_bullet_with_links(b, news) for b in state.get("news_draft", {}).get("bullets", [])]
    lines += ["", "## Bull case", state.get("bull_case", ""), "", "## Bear case", state.get("bear_case", "")]
    if state.get("warnings"):
        lines += ["", "## Warnings"] + [f"- {w}" for w in state["warnings"]]
    lines += ["", DISCLAIMER]
    return "\n".join(lines)
