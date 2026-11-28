"""Write one run's files: report.md, report.json, evidence.json (every claim with its provenance and every source) and
trace.jsonl (one line per step). The run folder is runs/<timestamp>/ when the CLI calls this."""
import json
from pathlib import Path

from app.results import RunResult


def write_run_files(result: RunResult, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    report_md = out_dir / "report.md"
    report_json = out_dir / "report.json"
    evidence = out_dir / "evidence.json"
    trace = out_dir / "trace.jsonl"
    report_md.write_text(result.report_md, encoding="utf-8")
    report_json.write_text(result.model_dump_json(indent=2, exclude={"report_md", "trace"}), encoding="utf-8")
    evidence.write_text(
        json.dumps(
            {
                "sources": [s.model_dump(mode="json") for s in result.sources],
                "claims": [c.model_dump(mode="json") for c in result.claims],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    trace.write_text("".join(json.dumps(event, ensure_ascii=False) + "\n" for event in result.trace), encoding="utf-8")
    return [report_md, report_json, evidence, trace]
