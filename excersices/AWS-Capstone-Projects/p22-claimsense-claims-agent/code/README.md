# ClaimSense (P22): motor claims agent code

Status: **written, not run.** Nothing in this folder has been installed, executed or tested by the author. The learner runs the offline tests first, then the live steps.

## What it does

A motor claim goes through a LangGraph pipeline:

intake → extract documents → retrieve clauses → coverage check (LLM returns JSON with clause ids) → check citations → calculate payable (`Decimal`) → fraud rules → decide

- `auto_approve` only when the verdict is covered, no fraud rule fired, nothing was excluded, and the payable is under the limit.
- `reject` and `review` pause at `interrupt()` until a reviewer with the `reviewer` role resumes with `approve` or `reject`. The reviewer must echo the `payload_hash` they were shown. The claim owner is refused with 403, even with the role.
- Every step appends to an audit trail (step, user id, time, summary, tokens).
- Every claim read filters by `user_id` from the `X-User-Id` header. The body cannot set `user_id`. The one lookup without an owner filter is the reviewer lookup on resume, which runs only after the role check.

Design: `../docs/DESIGN.md`. Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    main.py            create_app(): FastAPI app, fail-fast config
    auth.py            get_current_user (X-User-Id), get_current_roles and require_reviewer (X-User-Roles); dev headers, Entra ID later
    schemas.py         Pydantic contracts (request models forbid extra fields)
    api/claims.py      POST /claims, GET /claims/{id}, POST /claims/{id}/resume (reviewer role)
    core/llminfo.py    get_llm() (ChatAnthropic), enquire_llm()
    domain/            pure logic: money, fraud, citations, policy, extract, coverage, decision, audit
    graph/             LangGraph state, dependencies, node files, build.py
    store.py           in-memory claim repository (per-user filter on every call, except the reviewer lookup)
  tests/               offline pytest; fixtures/ holds the FICTIONAL policy and 4 claims
  deploy/main.bicep    minimal Azure Container Apps (registry, environment, app, Key Vault reference by name)
  requirements.txt, pytest.ini, .env.example
```

## Set up (later, on your machine)

```bash
cd code
python -m venv .venv
. .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Verify on first install

Nothing has been installed, so these are unchecked. If `pytest` fails on an import, check these paths first: `langgraph.types` (`Command`, `interrupt`), `langgraph.graph` (`StateGraph`, `START`, `END`), `langgraph.checkpoint.base` (`BaseCheckpointSaver`), `langgraph.checkpoint.memory` (`InMemorySaver`), `langchain_core.language_models.fake_chat_models` (`GenericFakeChatModel`), and `langchain_anthropic` (`ChatAnthropic`). Also check that each pinned version in `requirements.txt` exists on PyPI.

## Offline tests (no network, no LLM)

```bash
pytest
```

The tests use `GenericFakeChatModel` with scripted JSON replies. They do not read `.env`. They cover: exact payable values for the 4 fixture claims, the citation validator (unknown and unretrieved clause ids), each fraud rule, the reviewer gate, resume with a wrong hash, double resume (409), the resume role rules (403 for a non-reviewer, 403 for the claim owner even with the role, 200 for a reviewer), cross-user reads (404), bad model output (one retry, then review), provider timeout (503, no error text leaked), and a static check of the Bicep file.

## Live run (later)

1. Copy `.env.example` to `.env` and fill in the variable values. The names are `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `POLICY_PATH`.
2. Start the API: `uvicorn app.main:create_app --factory --port 8000`
3. Create a claim: `POST /api/claims` with header `X-User-Id: <uuid>` and the body from `tests/fixtures/claims.json` (only the claim fields).
4. Read the claim as its owner: `GET /api/claims/{claim_id}` shows `review.payload_hash` while it waits. A reviewer cannot read it yet (open issue 3).
5. Resume as a reviewer: `POST /api/claims/{claim_id}/resume` with headers `X-User-Id: <reviewer uuid>` and `X-User-Roles: reviewer`, and body `{"action": "approve" | "reject", "payload_hash": "..."}`. The same call from the claim owner returns 403.

## Not built or not tested

- **Streamlit reviewer page:** not built in this batch (optional). Nothing here is tested for a UI.
- **Persistence:** the repository and checkpointer are in memory. A restart loses claims. Production needs PostgreSQL for both (DESIGN.md section 12, item 7). The restart test reuses the same in-process checkpointer, so it is a simulation only.
- **Bicep:** not compiled or deployed. The Key Vault role for the app's identity is not in the template: grant "Key Vault Secrets User" on the vault to the app's managed identity, then redeploy if the first deploy cannot read the secret.
- **Container image:** no Dockerfile in this batch. The image must contain the policy JSON at the `policyPath` parameter's default (`/app/policy.json`).
- **Live LLM:** never called by the tests. The live quality numbers (decision agreement, clause recall, faithfulness) are not measured yet.
- **Auth:** `X-User-Id` and `X-User-Roles` are dev stand-ins. Any UUID is accepted, and any caller can send the reviewer role. Production uses Entra ID tokens (DESIGN.md section 12, item 9).
- **Reviewer read access:** a reviewer cannot read a claim they do not own, so a reviewer screen cannot show the payload hash yet (DESIGN.md section 12, item 8).
- **Self-review: fixed in the review pass,** for the claim owner's own id. A claimant can still send a second id with the reviewer header, so do not use the code for real decisions until roles come from a validated token (DESIGN.md section 12, items 5 and 9).

## Review pass (26 Nov 2026)

- `app/auth.py`: added `get_current_roles` and `require_reviewer`. Resume needs the `reviewer` role from `X-User-Roles`.
- `app/api/claims.py`: resume checks the role first, then looks the claim up with `get_for_reviewer`, refuses the owner with 403, and writes under the owner's id. A wrong hash and a double click still return 409.
- `app/store.py`: added `get_for_reviewer`, the one lookup without an owner filter. It is documented and runs only after the role check.
- `app/graph/state.py`, `app/graph/nodes_intake.py`: `owner_id` is set at intake from the creating request.
- `app/graph/nodes_review.py`: `OwnerReviewError` refuses the owner inside the graph too. `finish` writes under `owner_id`, so a reviewer's resume updates the owner's row.
- `tests/test_api.py`: the cross-user read test now has user A read user B's claim (404). Resume tests use reviewer headers. Added tests for the owner (403, with and without the role), a non-reviewer (403), a reviewer approve and reject (200), and an unknown claim (404).
- `tests/test_graph_flow.py`, `tests/helpers.py`: resume tests use a reviewer config. Added a graph-level owner refusal test.
- `docs/DESIGN.md`, `docs/PHASES.md`, `docs/adr/ADR-001`: test names, the LLM call counts (NF1, NF2, section 11), the limits (persistence, Streamlit, roles) and section 12 now match the code.

## Open issues (not fixed here)

1. Persistence is in memory: a restart loses claims and checkpoints.
2. The Streamlit reviewer page is not built.
3. A reviewer cannot read a claim they do not own, so the reviewer screen has no payload hash.
4. Roles and user ids come from headers. They are forgeable and are not authentication.
5. Extraction reads the three money lines only.
6. Nothing is installed, run or measured: call counts, token prices and LLM behaviour are unchecked, and the pinned versions are unverified.
