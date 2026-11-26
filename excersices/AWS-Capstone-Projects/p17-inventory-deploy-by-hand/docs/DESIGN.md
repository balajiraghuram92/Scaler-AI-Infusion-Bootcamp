# p17: Deploy it yourself, one command at a time (system design)

**Status:** designed and written, not run. Course: "Deploy it yourself, one command at a time" (AWS CLI steps). Cloud: Azure, per `TRIP_BUDDY_HANDOFF.md`. Scripts: [`code/deploy/`](../code/deploy/).
**Architecture:** the app is p15's. Read [p15's DESIGN](../../p15-inventory-start-here/docs/DESIGN.md) for the components, the data model and the security rules. This document covers only how the platform is built and removed.

## 1. Problem framing

The course has you create an AWS account's resources one command at a time, so you see each part of the platform before you automate it. The learner's version does the same on Azure: eight numbered scripts (01 to 07, and 99), each with one job, that take an empty subscription to a public URL and back to empty. Review pass: the count was nine. Nine phases exist because phase 0 is not scripted.

A good result: you can say what each resource is for, which identity can read which secret, and where the logs are. The restart test proves the data lives in PostgreSQL. Teardown removes everything in one command.

Who asks: the learner, before p18 automates the same steps.

## 2. Requirements

**Functional**
- F1. One script per job. Scripts run in order, and each one can be checked on its own.
- F2. Create: resource group, container registry, Key Vault with secrets, PostgreSQL server and database, Log Analytics, Container Apps environment, two container apps, one managed identity.
- F3. Build and push two images from p15's code. Do not copy the app into this project.
- F4. No secret value in any file. Secrets are read from Key Vault by the apps.
- F5. The restart test proves a row survives a revision restart.
- F6. Teardown deletes the resource group after the user types its name.
- F7. A troubleshooting table covers the failures you will likely hit.

**Non-functional**
- N1. Time from an empty subscription to a working URL: about 40 minutes. The PostgreSQL server takes most of it. Measure yours.
- N2. Cost while running: about US$15 to US$20 a month if left up, mostly PostgreSQL. Teardown stops all of it. Verify on the day.
- N3. Safety: placeholders fail fast. Teardown needs typed confirmation. Scripts are idempotent only where noted.
- N4. Reproducibility: every name is in `01-env.sh`. Another person can run the same steps with their own names.
- N5. Least privilege: one identity, two roles (`AcrPull`, `Key Vault Secrets User`). Your user holds the secrets officer role during setup only (you may remove it afterwards).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| Azure path: Container Apps, PostgreSQL Flexible Server, Key Vault, managed identity | Built step by step with Azure CLI | reused (plan), now scripted |
| Key Vault secrets for keys | Same secrets approach, with secret references in Container Apps | reused |
| Log Analytics | Container logs | new here |
| Docker images | Two images, one per container app | reused pattern |
| Bicep or `azd` (Trip Buddy plan) | Not used here. See ADR-001 | not reused yet |

### Course (AWS) to Azure mapping

| Course part (AWS) | Here (Azure) | Script |
|---|---|---|
| AWS CLI | Azure CLI (`az`) | all |
| ECR | Azure Container Registry (Basic, admin off) | 02 |
| Secrets Manager | Key Vault (RBAC) with four secrets | 03 |
| EFS with a SQLite file | PostgreSQL Flexible Server (B1ms). p15 ADR-001 | 03 |
| ECS Fargate | Container Apps environment (Consumption) and two apps | 04, 06 |
| ALB | Container Apps ingress | 06 |
| IAM task role | User-assigned managed identity with `AcrPull` and `Key Vault Secrets User` | 06 |
| CloudWatch Logs | Log Analytics workspace, 30-day retention | 04 |
| Stack delete | Resource group delete | 99 |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | How to build the platform | Bicep, `azd`, portal clicks | Numbered Azure CLI scripts | You see each command and its order. ADR-001 |
| D2 | Where secrets live | Environment values in the script, or secret values in Container Apps | Key Vault, read by reference through a managed identity | Values never sit in files, shell history or app config. ADR-002 |
| D3 | Image build | `az acr build` (cloud build) | Local `docker build` with `--platform linux/amd64` | Matches the course. Needs Docker on your machine. `az acr build` is a one-line swap |
| D4 | Registry tier and access | Premium with private endpoints | Basic, admin user disabled, pull by managed identity | Enough for a demo. Admin credentials would be a second secret to protect |
| D5 | Database size and access | Larger SKU with private networking | Burstable B1ms, public endpoint, TLS, firewall rules | Cheapest working option. Private networking is an open question (p15 D10) |
| D6 | App scale | Always on | Scale to zero, max one replica | Idle cost is near zero. The first request after idle is slow. Measured in script 07 |
| D7 | Restart proof | Trust the platform | A marker row, a revision restart, a read-back | Proves the durability claim with one command |
| D8 | Teardown | Delete individual resources | Delete the resource group | One boundary holds everything, so nothing is left billing |

## 5. Architecture

```mermaid
flowchart TB
  subgraph local[Your machine]
    scripts[code/deploy/*.sh]
    docker[Docker build from p15 code/]
  end
  subgraph rg[Resource group]
    acr[Container Registry: images]
    kv[Key Vault: secrets]
    pg[(PostgreSQL Flexible Server)]
    la[Log Analytics]
    env[Container Apps environment]
    id[Managed identity: AcrPull, Key Vault Secrets User]
    api[api container app]
    web[web container app]
  end
  scripts --> rg
  docker --> acr
  id -. pulls images .-> acr
  id -. reads secrets .-> kv
  api --> pg
  web --> api
  env --> api
  env --> web
  env -. logs .-> la
```

**Components:** the eight scripts, two Dockerfiles, and the resources they create. The table in section 6 lists the resources and the script that creates each one.

## 6. State and contracts

Each script's contract is its "done when" check in `docs/PHASES.md`. Scripts share state through names in `01-env.sh` and through Azure itself. Nothing is written to a local state file.

| Resource | Created by | Name variable |
|---|---|---|
| Resource group | 02 | `RG_NAME` |
| Container Registry (Basic) | 02 | `ACR_NAME` |
| Key Vault (RBAC) and 4 secrets | 03 | `KV_NAME` |
| PostgreSQL Flexible Server and database | 03 | `PG_SERVER`, `PG_DB` |
| Log Analytics workspace | 04 | `LA_NAME` |
| Container Apps environment | 04 | `ACA_ENV` |
| Images `inventory-api`, `inventory-web` | 05 | `IMAGE_TAG` |
| Managed identity and two role assignments | 06 | `IDENTITY_NAME` |
| `api` and `web` container apps | 06 | `API_APP`, `WEB_APP` |

## 7. Data and memory

- Data: the `products` and `stock_movements` tables, created by the API at startup (p15 section 7). Nothing is stored on the container's disk.
- Secrets: four Key Vault secrets (`database-url`, `azure-api-key`, `inventory-api-key`, `pg-admin-password`).
- Memory: none. No change to p15.

## 8. Security and isolation

- Secret values are never in a file. Scripts 03 and 06 read them from your shell or Key Vault only.
- Container Apps reference Key Vault secrets with `keyvaultref:` and the managed identity. The app's revision stores the reference, not the value.
- The managed identity has two roles and no others. Your own user has the Key Vault secrets officer role during setup. Remove it after setup if you want the least privilege.
- The registry has the admin user disabled. Images are pulled with `AcrPull` through the identity.
- The database requires TLS (`sslmode=require`). The firewall admits your IP and the Azure-services rule. That rule is the known weakness (p15 D10).
- The API key used by the UI is generated by script 03 and printed nowhere.
- A limit of this approach: `kv_set` passes the value as a command-line argument, which can be seen briefly in the process list on a shared machine. See ADR-002.
- The app has no write tool (p15 ADR-002). The API key travels in the `X-API-Key` header (p15 ADR-004), and script 06 passes it to the web app as a secret reference.
- Review pass: the app connects as the PostgreSQL admin login. Script 03 builds `database-url` from `PG_ADMIN`, which is broader than the app needs. Open question 5.

## 9. Failure modes

| Failure | What happens | Handling | Proof |
|---|---|---|---|
| A `REPLACE-ME` value was not edited | The script stops before touching Azure | `require_set` checks every name | Phase 1 "done when" |
| Key Vault write refused just after creation | Role not yet applied | `kv_set` retries six times with 20 s waits | Phase 3 |
| Name already taken (registry, vault, server) | Azure refuses the create | Change the name in `01-env.sh` | Troubleshooting table |
| Region has no PostgreSQL capacity | Server create fails | Pick another region | Troubleshooting table |
| Image built for Apple Silicon | `exec format error` on the cloud | `--platform linux/amd64` in script 05 | Phase 5 |
| Key Vault reference fails at revision start | Identity roles not yet applied | Script waits 60 s. Re-run 06 if needed | Phase 6 |
| Your IP changed | Scripts 03 and 07 cannot reach the database | Add a firewall rule for the new IP | Phase 7 |
| API restarted but the row is gone | Data was not in PostgreSQL | Would be a real bug: check the database URL | Script 07 prints FAIL |
| Teardown run by mistake | Everything in the group is deleted | Typed name required. Nothing deleted otherwise | Phase 8 |
| A script fails halfway | Some resources exist | Read the error, fix it, re-run. Scripts 02, 04 and 06 are safe to re-run. Script 03 is not (see its header) | Phase 3 |

## 10. Evaluation plan

No model is involved, so there is no eval. The checks are:
- The "done when" command for each phase (in `docs/PHASES.md`).
- Script 07 prints PASS.
- The public chat URL answers a stock question (manual, once).
- The Cost Management view shows the expected daily spend after one day.

## 11. Cost and latency budget

- Setup cost: almost nothing beyond the PostgreSQL server, which bills while it runs.
- Monthly cost while left running (estimate, verify): PostgreSQL B1ms about US$12.41 before storage and backup (pricing page, 23 Nov 2026), registry Basic, Log Analytics for a little ingestion, Container Apps inside the free grant at low traffic, Key Vault per operation.
- Teardown ends all charges. Check with `az group exists`.
- Latency: the first request after idle waits for a cold start. Budget 30 s. Script 07 measures it through the wait loop.

## 12. Open questions

1. Replace the eight scripts with Bicep or `azd` once you understand every resource (the Trip Buddy plan). Keep the scripts as the reference. Review pass: "nine" corrected to "eight".
2. Private networking for PostgreSQL, and removing the Azure-services firewall rule.
3. Move the `az acr build` option into the scripts if Docker on your machine becomes a blocker.
4. Application Insights next to Log Analytics, for traces.
5. Least-privilege database login for the app (section 8). Review pass: open, not fixed. The app and script 07 use the admin login.
6. Seed in Azure. Review pass: open. No script loads p15's fictional seed into the Azure database, so stock questions return "not found" until you load it. Load it by hand after script 07, from p15's `code/` folder, with `DATABASE_URL` set in your shell to the `database-url` secret read from Key Vault. Do not write that value to a file. Your IP must still be in the firewall.

## 13. Four senior interview questions

1. **Why does the restart test exist, when the platform already restarts containers?**
   Hint: a restart proves nothing about data. It shows the container is stateless, and the row being there proves the state is in PostgreSQL. Test the claim, not the platform.
2. **Why a managed identity with `AcrPull` and `Key Vault Secrets User` instead of a registry password and a connection string?**
   Hint: no long-lived secret to rotate or leak, and each role is one permission. Say what you would lose if the identity were deleted (the apps stop starting until you re-create it).
3. **Why is the teardown script a resource-group delete, and why does it ask for the name?**
   Hint: one boundary removes every billable resource, so nothing is forgotten. The typed name stops a stray keystroke from deleting everything.
4. **The API firewall admits every Azure service. What is the risk, and what is the next step?**
   Hint: any Azure tenant's service can reach the server and try the password. Mitigate with TLS, a strong password held in Key Vault, and then private networking (a private endpoint) to remove the rule.
