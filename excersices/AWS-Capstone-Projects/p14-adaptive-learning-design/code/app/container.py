"""Builds the shared objects once and stores them on app.state. Tests pass a fake `llm`; a server start does not.

With `llm` given, the gateway has one provider, "primary". Without it, the providers come from the
environment: LLM_* (primary), LLM_SMALL_MODEL (small) and LLM_BACKUP_* (backup), when they are set.
"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from app import models, models_jobs  # noqa: F401  (registers the tables on Base.metadata)
from app.adaptive import AdaptiveService
from app.config import Settings
from app.core.llminfo import get_llm
from app.cost_cap import DailyCostCap, Pricing
from app.counters import Counters
from app.db import Base, make_engine, make_session_factory
from app.generator import VariantGenerator
from app.job_queue import JobQueue
from app.jobs import JobService
from app.lesson_service import LessonService
from app.llm_gateway import LlmGateway, Provider
from app.metrics import Telemetry
from app.playlist import PlaylistStore, RefillLocks
from app.resilience import CircuitBreaker


@dataclass
class Container:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker
    generator: VariantGenerator
    lesson_service: LessonService
    gateway: LlmGateway
    adaptive: AdaptiveService
    jobs: JobService
    job_queue: JobQueue
    telemetry: Telemetry


def _providers(settings: Settings, llm: Any | None) -> dict[str, Provider]:
    def breaker() -> CircuitBreaker:
        return CircuitBreaker(
            failure_rate=settings.breaker_failure_rate,
            window_seconds=settings.breaker_window_seconds,
            min_calls=settings.breaker_min_calls,
            cooldown_seconds=settings.breaker_cooldown_seconds,
        )

    if llm is not None:
        return {"primary": Provider("primary", llm, breaker())}
    providers = {"primary": Provider("primary", get_llm(settings.max_output_tokens), breaker())}
    if settings.small_model:
        small = get_llm(settings.max_output_tokens, model=settings.small_model)
        providers["small"] = Provider("small", small, breaker())
    if settings.backup_provider:
        backup = get_llm(settings.max_output_tokens, prefix="LLM_BACKUP")
        providers["backup"] = Provider("backup", backup, breaker())
    return providers


def build_container(settings: Settings, llm: Any | None = None) -> Container:
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)  # development convenience; use migrations in production
    sf = make_session_factory(engine)
    telemetry = Telemetry()
    providers = _providers(settings, llm)
    gateway = LlmGateway(
        providers,
        attempts=settings.retry_attempts,
        base_seconds=settings.retry_base_seconds,
        counters=telemetry.counters,
        call_timeout_s=settings.llm_call_timeout_seconds,
    )
    cap = DailyCostCap(sf, settings.daily_cap_paise)
    pricing = Pricing(settings.input_paise_per_1k, settings.output_paise_per_1k)
    generator = VariantGenerator(
        sf,
        gateway,
        cap,
        pricing,
        settings.llm_model,
        settings.max_output_tokens,
        attempts=settings.retry_attempts * len(providers),  # worst case the cap must cover
    )
    lesson_service = LessonService(sf, generator, settings)
    adaptive = AdaptiveService(
        sf,
        lesson_service,
        gateway,
        PlaylistStore(settings.playlist_ttl_seconds),
        RefillLocks(),
        refill_below=settings.playlist_refill_below,
        min_items=settings.playlist_min_items,
        max_items=settings.playlist_max_items,
        counters=telemetry.counters,
    )
    job_queue = JobQueue()
    jobs = JobService(sf, generator, job_queue, settings.job_batch_size, telemetry.counters)
    return Container(
        settings=settings,
        engine=engine,
        session_factory=sf,
        generator=generator,
        lesson_service=lesson_service,
        gateway=gateway,
        adaptive=adaptive,
        jobs=jobs,
        job_queue=job_queue,
        telemetry=telemetry,
    )
