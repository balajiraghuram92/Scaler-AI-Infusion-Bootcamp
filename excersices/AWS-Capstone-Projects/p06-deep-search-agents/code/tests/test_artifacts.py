"""P6. Run files: report.md, report.json, evidence.json and trace.jsonl are written, and the trace has one line per step."""
import asyncio
import json

from app.artifacts import write_run_files
from app.run import run_research
from tests.fakes import make_deps


def test_the_four_files_are_written(brief, tmp_path):
    result = asyncio.run(run_research(brief, make_deps()))
    files = write_run_files(result, tmp_path / "run")
    assert {f.name for f in files} == {"report.md", "report.json", "evidence.json", "trace.jsonl"}
    assert (tmp_path / "run" / "report.md").read_text(encoding="utf-8") == result.report_md


def test_the_trace_has_one_json_line_per_event(brief, tmp_path):
    result = asyncio.run(run_research(brief, make_deps()))
    write_run_files(result, tmp_path / "run")
    lines = (tmp_path / "run" / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in lines]
    assert len(events) == len(result.trace) > 0
    assert any(e["step"] == "page" and e["status"] == "quarantined" for e in events)
    assert any(e["step"] == "verdict" for e in events)


def test_evidence_keeps_provenance_for_every_claim(brief, tmp_path):
    result = asyncio.run(run_research(brief, make_deps()))
    write_run_files(result, tmp_path / "run")
    evidence = json.loads((tmp_path / "run" / "evidence.json").read_text(encoding="utf-8"))
    assert len(evidence["claims"]) == len(result.claims)
    assert all(c["url"] and c["source_id"] and c["origin"] for c in evidence["claims"])
