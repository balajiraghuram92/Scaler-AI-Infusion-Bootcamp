# Deploy it yourself (p17): code

Eight numbered Bash scripts (01 to 07, and 99) that take the p15 inventory app from an empty Azure subscription to a public URL, then delete it. Each script does one job. Run them in order, one at a time, and read each one before you run it.

**Status:** written, not run. Nothing here has been executed.

## What you need first

- Azure CLI, logged in with `az login`, and the subscription you want.
- Docker Desktop (or Docker Engine) running. Script 05 uses it.
- `openssl` (for random secrets) and `curl`. Both come with macOS and WSL.
- The three shell variables for the LLM. Export them in your shell. Never write them into a file:
  `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`.
- A budget alert in Cost Management, set before you create anything billable (phase 0 in `docs/PHASES.md`).

## The scripts, in order

| Script | Job |
|---|---|
| `01-env.sh` | Names and placeholders. Edit every `REPLACE-ME` value. Sourced by the other scripts |
| `02-resource-group-and-registry.sh` | Resource providers, resource group, Container Registry (Basic) |
| `03-postgres.sh` | Key Vault with secrets, then PostgreSQL Flexible Server and its database |
| `04-container-apps-env.sh` | Log Analytics workspace and the Container Apps environment |
| `05-build-and-push.sh` | Build the api and web images from p15's code and push them to the registry |
| `06-deploy-apps.sh` | Managed identity with two roles, then the api and web container apps |
| `07-restart-test.sh` | Write a marker row, restart the api, read the row back. Prints PASS or FAIL |
| `99-teardown.sh` | Delete the resource group after you type its name |

`docker/Dockerfile.api` and `docker/Dockerfile.web` are used by script 05. Their build context is p15's `code/` folder. This project does not copy the app.

## Run it

```bash
cd excersices/AWS-Capstone-Projects/p17-inventory-deploy-by-hand
# 1. edit code/deploy/01-env.sh (replace every REPLACE-ME value)
bash code/deploy/02-resource-group-and-registry.sh
bash code/deploy/03-postgres.sh
bash code/deploy/04-container-apps-env.sh
bash code/deploy/05-build-and-push.sh
bash code/deploy/06-deploy-apps.sh
bash code/deploy/07-restart-test.sh
bash code/deploy/99-teardown.sh          # when you are finished
```

Each script checks the placeholders first (`require_set`) and stops with a message if one is left.

## Names and secrets

Names are in `01-env.sh`. Secret values never are. Key Vault holds `database-url`, `azure-api-key`, `inventory-api-key` and `pg-admin-password`. Container Apps read them through a managed identity. The troubleshooting table is in `docs/PHASES.md`.

## Files

- `.env.example`: a reminder of the shell variable names. It is not read by any script.
- `requirements.txt`: no Python packages. The tools are Azure CLI, Docker and `openssl`.

## Review pass (26 Nov 2026, read statically, nothing run)

- "Nine scripts" corrected to eight in this README, DESIGN and ADR-001. The folder has eight numbered scripts. The nine count came from the nine phases, and phase 0 is not scripted.
- PHASES: phase names now carry their file names. Phase 8 is `99-teardown.sh`.
- ADR-002: only script 03 writes secret values to Key Vault. Script 06 refers to them.
- DESIGN section 8 and open items 5 and 6 added: the app uses the PostgreSQL admin login, and no script seeds Azure.
- `docker/Dockerfile.web`: the comment said the image has no database code. `COPY app/` copies it, though the UI never imports it. Comment corrected.
- Open: nothing run. The Azure CLI calls are read-checked only. Script 06 re-run safety for the role assignments is not verified.
