# p18: Automate it, build phases

Course build text: "A pipeline that redeploys the agent on every push." Trip Buddy has no pipeline (DESIGN section 3), so phases 1 to 7 are **(extra)**. Review pass: the old header marked only four of them. Run every phase in order. The pipeline needs p17 phases 0 to 6 done first.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| 0. Read and copy | Read `deploy.yml` and `destroy.yml` line by line. Copy the workflow files to `<repo root>/.github/workflows/` | You can say what each `uses:` and each `run:` line does. `ls .github/workflows` at the repo root lists two files | Workflow syntax, triggers, why workflows must sit at the repo root | 1 h |
| 1. OIDC trust **(extra)** | Entra app registration, service principal, federated credential for `repo:OWNER/REPO:ref:refs/heads/main`. Roles: `Contributor` on the resource group, `AcrPush` on the registry | `az ad app federated-credential list --id <app-object-id> --query "[].subject" -o tsv` shows the subject. `az role assignment list --assignee <client-id> --resource-group $RG_NAME -o table` lists `Contributor` | OIDC, federated credentials, subject claims, least privilege | 1.5 h |
| 2. Secrets and variables **(extra)** | Add the three secrets and four variables in GitHub. Names from p17's `01-env.sh` for the variables | GitHub's Actions settings list the 7 names. `pytest` (phase 3) passes, which proves no GUID is in the files | Secrets versus variables, log masking | 30 min |
| 3. Offline workflow tests **(extra)** | Run `pytest` in `code/` | 11 test cases pass with no network. You can explain the `on` key that PyYAML reads as `True` | YAML 1.1 quirks, testing configuration as code | 1 h |
| 4. Deploy on push **(extra)** | Push a commit to `main` (a small README change is enough). Watch the run | The `deploy-inventory` run is green. The smoke test prints `{"status":"ok"}`. `az containerapp revision list --name $API_APP --resource-group $AZ_RESOURCE_GROUP -o table` shows a new active revision. Push twice quickly: the second run waits for the first | CI versus CD, SHA-tagged images, revision updates, concurrency | 1 h |
| 5. Destroy with a typed confirm **(extra)** | Run `destroy-inventory` once with a wrong word, then once with `destroy` on a throwaway environment | The wrong-word run fails at step 1, and the login step never runs. The right-word run deletes the group. `az group exists --name $AZ_RESOURCE_GROUP` prints `false` | Irreversible actions, confirmation gates, shared concurrency locks | 45 min |
| 6. Day-2 operations **(extra)** | Exercises: (a) on a branch, break the `/health` route and watch the smoke test fail, then revert. (b) Roll back by activating the previous revision with `az containerapp revision activate`. (c) Read a deploy's logs in the Actions tab and find the image tag | Each exercise has a short written result in your notes, with the run link | Rollback, reading pipeline logs, revisions as the unit of deploy | 2 h |
| 7. Pipeline exercises **(extra)** | Add a `test` job (pytest for p15) that `deploy` needs. Pin the Actions to commit SHAs. Add a `production` environment with a required reviewer | A deliberately failing test blocks `deploy` (keep the red run as evidence). `test_workflows.py` still passes after the edit | Job dependencies, supply-chain pinning, environments and reviewers | 3 h |
| 8. Ship and retro | Write the retro with the measured deploy durations for three runs | The retro lists the three durations, the open questions you chose to do, and the four interview answers with your critique | Delivery metrics: lead time, duration, failure rate | 1 h |

**Total:** about 12 hours, more if Entra ID setup needs approvals in your tenant.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Login step: "No matching federated identity record found" | The subject does not match: wrong repo name, wrong branch, or an environment subject | Compare the subject in the federated credential with `repo:OWNER/REPO:ref:refs/heads/main`. Check the repository name spelling |
| Login step fails with a missing token | `id-token: write` is missing from `permissions:` | Check the top of the workflow file |
| Login step reports a missing client ID or secret | The secret name is misspelled, or it is not set | Names must match exactly: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` |
| `denied: requested access to the resource is denied` on push | The service principal lacks `AcrPush` | Add `AcrPush` on the registry for that service principal |
| `containerapp update` refused with an authorization error | The service principal lacks `Contributor` on the resource group | Add `Contributor` on the resource group |
| Smoke test returns 404 on `/health` | `API_APP_NAME` points at the wrong app, or the image is old | Check the variable value and the revision list |
| Smoke test times out | Cold start longer than the retries | Raise `--retry` or `--retry-delay` in the smoke test step |
| `docker build` says it cannot read the Dockerfile | `DOCKER_DIR` or `APP_CONTEXT` is wrong (paths are from the repo root) | Check both values at the top of `deploy.yml` |
| Workflow does not appear in the Actions tab | The files are still under `p18 .../code/.github/` | Copy them to `<repo root>/.github/workflows/` and push |
| `destroy-inventory` is missing from "Run workflow" | `workflow_dispatch` only works from the default branch | Merge the file to `main` first |
| Test fails with `KeyError: 'on'` (only in a test you write yourself) | PyYAML reads `on` as `True` | Use the `triggers()` helper in `test_workflows.py`, which accepts both keys. The shipped tests already do |
| Destroy run fails at the check step | The typed word is not exactly `destroy` | Type the word in lowercase, with nothing else |

## Phase gates

- Do not push to `main` until phase 2 is complete. A push without secrets fails at the login step, which is a useful test but a wasted run.
- Keep the destroy run for last. It removes the environment that the other phases use.
