"""Page cap: collect never admits more than budget.max_pages sources. The newest hits are kept (S1 is freshest)."""
from datetime import date, timedelta
from types import SimpleNamespace

from app.graph.collect import apply_page_cap, make_collect_node
from app.schemas import SearchHit

AS_OF = date(2026, 11, 20)


def _hit(n: int, days_old: int) -> SearchHit:
    return SearchHit(
        url=f"https://wire-{n}.test/story-{n}",
        title=f"Story {n}",
        text=f"Story {n} reports figure {100 + n} for the quarter.",
        published=AS_OF - timedelta(days=days_old),
    )


def _deps(max_pages: int) -> SimpleNamespace:
    return SimpleNamespace(as_of=AS_OF, max_age_days=30, budget=SimpleNamespace(max_pages=max_pages))


def test_apply_page_cap_keeps_the_first_n_and_counts_the_rest():
    hits = [_hit(n, n) for n in range(5)]
    kept, over = apply_page_cap(hits, 3)
    assert [h.url for h in kept] == [h.url for h in hits[:3]]
    assert over == 2


def test_apply_page_cap_under_the_cap_drops_nothing():
    kept, over = apply_page_cap([_hit(1, 1)], 20)
    assert len(kept) == 1 and over == 0


def test_collect_admits_at_most_max_pages_and_keeps_the_newest():
    node = make_collect_node(_deps(max_pages=3))
    hits = [_hit(n, days_old=n) for n in range(5)]  # n=0 is the newest

    update = node({"hits": hits})

    assert len(update["sources"]) == 3
    assert [s.id for s in update["sources"]] == ["S1", "S2", "S3"]
    assert update["sources"][0].published == AS_OF
    assert update["dropped"]["page_cap"] == 2
