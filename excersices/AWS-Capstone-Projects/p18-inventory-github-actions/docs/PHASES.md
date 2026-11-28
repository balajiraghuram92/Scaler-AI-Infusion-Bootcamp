# p18: Automate it, build phases

Course build text: "A pipeline that redeploys the agent on every push." Trip Buddy has no pipeline (DESIGN section 3), so phases 1 to 7 are **(extra)**. Run every phase in order. The pipeline needs p17 phases 0 to 6 done first. Each stage in `docs/STAGES.md` names the phase it belongs to.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| 0. Read and copy | Read `deploy.yml` and `destroy.yml` line by line. Copy the workflow files to `<repo root>/.github/workflows/` | You can say what each `uses:` and each `run:` line does. `ls .github/workflows` at the repo root lists two files | Workflow syntax, triggers, why workflows must sit at the repo root | 1 h |
| 1. OIDC trust **(extra)** | Entra app registration, service principal, federated credential for `repo:OWNER/REPO:ref:refs/heads/main`. Roles: `Contributor` on the resource group, `AcrPush` on the registry | `az ad app federated-credential list --id <app-object-id> --query "[].subject" -o tsv` shows the subject. `az role assignment list --assignee <client-id> --resource-group $AZ_RESOURCE_GROUP -o table` lists `Contributor` and `AcrPush` at the right scopes | OIDC, federated credentials, subject claims, least privilege | 1.5 h |
| 2. Secrets and variables **(extra)** | Add the three secrets and five variables in GitHub. Names from p17's `01-env.sh` for the variables. `CAPSTONE_ROOT` is the folder, from the repo root, that holds the p15 and p17 project folders | GitHub's Actions settings list the 8 names. `CAPSTONE_ROOT` contains `p15-inventory-start-here` and `p17-inventory-deploy-by-hand` | Secrets versus variables, log masking, why the folder is a variable | 30 min |
| 3. Offline workflow tests **(extra)** | Run `pytest` in `code/` | 10 cases pass with no network (8 functions, 2 of them parametrized over two files). You can explain the `on` key that PyYAML reads as `True` | YAML 1.1 quirks, testing configuration as code, skip-when-missing | 1 h |
| 4. Deploy on push **(extra)** | Pre-flight check, paths filter, `workflow_dispatch`, build and push, two updates, smoke test of the web page, a check of the API's revision (the API is private, so `/health` is not called from GitHub), summary, diagnostics on failure. Push a change to `docs/` (no run) and a change to `p15` code (one run) | 17 cases pass. A push that changes app code gives a green `deploy-inventory` run with two HTTP 200 lines and a summary. A push that changes only docs starts no run. Push twice quickly: the second run waits for the first | CI versus CD, SHA-tagged images, paths filters, revision updates, concurrency, `if: failure()` | 1.5 h |
| 5. Destroy with a typed confirm and identity cleanup **(extra)** | Run `destroy-inventory` once with a wrong word, then once with `destroy` on a throwaway environment. Then once with `keep_entra_app` left unticked (the default) on a throwaway app registration | The wrong-word run fails at step 1, and the login step never runs. The right-word run deletes the group and prints a verification list. With `keep_entra_app` unticked, `az ad app show --id $AZURE_CLIENT_ID` finds nothing. 18 cases pass | Irreversible actions, confirmation gates, shared concurrency locks, deletion order | 1.5 h |
| 6. Day-2 operations **(extra)** | Exercises: (a) on a branch, point `WEB_APP_NAME` at a wrong app, or push a broken web image, and watch the web smoke test fail. Then revert. (b) Roll back by activating the previous revision with `az containerapp revision activate`. (c) Read a deploy's logs in the Actions tab and find the image tag | Each exercise has a short written result in your notes, with the run link | Rollback, reading pipeline logs, revisions as the unit of deploy | 2 h |
| 7. Pipeline exercises **(extra)** | (7.1) The `test` job (pytest for p15) is in `deploy.yml`. Make it fail on purpose, then pin the Actions to commit SHAs using the note at the top of `deploy.yml`. (7.2) The `production` environment is in both workflows. Create the environment with a required reviewer and the second federated credential (`code/README.md` setup 2b). (7.3) Create the chat webhook and store it as `DEPLOY_WEBHOOK_URL` (`code/README.md`, "Announcement webhook") | A deliberately failing test blocks `deploy` (keep the red run as evidence). `test_workflows.py` still passes after the edit (22 cases). The approval pause shows "Waiting for review". The announcement arrives in the channel, and a run with the secret unset shows the skip line | Job dependencies, supply-chain pinning, environments and reviewers, secrets for webhooks | 3 h |
| 8. Ship and retro | Write the retro with the measured deploy durations for three runs, and the cost check from DESIGN section 11 | The retro lists the three durations, the Actions minutes used, the registry size, the open questions you chose to do, and the four interview answers with your critique | Delivery metrics: lead time, duration, failure rate, cost per deploy | 1 h |

**Total:** about 14 hours, more if Entra ID setup needs approvals in your tenant.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Login step: "No matching federated identity record found" | The subject does not match: wrong repo name, wrong branch, or an environment subject | Compare the subject in the federated credential with `repo:OWNER/REPO:ref:refs/heads/main`. Check the repository name spelling and its letter case |
| Login step fails with a missing token | `id-token: write` is missing from `permissions:` | Check the top of the workflow file |
| Pre-flight: `Missing AZURE_CLIENT_ID` (or another name) | The secret or variable is not set, or the name is misspelled | Names must match exactly. Add it under Settings > Secrets and variables > Actions, then re-run. The log prints the name only |
| Pre-flight: `Folder not found` | `CAPSTONE_ROOT` is wrong. It must be the folder, from the repo root, that contains the p15 and p17 folders | Correct the variable, re-run |
| No run appears after a push | The change is outside the paths filter (docs, tests), or the push went to another branch | Change an app file on `main`, or use Run workflow (`workflow_dispatch`) |
| `denied: requested access to the resource is denied` on push | The service principal lacks `AcrPush` | Add `AcrPush` on the registry for that service principal |
| `containerapp update` refused with an authorization error | The service principal lacks `Contributor` on the resource group | Add `Contributor` on the resource group |
| `The API has external ingress` (API check step) | p17's API was created before the ingress fix | Fix it in p17 stage 6.2 (`az containerapp ingress enable --type internal`, check flags with `--help`, or delete and re-run p17 06). Then re-run the workflow |
| `The API revision was not Provisioned after 20 attempts` | The new API revision failed to start | Read the diagnostics revision list and the API logs. Roll back (phase 6) |
| Deploy waits at "Waiting for review" and never starts | The `production` environment has a reviewer, and nobody approved | Approve the run in the Actions tab |
| Login fails with "No matching federated identity record" only on a run with the `production` environment | The job's subject is `environment:production`, and the second federated credential is missing | Add the credential with subject `repo:OWNER/REPO:environment:production` (`code/README.md`, setup 2b) |
| `test` job fails, and `deploy` is skipped | A p15 test failed, or p15's requirements did not install | Read the test job log. Fix p15 or the test. Do not remove the `needs:` line |
| Announcement shows a warning, but the deploy is green | The webhook URL is wrong, or the channel rejected the payload | Check the URL. Teams needs a different payload (`code/README.md`, "Announcement webhook") |
| Smoke test: HTTP 503 for 5 minutes on the web page | The frontend never became healthy | Diagnostics shows the web app's last 80 log lines. Usually a start-up crash |
| Smoke test times out | Cold start longer than the attempts | Raise the attempt count in `wait_for_200` (deploy.yml) |
| `docker build` says it cannot read the Dockerfile | `DOCKER_DIR` or `APP_CONTEXT` is wrong (paths are from the repo root) | Check `CAPSTONE_ROOT`, and the folder names under it |
| Workflow does not appear in the Actions tab | The files are still under `p18 .../code/.github/` | Copy them to `<repo root>/.github/workflows/` and push |
| `destroy-inventory` is missing from "Run workflow" | `workflow_dispatch` only works from the default branch | Merge the file to `main` first |
| Test fails with `KeyError: 'on'` (only in a test you write yourself) | PyYAML reads `on` as `True` | Use the `triggers()` helper in `test_workflows.py`, which accepts both keys. The shipped tests already do |
| Destroy run fails at the check step | The typed word is not exactly `destroy` | Type the word in lowercase, with nothing else |
| Destroy: group delete fails three times | Azure still holds a resource (for example a network card) | Read the error in the log, wait a few minutes, re-run. The group delete is safe to repeat |
| Destroy identity step: `Authorization_RequestDenied` or `Insufficient privileges` | The identity lacks the Graph permission to manage app registrations | Delete the app, service principal and credential by hand (`code/README.md`, "Manual identity cleanup") |
| Setup retried and now there are two app registrations with one name | `az ad app create` made a second app. Entra allows duplicate display names | Keep the app whose client ID is in GitHub. Delete the other by its object ID, which needs no credential |
| Key Vault name cannot be reused after destroy | Key Vault keeps deleted vaults for its retention period | `az keyvault list-deleted`, then `az keyvault purge` if you need the name (verify flags with `--help`) |
| Run is refused: out of Actions minutes | A private repository on the Free plan has a monthly allowance | Fewer deploys, or a public repository (DESIGN section 11) |

## Phase gates

- Do not push app code to `main` until phase 2 is complete. A push without secrets fails at the pre-flight check, which is a useful test but a wasted run.
- Keep the destroy run for last. It removes the environment that the other phases use.
- Destroy deletes the Entra identity by default (phase 5, `keep_entra_app` unticked). Run it only after the last deploy. A deleted identity stops the next login until setup B is repeated.
