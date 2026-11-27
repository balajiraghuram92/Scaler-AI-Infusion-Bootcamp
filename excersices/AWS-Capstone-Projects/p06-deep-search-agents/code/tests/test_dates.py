"""P10. Four dates per claim. Freshness is judged on the event date, then the last-updated date, then the publication date.
An event date from the model is kept only when its year appears in the quote, so an invented date cannot make a claim fresh."""
from datetime import date

from app.graph.extract import build_claims, grounded_event_date
from app.schemas import ClaimDraft, ClaimReply, FetchedPage

QUOTE = "NimbusPay raised its per-transaction fee to 2.0% on 14 August 2025."
TEXT = "Notice: " + QUOTE


def _page(published: date | None = date(2024, 3, 2), last_updated: date | None = None) -> FetchedPage:
    return FetchedPage(
        url="https://ledger-blog.example/notes/fees",
        domain="ledger-blog.example",
        fetched=date(2026, 11, 27),
        published=published,
        last_updated=last_updated,
        text=TEXT,
    )


def _build(page: FetchedPage, draft: dict):
    seen: list = []

    def freshness_of(basis):
        seen.append(basis)
        return ("fresh", 0.5)

    claims, dropped = build_claims(ClaimReply.model_validate({"claims": [draft]}), TEXT, "c3", page, 2, freshness_of)
    return claims, dropped, seen


def test_the_event_date_is_the_freshness_basis_when_the_quote_states_it():
    claims, _, seen = _build(_page(last_updated=date(2026, 5, 1)), {"value": "2.0%", "quote": QUOTE, "event_date": "2025-08-14"})
    assert seen == [date(2025, 8, 14)]
    assert claims[0].event_date == date(2025, 8, 14)


def test_an_event_date_whose_year_is_not_in_the_quote_is_dropped():
    claims, _, seen = _build(_page(), {"value": "2.0%", "quote": QUOTE, "event_date": "2019-01-01"})
    assert claims[0].event_date is None
    assert seen == [date(2024, 3, 2)]


def test_without_an_event_date_the_last_updated_date_is_the_basis():
    _, _, seen = _build(_page(last_updated=date(2026, 5, 1)), {"value": "2.0%", "quote": QUOTE})
    assert seen == [date(2026, 5, 1)]


def test_the_publication_date_is_the_last_resort():
    _, _, seen = _build(_page(), {"value": "2.0%", "quote": QUOTE})
    assert seen == [date(2024, 3, 2)]


def test_null_text_for_the_event_date_means_no_date():
    draft = ClaimDraft.model_validate({"value": "2.0%", "quote": QUOTE, "event_date": "null"})
    assert draft.event_date is None
    assert grounded_event_date(draft) is None


def test_a_claim_keeps_its_publication_and_last_updated_dates_and_its_event_date():
    claims, _, _ = _build(_page(last_updated=date(2026, 5, 1)), {"value": "2.0%", "quote": QUOTE, "event_date": "2025-08-14"})
    claim = claims[0]
    assert (claim.event_date, claim.last_updated, claim.published) == (date(2025, 8, 14), date(2026, 5, 1), date(2024, 3, 2))
