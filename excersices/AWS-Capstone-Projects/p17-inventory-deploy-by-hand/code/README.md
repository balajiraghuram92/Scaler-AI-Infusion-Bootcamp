# Deploy it yourself (p17): code

Nine numbered Bash scripts that take the p15 inventory app from an empty Azure subscription to a public URL, then delete it. Each script does one job. Run them in order, one at a time, and read each one before you run it.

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
