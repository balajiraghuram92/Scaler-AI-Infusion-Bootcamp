# ClaimSense (P22): motor claims agent code

Status: **written, not run.** Nothing in this folder has been installed, executed or tested by the author. The learner runs the offline tests first, then the live steps.

## What it does

A motor claim goes through a LangGraph pipeline:

intake → extract documents → retrieve clauses → coverage check (LLM returns JSON with clause ids) → check citations → calculate payable (`Decimal`) → fraud rules → decide

- `auto_approve` only when the verdict is covered, no fraud rule fired, nothing was excluded, and the payable is under the limit.
- `reject` and `review` pause at `interrupt()` until a reviewer resumes with `approve` or `reject`. The reviewer must echo the `payload_hash` they were shown.
- Every step appends to an audit trail (step, user id, time, summary, tokens).
- Every claim lookup filters by `user_id` from the `X-User-Id` header. The body cannot set `user_id`.

Design: `../docs/DESIGN.md`. Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    main.py            create_app(): FastAPI app, fail-fast config
    auth.py            get_current_user (dev header; Entra ID later)
    schemas.py         Pydantic contracts (request models forbid extra fields)
    api/claims.py      POST /claims, GET /claims/{id}, POST /claims/{id}/resume
    core/llminfo.py    get_llm() (ChatAnthropic), enquire_llm()
    domain/            pure logic: money, fraud, citations, policy, extract, coverage, decision, audit
    graph/             LangGraph state, dependencies, node files, build.py
    store.py           in-memory claim repository (per-user filter on every call)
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

## Offline tests (no network, no LLM)

```bash
pytest
```

The tests use `GenericFakeChatModel` with scripted JSON replies. They do not read `.env`. They cover: exact payable values for the 4 fixture claims, the citation validator (unknown and unretrieved clause ids), each fraud rule, the reviewer gate, resume with a wrong hash, double resume (409), cross-user access (404), bad model output (one retry, then review), provider timeout (503, no error text leaked), and a static check of the Bicep file.

## Live run (later)

1. Copy `.env.example` to `.env` and fill in the variable values. The names are `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY`, `POLICY_PATH`.
2. Start the API: `uvicorn app.main:create_app --factory --port 8000`
3. Create a claim: `POST /api/claims` with header `X-User-Id: <uuid>` and the body from `tests/fixtures/claims.json` (only the claim fields).
4. Read the claim: `GET /api/claims/{claim_id}` shows `review.payload_hash` while it waits.
5. Resume: `POST /api/claims/{claim_id}/resume` with `{"action": "approve" | "reject", "payload_hash": "..."}`.

## Not built or not tested

- **Streamlit reviewer page:** not built in this batch (optional). Nothing here is tested for a UI.
- **Persistence:** the repository and checkpointer are in memory. A restart loses claims. Production needs PostgreSQL for both (DESIGN.md section 9). The restart test reuses the same in-process checkpointer, so it is a simulation only.
- **Bicep:** not compiled or deployed. The Key Vault role for the app's identity is not in the template: grant "Key Vault Secrets User" on the vault to the app's managed identity, then redeploy if the first deploy cannot read the secret.
- **Container image:** no Dockerfile in this batch. The image must contain the policy JSON at the `policyPath` parameter's default (`/app/policy.json`).
- **Live LLM:** never called by the tests. The live quality numbers (decision agreement, clause recall, faithfulness) are not measured yet.
- **Auth:** `X-User-Id` is a dev stand-in. Any UUID is accepted. Production uses Entra ID.
- **Self-review (known gap):** the resume route accepts the claim's owner, so a claimant could approve their own rejection. Add a reviewer role and block owner review before any real use (DESIGN.md section 12, item 5).
