# Phases: Mini Cursor (p23)

Build order follows the dependencies. The first working path is a read-only loop (P0 to P5 with `list_files` and `finish`). Write tools come after the guards exist. Each phase ends with a runnable check covered by offline tests. Phases marked **(extra)** are not in Trip Buddy.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| P0 Scaffold and model config | `code/` skeleton, `requirements.txt`, `.env.example`, `core/llminfo.py` with `get_llm()` | `test_llminfo.py` passes: a missing variable raises `ValueError` that names it | env config, fail fast, provider switch (`ChatAnthropic`, `ChatOpenAI`) | 2 h |
| P1 Path guards (extra) | `guards.py`, `errors.py` | `test_guards.py` passes: 11 refused paths, 5 allowed, a symlink escape refused | `Path.resolve`, `is_relative_to`, symlinks, denylist regex | 3 h |
| P2 File tools and diffs (extra) | `tools/files.py`, `tools/common.py` | Listing hides `.env` and `.git`. A write without a read is refused. The diff is recorded in `RunLog` | `difflib.unified_diff`, `os.replace`, read caps | 3 h |
| P3 Action protocol (extra) | `schemas.py` with `parse_action()` | `test_schemas.py` passes: extra fields, unknown tools and a free-form `run_tests` are refused | Pydantic v2 discriminated unions, `extra="forbid"`, `TypeAdapter.validate_json` | 2 h |
| P4 Test runner (extra) | `tools/runner.py` | `test_runner.py` passes: fixed argv, `shell=False`, allowlisted environment with no API key, and a timeout gives status `error` | `subprocess.run`, `shell=False`, timeout, environment allowlist | 2 h |
| P5 Loop, report and dispatch (extra) | `agent.py`, `prompts.py`, `report.py`, `state.py`, `tools/dispatch.py` | `test_loop.py` passes: a bad reply continues, an outage stops cleanly, STALE status, write limit enforced | plain loop, injected chat model, verified status vs claim | 4 h |
| P6 Acceptance tests (extra) | `tests/test_acceptance.py` on `tests/fixtures/workspace/` | All five pass offline, each on a fresh copy of the fixture, with real diffs and a real pytest run | scripted fake model, `tmp_path`, acceptance criteria as tests | 3 h |
| P7 CLI, live run and measurement (extra) | `cli.py`. Five live runs on a scratch copy of the fixture | One live run prints a diff and PASSED. Five live runs recorded in `code/README.md` with success rate, false-PASSED count (target 0) and median steps | CLI exit codes, `.env` loading, eval design, p95 | 5 h |
| P8 Ship and retro (extra) | ADR review, retro, interview answers | ADR-001 to ADR-003 marked Accepted or Revised, with evidence. The four answers to DESIGN section 13 are written and critiqued | retro, trade-off writing | 1.5 h |

**Interview questions:** each phase ends with four senior interview questions. For this project the set is DESIGN section 13. Answer them at the end of P5 and P8, and critique your answers bluntly.

**Evidence:** nothing in this batch has been run. Each phase's "done when" is checked by you, and the result goes into `code/README.md`.
