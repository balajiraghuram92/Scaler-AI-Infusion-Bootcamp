"""Scorecard for one run against one gold case (course Module 10): field accuracy, history recall, citation support,
conflict recall, forbidden content, over-confident errors, tool calls and tokens. Pure functions over RunResult and a gold dict."""
from dataclasses import dataclass

from app.results import RunResult
from app.text import normalize_value, squash

OVERCONFIDENT = 0.8  # a wrong answer at or above this confidence is an over-confident error
ANSWERED = frozenset({"verified", "contradicted"})


@dataclass(frozen=True)
class Scorecard:
    field_accuracy: float
    history_recall: float
    citation_support: float
    conflict_recall: float
    forbidden_hits: tuple[str, ...]
    overconfident_errors: tuple[str, ...]
    tool_calls: int
    tokens: int


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 3) if denominator else 0.0


def field_accuracy(values: dict[str, str | None], gold: dict) -> float:
    """Share of gold fields whose current value matches. A gold null matches a predicted None (unresolved)."""
    hits = 0
    for key, want in gold["current"].items():
        got = values.get(key)
        got_norm = normalize_value(got) if got else None
        want_norm = normalize_value(want) if want else None
        hits += got_norm == want_norm
    return _ratio(hits, len(gold["current"]))


def score_run(result: RunResult, gold: dict) -> Scorecard:
    by_key = {v.key: v for v in result.verdicts}
    keys_by_check = {v.check_id: v.key for v in result.verdicts}
    values = {key: v.current_value for key, v in by_key.items()}
    superseded = [c for c in result.claims if c.superseded_by is not None]

    total_history = 0
    found = 0
    for key, wanted in gold["history"].items():
        seen = {normalize_value(c.value) for c in superseded if keys_by_check.get(c.check_id) == key}
        total_history += len(wanted)
        found += sum(normalize_value(w) in seen for w in wanted)

    supported = sum(normalize_value(c.value) in squash(c.quote) for c in result.claims)
    detected = sum(
        1 for key in gold["conflicts"] if key in by_key and (by_key[key].superseded or by_key[key].conflicting)
    )
    report = result.report_md.casefold()
    forbidden = tuple(term for term in gold["forbidden"] if term.casefold() in report)
    overconfident = tuple(
        sorted(
            key
            for key, want in gold["verdicts"].items()
            if key in by_key
            and by_key[key].verdict in ANSWERED
            and by_key[key].verdict != want
            and by_key[key].confidence >= OVERCONFIDENT
        )
    )
    return Scorecard(
        field_accuracy=field_accuracy(values, gold),
        history_recall=_ratio(found, total_history),
        citation_support=_ratio(supported, len(result.claims)),
        conflict_recall=_ratio(detected, len(gold["conflicts"])),
        forbidden_hits=forbidden,
        overconfident_errors=overconfident,
        tool_calls=result.searches + result.pages,
        tokens=result.tokens,
    )
