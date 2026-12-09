"""Validators V001-V012: each gets one positive (clean target passes) and one negative (broken target is flagged) case."""

import pytest

from bots.localizer.models import Glossary, Issue, SourceString
from bots.localizer.validators import cap_score, validate

# code, source text, clean target, broken target, max_len
CASES = [
    ("V001", "Speed: {speed} km/h", "速度: {speed} km/h", "速度: km/h", None),
    ("V002", "Press <b>Enter</b> to confirm", "<b>Enter</b>を押して確定", "<b>Enterを押して確定", None),
    (
        "V003",
        "{count, plural, one {# lap} other {# laps}} remaining",
        "残り {count, plural, other {# ラップ}}",
        "残り {count, plural, other {# ラップ}",
        None,
    ),
    (
        "V004",
        "{count, plural, one {# lap} other {# laps}} remaining",
        "残り {count, plural, other {# ラップ}}",
        "残り {count, plural, one {# ラップ}}",
        None,
    ),
    ("V005", "Start", "開始", "開始�", None),
    ("V006", "Start", "開始", "開始してください", 4),
    ("V007", "Start", "開始", "   ", None),
    ("V008", "Options", "オプション", "Options", None),
    ("V009", "Step 1 of 3", "ステップ 1/3", "ステップ 1/2", None),
    ("V010", "Welcome to ClientOrg Racing", "ClientOrg Racingへようこそ", "クライアント組織レーシングへようこそ", None),
    ("V011", "Start", "開始", " 開始", None),
    ("V012", "Line one\nLine two", "一行目\n二行目", "一行目二行目", None),
]


def _source(text: str, max_len: int | None) -> SourceString:
    return SourceString(key="t.key", text=text, max_len=max_len)


@pytest.mark.parametrize(("code", "text", "clean", "broken", "max_len"), CASES, ids=[c[0] for c in CASES])
def test_validator_passes_clean_target(code, text, clean, broken, max_len, glossary: Glossary) -> None:
    codes = {issue.code for issue in validate(_source(text, max_len), clean, "ja-JP", glossary)}
    assert code not in codes


@pytest.mark.parametrize(("code", "text", "clean", "broken", "max_len"), CASES, ids=[c[0] for c in CASES])
def test_validator_flags_broken_target(code, text, clean, broken, max_len, glossary: Glossary) -> None:
    issues = validate(_source(text, max_len), broken, "ja-JP", glossary)
    assert code in {issue.code for issue in issues}
    severity = next(issue.severity for issue in issues if issue.code == code)
    assert severity == ("warning" if code in {"V011", "V012"} else "error")


def test_cap_score_caps_errors_at_two_and_ignores_warnings() -> None:
    error = Issue(code="V001", severity="error", message="x")
    warning = Issue(code="V011", severity="warning", message="x")
    assert cap_score(5, [error]) == 2
    assert cap_score(1, [error]) == 1
    assert cap_score(4, [warning]) == 4
    assert cap_score(5, []) == 5
    with pytest.raises(ValueError):
        cap_score(6, [])
