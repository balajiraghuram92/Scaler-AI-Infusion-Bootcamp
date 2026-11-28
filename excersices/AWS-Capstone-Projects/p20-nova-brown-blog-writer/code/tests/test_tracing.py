"""Tracing sinks, the LLM-call callback, and the content rule (no draft text in events). Offline. Phase 7 tests."""

from __future__ import annotations

import asyncio
import json

from app.core.callbacks import TraceCallback
from app.core.tracing import AppInsightsTracer, CompositeTracer, JsonlTracer, build_tracer
from app.graph import run_blog
from tests.fakes import DRAFT_CITED, PLAN_1, PLAN_2, PLAN_3, REVIEW_PASS, TOPIC, load_brief, make_deps, scripted_llm


def test_app_insights_event_no_longer_raises():
    # Fix pass for the audit bug (tracing.py): the connection string used to make every run raise.
    tracer = build_tracer("InstrumentationKey=00000000-0000-0000-0000-000000000000")
    assert isinstance(tracer, AppInsightsTracer)
    tracer.event("nova.round", {"round": 1, "kept": 2})  # must not raise


def test_jsonl_sink_writes_one_line_per_event(tmp_path):
    path = tmp_path / "trace.jsonl"
    JsonlTracer(str(path)).event("nova.round", {"round": 1})
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["event"] == "nova.round"


def test_two_sinks_are_fanned_out(tmp_path):
    path = tmp_path / "both.jsonl"
    tracer = build_tracer("InstrumentationKey=00000000", str(path))
    assert isinstance(tracer, CompositeTracer)
    tracer.event("citation.check", {"ok": True})
    assert path.read_text(encoding="utf-8").count("citation.check") == 1


def test_trace_callback_sends_one_event_per_llm_call():
    from tests.fakes import RecordingTracer

    recorder = RecordingTracer()
    llm = scripted_llm(["hello there"]).with_config(callbacks=[TraceCallback(recorder)])
    asyncio.run(llm.ainvoke("hi"))
    assert recorder.count("llm.call") == 1
    assert recorder.events[0][1] == {"chars": len("hello there")}


def test_no_event_carries_draft_text():
    deps, _, tracer = make_deps([PLAN_1, PLAN_2, PLAN_3, DRAFT_CITED, REVIEW_PASS])
    asyncio.run(run_blog(deps, TOPIC, load_brief()))
    assert tracer.events, "the run should have produced events"
    for name, attributes in tracer.events:
        assert DRAFT_CITED not in str(attributes), name
