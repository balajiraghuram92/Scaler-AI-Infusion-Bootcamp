"""Deterministic validators V001-V012. These are the hard gate: an error-severity issue caps the LLM score at 2."""

import re
from collections import Counter
from collections.abc import Callable, Iterable

from bots.localizer.models import Glossary, Issue, SourceString
from bots.localizer.syntax import TAG_RE, check_icu, iter_args, visible_text

Check = Callable[[SourceString, str, str, Glossary], Issue | None]

_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
_MOJIBAKE_MARKERS = ("�", "Ã", "Â", "â€", "﻿")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def v001_placeholders(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V001: every placeholder and ICU argument name in the source appears the same number of times in the target."""
    want = Counter(a.name for a in iter_args(source.text))
    got = Counter(a.name for a in iter_args(target))
    if want == got:
        return None
    missing = sorted((want - got).elements())
    extra = sorted((got - want).elements())
    return Issue(code="V001", severity="error", message=f"placeholder mismatch: missing {missing}, unexpected {extra}")


def v002_tags(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V002: rich-text tags match the source exactly (raw text, so attribute changes count) and are balanced."""
    problems: list[str] = []
    want = Counter(m.group(0) for m in TAG_RE.finditer(source.text))
    got = Counter(m.group(0) for m in TAG_RE.finditer(target))
    if want != got:
        problems.append(f"tag mismatch: missing {sorted((want - got).elements())}, unexpected {sorted((got - want).elements())}")
    stack: list[str] = []
    for m in TAG_RE.finditer(target):
        name = m.group("name")
        if m.group("close"):
            if stack and stack[-1] == name:
                stack.pop()
            else:
                problems.append(f"unbalanced closing tag </{name}>")
        else:
            stack.append(name)
    if stack:
        problems.append(f"unclosed tags {stack}")
    if not problems:
        return None
    return Issue(code="V002", severity="error", message="; ".join(problems))


def v003_icu_syntax(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V003: the target has balanced braces and every ICU plural/select block parses."""
    errors = check_icu(target)
    if not errors:
        return None
    return Issue(code="V003", severity="error", message="; ".join(errors))


def v004_plural_categories(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V004: each source plural exists in the target and has an 'other' branch (required for ja and zh)."""
    src_plurals = {a.name for a in iter_args(source.text) if a.kind == "plural"}
    tgt_plurals = {a.name: a.keys for a in iter_args(target) if a.kind == "plural"}
    problems: list[str] = []
    for name in sorted(src_plurals):
        if name not in tgt_plurals:
            problems.append(f"plural {name!r} missing in target")
        elif "other" not in tgt_plurals[name]:
            problems.append(f"plural {name!r} has no 'other' branch")
    if not problems:
        return None
    return Issue(code="V004", severity="error", message="; ".join(problems))


def v005_encoding(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V005: no replacement characters, mojibake markers or control characters in the target."""
    markers = [m for m in _MOJIBAKE_MARKERS if m in target]
    controls = _CONTROL_RE.findall(target)
    if not markers and not controls:
        return None
    return Issue(
        code="V005",
        severity="error",
        message=f"encoding problem: markers {markers}, control characters {len(controls)}",
    )


def v006_length(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V006: the target fits the length budget when the source declares one."""
    if source.max_len is None or len(target) <= source.max_len:
        return None
    return Issue(code="V006", severity="error", message=f"length {len(target)} exceeds budget {source.max_len}")


def v007_empty(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V007: a non-empty source must not produce an empty translation."""
    if source.text.strip() and not target.strip():
        return Issue(code="V007", severity="error", message="empty translation")
    return None


def v008_untranslated(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V008: the visible target text is not identical to the visible source text (placeholders ignored)."""
    src_visible = visible_text(source.text).strip()
    tgt_visible = visible_text(target).strip()
    if re.search(r"[A-Za-z]", src_visible) and src_visible == tgt_visible:
        return Issue(code="V008", severity="error", message="target is identical to source (untranslated)")
    return None


def _numbers(text: str) -> Counter[str]:
    """Numbers in the visible text, ignoring tag attributes and ICU branch keys such as '=0'."""
    stripped = TAG_RE.sub("", text)
    return Counter(_NUMBER_RE.findall(re.sub(r"=\d+\s*\{", "{", stripped)))


def v009_numbers(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V009: every number in the source appears in the target with the same multiplicity."""
    want, got = _numbers(source.text), _numbers(target)
    if want == got:
        return None
    return Issue(
        code="V009",
        severity="error",
        message=f"number mismatch: missing {sorted((want - got).elements())}, unexpected {sorted((got - want).elements())}",
    )


def v010_do_not_translate(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V010: glossary do-not-translate terms that appear in the source also appear verbatim in the target."""
    missing = [t for t in glossary.do_not_translate if t in source.text and t not in target]
    if not missing:
        return None
    return Issue(code="V010", severity="error", message=f"do-not-translate term(s) altered: {missing}")


def v011_edge_whitespace(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V011: leading and trailing whitespace on the target matches the source (warning only)."""
    if not target or not source.text:
        return None

    def edges(s: str) -> tuple[bool, bool]:
        return (s[:1].isspace(), s[-1:].isspace())

    if edges(source.text) != edges(target):
        return Issue(code="V011", severity="warning", message="leading or trailing whitespace differs from source")
    return None


def v012_newlines(source: SourceString, target: str, locale: str, glossary: Glossary) -> Issue | None:
    """V012: the newline count matches the source (warning only)."""
    if source.text.count("\n") == target.count("\n"):
        return None
    return Issue(code="V012", severity="warning", message="newline count differs from source")


CHECKS: tuple[Check, ...] = (
    v001_placeholders,
    v002_tags,
    v003_icu_syntax,
    v004_plural_categories,
    v005_encoding,
    v006_length,
    v007_empty,
    v008_untranslated,
    v009_numbers,
    v010_do_not_translate,
    v011_edge_whitespace,
    v012_newlines,
)


def validate(source: SourceString, target: str, locale: str, glossary: Glossary) -> list[Issue]:
    """Run all twelve checks and return the issues found (empty list means clean)."""
    issues: Iterable[Issue | None] = (check(source, target, locale, glossary) for check in CHECKS)
    return [issue for issue in issues if issue is not None]


def cap_score(llm_score: int, issues: Iterable[Issue]) -> int:
    """Any error-severity issue caps the LLM score at 2. Warnings do not change the score."""
    # PATCH-POINT LZ1-b: validator error caps score at 2
    if not 1 <= llm_score <= 5:
        raise ValueError(f"score must be 1-5, got {llm_score}")
    if any(issue.severity == "error" for issue in issues):
        return min(llm_score, 2)
    return llm_score
