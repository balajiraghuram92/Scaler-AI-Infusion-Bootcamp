"""Checkpointer factory: unknown kinds fail fast, and a refer paused at interrupt() survives a restart (sqlite)."""
from pathlib import Path

import pytest
from langgraph.types import Command

from app.eval.checkpoint import make_checkpointer
from tests.helpers import CLEAN_RATIONALE, build_test_graph, case_by_id, config_for, fake_llm, payload_for


def test_unknown_checkpointer_is_refused():
    with pytest.raises(ValueError, match="unknown checkpointer"):
        make_checkpointer("postgres")


def test_sqlite_checkpointer_needs_a_path():
    with pytest.raises(ValueError, match="file path"):
        make_checkpointer("sqlite", None)


def test_memory_checkpointer_needs_no_path_and_no_extra_package():
    assert make_checkpointer("memory") is not None


def test_a_refer_paused_at_interrupt_survives_a_restart(tmp_path: Path):
    pytest.importorskip("langgraph.checkpoint.sqlite")  # the extra package; fails loudly in CI if it is missing
    path = tmp_path / "checkpoints.sqlite"
    config = config_for("t-025-restart")

    first = build_test_graph(fake_llm(CLEAN_RATIONALE), checkpointer=make_checkpointer("sqlite", path))
    first.invoke(payload_for(case_by_id("KYC-025")), config)  # pauses at human_review

    # A new graph on a new connection stands in for a restarted process reading the same file.
    second = build_test_graph(fake_llm(CLEAN_RATIONALE), checkpointer=make_checkpointer("sqlite", path))
    assert second.get_state(config).next == ("human_review",)
    final = second.invoke(Command(resume={"decision": "approve", "note": "fresh document seen"}), config)
    assert final["decision"]["decision"] == "approve"
