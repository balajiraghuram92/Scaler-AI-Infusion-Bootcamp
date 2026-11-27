"""Markdown report. Code writes every section except the narrative, which the model wrote and is labelled as such."""
from datetime import date

from app.budget import STOP_WALL_CLOCK
from app.results import RunResult, SourceRecord, Verdict
from app.schemas import Claim


def _ids(ids: list[str]) -> str:
    return ", ".join(ids) if ids else "none"


def _verdict_row(v: Verdict) -> str:
    current = v.current_value if v.current_value is not None else "none"
    return (
        f"| {v.check_id} | {v.asserted_value} | **{v.verdict}** | {current} | {v.confidence} | "
        f"{_ids(v.supporting)} | {_ids(v.conflicting)} | {_ids(v.superseded)} | {v.reason} |"
    )


def _superseded_lines(claims: list[Claim]) -> list[str]:
    winners = {(c.check_id, c.source_id): c for c in claims}
    lines = []
    for claim in sorted(claims, key=lambda c: (c.check_id, c.source_id)):
        if claim.superseded_by is None:
            continue
        winner = winners[(claim.check_id, claim.superseded_by)]
        lines.append(
            f"- {claim.check_id}: [{claim.source_id}] {claim.value!r} ({claim.published}) superseded by "
            f"[{winner.source_id}] {winner.value!r} ({winner.published})"
        )
    return lines


def _unresolved_lines(verdicts: list[Verdict]) -> list[str]:
    return [
        f"- {v.check_id}: unresolved, sources {_ids(v.conflicting)}: {v.reason}"
        for v in verdicts
        if v.verdict == "unknown" and v.conflicting
    ]


def _source_line(s: SourceRecord) -> str:
    note = f"; {s.stripped} instruction-like item(s) removed" if s.stripped else ""
    return (
        f"- [{s.source_id}] {s.domain} (tier {s.tier}, origin {s.origin}); published {s.published or 'undated'}; "
        f"fetched {s.fetched}; checks {', '.join(s.check_ids)}; status {s.status}; identity {s.identity}{note}; {s.url}"
    )


def _security_lines(sources: list[SourceRecord]) -> list[str]:
    lines = []
    for s in sources:
        if s.status == "quarantined":
            lines.append(f"- [{s.source_id}] {s.domain}: quarantined, {s.stripped} instruction-like item(s) removed; not read for claims")
        elif s.status == "identity_rejected":
            lines.append(f"- [{s.source_id}] {s.domain}: identity {s.identity} below the gate; not about the company; not read")
    return lines


def _status_line(result: RunResult, plan_error: str | None) -> str:
    if result.status == "failed":
        return f"failed: {plan_error}"
    if result.status == "stopped_early":
        return "stopped early: " + ", ".join(result.stop_reasons)
    return "complete"


def render_report(
    result: RunResult,
    *,
    brief: str,
    narrative: str | None,
    plan_error: str | None,
    as_of: date,
    priced: bool,
    rounds: int,
) -> str:
    if narrative:
        prose = narrative
    elif STOP_WALL_CLOCK in result.stop_reasons:
        prose = "Not written: the wall-clock limit was spent before the narrative step."
    else:
        prose = "Not written: the narrative step failed (see errors)."
    cost = f"{result.usd} USD (priced)" if priced else "not priced (set DILIGENCE_USD_PER_MTOK)"
    lines = [
        "# Due-diligence report",
        "",
        f"Brief: {brief}",
        f"Status: {_status_line(result, plan_error)}",
        f"As of {as_of}. Freshness is per field: a claim is fresh within two half-lives (config/fields.json).",
        "",
        "## Verdicts (computed in code)",
        "",
        "| Check | Asserted | Verdict | Current | Confidence | Supporting | Conflicting | Superseded | Reason |",
        "|---|---|---|---|---|---|---|---|---|",
        *[_verdict_row(v) for v in result.verdicts],
        "",
        "## Narrative (written by the model; it changes no verdict)",
        "",
        prose,
        "",
        "## Conflicts kept",
        "",
        *(_superseded_lines(result.claims) + _unresolved_lines(result.verdicts) or ["- none"]),
        "",
        "## Security notes",
        "",
        *(_security_lines(result.sources) or ["- none"]),
        "",
        "## Sources",
        "",
        *([_source_line(s) for s in result.sources] or ["- none fetched"]),
        "",
        "## Budget and checks",
        "",
        f"- rounds run: {rounds}; searches: {result.searches}; pages read: {result.pages}",
        f"- instruction-like items removed: {result.injected_lines}; claims dropped as ungrounded: {result.dropped_claims}",
        f"- model tokens: {result.tokens}; cost: {cost}",
        f"- stop reasons: {', '.join(result.stop_reasons) or 'none'}",
        *[f"- {note}" for note in result.budget_notes],
    ]
    return "\n".join(lines) + "\n"
