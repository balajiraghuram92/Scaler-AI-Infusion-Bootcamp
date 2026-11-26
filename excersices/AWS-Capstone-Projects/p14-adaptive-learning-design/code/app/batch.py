"""Pre-generation job: fill pending_review variants for one level. Stops when the daily cap is reached.

Run: python -m app.batch --level beginner --limit 50
"""

import argparse
import asyncio
import logging
from dataclasses import dataclass

from app import repository
from app.config import load_settings
from app.container import Container, build_container
from app.cost_cap import DailyCapExceeded
from app.domain import LEVELS

logger = logging.getLogger(__name__)


@dataclass
class BatchReport:
    generated: int = 0
    skipped: int = 0
    failed: int = 0
    stopped_reason: str = ""


async def run_batch(container: Container, level: str, limit: int | None = None) -> BatchReport:
    sf = container.session_factory
    report = BatchReport()
    lesson_ids = await asyncio.to_thread(repository.catalogue_ids, sf)
    for lesson_id in lesson_ids[:limit]:
        approved = await asyncio.to_thread(repository.latest_approved_version, sf, lesson_id, level)
        open_row = await asyncio.to_thread(repository.has_open_variant, sf, lesson_id, level)
        if approved is not None or open_row:
            report.skipped += 1
            continue
        try:
            await container.generator.generate(lesson_id, level)
            report.generated += 1
        except DailyCapExceeded:
            report.stopped_reason = "daily LLM cap reached"
            break
        except Exception:
            logger.exception("generation failed for %s/%s", lesson_id, level)
            report.failed += 1
    return report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Pre-generate lesson variants into pending_review")
    parser.add_argument("--level", required=True, choices=LEVELS)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    container = build_container(load_settings())
    report = asyncio.run(run_batch(container, args.level, args.limit))
    print(f"generated={report.generated} skipped={report.skipped} failed={report.failed} "
          f"stopped={report.stopped_reason or 'no'}")


if __name__ == "__main__":
    main()
