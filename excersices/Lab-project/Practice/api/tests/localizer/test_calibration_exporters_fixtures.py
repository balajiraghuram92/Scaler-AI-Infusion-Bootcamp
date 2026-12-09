"""Calibration maths, XLIFF/CSV export, and the synthetic golden sets (flawed items must be caught, good items must pass)."""

import csv
import io
import xml.etree.ElementTree as ET

import pytest

from bots.localizer.calibration import agreement, cohens_kappa
from bots.localizer.exporters import XLIFF_NS, ExportUnit, to_csv, to_xliff12
from bots.localizer.models import FIXTURES_DIR, Glossary, SourceString, load_golden
from bots.localizer.validators import validate


def test_agreement_counts_exact_and_within_one() -> None:
    result = agreement([1, 2, 3, 4], [1, 3, 5, 4])
    assert result == {"exact": 0.5, "within_1": 0.75}


def test_kappa_identical_ratings_is_one() -> None:
    assert cohens_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) == pytest.approx(1.0)


def test_kappa_at_chance_level_is_zero() -> None:
    # judge and linguist agree on half the items, exactly what chance alone would give here
    assert cohens_kappa([1, 1, 2, 2], [1, 2, 1, 2]) == pytest.approx(0.0)


def test_xliff_parses_and_escapes_markup() -> None:
    units = [ExportUnit(key="menu.start", source="Start & go <now>", target="開始 & 行く <今>")]
    xliff = to_xliff12(units, "en-US", "ja-JP")

    root = ET.fromstring(xliff.split("\n", 1)[1])
    unit = root.find(f".//{{{XLIFF_NS}}}trans-unit")
    assert unit is not None and unit.get("id") == "menu.start"
    assert unit.find(f"{{{XLIFF_NS}}}source").text == "Start & go <now>"
    assert unit.find(f"{{{XLIFF_NS}}}target").text == "開始 & 行く <今>"
    assert root.find(f".//{{{XLIFF_NS}}}file").get("target-language") == "ja-JP"


def test_csv_round_trips_commas_and_quotes() -> None:
    units = [ExportUnit(key="k", source='Say "hi", then go', target="はい、行く")]
    rows = list(csv.reader(io.StringIO(to_csv(units))))
    assert rows[0] == ["key", "source", "target"]
    assert rows[1] == ["k", 'Say "hi", then go', "はい、行く"]


def test_catalog_covers_the_required_string_kinds(catalog: list[SourceString]) -> None:
    assert len(catalog) == 40
    assert len({s.key for s in catalog}) == 40
    texts = [s.text for s in catalog]
    assert any("{count, plural" in t for t in texts)
    assert any("<color=#FF0000>" in t for t in texts)
    assert any("<b>" in t for t in texts)
    assert sum(s.max_len is not None for s in catalog) >= 10


def _errors(item, locale: str, by_key: dict[str, SourceString], glossary: Glossary) -> list:
    return [i for i in validate(by_key[item.key], item.candidate, locale, glossary) if i.severity == "error"]


@pytest.mark.parametrize("locale", ["ja-JP", "zh-CN"])
def test_golden_validators_catch_catchable_flaws_and_pass_good_items(
    locale: str, by_key: dict[str, SourceString], glossary: Glossary
) -> None:
    golden = load_golden(FIXTURES_DIR / f"golden_{locale}.json")
    assert golden.locale == locale
    assert len(golden.items) == 36

    catchable = [g for g in golden.items if g.validator_catchable]
    flawed = [g for g in catchable if g.linguist_score <= 2]
    good = [g for g in catchable if g.linguist_score >= 3]
    assert len(catchable) == 30 and len(flawed) == 7
    for item in flawed:
        assert _errors(item, locale, by_key, glossary), f"validators missed flawed item {item.key}"
    for item in good:
        assert not _errors(item, locale, by_key, glossary), f"good item {item.key} wrongly flagged"


@pytest.mark.parametrize("locale", ["ja-JP", "zh-CN"])
def test_golden_semantic_items_pass_validators_so_the_judge_is_needed(
    locale: str, by_key: dict[str, SourceString], glossary: Glossary
) -> None:
    golden = load_golden(FIXTURES_DIR / f"golden_{locale}.json")
    semantic = [g for g in golden.items if not g.validator_catchable]
    assert len(semantic) == 6
    assert all(g.linguist_score <= 2 for g in semantic)
    for item in semantic:
        assert not _errors(item, locale, by_key, glossary), f"validator wrongly caught semantic item {item.key}"


def test_csv_guard_neutralises_formula_cells() -> None:
    units = [
        ExportUnit(key="=HYPERLINK", source="=SUM(A1:A2)", target="+1 more"),
        ExportUnit(key="k2", source="-5 laps", target="@user"),
        ExportUnit(key="k3", source="Safe text", target="安全"),
    ]
    rows = list(csv.reader(io.StringIO(to_csv(units))))
    assert rows[1] == ["'=HYPERLINK", "'=SUM(A1:A2)", "'+1 more"]
    assert rows[2] == ["k2", "'-5 laps", "'@user"]
    assert rows[3] == ["k3", "Safe text", "安全"]
