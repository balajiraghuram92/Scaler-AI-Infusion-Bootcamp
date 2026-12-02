# Trip Buddy — Azure Deployment & Operations Guide (Phase 6b)

This folder deploys Trip Buddy's 4 containerized services (`mcp-tools`, `booking-agent`, `api`, `web`) + Azure Database for PostgreSQL Flexible Server (`pgvector` enabled) using **Bicep** and **GitHub Actions OIDC** (zero local Docker or `az` CLI required—everything builds remotely via `az acr build`).

---

## Step 0: Set a Budget Alert First
Before provisioning any cloud resources:
1. Open **Azure Portal -> Cost Management + Billing -> Budgets -> + Add**.
2. Set a monthly budget (for example, ₹1,000 / \$15 with alerts at 50%, 80%, 100%).

---

## Step 1: One-Time Azure OIDC Setup (Run in Azure Cloud Shell)
Open **Azure Cloud Shell (Bash)** in the Azure Portal (`https://shell.azure.com`) and run:

```bash
# 1. Set your variables
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
TENANT_ID=$(az account show --query tenantId -o tsv)
LOCATION="centralindia"
RG_NAME="rg-trip-buddy"
APP_NAME="github-trip-buddy-oidc"
GITHUB_REPO="<your-github-username>/Scaler-AI-Infusion-Bootcamp"

# 2. Create Resource Group
az group create --name "$RG_NAME" --location "$LOCATION"

# 3. Create Entra ID App + Service Principal
APP_ID=$(az ad app create --display-name "$APP_NAME" --query appId -o tsv)
az ad sp create --id "$APP_ID"

# 4. Grant Contributor + User Access Administrator on the Resource Group ONLY (least-privilege scope)
#    (User Access Administrator is needed once so Bicep can assign AcrPull to the managed identity.)
az role assignment create --assignee "$APP_ID" --role "Contributor" \
  --scope "/subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG_NAME"
az role assignment create --assignee "$APP_ID" --role "User Access Administrator" \
  --scope "/subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG_NAME"

# 5. Trust GitHub Actions OIDC for branch `main`
az ad app federated-credential create --id "$APP_ID" --parameters "{
  \"name\": \"github-main\",
  \"issuer\": \"https://token.actions.githubusercontent.com\",
  \"subject\": \"repo:${GITHUB_REPO}:ref:refs/heads/main\",
  \"description\": \"GitHub Actions OIDC on main\",
  \"audiences\": [\"api://AzureADTokenExchange\"]
}"

echo "AZURE_CLIENT_ID=$APP_ID"
echo "AZURE_TENANT_ID=$TENANT_ID"
echo "AZURE_SUBSCRIPTION_ID=$SUBSCRIPTION_ID"
```

> **Note:** Also register `Microsoft.App`, `Microsoft.ContainerRegistry`, `Microsoft.DBforPostgreSQL`, `Microsoft.KeyVault`, and `Microsoft.OperationalInsights` resource providers if using a brand-new Azure subscription (`az provider register -n Microsoft.App`, etc.).

---

## Step 2: Configure GitHub Repository Secrets & Variables
In GitHub (`Settings -> Secrets and variables -> Actions`):

### Secrets (required)
| Name | Value |
| :--- | :--- |
| `AZURE_CLIENT_ID` | Output from Step 1 |
| `AZURE_TENANT_ID` | Output from Step 1 |
| `AZURE_SUBSCRIPTION_ID` | Output from Step 1 |
| `PG_ADMIN_PASSWORD` | Strong Postgres password for Azure Flexible Server |
| `AZURE_OPENAI_ENDPOINT` | Same base URL as `.env` |
| `AZURE_HAIKU_ENDPOINT` | Same endpoint as `.env` |
| `AZURE_HAIKU_MODEL_NAME` | Same model name as `.env` |
| `AZURE_API_KEY` | Same API key as `.env` |
| `ADMIN_API_KEY` | Same key as `.env` (used for `/admin/ingest`) |
| `BOOKING_AGENT_SECRET` | Random secret shared between `api` and `booking-agent` |
| `MCP_API_KEY` | **Required before deploy** — Bearer token shared between `api` and `mcp-tools` (`mcp-tools` fails fast at startup if empty) |
| `LANGSMITH_API_KEY` | *(Optional)* Same as `.env` to enable LangSmith traces |

### Variables (optional)
| Name | Default | Purpose |
| :--- | :--- | :--- |
| `AZURE_RG_NAME` | `rg-trip-buddy` | Resource group name |
| `AZURE_LOCATION` | `centralindia` | Azure region |
| `AZURE_OPENAI_EMBED_DEPLOYMENT` | `text-embedding-3-small` | Embedding deployment |
| `AZURE_OPENAI_API_VERSION` | `2024-10-21` | OpenAI API version |
| `ENABLE_LIVE_EVAL` | `false` | Set `'true'` to run live `eval_generation.py` gate before deploy |
| `ENABLE_AUTO_DEPLOY` | `false` | Set `'true'` to auto-deploy on every push to `main` |

---

## Step 3: Two-Stage Rollout (Backend Now -> Dashboard Later)

1. **Push backend to Azure right now (while dashboard is finishing):**
   - Go to **GitHub -> Actions -> `Trip Buddy - Azure CI/CD` -> Run workflow -> `deploy-backend`**.
   - This creates Azure Postgres (`vector` enabled), builds `trip-buddy-api` remotely in ACR, deploys `mcp-tools`, `booking-agent`, and `api` (externally reachable), and prints `apiUrl` + `postgresFqdn` in the job summary.
2. **Migrate your local PostgreSQL schema & data to Azure (100% free):**
   ```powershell
   # Dump local DB as portable plain SQL (keeps file out of git!)
   pg_dump -h 127.0.0.1 -p 5433 -U postgres -d trip_buddy --format=plain --no-owner --no-privileges --file=trip_buddy_backup.sql

   # Restore into Azure Postgres Flexible Server over SSL
   $env:PGSSLMODE="require"
   psql -h <postgresFqdn> -p 5432 -U pgadmin -d trip_buddy -f trip_buddy_backup.sql
   ```
   *(Allow your client IP briefly in Azure Portal -> PostgreSQL -> Networking if restoring from your local machine, or run `psql` from Azure Cloud Shell.)*
3. **Trigger embedding ingestion:**
   - Either run **GitHub Actions -> Run workflow -> `ingest-embeddings`**, **or** open the Admin Ops drawer once the dashboard is online and click **Sync Embeddings**.
4. **Onboard the React dashboard once ready:**
   - Commit the `Practice/app/` dashboard changes and run **GitHub Actions -> Run workflow -> `deploy-all`**.
   - This builds `trip-buddy-web`, switches `api` to internal-only ingress behind nginx, and outputs your public `webUrl`.
5. **Save Azure credits when idle:**
   - Run **Run workflow -> `stop-postgres`** to pause PostgreSQL compute billing (`minReplicas: 0` keeps Container Apps at ₹0 when idle).
   - Run **Run workflow -> `teardown`** when you want to delete the entire resource group cleanly.
     After a teardown the resource group **and the OIDC app's role assignments on it** are gone. Before the next deploy, re-run Step 1 items 2 and 4 (create the resource group, re-grant `Contributor` + `User Access Administrator`); the federated credential (item 5) survives.

---

## Workflow actions (`workflow_dispatch`)

| Action | What it does |
| :--- | :--- |
| `deploy-backend` | CI (pytest + dashboard build) -> optional live eval gate -> starts Postgres if stopped -> builds `trip-buddy-api` in ACR -> deploys `mcp-tools`, `booking-agent`, `api`. Before the first `deploy-all`, `api` is external and there is no `web`. Once `web` exists, it stays on its current image and `api` stays internal behind it. |
| `deploy-all` | Same, plus builds `trip-buddy-web` and deploys `web` (external); `api` becomes internal behind nginx. |
| `ingest-embeddings` | `POST /api/bots/trip-buddy/admin/ingest` with the `ADMIN_API_KEY` secret (through `web` if it exists, else `api`). |
| `stop-postgres` | Stops the Flexible Server to pause compute billing (Azure auto-starts it again after 7 days). |
| `teardown` | `az group delete --yes --no-wait` on the resource group. |

A `push` to `main` runs CI, meaning pytest, the offline eval dry run and the dashboard `npm run build` (plus the live eval gate if `ENABLE_LIVE_EVAL`),, and deploys everything only when `ENABLE_AUTO_DEPLOY == 'true'`. Pull requests run CI only.

## Known limits (dev sandbox, to close in Phase 6c)

- Postgres firewall rule `AllowAzureServices` (0.0.0.0) admits any Azure-hosted client, not just this subscription; use VNet integration or a private endpoint for real data.
- Secrets are Container Apps secrets set from GitHub Secrets. Key Vault is provisioned (RBAC mode) but not yet wired; move them to Key Vault references read by the managed identity.
- `minReplicas: 0` everywhere: first request after idle pays a cold start, and `api` loads MCP tools at startup, so it also wakes `mcp-tools`. Thread ownership now persists in PostgreSQL (`thread_owners`), so `api` scales up to `maxReplicas: 3`.
- `ADMIN_API_KEY` is a shared dev key; Phase 6c replaces it with Entra ID (Easy Auth) role checks.
