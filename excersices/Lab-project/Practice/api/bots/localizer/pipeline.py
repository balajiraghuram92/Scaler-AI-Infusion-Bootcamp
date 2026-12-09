"""Three-pass localization flow: MT draft, validators, small-model scan, batch score, then the done-guard."""

from collections.abc import Sequence

from bots.localizer.batching import BatchQueue, BatchStatus, chunk_by_words
from bots.localizer.hashing import is_stale
from bots.localizer.masking import MaskParityError, mask, unmask
from bots.localizer.models import (
    BatchItem,
    Draft,
    Glossary,
    ItemResult,
    ItemState,
    Issue,
    PassResult,
    SourceString,
)
from bots.localizer.scoring import DraftScanner
from bots.localizer.translator_client import Translator, needs_human_skip
from bots.localizer.validators import cap_score, validate

MAX_POLLS = 100
PASS3_ENGINE = "global-batch-score-only"


def _pass1(source: SourceString, locale: str, translator: Translator, glossary: Glossary) -> ItemResult:
    """Pass 1: masked MT draft and the deterministic validators. Complex nested ICU goes to a human."""
    item = ItemResult(source=source, locale=locale)
    if needs_human_skip(source.text):
        item.state = ItemState.NEEDS_HUMAN
        return item

    masked_html, mapping = mask(source.text)
    try:
        text = unmask(translator.translate_html(masked_html, locale), mapping)
    except MaskParityError as exc:
        item.state = ItemState.NEEDS_HUMAN
        item.issues = [Issue(code="M001", severity="error", message=str(exc))]
        return item

    item.draft = Draft(
        key=source.key,
        locale=locale,
        text=text,
        source_hash=source.source_hash,
        engine=translator.engine,
    )
    item.issues = validate(source, text, locale, glossary)
    item.passes.append(PassResult(pass_no=1, engine=translator.engine, issues=item.issues))
    item.state = ItemState.MT_DONE
    return item


def run_pipeline(
    catalog: Sequence[SourceString],
    locale: str,
    translator: Translator,
    scanner: DraftScanner,
    batch_queue: BatchQueue,
    glossary: Glossary,
    *,
    source_locale: str = "en-US",
    chunk_min_words: int = 10_000,
    chunk_max_words: int = 50_000,
) -> list[ItemResult]:
    """Run pass 1 (MT + validators), pass 2 (scan, capped), and pass 3 (batch score, capped). Returns all items."""
    items = [_pass1(source, locale, translator, glossary) for source in catalog]

    for item in items:
        if item.state is not ItemState.MT_DONE or item.draft is None:
            continue
        scan = scanner.scan(item.source, item.draft.text, locale)
        item.passes.append(
            PassResult(
                pass_no=2,
                engine=scanner.engine,
                score=cap_score(scan.score, item.issues),
                issues=scan.issues,
                correction=scan.correction,
            )
        )
        item.state = ItemState.SCANNED

    pending = {item.source.key: item for item in items if item.state is ItemState.SCANNED and item.draft}
    batch_items = [
        BatchItem(
            key=key,
            locale=locale,
            source=item.source.text,
            target=item.draft.text,
            source_locale=source_locale,
        )
        for key, item in pending.items()
        if item.draft is not None
    ]
    for chunk in chunk_by_words(batch_items, min_words=chunk_min_words, max_words=chunk_max_words):
        for entry in chunk:
            pending[entry.key].state = ItemState.BATCH_PENDING
        job_id = batch_queue.submit(chunk)
        for _ in range(MAX_POLLS):
            if batch_queue.poll(job_id) is BatchStatus.COMPLETED:
                break
        else:
            raise RuntimeError(f"batch job {job_id} did not complete after {MAX_POLLS} polls")
        scores = batch_queue.collect(job_id)
        for entry in chunk:
            if entry.key not in scores:
                raise RuntimeError(f"batch job {job_id} returned no score for {entry.key!r}")
            item = pending[entry.key]
            item.passes.append(
                PassResult(
                    pass_no=3,
                    engine=PASS3_ENGINE,
                    score=cap_score(scores[entry.key], item.issues),
                )
            )
            item.state = ItemState.SCORED
    return items


def pass_score(item: ItemResult, pass_no: int) -> int | None:
    """Latest score recorded by the given pass, or None."""
    for result in reversed(item.passes):
        if result.pass_no == pass_no:
            return result.score
    return None


def is_done(item: ItemResult) -> bool:
    """Done only when a pass-3 score exists. The state field alone is not trusted."""
    return pass_score(item, 3) is not None


def group_by_score(items: Sequence[ItemResult]) -> dict[int, list[ItemResult]]:
    """Group done items by pass-3 score, lowest first, for the review queue."""
    groups: dict[int, list[ItemResult]] = {}
    for item in items:
        score = pass_score(item, 3)
        if score is not None:
            groups.setdefault(score, []).append(item)
    return dict(sorted(groups.items()))


def approve(item: ItemResult) -> None:
    """Client approval. Refused until the item is done."""
    if not is_done(item):
        raise ValueError(f"cannot approve {item.source.key!r}: no pass-3 score yet")
    item.state = ItemState.APPROVED


def return_item(item: ItemResult, reason: str) -> None:
    """Client returns the item with a reason. Refused until the item is done or without a reason."""
    if not is_done(item):
        raise ValueError(f"cannot return {item.source.key!r}: no pass-3 score yet")
    if not reason.strip():
        raise ValueError("a return needs a reason")
    item.state = ItemState.RETURNED
    item.return_reason = reason


def stale_keys(items: Sequence[ItemResult], catalog: Sequence[SourceString]) -> list[str]:
    """Keys whose drafted source version no longer matches the current catalog text (flag, do not overwrite)."""
    current = {source.key: source.text for source in catalog}
    return [
        item.source.key
        for item in items
        if item.draft is not None and item.source.key in current and is_stale(item.draft.source_hash, current[item.source.key])
    ]
