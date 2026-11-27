"""One search hit for one check: fetch it, sanitise it, quarantine it if it carries instructions, apply the identity gate,
then extract grounded claims. Writes only to the worker's update dict. It never writes a verdict."""
from typing import TYPE_CHECKING

from app.checks.identity import IDENTITY_GATE, identity_score
from app.graph.extract import ReplyError, build_claims, parse_claims
from app.prompts import build_extract_prompt
from app.schemas import CheckSpec, FetchedPage, PageRecord, SearchHit
from app.security.injection import sanitize
from app.security.spotlight import spotlight
from app.sources.copies import shingles
from app.sources.freshness import claim_freshness
from app.usage import total_tokens

if TYPE_CHECKING:
    from app.graph.deps import Deps

SAMPLE_CHARS = 120  # stripped-item samples are cut to this length in the record
MAX_PAGE_CHARS = 6000  # cleaned text sent to the extractor; quotes past this cut cannot be grounded


async def read_page(deps: "Deps", check: CheckSpec, hit: SearchHit, update: dict) -> None:
    try:
        page = await deps.gate.run("fetch", deps.fetch.fetch, hit.url, deps.as_of)
    except Exception as exc:  # timeout, 404, SSRF refusal: record the type name and move on
        update["errors"].append(f"{check.id} fetch: {type(exc).__name__}")
        return
    page = page.model_copy(update={"published": page.published or hit.published})
    clean = sanitize(page.text, page.url)
    text = clean.text[:MAX_PAGE_CHARS]
    status, identity = _status_and_identity(deps, page, text, bool(clean.stripped))
    update["pages"].append(
        PageRecord(
            check_id=check.id,
            url=page.url,
            domain=page.domain,
            fetched=page.fetched,
            published=page.published,
            status=status,
            identity=identity,
            stripped=len(clean.stripped),
            stripped_samples=[s[:SAMPLE_CHARS] for s in clean.stripped[:3]],
            shingles=shingles(text),
        )
    )
    update["trace"].append(
        {"step": "page", "check": check.id, "url": page.url, "status": status, "identity": identity, "stripped": len(clean.stripped)}
    )
    if status == "used":
        await _extract(deps, check, page, text, update)


def _status_and_identity(deps: "Deps", page: FetchedPage, text: str, has_strips: bool) -> tuple[str, float]:
    if has_strips:
        return "quarantined", 1.0  # quarantined pages are not identity-checked and not read
    if not deps.validate:
        return "used", 1.0
    identity = identity_score(page.url, text, deps.entity, page.domain)
    return ("used" if identity >= IDENTITY_GATE else "identity_rejected"), identity


async def _extract(deps: "Deps", check: CheckSpec, page: FetchedPage, text: str, update: dict) -> None:
    prompt = build_extract_prompt(check, page.url, spotlight(text, deps.nonce()))
    try:
        raw = await deps.llm.ainvoke(prompt)
    except Exception as exc:
        update["errors"].append(f"{check.id} extraction: {type(exc).__name__}")
        return
    update["tokens"].append(total_tokens(raw))
    try:
        reply = parse_claims(str(raw.content))
    except ReplyError:
        update["errors"].append(f"{check.id} extraction: invalid reply")
        return
    status, score = claim_freshness(page.published, deps.as_of, deps.half_life_for(check.key))
    claims, dropped = build_claims(reply, text, check.id, page, deps.tier_of(page.domain), status, score)
    update["claims"].extend(claims)
    update["drops"].extend(["ungrounded"] * dropped)
