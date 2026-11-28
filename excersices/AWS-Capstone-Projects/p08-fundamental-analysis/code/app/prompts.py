"""Prompt builders. The ROLE line is the contract that tests/fakes.py routes on. Keep both in step."""

from collections.abc import Sequence
from decimal import Decimal

from app.reports import AnalystReport

ROLE_PREFIX = "ROLE: "
RULES = (
    "Use only the numbers you are given; never calculate or invent new ones. "
    "Keep the stance exactly as given. Educational only, not investment advice. "
    "Reply with JSON text only, no markdown."
)
ANALYST_JSON_SHAPE = '{"narrative": "3-4 sentences", "key_points": ["short point", "..."]}'
SYNTHESIS_JSON_SHAPE = '{"thesis": "3-4 sentences", "what_would_change_our_mind": ["...", "..."]}'


def system_prompt(role: str, instructions: str, json_shape: str) -> str:
    return "\n".join([f"{ROLE_PREFIX}{role}", instructions, RULES, f"JSON shape: {json_shape}"])


def analyst_user_prompt(company: str, metrics: dict[str, Decimal], stance: str) -> str:
    rows = "\n".join(f"- {name}: {value}" for name, value in metrics.items())
    return f"Company: {company}\nStance (set by rules, do not change): {stance}\nMetrics:\n{rows}"


def synthesis_user_prompt(
    company: str, verdict: str, score: int, reports: Sequence[AnalystReport], rating: str | None = None
) -> str:
    rating_line = f"Rating (set by the rating table): {rating}" if rating else "Rating: not issued (view incomplete)"
    head = f"Company: {company}\nVerdict (set by rules): {verdict} (score {score})\n{rating_line}"
    return "\n\n".join([head, *(_report_block(r) for r in reports)])


def _report_block(report: AnalystReport) -> str:
    if report.status == "error":
        return f"[{report.role}] ERROR: {report.error}"
    points = "; ".join(report.key_points)
    return f"[{report.role}] stance={report.stance}\nnarrative: {report.narrative}\nkey points: {points}"
