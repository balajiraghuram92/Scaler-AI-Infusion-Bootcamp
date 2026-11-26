"""Report node: builds the RunResult and the Markdown report from run data. Status, verdict tables, conflicts and budget
lines are written by code. Only the narrative section comes from the model, and it is labelled as such."""
from datetime import date

from app.budget import STOP_WALL_CLOCK
from app.graph.deps import Deps
from app.graph.state import DiligenceState
from app.results import RunResult, SourceRecord, Verdict
from app.schemas import Claim


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _status(state: DiligenceState) -> str:
    if state.get("plan_error"):
        return "stopped_early" if STOP_WALL_CLOCK in state.get("stop_reasons", []) else "failed"
    return "stopped_early" if state.get("stop_reasons") else "complete"


def make_report_node(deps: Deps):
    def report(state: DiligenceState) -> dict:
        sources: list[SourceRecord] = state.get("sources", [])
        result = RunResult(
            status=_status(state),
            report_md="",
            verdicts=state.get("verdicts", []),
            claims=state.get("resolved", []),
            sources=sources,
            stop_reasons=_unique(state.get("stop_reasons", [])),
            budget_notes=_unique(state.get("budget_notes", [])) + [f"error: {e}" for e in state.get("errors", [])],
            searches=len(state.get("searched", [])),
            pages=len(sources),
            injected_lines=sum(s.stripped for s in sources),
            dropped_claims=len(state.get("drops", [])),
        )
        markdown = render_report(
            result,
            brief=state["brief"],
            narrative=state.get("narrative"),
            plan_error=state.get("plan_error"),
            as_of=deps.as_of,
            max_age_days=deps.max_age_days,
        )
        return {"result": result.model_copy(update={"report_md": markdown})}

    return report


def _ids(ids: list[str]) -> str:
    return ", ".join(ids) if ids else "none"


def _verdict_row(v: Verdict) -> str:
    current = v.current_value if v.current_value is not None else "none"
    return (
        f"| {v.check_id} | {v.asserted_value} | **{v.verdict}** | {current} | "
        f"{_ids(v.supporting)} | {_ids(v.conflicting)} | {_ids(v.superseded)} | {v.reason} |"
    )


def _kept_conflicts(claims: list[Claim]) -> list[str]:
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


def _source_line(s: SourceRecord) -> str:
    note = f"; {s.stripped} instruction-like line(s) removed" if s.stripped else ""
    return (
        f"- [{s.source_id}] {s.domain} (tier {s.tier}); published {s.published or 'undated'}; "
        f"fetched {s.fetched}; checks {', '.join(s.check_ids)}{note}; {s.url}"
    )


def render_report(
    result: RunResult,
    *,
    brief: str,
    narrative: str | None,
    plan_error: str | None,
    as_of: date,
    max_age_days: int,
) -> str:
    if result.status == "failed":
        status_line = f"failed: {plan_error}"
    elif result.status == "stopped_early":
        status_line = "stopped early: " + ", ".join(result.stop_reasons)
    else:
        status_line = "complete"
    prose = narrative or "Not written: the wall-clock limit was spent before the narrative step."
    lines = [
        "# Due-diligence report",
        "",
        f"Brief: {brief}",
        f"Status: {status_line}",
        f"As of {as_of}; freshness window {max_age_days} days. Verdicts use only fresh, current claims.",
        "",
        "## Verdicts (computed in code)",
        "",
        "| Check | Asserted | Verdict | Current | Supporting | Conflicting | Superseded | Reason |",
        "|---|---|---|---|---|---|---|---|",
        *[_verdict_row(v) for v in result.verdicts],
        "",
        "## Narrative (written by the model; it changes no verdict)",
        "",
        prose,
        "",
        "## Conflicts kept",
        "",
        *(_kept_conflicts(result.claims) or ["- none"]),
        "",
        "## Sources",
        "",
        *([_source_line(s) for s in result.sources] or ["- none fetched"]),
        "",
        "## Budget and checks",
        "",
        f"- searches attempted: {result.searches}; pages fetched: {result.pages}",
        f"- instruction-like lines removed: {result.injected_lines}; claims dropped as ungrounded: {result.dropped_claims}",
        f"- stop reasons: {', '.join(result.stop_reasons) or 'none'}",
        *[f"- {note}" for note in result.budget_notes],
    ]
    return "\n".join(lines) + "\n"
