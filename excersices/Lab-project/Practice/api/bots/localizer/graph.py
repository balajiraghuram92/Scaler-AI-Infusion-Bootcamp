"""LangGraph review flow for localizer: run passes 1-3 -> score-grouped review interrupt -> approve/return."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore
from langgraph.types import interrupt

from bots.localizer.batching import BatchQueue
from bots.localizer.models import Glossary, ItemResult, SourceString, load_catalog, load_glossary
from bots.localizer.pipeline import approve, group_by_score, return_item, run_pipeline
from bots.localizer.scoring import DraftScanner
from bots.localizer.store import LocalizerStore
from bots.localizer.translator_client import Translator


class LocalizerState(TypedDict, total=False):
    """JSON-serialisable graph state for the 3-pass + human-review flow."""

    message: str
    locale: str
    source_locale: str
    catalog: list[dict[str, Any]]
    items: list[dict[str, Any]]
    queue: dict[str, list[str]]
    approved_keys: list[str]
    returned_keys: dict[str, str]
    reply: str


def _resolve_locale(state: LocalizerState) -> str:
    if state.get("locale"):
        return str(state["locale"])
    msg = str(state.get("message") or "").lower()
    if "zh-cn" in msg or "chinese" in msg or "zh" in msg:
        return "zh-CN"
    return "ja-JP"


def _apply_review_decision(
    items: list[ItemResult],
    decision: Any,
    locale: str,
) -> tuple[list[str], dict[str, str]]:
    decision_dict = dict(decision or {})
    by_key = {item.source.key: item for item in items}

    approved: list[str] = []
    for key in decision_dict.get("approve", []):
        approve(by_key[key])
        approved.append(key)

    returned: dict[str, str] = {}
    for key, reason in dict(decision_dict.get("return", {})).items():
        return_item(by_key[key], reason)
        returned[key] = reason

    if not approved and not returned and decision_dict.get("action") == "approve":
        for item in items:
            if item.locale == locale and item.state.value == "scored":
                approve(item)
                approved.append(item.source.key)
    return approved, returned


def build_localizer_graph(
    translator: Translator,
    scanner: DraftScanner,
    batch_queue: BatchQueue,
    glossary: Glossary | None = None,
    *,
    default_catalog: Sequence[SourceString] | None = None,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    store: BaseStore | None = None,
    item_store: LocalizerStore | None = None,
    chunk_min_words: int = 10_000,
    chunk_max_words: int = 50_000,
) -> Any:
    """Compile `run_pass1_2_3 -> review(interrupt) -> END` with no writes above the interrupt."""
    active_glossary = glossary if glossary is not None else load_glossary()

    def run_pass1_2_3(state: LocalizerState) -> dict[str, Any]:
        locale = _resolve_locale(state)
        source_locale = state.get("source_locale") or "en-US"
        raw_catalog = state.get("catalog")
        if raw_catalog is not None:
            catalog = [SourceString.model_validate(row) for row in raw_catalog]
        elif default_catalog is not None:
            catalog = list(default_catalog)
        else:
            catalog = load_catalog()

        results = run_pipeline(
            catalog,
            locale,
            translator,
            scanner,
            batch_queue,
            active_glossary,
            source_locale=source_locale,
            chunk_min_words=chunk_min_words,
            chunk_max_words=chunk_max_words,
        )
        grouped = group_by_score(results)
        queue = {str(score): [item.source.key for item in group] for score, group in grouped.items()}
        return {
            "locale": locale,
            "source_locale": source_locale,
            "items": [item.model_dump(mode="json") for item in results],
            "queue": queue,
        }

    def review(state: LocalizerState, config: RunnableConfig) -> dict[str, Any]:
        # Pure computation only above interrupt(): nodes re-run from the top on resume.
        locale = state.get("locale", "ja-JP")
        items = [ItemResult.model_validate(row) for row in state.get("items", [])]
        grouped = group_by_score(items)
        queue = {str(score): [item.source.key for item in group] for score, group in grouped.items()}

        decision = interrupt(
            {
                "kind": "approval",
                "title": f"Review localization queue ({locale})",
                "locale": locale,
                "queue": queue,
            }
        )
        approved, returned = _apply_review_decision(items, decision, locale)
        if item_store is not None:
            cfg = config.get("configurable") or {}
            item_store.save_items(
                user_id=str(cfg.get("user_id", "local-user")),
                thread_id=str(cfg.get("thread_id", "local-thread")),
                items=items,
            )

        return {
            "items": [item.model_dump(mode="json") for item in items],
            "queue": queue,
            "approved_keys": approved,
            "returned_keys": returned,
            "reply": f"Reviewed {locale}: {len(approved)} approved, {len(returned)} returned.",
        }

    graph = StateGraph(LocalizerState)
    graph.add_node("run_pass1_2_3", run_pass1_2_3)
    graph.add_node("review", review)
    graph.add_edge(START, "run_pass1_2_3")
    graph.add_edge("run_pass1_2_3", "review")
    graph.add_edge("review", END)
    return graph.compile(checkpointer=checkpointer, store=store)


def build_async_localizer_graph(
    translator: Translator,
    scanner: DraftScanner,
    batch_queue: BatchQueue,
    glossary: Glossary | None = None,
    *,
    default_catalog: Sequence[SourceString] | None = None,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    store: BaseStore | None = None,
    item_store: LocalizerStore | None = None,
    chunk_min_words: int = 10_000,
    chunk_max_words: int = 50_000,
) -> Any:
    """Async-safe localizer graph wrapping sync LLM/REST/DB steps in `asyncio.to_thread`."""
    active_glossary = glossary if glossary is not None else load_glossary()

    async def run_pass1_2_3(state: LocalizerState) -> dict[str, Any]:
        locale = _resolve_locale(state)
        source_locale = state.get("source_locale") or "en-US"
        raw_catalog = state.get("catalog")
        if raw_catalog is not None:
            catalog = [SourceString.model_validate(row) for row in raw_catalog]
        elif default_catalog is not None:
            catalog = list(default_catalog)
        else:
            catalog = load_catalog()

        results = await asyncio.to_thread(
            run_pipeline,
            catalog,
            locale,
            translator,
            scanner,
            batch_queue,
            active_glossary,
            source_locale=source_locale,
            chunk_min_words=chunk_min_words,
            chunk_max_words=chunk_max_words,
        )
        grouped = group_by_score(results)
        queue = {str(score): [item.source.key for item in group] for score, group in grouped.items()}
        return {
            "locale": locale,
            "source_locale": source_locale,
            "items": [item.model_dump(mode="json") for item in results],
            "queue": queue,
        }

    async def review(state: LocalizerState, config: RunnableConfig) -> dict[str, Any]:
        locale = state.get("locale", "ja-JP")
        items = [ItemResult.model_validate(row) for row in state.get("items", [])]
        grouped = group_by_score(items)
        queue = {str(score): [item.source.key for item in group] for score, group in grouped.items()}

        decision = interrupt(
            {
                "kind": "approval",
                "title": f"Review localization queue ({locale})",
                "locale": locale,
                "queue": queue,
            }
        )
        approved, returned = _apply_review_decision(items, decision, locale)
        if item_store is not None:
            cfg = config.get("configurable") or {}
            await asyncio.to_thread(
                item_store.save_items,
                user_id=str(cfg.get("user_id", "local-user")),
                thread_id=str(cfg.get("thread_id", "local-thread")),
                items=items,
            )

        return {
            "items": [item.model_dump(mode="json") for item in items],
            "queue": queue,
            "approved_keys": approved,
            "returned_keys": returned,
            "reply": f"Reviewed {locale}: {len(approved)} approved, {len(returned)} returned.",
        }

    graph = StateGraph(LocalizerState)
    graph.add_node("run_pass1_2_3", run_pass1_2_3)
    graph.add_node("review", review)
    graph.add_edge(START, "run_pass1_2_3")
    graph.add_edge("run_pass1_2_3", "review")
    graph.add_edge("review", END)
    return graph.compile(checkpointer=checkpointer, store=store)
