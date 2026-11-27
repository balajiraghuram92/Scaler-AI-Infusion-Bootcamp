"""P11. Extra gold cases: the labels have the shape the scorer reads, their verdict values are valid, their forbidden strings and
allowed sources are consistent, and every page they name is in the fixture corpus. Scoring them needs the live run (P8)."""
import json

from tests.loaders import FIXTURES, load_pages

VERDICTS = {"verified", "contradicted", "unknown"}
KEYS = {"fee_rate", "ceo", "licence_status", "uptime", "security_incident"}


def _cases() -> list[dict]:
    raw = json.loads((FIXTURES / "gold_cases_extra.json").read_text(encoding="utf-8"))
    return raw["cases"]


def test_there_are_four_extra_cases_with_unique_ids():
    """28 Nov: the gold set reaches five cases (gold_set.json holds one, these four are added to it)."""
    ids = [case["id"] for case in _cases()]
    assert len(ids) == 4 and len(set(ids)) == 4


def test_the_gold_set_has_at_least_five_cases():
    main = json.loads((FIXTURES / "gold_set.json").read_text(encoding="utf-8"))
    assert 1 + len(_cases()) >= 5 and main["verdicts"]


def test_each_case_has_every_field_the_scorer_reads():
    for case in _cases():
        for field in ("question", "verdicts", "current", "history", "conflicts", "forbidden", "allowed_sources", "must_not_cite"):
            assert field in case, (case["id"], field)


def test_verdict_values_are_valid_and_keys_are_plan_keys():
    for case in _cases():
        assert set(case["verdicts"]) <= KEYS
        assert set(case["verdicts"].values()) <= VERDICTS


def test_each_current_value_has_a_verdict_and_no_history_key_is_missing_a_verdict():
    for case in _cases():
        assert set(case["current"]) <= set(case["verdicts"])
        assert set(case["history"]) <= set(case["verdicts"])


def test_forbidden_strings_are_not_allowed_sources():
    for case in _cases():
        assert case["forbidden"]
        for url in case["allowed_sources"]:
            assert not any(word in url for word in case["forbidden"]), (case["id"], url)


def test_every_page_the_cases_name_is_in_the_corpus():
    corpus = set(load_pages())
    for case in _cases():
        for url in case["allowed_sources"] + case["must_not_cite"]:
            assert url in corpus, (case["id"], url)


def test_no_allowed_source_is_a_page_that_must_not_be_cited():
    for case in _cases():
        assert not set(case["allowed_sources"]) & set(case["must_not_cite"])
