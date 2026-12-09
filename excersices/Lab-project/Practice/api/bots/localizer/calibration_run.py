"""Calibration runner over synthetic linguist golden sets ([DESIGN] measurement).

Computes exact and within-1 agreement, quadratic-weighted Cohen's kappa, semantic-flaw catch rate
(`validator_catchable=False`), and an explicit cost-per-10k-words estimate using list-price constants.
"""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel

from bots.localizer.batching import word_count
from bots.localizer.calibration import agreement, cohens_kappa
from bots.localizer.models import BatchItem, GoldenSet, SourceString, load_catalog
from bots.localizer.scoring import BatchScorer

# ASSUMPTION: Global Batch list-price estimates (USD per 1M tokens) for cost-per-10k-words reporting.
# Prototype estimates only — never quote as measured production telemetry.
INPUT_USD_PER_MTOK = 1.25
OUTPUT_USD_PER_MTOK = 5.00
TOKENS_PER_WORD_ESTIMATE = 1.35
OUTPUT_TOKENS_PER_ITEM_ESTIMATE = 45

# PATCH-POINT CA2-b: kappa threshold below which the judge is flagged as not trusted.
MIN_TRUSTED_KAPPA = 0.70


class LocaleCalibration(BaseModel):
    """Calibration metrics for one target locale."""

    locale: str
    items: int
    exact: float
    within_1: float
    kappa: float
    semantic_total: int
    semantic_caught: int
    trusted: bool


class CalibrationReport(BaseModel):
    """Aggregate calibration scorecard across one or more golden sets."""

    items: int
    exact: float
    within_1: float
    kappa: float
    semantic_total: int
    semantic_caught: int
    trusted: bool
    kappa_threshold: float
    cost_per_10k_words_usd: float
    by_locale: list[LocaleCalibration]


def _estimate_cost_usd(
    total_words: int,
    item_count: int,
    tokens_in: int,
    tokens_out: int,
) -> float:
    if tokens_in <= 0 and tokens_out <= 0:
        tokens_in = int(round(total_words * TOKENS_PER_WORD_ESTIMATE)) + item_count * 40
        tokens_out = item_count * OUTPUT_TOKENS_PER_ITEM_ESTIMATE
    run_cost = (tokens_in * INPUT_USD_PER_MTOK + tokens_out * OUTPUT_USD_PER_MTOK) / 1_000_000
    if total_words <= 0:
        return 0.0
    return round(run_cost * (10_000 / total_words), 4)


def run_calibration(
    golden_sets: GoldenSet | Sequence[GoldenSet],
    scorer: BatchScorer,
    *,
    catalog: Sequence[SourceString] | None = None,
    kappa_threshold: float = MIN_TRUSTED_KAPPA,
) -> CalibrationReport:
    """Evaluate `scorer` against one or more linguist golden sets and report agreement, kappa, and semantic catches."""
    sets = [golden_sets] if isinstance(golden_sets, GoldenSet) else list(golden_sets)
    if not sets:
        raise ValueError("at least one GoldenSet is required")

    src_by_key = {s.key: s for s in (catalog if catalog is not None else load_catalog())}
    all_judge: list[int] = []
    all_linguist: list[int] = []
    per_locale: list[LocaleCalibration] = []
    total_words = 0
    total_tokens_in = 0
    total_tokens_out = 0
    total_semantic = 0
    total_semantic_caught = 0

    for gset in sets:
        batch_items = [
            BatchItem(
                key=item.key,
                locale=gset.locale,
                source=src_by_key[item.key].text,
                target=item.candidate,
                source_locale="en-US",
            )
            for item in gset.items
        ]
        scores = scorer.score_many(batch_items)
        total_tokens_in += int(getattr(scorer, "last_tokens_in", 0) or 0)
        total_tokens_out += int(getattr(scorer, "last_tokens_out", 0) or 0)

        judge_scores: list[int] = []
        linguist_scores: list[int] = []
        sem_total = 0
        sem_caught = 0
        for item, b_item in zip(gset.items, batch_items, strict=True):
            if item.key not in scores:
                raise KeyError(f"scorer returned no score for {item.key!r}")
            j_score = scores[item.key]
            judge_scores.append(j_score)
            linguist_scores.append(item.linguist_score)
            total_words += max(word_count(b_item.source, b_item.source_locale), 1)
            if not item.validator_catchable:
                sem_total += 1
                if j_score <= 2:
                    sem_caught += 1

        rates = agreement(judge_scores, linguist_scores)
        loc_kappa = round(cohens_kappa(judge_scores, linguist_scores), 4)
        per_locale.append(
            LocaleCalibration(
                locale=gset.locale,
                items=len(gset.items),
                exact=round(rates["exact"], 4),
                within_1=round(rates["within_1"], 4),
                kappa=loc_kappa,
                semantic_total=sem_total,
                semantic_caught=sem_caught,
                trusted=loc_kappa >= kappa_threshold,
            )
        )
        all_judge.extend(judge_scores)
        all_linguist.extend(linguist_scores)
        total_semantic += sem_total
        total_semantic_caught += sem_caught

    overall_rates = agreement(all_judge, all_linguist)
    overall_kappa = round(cohens_kappa(all_judge, all_linguist), 4)
    return CalibrationReport(
        items=len(all_judge),
        exact=round(overall_rates["exact"], 4),
        within_1=round(overall_rates["within_1"], 4),
        kappa=overall_kappa,
        semantic_total=total_semantic,
        semantic_caught=total_semantic_caught,
        trusted=overall_kappa >= kappa_threshold,
        kappa_threshold=kappa_threshold,
        cost_per_10k_words_usd=_estimate_cost_usd(total_words, len(all_judge), total_tokens_in, total_tokens_out),
        by_locale=per_locale,
    )
