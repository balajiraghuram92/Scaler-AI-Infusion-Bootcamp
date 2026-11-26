"""Claim extraction. Parse the model reply, keep only claims whose quote appears in the cleaned page text,
and attach the tier and freshness. A claim the page does not contain is dropped and counted."""
import re

from pydantic import ValidationError

from app.schemas import Claim, ClaimReply, FetchedPage

FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")


class ReplyError(ValueError):
    """The extraction reply is not JSON that matches ClaimReply."""


def parse_claims(raw: str) -> ClaimReply:
    text = FENCE_RE.sub("", raw).strip()
    try:
        return ClaimReply.model_validate_json(text)
    except ValidationError as exc:
        raise ReplyError(f"extraction reply is not valid ({exc.error_count()} error(s))") from exc


def normalize_value(value: str) -> str:
    """Collapse spaces, lower-case, drop a trailing full stop. '1.5 %' and '1.5%' differ; 'Active.' and 'active' do not."""
    return " ".join(value.split()).casefold().rstrip(".")


def _squash(text: str) -> str:
    return " ".join(text.split()).casefold()


def quote_is_grounded(quote: str, clean_text: str) -> bool:
    """True when the quote appears word for word in the cleaned page (spacing and case ignored)."""
    return _squash(quote) in _squash(clean_text)


def build_claims(
    reply: ClaimReply,
    clean_text: str,
    check_id: str,
    page: FetchedPage,
    tier: int,
    freshness: str,
) -> tuple[list[Claim], int]:
    """Returns the grounded claims and the number of claims dropped as ungrounded."""
    claims: list[Claim] = []
    dropped = 0
    for draft in reply.claims:
        if not quote_is_grounded(draft.quote, clean_text):
            dropped += 1
            continue
        claims.append(
            Claim(
                check_id=check_id,
                value=normalize_value(draft.value),
                quote=" ".join(draft.quote.split()),
                url=page.url,
                domain=page.domain,
                tier=tier,
                published=page.published,
                freshness=freshness,
            )
        )
    return claims, dropped
