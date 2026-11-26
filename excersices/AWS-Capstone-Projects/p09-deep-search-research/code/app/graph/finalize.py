"""Finalize: run the number guard on the draft, then render the memo. Status and budget lines come from run data, not from the model."""
from collections import Counter

from app.budget import expired
from app.checks.numbers import check_memo
from app.graph.deps import Deps
from app.graph.state import ResearchState
from app.schemas import MemoCheck, Source


def make_finalize_node(deps: Deps):
    def finalize(state: ResearchState) -> dict:
        draft = state.get("draft")
        check = check_memo(draft, state.get("sources", []), deps.min_domains) if draft is not None else None
        # Read the clock here too: an in-flight call can finish after the limit, and no earlier check sees that.
        timed_out = expired(state["started_at"], deps.clock(), deps.budget.timeout_s)
        status = status_of(state, timed_out)
        return {
            "status": status,
            "withheld": check.withheld if check is not None else [],
            "memo": render_memo(state, check, deps, status, timed_out),
        }

    return finalize


def status_of(state: ResearchState, timed_out: bool) -> str:
    if timed_out:  # first: a run that ends past the limit is a timeout, whatever else it also did
        return "stopped: timeout"
    if state.get("plan_error"):
        return f"failed: {state['plan_error']}; no searches were run"
    if state.get("budget_notes"):
        return "stopped early by the budget; findings are partial"
    if not state.get("sources"):
        return "no usable sources were found"
    return "complete"


def render_memo(
    state: ResearchState, check: MemoCheck | None, deps: Deps, status: str, timed_out: bool
) -> str:
    sources = state.get("sources", [])
    lines = [
        "# Research memo",
        "",
        f"**Question:** {state['question']}",
        f"**Status:** {status}",
        f"**As of:** {deps.as_of.isoformat()} · **Window:** {deps.max_age_days} days",
        "",
        "## Findings",
        _findings(sources, check),
    ]
    if check is not None and check.withheld:
        lines += ["", "## Withheld for review", *_withheld_lines(check, deps.min_domains)]
    lines += ["", "## Sources", *([_source_line(s) for s in sources] or ["None admitted."])]
    lines += ["", "## Budget and checks", *_budget_lines(state, deps, check, timed_out)]
    return "\n".join(lines) + "\n"


def _findings(sources: list[Source], check: MemoCheck | None) -> str:
    if check is None:
        return "No findings are stated: " + ("the memo draft was skipped." if sources else "no sources were admitted.")
    if not check.kept:
        return "No sentence could be backed by the required number of independent domains."
    return " ".join(check.kept)


def _withheld_lines(check: MemoCheck, min_domains: int) -> list[str]:
    counts = Counter(item.reason for item in check.withheld)
    lines = []
    if counts["not_in_sources"]:
        lines.append(f"- {counts['not_in_sources']} sentence(s): a figure is not in any admitted source")
    if counts["needs_two_domains"]:
        lines.append(
            f"- {counts['needs_two_domains']} sentence(s): a figure is cited from fewer than "
            f"{min_domains} independent domains"
        )
    return lines


def _source_line(source: Source) -> str:
    published = source.published.isoformat() if source.published else "undated"
    return f"- [{source.id}] {source.title or source.domain} · {source.domain} · {published} · {source.url}"


def _budget_lines(state: ResearchState, deps: Deps, check: MemoCheck | None, timed_out: bool) -> list[str]:
    planned = len(state.get("sub_questions", []))
    dropped = state.get("dropped") or {}
    dropped_text = ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in dropped.items() if v) or "none"
    lines = [
        f"- Searches completed: {len(state.get('searched', []))} of {planned} planned "
        f"(limit {deps.budget.max_searches})",
        f"- Sources admitted: {len(state.get('sources', []))} (page limit {deps.budget.max_pages})",
        f"- Dropped: {dropped_text}",
    ]
    notes = list(state.get("budget_notes", []))
    if timed_out and not any("wall-clock" in note for note in notes):
        notes.append("wall-clock limit passed while a step was running (an in-flight call is not cut off)")
    lines += [f"- Stopped: {note}" for note in notes] or ["- Budget: no limit reached"]
    lines += [f"- Search error: {err}" for err in state.get("errors", [])]
    if check is not None and check.unknown_citations:
        lines.append(f"- Unknown citations ignored: {', '.join(check.unknown_citations)}")
    return lines
