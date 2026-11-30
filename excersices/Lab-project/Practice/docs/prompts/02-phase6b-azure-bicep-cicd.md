# Prompt 2 — Phase 6b Reusable Azure Bicep IaC + GitHub Actions OIDC Pipeline

> **When to run:** Second (infra + CI/CD only, plus fixing the misplaced Dockerfile).

```markdown
Read `AGENTS.md`, `AZURE_REPLACEMENTS.md`, and `excersices/Lab-project/Practice/docker-compose.yml` first. Do NOT edit any learner Python files under `excersices/Lab-project/Practice/api/` (except moving the misplaced Dockerfile below) and NEVER read, print, or commit `.env` values.

Your task: implement **Phase 6b (Azure Bicep IaC + GitHub Actions OIDC CI/CD)** for Trip Buddy as a clean, reusable Azure deployment template that later capstones (P15–P18, P21, P22) can reuse.

First inspect:
- `excersices/Lab-project/Practice/api/booking_agent/Dockerfile`
- `excersices/Lab-project/Practice/app/Dockerfile`
- `excersices/Lab-project/Practice/docker-compose.yml`
- `excersices/Lab-project/Practice/requirements.txt`
- `excersices/Lab-project/Practice/api/tests/test_trip_buddy.py`
- `excersices/Lab-project/Practice/api/bots/trip_buddy/eval_generation.py`

Deliverables:
1. **Fix misplaced Dockerfile:** Move `excersices/Lab-project/Practice/api/booking_agent/Dockerfile` to `excersices/Lab-project/Practice/api/Dockerfile` so it matches `docker-compose.yml` lines 21, 44, and 65 (verify `COPY` paths inside it work with build context `excersices/Lab-project/Practice`).
2. **Create `excersices/Lab-project/Practice/infra/main.bicep` + `main.bicepparam.example`:**
   - Parameters for location, environment name, PostgreSQL admin user/password (`@secure()`), and optional image tags (placeholders only in `.example` — NO real secrets).
   - Resources:
     - Azure Container Registry (`Basic` SKU)
     - Log Analytics Workspace + Application Insights
     - Azure Key Vault (`enableRbacAuthorization: true`)
     - Azure Database for PostgreSQL Flexible Server (`Standard_B1ms`, PG 16, SSL required, server configuration `azure.extensions = 'vector'`, database `trip_buddy`)
     - Azure Container Apps Managed Environment + 4 Container Apps matching `docker-compose.yml`:
       - `mcp-tools` (internal ingress, port `8002`, `minReplicas: 0`)
       - `booking-agent` (internal ingress, port `8001`, `minReplicas: 0`)
       - `api` (internal ingress, port `8000`, `minReplicas: 0`, wired to `mcp-tools` and `booking-agent`)
       - `web` (external ingress, port `80`, `minReplicas: 0`, `API_UPSTREAM` pointing to internal `api`)
     - Enable System-Assigned Managed Identity on the Container Apps.
   - Outputs: `webUrl`, `acrName`, `acrLoginServer`, `postgresFqdn`, `keyVaultName`.
3. **Create `.github/workflows/trip-buddy-azure.yml`:**
   - Top-level `permissions: { id-token: write, contents: read }` for Entra ID OIDC (zero stored client secrets).
   - Triggers:
     - `pull_request` & `push` to `main` (path-filtered to `excersices/Lab-project/Practice/**` and this workflow file).
     - `workflow_dispatch` with `action` choice input: `deploy` | `ingest-embeddings` | `stop-postgres` | `teardown`.
   - Jobs:
     - **`ci`** (runs on PR, push, and `deploy`): Python 3.12 setup -> install `Practice/requirements.txt` -> run `pytest -v excersices/Lab-project/Practice/api/tests/test_trip_buddy.py` -> run offline zero-LLM mock dry-run of `eval_generation.py`.
     - **`eval-gate`** (runs after `ci` on `main` or `deploy` when `vars.ENABLE_LIVE_EVAL == 'true'`): runs live `python excersices/Lab-project/Practice/api/bots/trip_buddy/eval_generation.py` using GitHub Secrets for Azure AI Foundry; non-zero exit blocks deployment.
     - **`deploy`** (runs after `ci` & `eval-gate` on `main` or `action == 'deploy'`): `azure/login@v2` (OIDC via `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`) -> start Azure Postgres if stopped -> `az acr build` for `api` (context `excersices/Lab-project/Practice`, file `api/Dockerfile`) and `web` (context `excersices/Lab-project/Practice/app`) -> `az deployment group create` with `infra/main.bicep`.
     - **`ops-ingest-embeddings`** (`workflow_dispatch` `action == 'ingest-embeddings'`): calls `POST https://<WEB_URL>/api/bots/trip-buddy/admin/ingest` with `X-Admin-Key` secret (`curl --fail-with-body`).
     - **`ops-stop-postgres`** (`workflow_dispatch` `action == 'stop-postgres'`): `azure/login@v2` -> `az postgres flexible-server stop` to pause compute billing.
     - **`ops-teardown`** (`workflow_dispatch` `action == 'teardown'`): `azure/login@v2` -> `az group delete --yes --no-wait` on the resource group.
4. **Create `excersices/Lab-project/Practice/infra/README.md`:**
   - Step-by-step one-time setup guide: (1) Set Azure **Budget Alert** first, (2) create Entra ID App Registration + GitHub OIDC Federated Credential, (3) list required GitHub Secrets/Vars (names only!), (4) free local-to-Azure Postgres migration via `pg_dump --format=plain --no-owner --no-privileges` + `psql` with `PGSSLMODE=require`.
5. **Verify:**
   - Validate `.github/workflows/trip-buddy-azure.yml` parses cleanly as YAML.
   - Run `az bicep build --file excersices/Lab-project/Practice/infra/main.bicep` if `az` CLI is installed (note clearly if `az` is unavailable).
   - Confirm zero secret values from `.env` appear in any created/edited file.
   - End with an **Evidence Ledger**.
```
