# p11 Teams of agents: code

**Status: written and read, not run.** Nothing here has been executed yet. The offline tests are the first thing to run.

Two packages on one LangGraph base:

- `app/committee/`: bull and bear analysts (max 2 debate rounds), a Python risk officer, and a portfolio chair who decides. Each run writes one JSON decision record.
- `app/claims/`: seven agents (intake, extractor, policy matcher, coverage checker, payable calculator, fraud flagger, human approval) plus two plain finish nodes (settle, escalate). Only rejections pause for a human.

All company, policy and claim data is **fictional** and lives in `tests/fixtures/`.

## Layout

```
code/
  app/
    core/        llminfo.py (get_llm, enquire_llm), llm_json.py, audit.py, context.py, citations.py, resilience.py
    committee/   schemas, data, risk, debate, chair, record, state, graph
    claims/      schemas, data, money, citations, fraud_rules, prompts, state,
                 nodes_intake, nodes_policy, nodes_money, nodes_final, store, graph
    cli.py       live runs (needs .env)
  tests/         offline pytest; helpers.py has the scripted fake LLM
    fixtures/    policy.json, claims.json, companies.json, committee_cases.json (all FICTIONAL)
  requirements.txt, pytest.ini, .env.example
```

## Setup

```bash
cd code
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests (no network, no keys)

```bash
cd code
pytest
```

What the tests prove:

| Test file | Claim it checks |
|---|---|
| `test_payable.py` | Payable maths is exact Decimal (deductible, co-pay, cap, HALF_UP rounding) |
| `test_citations.py` | A finding without a real clause id is rejected; so is a committee point without a fact id |
| `test_approval.py` | A rejection pauses and cannot settle without the resume; a wrong payload hash escalates; a double settle writes one record |
| `test_audit_trail.py` | One `node_done` event per node, no sequence gaps, the actor on every event |
| `test_failure_escalation.py` | Two retries, then the human queue; recovery on the second retry; missing LLM settings fail fast |
| `test_debate.py` | Debate stops at 2 rounds; a risk breach turns BUY into PASS; uncited arguments end in `no_decision` |

The fake LLM is `RecordingFakeChat` (a `FakeListChatModel` subclass) in `tests/helpers.py`. It fails the test if the code asks for more replies than the script has.

## Live run (needs your Azure AI Foundry settings)

1. `cp .env.example .env`, then fill in the three values yourself. Do not paste keys into chat or commit `.env`.
2. Committee case: `python -m app.cli committee --case IC-04 --actor analyst-01`
3. Claim: `python -m app.cli claim --claim C-1002 --actor adjuster-07 --review uphold`
   (`--review` answers the approval pause in the same process; without it the run stops at the pause.)

Output goes to `code/runs/` (records, ledger, queue). Add `runs/` to `.gitignore` before the first live run.

## Not built in v1 (on purpose)

- No HTTP API, no UI. The `--actor` flag stands in for the authenticated `user_id`.
- No Postgres checkpointer yet. Pauses live in memory, so a restart loses a waiting rejection. This is a Phase 8 extra in `docs/PHASES.md`.
- Not tested: live model quality, latency and cost. These are measured in Phases 6 and 7.
