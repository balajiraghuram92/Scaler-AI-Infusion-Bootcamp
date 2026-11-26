"""Builds the shared objects once: engine, session factory, cost cap, generator and lesson service."""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (registers the tables on Base.metadata)
from app.config import Settings
from app.core.llminfo import get_llm
from app.cost_cap import DailyCostCap, Pricing
from app.db import Base, make_engine, make_session_factory
from app.generator import VariantGenerator
from app.lesson_service import LessonService


@dataclass
class Container:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker
    generator: VariantGenerator
    lesson_service: LessonService


def build_container(settings: Settings, llm: BaseChatModel | None = None) -> Container:
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)  # development convenience; use migrations in production
    sf = make_session_factory(engine)
    chat = llm if llm is not None else get_llm(settings.max_output_tokens)
    cap = DailyCostCap(sf, settings.daily_cap_paise)
    pricing = Pricing(settings.input_paise_per_1k, settings.output_paise_per_1k)
    generator = VariantGenerator(
        sf, chat, cap, pricing, settings.llm_model, settings.max_output_tokens
    )
    service = LessonService(sf, generator, settings)
    return Container(settings, engine, sf, generator, service)
