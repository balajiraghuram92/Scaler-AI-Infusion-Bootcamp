"""Tests for CA6: issue_intel FastAPI router SSE /chat + /resume round-trip with async supervisor graph."""

from __future__ import annotations

import json
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver

from bots.issue_intel.adapter import LLMHunkAdapter
from bots.issue_intel.gitops import run_git
from bots.issue_intel.repo_fixture import FIXED_BILLING, AcmeRepo
from bots.issue_intel.router import router as issue_intel_router
from bots.issue_intel.supervisor_graph import build_async_supervisor_graph
from core.users import User, get_current_user
from tests.conftest import FakeToolCallingLLM

ADAPTED_LEGACY_FN = '''def calc_invoice_total(lines: list[float], tax_rate: float) -> float:
    """Return the legacy invoice total including tax."""
    subtotal = sum(lines)
    return round(subtotal * (1 + tax_rate), 2)
'''


def _parse_sse(raw: str) -> list[dict]:
    return [json.loads(line.removeprefix("data: ")) for line in raw.splitlines() if line.startswith("data: ")]


def test_issue_intel_router_chat_and_resume_sse_roundtrip(acme_repo: AcmeRepo) -> None:
    run_git(acme_repo.path, "checkout", "-q", "main")
    run_git(acme_repo.path, "reset", "--hard", f"{acme_repo.fix_sha}^")

    triage_llm = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content=json.dumps(
                    {
                        "component": "billing",
                        "suspected_function": "compute_invoice_total",
                        "repro_steps": ["3-line invoice"],
                        "affected_versions": ["2021.3", "2022.3"],
                        "severity": "high",
                    }
                )
            )
        ]
    )
    fix_llm = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content=json.dumps(
                    {
                        "plan": "Sum lines before rounding",
                        "edits": [{"path": "acme_engine/billing.py", "action": "write", "new_content": FIXED_BILLING}],
                    }
                )
            )
        ]
    )
    adapter_llm = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content=json.dumps(
                    {"decision": "apply", "new_function_source": ADAPTED_LEGACY_FN, "rationale": "ok"}
                )
            )
        ]
    )
    graph = build_async_supervisor_graph(
        triage_llm=triage_llm,
        fix_llm=fix_llm,
        adapter=LLMHunkAdapter(llm=adapter_llm),
        checkpointer=MemorySaver(),
    )

    app = FastAPI()
    app.state.issue_intel_graph = graph
    app.include_router(issue_intel_router, prefix="/api/bots/issue-intel")
    user = User(user_id=uuid.uuid4(), display_name="EngLead", has_prefs=True, prefs={})
    app.dependency_overrides[get_current_user] = lambda: user

    client = TestClient(app)
    r1 = client.post(
        "/api/bots/issue-intel/chat",
        json={"thread_id": "ii-sse-1", "message": "Backport ACME-123"},
    )
    assert r1.status_code == 200
    ev1 = _parse_sse(r1.text)
    intr = next(e["interrupt"] for e in ev1 if e["type"] == "interrupt")
    assert intr["kind"] == "approval"
    assert intr["ticket"] == "ACME-123"
    assert [(r["branch"], r["outcome"]) for r in intr["pr_records"]] == [
        ("release/2022.3", "clean"),
        ("release/2021.3", "adapted"),
    ]
    assert ev1[-1]["type"] == "done"

    r2 = client.post(
        "/api/bots/issue-intel/resume",
        json={"thread_id": "ii-sse-1", "interrupt_id": intr["id"], "resume": {"action": "approve"}},
    )
    assert r2.status_code == 200
    ev2 = _parse_sse(r2.text)
    assert ev2[-1]["type"] == "done"
    text = "".join(e["text"] for e in ev2 if e["type"] == "token")
    assert "ACME-123 approved" in text
