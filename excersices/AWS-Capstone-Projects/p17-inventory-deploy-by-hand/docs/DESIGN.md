# p17: Deploy it yourself, one command at a time (system design)

**Status:** designed and written, not run. Course: "Deploy it yourself, one command at a time" (AWS CLI steps). Cloud: Azure, per [ADR-003](adr/ADR-003-azure-and-foundry-instead-of-aws-and-openai.md). Scripts: [`code/deploy/`](../code/deploy/).
**Architecture:** the app is p15's. Read [p15's DESIGN](../../p15-inventory-start-here/docs/DESIGN.md) for the components, the data model and the security rules. This document covers only how the platform is built, used, changed and removed.
**Fix pass (27 Nov 2026):** scope table added (section 0). The API is private. Script 07 uses `psql` with `PGPASSWORD`. Passwords are off the command line except one residual. Phases 9 to 12 added. Read `code/README.md` "Fix pass" for the line-level list.

## 0. Scope from the site page

Source: the course page "Deploy it yourself, one command at a time" (Project 17, Part 2 of 3). Every deliverable, check, expected output, teaching tip and experiment on that page has a row. **Covered** means a script, an ADR or a phase stage covers it. **Added** means this pass added it. **Out of scope** needs a reason.

| # | Site item | Where we cover it | Status |
|---|---|---|---|
| S1 | Laptop tools: AWS CLI v2 | Azure CLI `az`. Phase 0, script 01 | Covered (swap, ADR-003) |
| S2 | Docker Desktop running (`docker info`) | Phase 0. Script 05 | Covered |
| S3 | A bash shell (WSL or Git Bash on Windows, not PowerShell) | Phase 0 | Covered |
| S4 | session-manager-plugin for ECS Exec | Not needed. `az containerapp exec` uses no plugin (stage 9.2) | Out of scope: AWS-only plugin |
| S5 | Two accounts: an IAM admin user, not root | Phase 0: an Azure user with Contributor on the subscription, and the Key Vault officer role during setup (N5) | Covered (swap) |
| S6 | An OpenAI API key on a billed project | Claude Haiku deployment on Azure AI Foundry (`AZURE_API_KEY`), as p15 uses it | Covered (swap, ADR-003) |
| S7 | Budget alert: $10 a month, email at 80% | Phase 0, stage 0.1 | Covered |
| S8 | Teaching tip: create the budget before anything else | Phase 0 | Covered |
| S9 | The plan at a glance: five phases (prepare, pack, build, open up, close) | Phase order 0 to 12 in `docs/PHASES.md` | Covered |
| S10 | Step 5 does the heavy lifting, about 7 minutes | Scripts 02 to 06, one job each (ADR-001). Time budget N1 | Covered (swap, ADR-001) |
| S11 | Teaching tip: walk the architecture while the build runs | "Running this as a class" in `docs/PHASES.md` | Added |
| S12 | One-time setup: `aws configure` with four answers | `az login` and `az account set` (phase 0, stage 0.1) | Covered |
| S13 | Service-linked roles for ECS and the load balancer | Not needed. Resource providers are registered in script 02 | Covered (swap) |
| S14 | The variables block, run at the start of every session | `01-env.sh` names. Reminder in phase 1 | Covered |
| S15 | VERSION: lowercase, digits and dashes, at most 12 characters | `IMAGE_TAG` in `01-env.sh`, stage 1.1 | Covered |
| S16 | API_KEY: one key, chosen once, shared by both apps | Script 03 generates `inventory-api-key` once. Script 06 shares it (stage 6.3) | Covered (generated, not chosen) |
| S17 | Keep the OpenAI key out of shell history (`read -rs`) | Phase 0. The same trick works for `AZURE_API_KEY` | Covered |
| S18 | Step 1: check who you are logged in as | Phase 0 done-when (`az account show`), stage 0.1 | Covered |
| S19 | Step 2: create the image repositories, safe to re-run | Script 02 creates the Basic registry. Re-run is safe (DESIGN section 9, not verified) | Covered (one registry) |
| S20 | Step 3: log in, build with `linux/amd64`, push both images | Script 05, stage 5.2 | Covered |
| S21 | Reading an image name piece by piece | Stage 5.2 concepts | Added |
| S22 | Step 4: secrets in a managed store, encrypted, overwritten to rotate | Key Vault, script 03 | Covered (swap) |
| S23 | Rotating a secret: the same command with a new value, then a restart | Phase 10, stage 10.2 | Added |
| S24 | Step 5: one command builds about 35 resources in dependency order | Scripts 02 to 06, one job each (ADR-001) | Covered (swap) |
| S25 | Network: VPC, subnets, route table, security groups | The Container Apps environment manages its network. No VNet here. Design row and stage for private networking | Added (design only, phase 12) |
| S26 | Disk: EFS file system and access point | PostgreSQL Flexible Server holds the data (p15 ADR-001, ADR-003) | Covered (swap) |
| S27 | Front door: load balancer, target group, listener | Container Apps ingress on the web app (script 06) | Covered (swap) |
| S28 | The backend accepts traffic only from the frontend | API on internal ingress (script 06, ADR-004) | Added this pass |
| S29 | Watch the change set and stack events while it builds | Azure: `az containerapp show` and the quick reference (`docs/PHASES.md`) | Covered (replaced) |
| S30 | Disable rollback, so the failed resources stay for reading | Not applicable: each script stops at the failed command. Troubleshooting in phase 11 | Covered (swap) |
| S31 | Step 6: desired and running counts for both services | Phase 6 done-when, quick reference | Covered |
| S32 | Step 6: the backend start-up log (tables created, server running) | `az containerapp logs show` (phase 11, quick reference) | Covered |
| S33 | Step 7: read the backend's internal address; it does not resolve from your laptop | `az containerapp show ... ingress.fqdn` and the check in stage 6.2 | Covered (swap: no stack outputs) |
| S34 | Step 8: ECS Exec into the frontend, call `/health` and `/chat` from inside | Phase 9, stage 9.2: `az containerapp exec` on the web app | Added this pass (untested) |
| S35 | Step 8 troubleshooting: plugin missing, exec not connected yet | Phase 11 symptoms table | Added |
| S36 | Step 9: open the public URL (the course says `http`) | Script 06 echo. Azure gives `https` by default (ADR-003) | Covered |
| S37 | Five-minute test: lookup, reorder questions, the tool-skip question | Phase 9, stage 9.2. Uses p15's fixture rows `SKU001` and `SKU002`, which hold the same numbers as the site's table | Added this pass |
| S38 | The first page load can take about a minute; a 503 is normal | Phase 11 symptoms (cold start rows) | Covered |
| S39 | Experiment: change stock, restart, see the change survive | Phase 9, stage 9.3. Uses a `psql` movement, because p15 has no write endpoint (ADR-002 in p15) | Added this pass |
| S40 | Step 10: pause by setting the desired count to 0, resume backend first | Phase 10, stage 10.1: stop PostgreSQL, because the apps already scale to zero | Covered (different mechanism, ADR-003) |
| S41 | Pausing still bills the load balancer and DNS | Cost note in section 11, stage 10.1 | Covered |
| S42 | ECS does not wake by itself; Azure does | Stage 10.1 note | Covered |
| S43 | Step 11: delete the stack and wait for the deletion | Script 99 (typed name), stage 8.2 | Covered (swap) |
| S44 | Step 11: what gets deleted, and what stays | Phase 8, stage 8.3 | Covered |
| S45 | Update a frontend-only change: build, push, force a new deployment | Phase 10, stage 10.2 (`az containerapp update --image`) | Added this pass |
| S46 | Update a backend-only change (the database is kept) | Phase 10, stage 10.2 | Added this pass |
| S47 | Change a setting (model, CPU, memory) by re-running the deploy step | Script 06 update branch sets the model settings. CPU and memory in stage 10.2 | Covered (script updated) |
| S48 | A whole new version beside the old one, then delete the old one | Phase 10, stage 10.2 | Added this pass |
| S49 | Same-tag limitation: the Part 3 fix is git-SHA tags | Out of scope: p18 (automate with GitHub Actions) covers it | Out of scope: p18 |
| S50 | Full cleanup: delete every version's stack | Stage 8.2 (one resource group per version) | Covered |
| S51 | Full cleanup: delete the shared images and secrets | Stage 8.2: the group removes the registry and vault. Purge is a separate step | Covered (swap) |
| S52 | Prove nothing is left: the empty-output checks | Stage 8.3 | Added this pass |
| S53 | What legitimately remains (service roles, the IAM user) | Stage 8.3 note: resource providers stay and are free | Covered (swap) |
| S54 | Deactivate a course-only access key | Stage 8.3: `az logout`, and remove the course-only account | Covered |
| S55 | Check billing the next day | Stage 8.3, phase 8 done-when | Covered |
| S56 | Four-question troubleshooting method | Phase 11, stage 11.1 (Azure equivalents) | Added this pass |
| S57 | Symptoms table (about 25 rows) | Troubleshooting table in `docs/PHASES.md` (rows added this pass) | Covered |
| S58 | Quick reference: list, outputs, logs, status, pause, redeploy, delete | Quick reference in `docs/PHASES.md` | Added this pass |
| S59 | Two-hour class plan with timings | "Running this as a class" in `docs/PHASES.md` | Added this pass |
| S60 | Day-before checklist (deploy and delete once, accounts, WSL, a pre-pulled image) | "Running this as a class" in `docs/PHASES.md` | Added this pass |
| S61 | Teaching tip: every learner shows the empty verification output | Stage 8.3 | Added this pass |

**Counts:** 61 site items. 41 covered, 18 added, 2 out of scope (S4 an AWS-only plugin, S49 belongs to p18).

## 1. Problem framing

The course has you create an AWS account's resources one command at a time, so you see each part of the platform before you automate it. The learner's version does the same on Azure: eight numbered scripts (01 to 07, and 99), each with one job, that take an empty subscription to a public chat URL and back to empty. Phases 9 to 12 then cover the checks, the day-2 work (pause, update, troubleshoot) and the private networking design, which are commands and not scripts.

A good result: you can say what each resource is for, which identity can read which secret, where the logs are, and why the API has no public address. The restart test proves the data lives in PostgreSQL. Teardown removes everything in one command, and you can prove it.

Who asks: the learner, before p18 automates the same steps.

## 2. Requirements

**Functional**
- F1. One script per job. Scripts run in order, and each one can be checked on its own.
- F2. Create: resource group, container registry, Key Vault with secrets, PostgreSQL server and database, Log Analytics, Container Apps environment, two container apps, one managed identity.
- F3. Build and push two images from p15's code. Do not copy the app into this project.
- F4. No secret value in any file. Secrets are read from Key Vault by the apps.
- F5. The restart test proves a row survives a revision restart.
- F6. Teardown deletes the resource group after the user types its name, and phase 8 proves nothing is left.
- F7. A troubleshooting method and table cover the failures you will likely hit.
- F8. The API has no public address. Only the web app can call it (S28).
- F9. The app can be paused and resumed without losing data (phase 10).
- F10. A change to the code, the settings or the secrets can be rolled out without a rebuild of the whole platform, and a second version can run beside the first (phase 10).
- F11. The five-minute check uses p15's fictional seed, and it checks the answers and the tools used (phase 9).

**Non-functional**
- N1. Time from an empty subscription to a working URL: about 40 minutes. The PostgreSQL server takes most of it. Measure yours.
- N2. Cost while running: about US$15 to US$20 a month if left up, mostly PostgreSQL. Teardown stops all of it. Verify on the day.
- N3. Safety: placeholders fail fast. Teardown needs typed confirmation. Scripts are idempotent only where noted.
- N4. Reproducibility: every name is in `01-env.sh`. Another person can run the same steps with their own names.
- N5. Least privilege: one identity, two roles (`AcrPull`, `Key Vault Secrets User`). Your user holds the secrets officer role during setup only (you may remove it afterwards).
- N6. No password on a command line, except the one residual in script 03 (ADR-002).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| Azure path: Container Apps, PostgreSQL Flexible Server, Key Vault, managed identity | Built step by step with Azure CLI | reused (plan), now scripted |
| Key Vault secrets for keys | Same secrets approach, with secret references in Container Apps | reused |
| Log Analytics | Container logs | new here |
| Docker images | Two images, one per container app | reused pattern |
| Bicep or `azd` (Trip Buddy plan) | Not used here. See ADR-001 | not reused yet |

### Course (AWS) to Azure mapping

| Course part (AWS) | Here (Azure) | Script or phase |
|---|---|---|
| AWS CLI | Azure CLI (`az`) | all |
| ECR | Azure Container Registry (Basic, admin off) | 02 |
| Parameter Store (SecureString) | Key Vault (RBAC) with four secrets | 03 |
| EFS with a SQLite file | PostgreSQL Flexible Server (B1ms). p15 ADR-001 | 03 |
| ECS Fargate | Container Apps environment (Consumption) and two apps | 04, 06 |
| Cloud Map private name | Internal ingress FQDN of the api | 06 |
| ALB | Container Apps ingress on the web app | 06 |
| IAM task role | User-assigned managed identity with `AcrPull` and `Key Vault Secrets User` | 06 |
| CloudWatch Logs | Log Analytics workspace, 30-day retention | 04 |
| Stack outputs | `az ... show --query` | phases 6 to 10 |
| ECS Exec | `az containerapp exec` | phase 9 |
| Stack delete | Resource group delete | 99 |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | How to build the platform | Bicep, `azd`, portal clicks | Numbered Azure CLI scripts | You see each command and its order. ADR-001 |
| D2 | Where secrets live | Environment values in the script, or secret values in Container Apps | Key Vault, read by reference through a managed identity | Values never sit in files, shell history or app config. ADR-002 |
| D3 | Image build | `az acr build` (cloud build) | Local `docker build` with `--platform linux/amd64` | Matches the course. Needs Docker on your machine. `az acr build` is a one-line swap |
| D4 | Registry tier and access | Premium with private endpoints | Basic, admin user disabled, pull by managed identity | Enough for a demo. Admin credentials would be a second secret to protect |
| D5 | Database size and access | Larger SKU with private networking | Burstable B1ms, public endpoint, TLS, firewall rules | Cheapest working option. Private networking is phase 12 (design only). p15 D10 |
| D6 | App scale | Always on | Scale to zero, max one replica | Idle cost is near zero. The first request after idle is slow. Measured in script 07 |
| D7 | Restart proof | Trust the platform | A marker row, a revision restart, a read-back with `psql` | Proves the durability claim with one command. ADR-004 |
| D8 | Teardown | Delete individual resources | Delete the resource group | One boundary holds everything, so nothing is left billing. Phase 8 proves it |
| D9 | API exposure | External ingress with the API key as the only protection | Internal ingress. Only the web app in the environment can call it | The course keeps the backend private. ADR-004 |
| D10 | Pause | Delete the environment, or scale to zero only | Stop PostgreSQL. The apps already scale to zero | PostgreSQL is the main cost. Resume is one command. Phase 10 |
| D11 | Cloud and model | Course's AWS and OpenAI | Azure and Claude Haiku on Foundry | The learner's stack and the p15 app. ADR-003 |

## 5. Architecture

```mermaid
flowchart TB
  subgraph local[Your machine]
    scripts[code/deploy/*.sh]
    docker[Docker build from p15 code/]
    psql[psql: restart test only]
  end
  subgraph rg[Resource group]
    acr[Container Registry: images]
    kv[Key Vault: secrets]
    pg[(PostgreSQL Flexible Server)]
    la[Log Analytics]
    subgraph env[Container Apps environment]
      web[web container app: public ingress]
      api[api container app: internal ingress only]
    end
    id[Managed identity: AcrPull, Key Vault Secrets User]
  end
  internet((Internet)) --> web
  web -- internal HTTPS --> api
  scripts --> rg
  docker --> acr
  id -. pulls images .-> acr
  id -. reads secrets .-> kv
  api --> pg
  psql --> pg
  env -. logs .-> la
```

**Components:** the eight scripts, two Dockerfiles, and the resources they create. The table in section 6 lists the resources and the script that creates each one. The api has no route from the internet (S28, ADR-004).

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
| `api` (internal) and `web` (public) container apps | 06 | `API_APP`, `WEB_APP` |

## 7. Data and memory

- Data: the `products`, `stock_movements` and `chat_log` tables, created by the seed (stage 9.1), not by the API (p15 section 7, changed 27 Nov). Script 09 then creates the two logins and their grants. Stock on hand is the sum of `stock_movements.qty_change` (p15 `models.py`). Nothing is stored on the container's disk.
- Secrets: six Key Vault secrets. `database-url` (the api's URL, login `inventory_app`), `azure-api-key`, `inventory-api-key`, `pg-admin-password` (the admin), and `inventory-app-db-password` and `inventory-retention-db-password` (the two least-privilege logins, script 03).
- Seed: p15's fictional CSV (`tests/fixtures/inventory_seed.csv`, 3 SKUs `SKU001` to `SKU003`), loaded by hand in phase 9 with the admin login. Nothing is copied into this project.
- Memory: none. No change to p15.

## 8. Security and isolation

- Secret values are never in a file. Scripts 03 and 06 read them from your shell or Key Vault only.
- Script 03 writes each value to Key Vault through a 600-mode temporary file (`--file`), not the command line. The one residual is `--admin-password` on the PostgreSQL server create, which the Azure CLI accepts only as a flag (ADR-002, DESIGN section 12 item 7).
- Container Apps reference Key Vault secrets with `keyvaultref:` and the managed identity. The app's revision stores the reference, not the value.
- The managed identity has two roles and no others. Your own user has the Key Vault secrets officer role during setup. Remove it after setup if you want the least privilege.
- The registry has the admin user disabled. Images are pulled with `AcrPull` through the identity.
- The api has internal ingress (ADR-004). The internet cannot reach it. The web app is the only caller, and it is protected by the same API key.
- The database requires TLS (`sslmode=require`). The firewall admits your IP and the Azure-services rule. That rule is the known weakness (p15 D10, phase 12).
- The restart test passes the database password to `psql` through `PGPASSWORD`. It never appears in an argument list.
- The API key used by the UI is generated by script 03 and printed nowhere.
- The app has no write tool (p15 ADR-002). The API key travels in the `X-API-Key` header (p15 ADR-004), and script 06 passes it to the web app as a secret reference.
- Least privilege (decided 28 Nov 2026, reference default; learner may change): the api connects as `inventory_app`. Script 03 builds `database-url` with that login and its own Key Vault password. Script 09 creates `inventory_app` and `inventory_retention` from p15's `scripts/least_privilege.sql`, read through `APP_CODE_DIR`. The admin login is used only by the seed, script 07 and script 09. Passwords reach `psql` on stdin, never on the command line.
- Day-2 secret rotation (script 10, stage 10.3). `inventory-api-key` is generated with `openssl rand -hex 32` and never printed. `azure-api-key` comes from `AZURE_API_KEY_NEW` in your shell. Both are written as a new Key Vault version through the same 600-mode temporary file as script 03. The old version is disabled only after every app that reads the secret reports Healthy and Running.
- Rotation scope: the api and the web app both read `inventory-api-key`, so script 10 restarts both in one run. There is a short window between the two restarts when one app holds the old key, and the chat shows HTTP 401 (p15 answers a wrong key that way). Do it in a quiet period. `database-url` is not rotated by script 10 (open item 9).

## 9. Failure modes

| Failure | What happens | Handling | Proof |
|---|---|---|---|
| A `REPLACE-ME` value was not edited | The script stops before touching Azure | `require_set` checks every name | Phase 1 "done when" |
| `APP_CODE_DIR` points nowhere | Script 05 stops before the build | The check in 05 names the variable | Stage 1.2, phase 5 |
| Key Vault write refused just after creation | Role not yet applied | `kv_set` retries six times with 20 s waits. The Key Vault error is shown on each attempt | Phase 3 |
| Name already taken (registry, vault, server) | Azure refuses the create | Change the name in `01-env.sh` | Troubleshooting table |
| Region has no PostgreSQL capacity | Server create fails | Pick another region | Troubleshooting table |
| Image built for Apple Silicon | `exec format error` on the cloud | `--platform linux/amd64` in script 05 | Phase 5 |
| Key Vault reference fails at revision start | Identity roles not yet applied | Script waits 60 s. Re-run 06 if needed | Phase 6 |
| The api was created before the fix pass (external ingress) | Script 06 stops before the update, so the api keeps its public address until fixed | Fix step: `az containerapp ingress enable --type internal --target-port 8000` (flags to check with `--help`), or delete the api and re-run 06. Script 07 also refuses to run while ingress is external | Stage 6.2 |
| Same image tag redeployed (for example `v1` again) | No template change, so Container Apps keeps the old revision | Both update branches of 06 pass `--revision-suffix`, which forces a new revision | Stage 6.2, stage 10.2 |
| Restart reported but no new replica started | The revision looks Healthy while the old replica still serves | Script 07 compares replica names before and after the restart and fails if they match | Stage 7.2 |
| Marker row written twice, or lost | Duplicate insert, or data not in PostgreSQL | Script 07 requires exactly one movement row and one product row | Stage 7.2 |
| Rotation: new version written, one app restart fails | That app keeps its old value; the old version is still enabled | Script 10 stops before disabling the old version. Fix the app's revision, then run 10 again | Stage 10.3 |
| Your IP changed | Scripts 03 and 07 cannot reach the database | Add a firewall rule for the new IP | Phase 7 |
| `psql` not installed | Script 07 stops before any change | The check at the top of 07 names the install command | Stage 7.1 |
| The API revision is not Healthy in two minutes | Script 07 prints FAIL and exits 1 | Read the system and console logs (phase 11) | Script 07 |
| `min-replicas` left at 1 after a failed test | The api keeps running and bills | The exit trap in 07 sets it back to 0 | Stage 7.1 |
| API restarted but the row is gone | Data was not in PostgreSQL | Would be a real bug: check the database URL | Script 07 prints FAIL |
| The API key is rotated on one app only | The web app's calls to the api get HTTP 401 (the chat fails) | Run script 10 with `inventory-api-key`. It restarts both apps. Do not restart only one by hand (ADR-002) | Stage 10.3 |
| PostgreSQL stopped (phase 10 pause) | The chat answers with a server error | Resume with `az postgres flexible-server start` | Stage 10.1 |
| Teardown run by mistake | Everything in the group is deleted | Typed name required. Nothing deleted otherwise | Phase 8 |
| A script fails halfway | Some resources exist | Read the error, fix it, re-run. Scripts 02, 04 and 06 are safe to re-run (06's role re-run is not verified). Script 03 is not (see its header) | Phase 3 |

## 10. Evaluation plan

No model is trained, so there is no eval set. The checks are:
- The "done when" command for each phase (in `docs/PHASES.md`).
- Script 07 prints PASS.
- Phase 9: the five-minute check. Against p15's fixture: `SKU001` shows 100 units on hand against a reorder point of 90, so no reorder is needed (about 1 day to go). `SKU002` shows 40 on hand against a reorder point of 55, so a reorder of 55 units is needed. The reply's `tools_called` names the stock tools it used. The reply text itself is the model's, so judge it by these numbers, not by exact wording.
- Phase 9 (stage 9.3): after a `psql` movement of +36 on `SKU002` and a restart, the answer shows 76 units on hand, so no reorder is needed.
- The Cost Management view shows the expected daily spend after one day.

## 11. Cost and latency budget

- Setup cost: almost nothing beyond the PostgreSQL server, which bills while it runs.
- Monthly cost while left running (estimate, verify): PostgreSQL B1ms about US$12.41 before storage and backup (pricing page, 23 Nov 2026), registry Basic, Log Analytics for a little ingestion, Container Apps inside the free grant at low traffic, Key Vault per operation.
- Paused (phase 10, PostgreSQL stopped): the database compute stops. Storage and backup still bill. The apps are idle, and they scale to zero.
- Teardown ends all charges. Check with `az group exists`.
- Latency: the first request after idle waits for a cold start. Budget 30 s. Script 07 measures it through the wait loop.

## 12. Open questions

1. Replace the nine scripts with Bicep or `azd` once you understand every resource (the Trip Buddy plan). Keep the scripts as the reference.
2. Private networking (phase 12, design only): a VNet-integrated environment, PostgreSQL on private access, and removal of the Azure-services firewall rule. No reference code.
3. Move the `az acr build` option into the scripts if Docker on your machine becomes a blocker.
4. Application Insights next to Log Analytics, for traces.
5. **Decided 28 Nov 2026: reference default; learner may change.** The api's `database-url` uses the least-privilege login `inventory_app` (section 8). Script 09 creates the roles after the seed. **Still open:** script 07 uses the admin login on purpose, because the app role cannot write `stock_movements`. A marker write as the app role would need the API, not `psql`.
6. **Decided 28 Nov 2026: reference default; learner may change.** Seed: phase 9, stage 9.1 loads p15's CSV by hand with the admin login (`SEED_DATABASE_URL`, built from `pg-admin-password`). Script 09 runs after it. **Still open:** script 07 (phase 7) needs the tables, so it stops with a message until the seed has run. The phase order puts the seed after 07; moving the seed before 07 is a learner decision.
7. Residual: `--admin-password` on the server create (script 03). The reference notes say the Azure CLI accepts this password only as a flag, with no file or stdin option (not re-checked with `az --help` in this pass). While `az` runs, the value is visible in the process list to other users on the same machine. Script 03 reads it from Key Vault and never echoes it. Mitigations until the fix: (a) run script 03 only on a machine you alone use; (b) do not type the value into a command yourself, because the script reads it from Key Vault; if you run any `az` command that carries it by hand, turn shell history off first (bash: `set +o history`; zsh: start the line with a space, with `HIST_IGNORE_SPACE` set); (c) the password lives only as long as the server, and script 99 deletes the server when the project ends; (d) script 10 does not rotate it. A manual change with `az postgres flexible-server update --admin-password` has the same residual (`code/README.md` item 8). Fix with Entra-only authentication, or the ARM API with a body file (ADR-002).
8. The restart test's revision check is a proxy (ADR-004). Since the 27 Nov pass it also compares replica names before and after the restart, and it requires exactly one marker row. The read-back is still the proof of data, and no check runs inside the api.
9. `database-url` is not rotated by script 10. Its password is now `inventory-app-db-password` (decided 28 Nov, was the admin password). Rotating it needs `ALTER ROLE inventory_app PASSWORD` run as the admin, then `kv_set database-url` with the new URL, then a restart of the api. Stage 10.3 has the steps. Not scripted.
10. Rotation window: `inventory-api-key` changes in two restarts. Zero-downtime rotation would need the api to accept old and new keys for a short time. Not built.

## 13. Four senior interview questions

1. **Why does the restart test exist, when the platform already restarts containers?**
   Hint: a restart proves nothing about data. It shows the container is stateless, and the row being there proves the state is in PostgreSQL. Test the claim, not the platform.
2. **Why a managed identity with `AcrPull` and `Key Vault Secrets User` instead of a registry password and a connection string?**
   Hint: no long-lived secret to rotate or leak, and each role is one permission. Say what you would lose if the identity were deleted (the apps stop starting until you re-create it).
3. **Why is the teardown script a resource-group delete, and why does it ask for the name?**
   Hint: one boundary removes every billable resource, so nothing is forgotten. The typed name stops a stray keystroke from deleting everything.
4. **The API firewall admits every Azure service. What is the risk, and what is the next step?**
   Hint: any Azure tenant's service can reach the server and try the password. Mitigate with TLS, a strong password held in Key Vault, and then private networking (a private endpoint) to remove the rule.
