"""Number guard: a figure must appear in the cited sources, from at least two independent sources.

Independent means a different domain, and not a syndicated copy (same normalised title, or same text hash)."""
from app.checks.numbers import check_memo, numbers_in, split_sentences
from app.checks.sources import domain_of
from app.schemas import Source
from tests.fakes import AS_OF


def _src(source_id: str, url: str, text: str) -> Source:
    return Source(id=source_id, url=url, domain=domain_of(url), title="", text=text, published=AS_OF)


def _story(source_id: str, url: str, title: str, text: str) -> Source:
    return Source(id=source_id, url=url, domain=domain_of(url), title=title, text=text, published=AS_OF)


SOURCES = [
    _src("S1", "https://ledgerbrief.test/a", "Revenue guidance is $412 million, up 9%."),
    _src("S2", "https://markettape.test/b", "Guidance of $412 million reaffirmed; consensus $405 million."),
    _src("S3", "https://ledgerbrief.test/c", "Margins may slip 2 points. Guidance is $412 million."),
]


def test_figure_cited_from_two_domains_is_kept():
    check = check_memo("Guidance is $412 million [S1][S2].", SOURCES)
    assert check.kept == ["Guidance is $412 million [S1][S2]."]
    assert check.withheld == []


def test_figure_missing_from_every_source_is_withheld():
    check = check_memo("Guidance was cut to $390 million [S1][S2].", SOURCES)
    assert check.kept == []
    assert [item.reason for item in check.withheld] == ["not_in_sources"]


def test_figure_from_one_domain_is_withheld():
    check = check_memo("Growth was 9% [S1].", SOURCES)
    assert [item.reason for item in check.withheld] == ["needs_two_domains"]


def test_two_articles_from_one_domain_count_once():
    check = check_memo("Guidance is $412 million [S1][S3].", SOURCES)
    assert [item.reason for item in check.withheld] == ["needs_two_domains"]


def test_unknown_citation_is_reported_and_does_not_count():
    check = check_memo("Guidance is $412 million [S1][S9].", SOURCES)
    assert check.unknown_citations == ["S9"]
    assert [item.reason for item in check.withheld] == ["needs_two_domains"]


def test_number_forms_are_normalised():
    assert numbers_in("4.20 and 412,000") == {"4.2", "412000"}


def test_quarter_labels_and_source_ids_are_not_figures():
    assert numbers_in("Q3 guidance [S1][S2]") == set()


def test_sentences_split_on_full_stops_and_newlines():
    assert len(split_sentences("A is 1. B is 2.\nC is 3")) == 3


def test_syndicated_copy_with_the_same_title_counts_once():
    wire = [
        _story("S1", "https://ledgerbrief.test/a", "Harbourline sets Q3 guidance", "Guidance is $412 million."),
        _story("S2", "https://markettape.test/b", "harbourline sets Q3 guidance.", "Guidance is $412 million, per the desk."),
    ]
    check = check_memo("Guidance is $412 million [S1][S2].", wire)
    assert [item.reason for item in check.withheld] == ["needs_two_domains"]


def test_syndicated_copy_with_the_same_text_hash_counts_once():
    wire = [
        _story("S1", "https://ledgerbrief.test/a", "Harbourline sets Q3 guidance", "Guidance is $412 million."),
        _story("S2", "https://markettape.test/b", "Guidance update", "GUIDANCE is $412 million."),
    ]
    check = check_memo("Guidance is $412 million [S1][S2].", wire)
    assert [item.reason for item in check.withheld] == ["needs_two_domains"]


def test_different_stories_on_two_domains_still_count_twice():
    two = [
        _story("S1", "https://ledgerbrief.test/a", "Harbourline sets Q3 guidance", "Guidance is $412 million."),
        _story("S2", "https://markettape.test/b", "Analysts question the outlook", "Analysts cite $412 million."),
    ]
    check = check_memo("Guidance is $412 million [S1][S2].", two)
    assert check.kept == ["Guidance is $412 million [S1][S2]."]
