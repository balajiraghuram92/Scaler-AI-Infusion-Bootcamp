"""Claim extraction helpers: parse the model reply, keep only claims whose quote appears in the cleaned page text,
and build Claim objects. A claim the page does not contain is dropped and counted (ADR-003).
Freshness is judged on the best date the claim has: its event date, then the page's last-updated date, then its
publication date (course Module 5, four dates per claim)."""
import re
from collections.abc import Callable
from datetime import date

from pydantic import ValidationError

from app.schemas import Claim, ClaimDraft, ClaimReply, FetchedPage
from app.sources.freshness import Freshness
from app.text import normalize_value, squash

FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")


class ReplyError(ValueError):
    """The extraction reply is not JSON that matches ClaimReply."""


def parse_claims(raw: str) -> ClaimReply:
    text = FENCE_RE.sub("", raw).strip()
    try:
        return ClaimReply.model_validate_json(text)
    except ValidationError as exc:
        raise ReplyError(f"extraction reply is not valid ({exc.error_count()} error(s))") from exc


def quote_is_grounded(quote: str, clean_text: str) -> bool:
    """True when the quote appears word for word in the cleaned page (spacing and case ignored)."""
    return squash(quote) in squash(clean_text)


def grounded_event_date(draft: ClaimDraft) -> date | None:
    """The model's event date is kept only when its year appears in the quote, so an invented date cannot make a claim fresh."""
    if draft.event_date is None or str(draft.event_date.year) not in draft.quote:
        return None
    return draft.event_date


def build_claims(
    reply: ClaimReply,
    clean_text: str,
    check_id: str,
    page: FetchedPage,
    tier: int,
    freshness_of: Callable[[date | None], tuple[Freshness, float]],
) -> tuple[list[Claim], int]:
    """Returns the grounded claims and the number of claims dropped as ungrounded. freshness_of maps a date to (status, score)."""
    claims: list[Claim] = []
    dropped = 0
    for draft in reply.claims:
        if not quote_is_grounded(draft.quote, clean_text):
            dropped += 1
            continue
        event = grounded_event_date(draft)
        status, score = freshness_of(event or page.last_updated or page.published)
        claims.append(
            Claim(
                check_id=check_id,
                value=normalize_value(draft.value),
                quote=" ".join(draft.quote.split()),
                url=page.url,
                domain=page.domain,
                tier=tier,
                published=page.published,
                event_date=event,
                last_updated=page.last_updated,
                freshness=status,
                freshness_score=score,
            )
        )
    return claims, dropped
