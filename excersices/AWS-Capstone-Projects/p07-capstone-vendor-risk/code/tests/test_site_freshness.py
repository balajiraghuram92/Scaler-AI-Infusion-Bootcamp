"""Per-field freshness (rule 8): every extracted field carries as_of, and a field whose source date is older than the max age
(or undated) is flagged stale. Flags only; no verdict changes here. Fictional data only.
"""

from datetime import date, timedelta

import pytest

from app.site.data import load_internal_facts, load_pages
from app.site.facts import DEFAULT_MAX_AGE_DAYS, extract_facts, flag_stale
from app.site.types import Fact
from tests.site_helpers import corpus, fact, vendor

AS_OF = date(2026, 11, 26)


def _extract(max_age_days: int = DEFAULT_MAX_AGE_DAYS):
    corp = corpus()
    return extract_facts(
        vendor("ledgerlens"), load_pages(corp), groups=["security"], internal=load_internal_facts(corp),
        as_of=AS_OF, max_age_days=max_age_days,
    )


def test_every_extracted_field_carries_the_review_date():
    facts, _ = _extract()
    assert facts
    assert all(f.as_of == AS_OF for f in facts.values())


def test_a_wide_max_age_flags_nothing_and_a_narrow_one_flags_something():
    wide, _ = _extract(max_age_days=100_000)
    assert not any(f.stale for f in wide.values())
    narrow, _ = _extract(max_age_days=30)
    assert any(f.stale for f in narrow.values())


def test_stale_flag_matches_the_age_rule_for_each_field():
    facts, _ = _extract(max_age_days=90)
    for f in facts.values():
        assert f.stale == ((AS_OF - f.date).days > 90), f.field


def test_an_undated_field_is_stale():
    undated = Fact(field="iso", value="ISO 27001", evidence="documented", source_id="s", url="u", date=None, quote="q")
    out = flag_stale({"iso": undated}, AS_OF)
    assert out["iso"].stale is True
    assert out["iso"].as_of == AS_OF


def test_a_field_inside_the_window_is_not_stale():
    recent = fact("certification", "ISO 27001", day=AS_OF - timedelta(days=10))
    assert flag_stale({"certification": recent}, AS_OF, max_age_days=30)["certification"].stale is False


def test_a_field_exactly_at_the_max_age_is_not_stale():
    edge = fact("certification", "ISO 27001", day=AS_OF - timedelta(days=30))
    assert flag_stale({"certification": edge}, AS_OF, max_age_days=30)["certification"].stale is False


def test_max_age_must_be_at_least_one_day():
    with pytest.raises(ValueError):
        flag_stale({}, AS_OF, max_age_days=0)
