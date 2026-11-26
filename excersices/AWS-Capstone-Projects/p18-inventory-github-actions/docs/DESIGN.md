# p18: Automate it, push code and get a deployment (system design)

**Status:** designed and written, not run. Course: "Automate it: push code, get a deployment" (CI and CD, GitHub OIDC to the cloud). Cloud: Azure, per `TRIP_BUDDY_HANDOFF.md`. Workflows: [`code/.github/workflows/`](../code/.github/workflows/).
**Architecture:** the app is p15's. The platform is p17's. Read those DESIGNs first. This document covers only the pipeline and the trust between GitHub and Azure.

## 1. Problem framing

Every change to the inventory agent should reach the live URL without anyone logging in to Azure by hand. Tearing the environment down should be one deliberate action, not something that happens by accident.

**CI and CD in plain words.** Continuous integration (CI) checks each change automatically: it builds, runs tests and reports the result. Continuous delivery (CD) takes a passing build and puts it in an environment without a manual copy step. This pipeline does the CD part: build two images, push them, point the apps at them, and check the result. The offline workflow tests run on your machine with `pytest` in `code/`. No job runs them yet. Adding them as a gate is an extra phase (open question 3). Review pass: the old sentence named no place where the tests run.

Who asks: the learner, who will own the pipeline the way a team would.

## 2. Requirements

**Functional**
- F1. A push to `main` builds and deploys both images.
- F2. Azure login uses OIDC. No Azure password or client secret is stored in GitHub.
- F3. Images are tagged with the commit SHA, so every deploy traces to one commit.
- F4. A smoke test calls `GET /health` on the API after the update.
- F5. Destroy is manual (`workflow_dispatch`) and needs the typed word `destroy`. The check runs before any login.
- F6. Workflow files are checked offline by pytest: triggers, OIDC permission, secret names, the confirm input, and no GUIDs.

**Non-functional**
- N1. Deploy takes under 10 minutes from push to a passing smoke test (measure over three runs).
- N2. No long-lived Azure credential in GitHub (OIDC only).
- N3. Deploys do not overlap, and a deploy is never cancelled part way through (concurrency group).
- N4. Least permissions: the workflow asks for `contents: read` and `id-token: write`, and nothing else.
- N5. Traceability: image tag equals commit SHA. The revision in Container Apps is one deploy.
- N6. Recovery: a bad deploy is rolled back by a revert commit, or by activating the previous revision in Azure.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| Azure path with managed identity and Key Vault | Used through p17. The pipeline uses OIDC instead of a stored secret | changed |
| Offline pytest rule | Applied to the YAML files with PyYAML | reused |
| Docker image per container app | Built in the pipeline, pushed to ACR | reused |
| CI workflow | Not in Trip Buddy yet | new here |

### Course (AWS) to Azure mapping

| Course part (AWS) | Here (Azure) | Where |
|---|---|---|
| GitHub OIDC to an AWS role | GitHub OIDC to an Entra ID federated credential | `azure/login@v2`, ADR-001 |
| AWS CLI in the pipeline | Azure CLI in the pipeline | `deploy.yml` |
| Image push to ECR | Image push to ACR | `deploy.yml` |
| ECS service update | `az containerapp update --image` | `deploy.yml` |
| Load balancer health check | `curl` smoke test on `/health` | `deploy.yml` |
| Stack delete | `az group delete` after a typed confirm | `destroy.yml` |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Azure login | Client secret in GitHub | OIDC federated credential. ADR-001 | No stored password |
| D2 | Trigger | Manual deploy, or a tag | Push to `main` | Simplest path from commit to live. Gate with environments later |
| D3 | Image tag | `latest` | Commit SHA | `latest` moves, so a rollback is unclear. A SHA is one commit |
| D4 | Update method | Bicep deploy in the pipeline | `az containerapp update --image` | Only the image changes. Platform config stays as created by p17 |
| D5 | Names | Hard-coded in the YAML | Repository variables | Same workflow file for any subscription. No IDs in the file |
| D6 | Secrets in GitHub | Many secrets | Three: client, tenant, subscription IDs | These are identifiers. The app's secrets stay in Key Vault |
| D7 | Destroy | Button with no check | Typed word, checked before login, same concurrency lock | Deletion cannot be undone |
| D8 | Jobs | Several jobs | One `deploy` job | Short pipeline, easy to read line by line |

## 5. Architecture

```mermaid
sequenceDiagram
  participant You as You: git push to main
  participant GH as GitHub Actions runner
  participant Entra as Entra ID
  participant ACR as Container Registry
  participant ACA as Container Apps
  You->>GH: push to main
  GH->>GH: build api and web images (SHA tag)
  GH->>Entra: OIDC token (subject repo:OWNER/REPO:ref:refs/heads/main)
  Entra-->>GH: short-lived Azure access token
  GH->>ACR: docker push both images
  GH->>ACA: containerapp update --image (new revision)
  GH->>ACA: curl GET /health (retries for cold start)
```

**Components**
- `deploy.yml`: trigger, permissions, concurrency, six steps.
- `destroy.yml`: manual trigger, confirmation check, login, delete.
- Entra app registration with one federated credential (`main` branch).
- Role assignments: `Contributor` on the resource group, `AcrPush` on the registry.
- GitHub secrets (3) and variables (4), listed in `code/README.md`.

## 6. State and contracts

- The pipeline keeps no state. The source of truth is Azure (resource names in the variables) and git (the commit that produced each image).
- Destroy input: `confirm` (string, required). The job proceeds only if it equals `destroy`.
- Smoke test contract: `GET https://<api-fqdn>/health` returns HTTP 200 with `{"status":"ok"}`. Anything else fails the job.
- Image names: `inventory-api:<SHA>` and `inventory-web:<SHA>`.

## 7. Data and memory

None in the pipeline. Images accumulate in the registry (Basic tier, no automatic purge). Add a retention rule or delete old tags as a day-2 task.

## 8. Security and isolation

- OIDC trust is exact. The token is accepted only for the federated credential's subject, audience and issuer. A fork, another branch or another repository cannot match `repo:OWNER/REPO:ref:refs/heads/main`.
- No secret values in YAML. The test `test_no_literal_azure_ids_appear_in_the_workflow_files` fails if a GUID appears.
- Untrusted input is kept out of scripts. The confirmation text reaches the shell through an `env:` variable, not by pasting `${{ inputs.confirm }}` into the `run:` script. This prevents script injection.
- Minimal `permissions:` at the top of each file: `contents: read`, `id-token: write`.
- Actions are referenced by major version (`@v4`, `@v2`). Pinning to commit SHAs is an extra step (open question 4).
- Limit of this design: one federated credential serves both workflows, so one identity can deploy and destroy. Split them in open question 1.
- Docker build context is p15's `code/`, and its `.dockerignore` keeps `.env` out of the image.

## 9. Failure modes

| Failure | What happens | Handling | Proof |
|---|---|---|---|
| Subject does not match (renamed repo or branch) | Login fails with "no matching federated identity" | Fix the federated credential's subject | Troubleshooting table, phase 1 |
| Service principal lacks `AcrPush` | Push is denied | Add the role on the registry | Phase 4 |
| Service principal lacks `Contributor` on the group | Update is refused | Add the role on the resource group | Phase 4 |
| New image does not start | Smoke test fails, job is red | Read the revision logs. Roll back: revert the commit, or activate the previous revision | Phase 6 exercise (a) |
| Cold start longer than the retries | Smoke test fails although the app is fine | `--retry 5 --retry-delay 10 --retry-all-errors` covers about a minute. Raise it if needed | Phase 4 |
| Two pushes in quick succession | Second deploy waits for the first | Concurrency group queues, never cancels | Phase 4 (push twice) |
| Destroy with a wrong word | Step 1 fails. No Azure login happens | Check runs first | Test `test_destroy_checks_the_confirmation_before_login_and_delete`, phase 5 |
| Destroy during a deploy | Destroy waits for the deploy | Shared concurrency group | Phase 5 |
| Workflow typo in a key | Pipeline does not run as intended | Offline tests catch missing keys, not every error. Add `actionlint` as an extra | Tests in phase 3 |
| Secret echoed in logs | GitHub masks secret values in logs | Values never printed. Test blocks GUIDs in files | Phase 2 |

## 10. Evaluation plan

- Offline: 11 test cases (9 functions, two of them parametrized) in `code/tests/test_workflows.py`. Run with `pytest` before each push.
- Live: three pushes to `main`. Record duration, result, and the revision name for each. Targets: all three green, each under 10 minutes.
- Live: one destroy with a wrong word (must fail at step 1), then one with the right word on a throwaway environment (must delete).

## 11. Cost and latency budget

- Runner time: a deploy takes several minutes of hosted-runner time. Check your GitHub plan's included minutes for your repository's visibility. The cost is usually inside the included allowance for a small project.
- Azure: the pipeline makes no extra resources. Registry storage grows with each image (small).
- Latency: push to live is the build and push time, plus the revision update, plus the smoke test. Target under 10 minutes.

## 12. Open questions

1. Split the identity. A narrow app registration for deploy (update images only), and a separate one for destroy, each with its own federated credential.
2. Add GitHub environments (`production`) with required reviewers for destroy and deploy. The subject claim then becomes `repo:OWNER/REPO:environment:production`, which needs its own federated credential.
3. Add a test job (`pytest` for p15) that the deploy job needs, so a failing test blocks the deploy.
4. Pin the third-party actions to commit SHAs.
5. Move from `az containerapp update` to Bicep, so the image and the platform config change together.
6. A rollback workflow with an input for a revision name.

## 13. Four senior interview questions

1. **Why OIDC instead of a client secret in GitHub?**
   Hint: there is no long-lived credential to leak or rotate. Each run gets a token that Entra accepts only for one subject, such as one branch of one repository.
2. **What exactly does the federated credential check?**
   Hint: issuer, audience and subject. A fork, another branch or a renamed repository gets a different subject, so the login fails. Name the three checks in order.
3. **Why is destroy a separate manual workflow with a typed word, and why does it share the deploy's concurrency group?**
   Hint: deletion is irreversible, so an accidental trigger must be impossible. Sharing the lock stops a destroy from racing a deploy, which leaves a half-built environment.
4. **The smoke test passes, but /chat returns errors after the deploy. What does the pipeline miss, and what would you add?**
   Hint: `/health` checks that the process answers, not that the agent works. Add a synthetic chat call with the key and an assertion on the reply, and a rollback path. Name the cost of that extra call.
