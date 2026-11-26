# p06 phases

Phases marked **(extra)** are not in Trip Buddy: the planner, parallel check workers, source rules, injection defence, supersession and verdicts, budgets, the offline eval and the SSRF guard. Each phase ends with something runnable that offline tests cover. P7 also has a live run that is planned here and **not run**.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| P0 Scaffold and contracts **(extra for budget and trust config)** | Folder layout; `config.py`; `budget.py`; `core/llminfo.py` (`get_llm`); `schemas.py`; `results.py`; `config/domain_tiers.json`; offline test setup with `conftest.py` | `test_llminfo.py` passes: missing Azure settings and a missing Tavily key raise `ValueError`. `test_budget.py` passes: zero or oversized limits rejected. `test_sources.py` passes: a domain listed in two tiers is rejected. | Fail-fast config, frozen dataclass with `__post_init__` checks, Pydantic v2 contracts, config as data | half day |
| P1 Planner as JSON, capped and grounded **(extra)** | `graph/plan.py`: `build_planner_prompt`, `parse_plan`, `cap_checks`, brief grounding of asserted values, id renumbering by position | `test_planner.py` passes: prose and duplicate ids rejected; 7 checks cut to 5 with a note; a check whose asserted value is not in the brief is dropped; a prose plan fails the run before any search | Structured output without tool calls, Pydantic validation, grounding a model value against user input | 1 day |
| P2 Parallel check workers with `Send` **(extra)** | `graph/worker.py`; fan-out in `graph/plan.py`; `tools/search.py` (protocol and Tavily wrapper); `tools/fetch.py` (protocol and httpx); `security/tool_gate.py`; stubs in `tests/fake_web.py` | `test_fanout.py` passes: one `Send` and one search per check; a failed search is recorded and the other checks still verdict; page quotas sum to at most `max_pages` | LangGraph `Send`, reducers, `Protocol`, async I/O, an allowlist of tool names | 1 day |
| P3 Source rules **(extra)** | `sources/domains.py` (tiers, registrable domain); `sources/freshness.py`; `sources/urls.py`; six fictional pages with front matter in `tests/fixtures/pages/` | `test_sources.py` passes: `*.example.test` hosts stay apart; the 365-day boundary is inclusive; tracking parameters are ignored; every fixture page's domain matches its URL | Registrable domains and suffix lists, date windows, URL normalisation | half day |
| P4 Injection defence **(extra)** | `security/injection.py` (line patterns, count, log); `graph/extract.py` (quote grounding); prompts that keep page text out of the planner and narrator | `test_injection.py` passes: two injected lines stripped and counted; no injected text in any prompt; plan and verdicts unchanged; only `search` and `fetch` called; the gate refuses other names; clean pages have zero stripped lines | Layered prompt-injection defence, grounding, least privilege for tools, false-positive checks | 1 day |
| P5 Supersession and verdicts in code **(extra)** | `checks/conflicts.py` (newest dated claim supersedes older different values); `checks/verdicts.py` (corroboration, verdict rules); `graph/merge.py` (source ids by sorted URL) | `test_conflicts.py` and `test_verdicts.py` pass: newer supersedes older and keeps it; a same-day disagreement is unknown; fixture verdicts match the hand labels; one tier 3 domain cannot verify | Pure functions, deterministic rules, keep the record instead of deleting | 1 day |
| P6 Budgets, narrative and report **(extra)** | `graph/narrate.py` (model prose, labelled); `graph/report.py` (status, tables, conflicts, sources, budget lines); wall-clock checks between steps; stop reasons | `test_budget.py` passes: a wall-clock stop before planning makes zero searches; a mid-run stop skips the narrative; the search cap and page cap appear in the status line. `test_end_to_end.py` passes: every report section is present. | Deadline checks with an injected clock, graceful stop, labelled model prose | 1 day |
| P7 Offline eval, then live run (live part **not run**) **(extra)** | `evals/verdict_eval.py` (precision, accuracy, coverage). Live plan below. | `test_eval.py` passes: fixture precision 1.00 over 3 answered checks; a wrong answer lowers precision; an unknown counts against accuracy only. Live table in DESIGN sections 10 and 11 filled with measured values, not targets. | Precision versus coverage, human labelling, p95 latency, cost per run, the live versus offline gap | 2 days |
| P8 Ship and retro **(extra)** | SSRF guard in `tools/fetch.py` (block private, loopback and link-local addresses after DNS resolution) with a test; README steps on a clean venv; ADR review; retro | A fresh venv runs `python -m pytest -q` with the same result as the learner's machine. `test_fetch_guard.py` passes: a private address is refused before any request. The retro names three measured numbers. | Reproducible setup, SSRF and DNS rebinding, ADR review, runbook | half day |

## Live plan for P7 (not run)

1. Put `AZURE_HAIKU_*`, `AZURE_API_KEY` and `TAVILY_API_KEY` in `.env` (names in `.env.example`). Never commit `.env`.
2. Write 20 briefs about public companies and events. For each, label 2 or more expected sources and the expected verdict per check before any run.
3. Run `python -m app.run "<brief>"` for each. Save the report and the source pages for each run, so the figure and quote checks can be re-run offline.
4. Record per run: status, wall-clock time, model calls and tokens, searches, pages, dropped claims and removed lines.
5. Score verdict precision, coverage and accuracy with `score_verdicts`. Look at every miss by hand.
6. Run the injection set: 10 public pages with instruction lines added. Confirm that no verdict changes.
7. Fill the measured numbers into DESIGN section 10 (metrics) and section 11 (cost and latency).

## Senior interview questions (4 per phase, answer in writing, then get critiqued)

- **P0:** Why fail at construction for a missing key instead of at the first model call? Why keep the tiers in a JSON file, and what must a reviewer see when a tier changes?
- **P1:** Why ground the asserted value against the brief, and what does a substring check on a short value like "none" miss? Why renumber check ids in code?
- **P2:** Why `Send` rather than a loop inside one node? Why a fixed page quota per worker instead of a shared counter, and what does that cost?
- **P3:** Why mark stale evidence instead of dropping it? Why is "last two labels" wrong for `.co.uk`, and what does the suffix list fix and miss?
- **P4:** Name three layers of the injection defence and the attack each one stops. Does line stripping produce false positives on real pages, and how would you measure that?
- **P5:** Argue against "the newest dated source wins regardless of tier". Why does a same-day tie give unknown rather than a pick?
- **P6:** Why is the wall-clock check between steps rather than a hard kill, and what is the worst-case overrun? Why does a stopped run return a report instead of raising?
- **P7:** Why is a precision of 1.00 on 3 answers not evidence? Why measure precision over answered checks only, and when is that misleading?
- **P8:** What must an SSRF guard check, including DNS rebinding? Which ADR would you revisit first after the live run, and why?
