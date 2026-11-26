# Automate it (p18): code

Two GitHub Actions workflows. `deploy.yml` redeploys the inventory agent on every push to `main`. `destroy.yml` deletes the resource group when you start it by hand and type `destroy`. Azure login uses OIDC, so no Azure password is stored in GitHub.

**Status:** written, not run.

## Important: copy the .github folder to the repo root

GitHub reads workflows only from `<repo root>/.github/workflows/`. The files here are under `code/.github/` so they are kept with this project. To run them, copy the folder:

```bash
# from the repository root
mkdir -p .github/workflows
cp excersices/AWS-Capstone-Projects/p18-inventory-github-actions/code/.github/workflows/*.yml .github/workflows/
```

The workflows build images from two other projects, using paths from the repo root:
- app code: `excersices/AWS-Capstone-Projects/p15-inventory-start-here/code`
- Dockerfiles: `excersices/AWS-Capstone-Projects/p17-inventory-deploy-by-hand/code/deploy/docker`

If you move those folders, change the `APP_CONTEXT` and `DOCKER_DIR` values at the top of `deploy.yml`.

## Setup order

1. Run p17 scripts 01 to 06 first. The apps must exist, because this pipeline updates them and does not create them.
2. Create an Entra app registration with a federated credential for the `main` branch. Subject: `repo:OWNER/REPO:ref:refs/heads/main`. Issuer: `https://token.actions.githubusercontent.com`. Audience: `api://AzureADTokenExchange`. Replace `OWNER/REPO` with your GitHub owner and repository name.
3. Give that app's service principal `Contributor` on the resource group and `AcrPush` on the registry.
4. In GitHub, add the secrets and variables below.
5. Push to `main`, or run `destroy-inventory` from the Actions tab.

## GitHub settings (names only)

| Kind | Name | Used for |
|---|---|---|
| Secret | `AZURE_CLIENT_ID` | App registration client ID (not a password) |
| Secret | `AZURE_TENANT_ID` | Entra tenant ID |
| Secret | `AZURE_SUBSCRIPTION_ID` | Subscription ID |
| Variable | `AZ_RESOURCE_GROUP` | Resource group from p17 `01-env.sh` |
| Variable | `ACR_NAME` | Registry name from p17 `01-env.sh` |
| Variable | `API_APP_NAME` | API container app name (`API_APP`) |
| Variable | `WEB_APP_NAME` | Web container app name (`WEB_APP`) |

Values are never written in any file. `tests/test_workflows.py` checks that no GUID appears in the workflow files.

## Offline tests

```bash
cd code
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

The tests parse the YAML and check the required keys. They do not call Azure or GitHub.

## What each workflow does

- `deploy.yml`: checks out the code, logs in with OIDC, builds and pushes both images tagged with the commit SHA, points each container app at its new image, and calls `GET /health`.
- `destroy.yml`: checks the typed word first, then logs in, then runs `az group delete`. A wrong word stops the run before any login.

## Review pass (26 Nov 2026, read statically, nothing run)

- `tests/test_workflows.py`: `triggers()` accepts the `on` key and the boolean `True` key that PyYAML produces. Checked by reading.
- Both workflow files were read as YAML 1.1 by hand: indentation, quoting of `${{ }}` plain scalars, `run: |` blocks, and booleans (`true`, `false`). No parse error found. Not parsed by a tool.
- The test count (11 cases from 9 functions, two parametrized) matches the file.
- No GUID appears in either workflow file.
- PHASES: phases 1 to 7 are marked (extra). The `KeyError: 'on'` troubleshooting row now says it applies only to a new test.
- Open: nothing run. `actionlint` is not run (DESIGN section 9 lists it as an extra).
