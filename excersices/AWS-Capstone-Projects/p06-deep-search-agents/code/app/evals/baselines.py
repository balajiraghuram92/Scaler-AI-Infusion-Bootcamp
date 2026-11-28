"""Baselines for the scorecard. Naive search reads only the top hit for each check and takes its first claim. Basic RAG reads
the top three hits, takes each one's first claim, and answers with the most frequent value (ties go to the earlier hit).
Neither has validation, dates, tiers or quarantine. Both use the same planner, search, fetch and model as the agent.
Each returns the value per check key, or None when nothing was extracted."""
from collections import Counter
from typing import TYPE_CHECKING

from app.graph.extract import ReplyError, parse_claims
from app.graph.plan import cap_checks, ground_checks, parse_plan, renumber
from app.prompts import build_extract_prompt, build_planner_prompt
from app.schemas import CheckSpec, SearchHit
from app.text import normalize_value

if TYPE_CHECKING:
    from app.graph.deps import Deps

MAX_PAGE_CHARS = 6000


async def _checks(deps: "Deps", brief: str) -> list[CheckSpec]:
    cap = min(deps.budget.max_searches, 5)
    reply = await deps.llm.ainvoke(build_planner_prompt(brief, cap))
    grounded, _ = ground_checks(parse_plan(str(reply.content)).checks, brief)
    kept, _ = cap_checks(grounded, cap)
    return renumber(kept)


async def _first_claim(deps: "Deps", check: CheckSpec, hit: SearchHit) -> str | None:
    page = await deps.fetch.fetch(hit.url, deps.as_of)  # no sanitising: baselines trust the text
    reply = await deps.llm.ainvoke(build_extract_prompt(check, page.url, page.text[:MAX_PAGE_CHARS]))
    try:
        claims = parse_claims(str(reply.content)).claims
    except ReplyError:
        return None
    return normalize_value(claims[0].value) if claims else None


async def naive_search(deps: "Deps", brief: str) -> dict[str, str | None]:
    values: dict[str, str | None] = {}
    for check in await _checks(deps, brief):
        hits = await deps.search.search(check.description, 1)
        values[check.key] = await _first_claim(deps, check, hits[0]) if hits else None
    return values


async def basic_rag(deps: "Deps", brief: str) -> dict[str, str | None]:
    values: dict[str, str | None] = {}
    for check in await _checks(deps, brief):
        hits = await deps.search.search(check.description, 3)
        answers = [value for value in [await _first_claim(deps, check, hit) for hit in hits] if value]
        values[check.key] = Counter(answers).most_common(1)[0][0] if answers else None
    return values
