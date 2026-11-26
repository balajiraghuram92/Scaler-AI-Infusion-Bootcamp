"""Check worker: one run per check, in parallel (Send). It searches once, fetches up to its page quota, removes
instruction-like lines, and keeps only claims whose quote is on the page. It never writes a verdict."""
from app.budget import STOP_PAGE_CAP, STOP_WALL_CLOCK, expired
from app.graph.deps import Deps
from app.graph.extract import ReplyError, build_claims, parse_claims
from app.graph.state import WorkerInput
from app.prompts import build_extract_prompt
from app.schemas import CheckSpec, PageRecord, SearchHit
from app.security.injection import strip_instructions
from app.sources.freshness import freshness_status
from app.sources.urls import unique_hits

SEARCH_RESULTS = 3  # hits asked for per check; the page quota decides how many are fetched
SAMPLE_CHARS = 120  # stripped-line samples are cut to this length in the record
MAX_PAGE_CHARS = 6000  # cleaned text sent to the extractor; quotes past this cut cannot be grounded and are dropped


def make_worker_node(deps: Deps):
    async def check_worker(payload: WorkerInput) -> dict:
        check, quota, started = payload["check"], payload["quota"], payload["started_at"]
        if expired(started, deps.clock(), deps.budget.timeout_s):
            return {
                "budget_notes": [f"wall-clock limit reached before {check.id}; not searched"],
                "stop_reasons": [STOP_WALL_CLOCK],
            }
        update: dict = {"searched": [check.id], "pages": [], "claims": [], "errors": [], "drops": [], "budget_notes": [], "stop_reasons": []}
        try:
            hits = await deps.gate.run("search", deps.search.search, check.description, SEARCH_RESULTS)
        except Exception as exc:  # outage or bad key: record the type name; other workers keep going
            update["errors"].append(f"{check.id} search: {type(exc).__name__}")
            return update
        await _fetch_checked(deps, check, unique_hits(hits), quota, started, update)
        return update

    return check_worker


async def _fetch_checked(
    deps: Deps,
    check: CheckSpec,
    hits: list[SearchHit],
    quota: int,
    started: float,
    update: dict,
) -> None:
    if len(hits) > quota:
        update["budget_notes"].append(f"page cap: {len(hits) - quota} hit(s) for {check.id} not fetched")
        update["stop_reasons"].append(STOP_PAGE_CAP)
    for hit in hits[:quota]:
        if expired(started, deps.clock(), deps.budget.timeout_s):
            update["budget_notes"].append(f"wall-clock limit reached during {check.id} fetches")
            update["stop_reasons"].append(STOP_WALL_CLOCK)
            return
        await _one_page(deps, check, hit, update)


async def _one_page(deps: Deps, check: CheckSpec, hit: SearchHit, update: dict) -> None:
    try:
        page = await deps.gate.run("fetch", deps.fetch.fetch, hit.url, deps.as_of)
    except Exception as exc:
        update["errors"].append(f"{check.id} fetch: {type(exc).__name__}")
        return
    page = page.model_copy(update={"published": page.published or hit.published})
    cleaned = strip_instructions(page.text, page.url)
    text = cleaned.text[:MAX_PAGE_CHARS]
    update["pages"].append(
        PageRecord(
            check_id=check.id,
            url=page.url,
            domain=page.domain,
            fetched=page.fetched,
            published=page.published,
            stripped=len(cleaned.stripped),
            stripped_samples=[line[:SAMPLE_CHARS] for line in cleaned.stripped[:3]],
        )
    )
    try:
        raw = await deps.llm.ainvoke(build_extract_prompt(check, page.url, text))
        reply = parse_claims(str(raw.content))
    except ReplyError:
        update["errors"].append(f"{check.id} extraction: invalid reply")
        return
    except Exception as exc:
        update["errors"].append(f"{check.id} extraction: {type(exc).__name__}")
        return
    claims, dropped = build_claims(
        reply,
        text,
        check.id,
        page,
        deps.trust.tier_of(page.domain),
        freshness_status(page.published, deps.as_of, deps.max_age_days),
    )
    update["claims"].extend(claims)
    update["drops"].extend(["ungrounded"] * dropped)
