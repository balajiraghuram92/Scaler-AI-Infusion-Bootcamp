"""Seeded bug evaluation over 8 offline scenarios on the temp acme-engine repo (CA5)."""

from __future__ import annotations

import json
import math
import tempfile
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from pydantic import BaseModel, Field, PrivateAttr

from bots.issue_intel.adapter import LLMHunkAdapter
from bots.issue_intel.gitops import run_git
from bots.issue_intel.repo_fixture import FIXED_BILLING, AcmeRepo, build_acme_repo
from bots.issue_intel.supervisor_graph import StageRecord, build_supervisor_graph

OutcomeKind = Literal["clean", "adapted", "needs_human", "fix_failed"]

ADAPTED_LEGACY_FN = '''def calc_invoice_total(lines: list[float], tax_rate: float) -> float:
    """Return the legacy invoice total including tax."""
    subtotal = sum(lines)
    return round(subtotal * (1 + tax_rate), 2)
'''


class _ScriptedLLM(BaseChatModel):
    responses: list[AIMessage]
    _idx: int = PrivateAttr(default=0)

    @property
    def _llm_type(self) -> str:
        return "eval-scripted"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        msg = self.responses[self._idx] if self._idx < len(self.responses) else self.responses[-1]
        self._idx += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])


class SeededBugCase(BaseModel):
    case_id: str
    description: str
    expected_fix: bool
    expected_branch_outcomes: dict[str, str]
    actual_fix: bool
    actual_branch_outcomes: dict[str, str]
    matched: bool
    latency_ms: float
    cost_usd: float


class SeededBugReport(BaseModel):
    cases: int
    expected_counts: dict[str, int]
    actual_counts: dict[str, int]
    fix_rate: float
    wrong_outcomes: list[str] = Field(default_factory=list)
    cost_per_run_usd: float
    p50_latency_ms: float
    p95_latency_ms: float
    details: list[SeededBugCase] = Field(default_factory=list)


def percentile(values: Sequence[float], pct: float) -> float:
    """Linear-interpolated percentile (0-100) for latency reporting."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(ordered[0], 3)
    rank = (pct / 100.0) * (len(ordered) - 1)
    lo = int(math.floor(rank))
    hi = min(lo + 1, len(ordered) - 1)
    frac = rank - lo
    return round(ordered[lo] + (ordered[hi] - ordered[lo]) * frac, 3)


def _triage_reply(versions: list[str]) -> AIMessage:
    return AIMessage(
        content=json.dumps(
            {
                "component": "billing",
                "suspected_function": "compute_invoice_total",
                "repro_steps": ["multi-line invoice rounding"],
                "affected_versions": versions,
                "severity": "high",
            }
        ),
        usage_metadata={"input_tokens": 180, "output_tokens": 55, "total_tokens": 235},
    )


def _good_fix_reply() -> AIMessage:
    return AIMessage(
        content=json.dumps(
            {
                "plan": "Sum lines before rounding once on total",
                "edits": [{"path": "acme_engine/billing.py", "action": "write", "new_content": FIXED_BILLING}],
            }
        ),
        usage_metadata={"input_tokens": 260, "output_tokens": 95, "total_tokens": 355},
    )


def _bad_fix_reply() -> AIMessage:
    return AIMessage(
        content=json.dumps(
            {
                "plan": "Broken fix returning zero",
                "edits": [
                    {
                        "path": "acme_engine/billing.py",
                        "action": "write",
                        "new_content": "def compute_invoice_total(lines, tax_rate):\n    return 0.0\n",
                    }
                ],
            }
        ),
        usage_metadata={"input_tokens": 250, "output_tokens": 70, "total_tokens": 320},
    )


def _apply_adapter_reply() -> AIMessage:
    return AIMessage(
        content=json.dumps(
            {
                "decision": "apply",
                "new_function_source": ADAPTED_LEGACY_FN,
                "rationale": "adapted rounding",
            }
        ),
        usage_metadata={"input_tokens": 210, "output_tokens": 80, "total_tokens": 290},
    )


def _decline_adapter_reply() -> AIMessage:
    return AIMessage(
        content=json.dumps({"decision": "decline", "new_function_source": "", "rationale": "declined"}),
        usage_metadata={"input_tokens": 200, "output_tokens": 30, "total_tokens": 230},
    )


class _MCPFake:
    def search_issues(self, query: str) -> list[dict[str, Any]]:
        return []

    def get_issue(self, key: str) -> dict[str, Any] | None:
        return {"key": key, "summary": "Rounding off by a cent", "components": ["billing"]}

    def search_messages(self, query: str) -> list[dict[str, Any]]:
        return []

    def get_thread(self, thread_id: str) -> dict[str, Any] | None:
        return None


def _run_case(
    root: Path,
    case_id: str,
    description: str,
    *,
    versions: list[str],
    fix_ok: bool,
    adapter_mode: Literal["apply", "decline", "unparsable"],
    expected_branches: dict[str, str],
    extra_branch: Literal["none", "already_fixed", "no_counterpart"] = "none",
) -> SeededBugCase:
    repo: AcmeRepo = build_acme_repo(root / case_id)
    run_git(repo.path, "checkout", "-q", "main")
    run_git(repo.path, "reset", "--hard", f"{repo.fix_sha}^")

    if extra_branch == "already_fixed":
        run_git(repo.path, "checkout", "-q", "-b", "release/2023.1")
        (repo.path / "acme_engine/billing.py").write_text(FIXED_BILLING, encoding="utf-8")
        run_git(repo.path, "commit", "-q", "-am", "already fixed on 2023.1")
        run_git(repo.path, "checkout", "-q", "main")
    elif extra_branch == "no_counterpart":
        run_git(repo.path, "checkout", "-q", "-b", "release/2020.1", repo.branch_2021)
        (repo.path / "acme_engine/legacy/billing_legacy.py").write_text('"""Removed."""\n', encoding="utf-8")
        run_git(repo.path, "commit", "-q", "-am", "remove legacy fn")
        run_git(repo.path, "checkout", "-q", "main")

    if adapter_mode == "apply":
        adapter_msgs = [_apply_adapter_reply()]
    elif adapter_mode == "decline":
        adapter_msgs = [_decline_adapter_reply()]
    else:
        adapter_msgs = [
            AIMessage(content=json.dumps({"decision": "apply", "new_function_source": "def calc_invoice_total(:\n"}))
        ]

    fix_msgs = [_good_fix_reply()] if fix_ok else [_bad_fix_reply(), _bad_fix_reply(), _bad_fix_reply()]
    graph = build_supervisor_graph(
        triage_llm=_ScriptedLLM(responses=[_triage_reply(versions)]),
        fix_llm=_ScriptedLLM(responses=fix_msgs),
        adapter=LLMHunkAdapter(llm=_ScriptedLLM(responses=adapter_msgs)),
        mcp_client=_MCPFake(),
        checkpointer=MemorySaver(),
    )
    cfg = {"configurable": {"thread_id": f"eval-{case_id}"}}
    out = graph.invoke({"repo_path": str(repo.path), "ticket": "ACME-123", "affected_versions": versions}, cfg)
    if "__interrupt__" in out:
        out = graph.invoke(Command(resume={"approved": True}), cfg)

    actual_fix = bool(out.get("fix_passed", False))
    actual_branches = {r["branch"]: r["outcome"] for r in out.get("results", [])}
    stages = [StageRecord.model_validate(s) for s in out.get("stages", [])]
    latency_ms = round(sum((s.end - s.start) * 1000 for s in stages), 3)
    cost_usd = round(sum(s.cost for s in stages), 6)
    matched = (actual_fix == fix_ok) and (actual_branches == expected_branches)

    return SeededBugCase(
        case_id=case_id,
        description=description,
        expected_fix=fix_ok,
        expected_branch_outcomes=expected_branches,
        actual_fix=actual_fix,
        actual_branch_outcomes=actual_branches,
        matched=matched,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
    )


def run_seeded_bugs(base_dir: Path | None = None) -> SeededBugReport:
    """Execute 8 deterministic offline bug-fix + backport scenarios and aggregate metrics."""
    with tempfile.TemporaryDirectory(prefix="ii4_eval_") as tmp:
        root = base_dir if base_dir is not None else Path(tmp)
        specs = [
            ("BUG-01", "Clean backport to 2022.3", ["2022.3"], True, "apply", {"release/2022.3": "clean"}, "none"),
            ("BUG-02", "Adapted backport to 2021.3", ["2021.3"], True, "apply", {"release/2021.3": "adapted"}, "none"),
            (
                "BUG-03",
                "Mixed 2022.3 clean + 2021.3 adapted",
                ["2021.3", "2022.3"],
                True,
                "apply",
                {"release/2022.3": "clean", "release/2021.3": "adapted"},
                "none",
            ),
            ("BUG-04", "Adapter declines -> needs_human", ["2021.3"], True, "decline", {"release/2021.3": "needs_human"}, "none"),
            (
                "BUG-05",
                "Adapter outputs broken AST -> needs_human",
                ["2021.3"],
                True,
                "unparsable",
                {"release/2021.3": "needs_human"},
                "none",
            ),
            (
                "BUG-06",
                "Bug already fixed on 2023.1 -> needs_human",
                ["2023.1"],
                True,
                "apply",
                {"release/2023.1": "needs_human"},
                "already_fixed",
            ),
            (
                "BUG-07",
                "Counterpart deleted on 2020.1 -> needs_human",
                ["2020.1"],
                True,
                "apply",
                {"release/2020.1": "needs_human"},
                "no_counterpart",
            ),
            ("BUG-08", "Fix fails 3 attempts -> fix_failed", ["2022.3"], False, "apply", {}, "none"),
        ]
        details = [
            _run_case(
                root,
                cid,
                desc,
                versions=vers,
                fix_ok=fix_ok,
                adapter_mode=mode,  # type: ignore[arg-type]
                expected_branches=exp,
                extra_branch=extra,  # type: ignore[arg-type]
            )
            for cid, desc, vers, fix_ok, mode, exp, extra in specs
        ]

    expected_counts: Counter[str] = Counter()
    actual_counts: Counter[str] = Counter()
    wrong: list[str] = []
    for c in details:
        if not c.expected_fix:
            expected_counts["fix_failed"] += 1
        for outcome in c.expected_branch_outcomes.values():
            expected_counts[outcome] += 1
        if not c.actual_fix:
            actual_counts["fix_failed"] += 1
        for outcome in c.actual_branch_outcomes.values():
            actual_counts[outcome] += 1
        if not c.matched:
            wrong.append(f"{c.case_id}: expected {c.expected_branch_outcomes} got {c.actual_branch_outcomes}")

    fix_rate = round(sum(1 for c in details if c.actual_fix) / len(details), 4)
    latencies = [c.latency_ms for c in details]
    avg_cost = round(sum(c.cost_usd for c in details) / len(details), 6)

    return SeededBugReport(
        cases=len(details),
        expected_counts=dict(sorted(expected_counts.items())),
        actual_counts=dict(sorted(actual_counts.items())),
        fix_rate=fix_rate,
        wrong_outcomes=wrong,
        cost_per_run_usd=avg_cost,
        p50_latency_ms=percentile(latencies, 50),
        p95_latency_ms=percentile(latencies, 95),
        details=details,
    )
