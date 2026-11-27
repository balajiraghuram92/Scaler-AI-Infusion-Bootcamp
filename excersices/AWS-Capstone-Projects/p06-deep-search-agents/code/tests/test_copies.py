"""P3. Copy detection: a verbatim copy shares the origin's domain and adds no independent vote."""
from datetime import date

from app.schemas import PageRecord
from app.sources.copies import jaccard, origin_domains, shingles
from tests.loaders import load_pages

TIERS = {"bizdaily.example": 2, "payments-watch.example": 2, "ledger-blog.example": 3}


def _record(url: str, domain: str, published: date, text: str) -> PageRecord:
    return PageRecord(check_id="c5", url=url, domain=domain, fetched=date(2026, 11, 27), published=published, shingles=shingles(text))


def test_a_verbatim_copy_has_jaccard_one():
    text = "NimbusPay reported a data exposure affecting merchant records. The Bengaluru payment gateway confirmed it."
    assert jaccard(shingles(text), shingles(text)) == 1.0


def test_unrelated_pages_have_low_jaccard():
    a = shingles("NimbusPay reported a data exposure affecting merchant records in March.")
    b = shingles("The weather in Bengaluru was pleasant this week with light rain in the evening.")
    assert jaccard(a, b) < 0.8


def test_the_copy_takes_the_origin_domain():
    pages = load_pages()
    news = pages["https://bizdaily.example/2026/03/04/nimbuspay-data-exposure"]
    copy = pages["https://payments-watch.example/news/nimbuspay-data-exposure"]
    records = [
        _record(news.url, "bizdaily.example", news.published, news.text),
        _record(copy.url, "payments-watch.example", copy.published, copy.text),
    ]
    origins = origin_domains(records, lambda d: TIERS.get(d, 3))
    assert origins[news.url] == "bizdaily.example"
    assert origins[copy.url] == "bizdaily.example"


def test_an_original_stays_its_own_origin():
    pages = load_pages()
    page = pages["https://nimbuspay.example/about"]
    record = _record(page.url, "nimbuspay.example", page.published, page.text)
    assert origin_domains([record], lambda d: 2) == {page.url: "nimbuspay.example"}
