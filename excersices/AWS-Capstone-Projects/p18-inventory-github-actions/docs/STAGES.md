# p18 Automate it: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep the answer keys hidden until the learner has answered.

- Learner folder: `excersices/Capstone-Practice/p18-inventory-github-actions/`. Mirror the reference layout inside it: `code/.github/workflows/`, `code/tests/`, `code/requirements.txt`. All "Files" paths are relative to the learner folder.
- Reference: `excersices/AWS-Capstone-Projects/p18-inventory-github-actions/code/`. All "Reference" paths and line numbers are relative to that folder. The reference was never run, so it can be wrong. Read the "Known reference issues" line of each stage before the learner runs anything.
- The workflows build images from p15 (app) and p17 (Dockerfiles), and update the apps that p17 created. Read p17's `docs/STAGES.md` first, and finish p17 phases 0 to 6 before phase 4 here.
- The reference workflows use paths from the repo root (`deploy.yml:22-23`). The learner's copy must point at the learner's own folders, or the reference paths must be kept in a repo that has the same layout.

**Cost rule (read before every stage).**
- Azure: the resources built by p17 bill while they exist (PostgreSQL B1ms is the largest cost, DESIGN section 11 of p17). A push to `main` updates live apps. Each session that touches Azure ends with teardown.
- Teardown: the right-word run of `destroy-inventory` (phase 5, on a throwaway environment only), or `bash code/deploy/99-teardown.sh` from the p17 folder. Stopping means teardown. The next session starts again from p17 scripts 01 to 06, which costs about 40 minutes each time. That is the price of not leaving resources running.
- GitHub: hosted runner minutes. Check the plan's included minutes for the repository's visibility (DESIGN section 11).
- Read-only and offline stages change nothing in Azure. End those with a check that the group state is what you expect (`az group exists --name "$AZ_RESOURCE_GROUP"`).

## Module warm-up (once, before Phase 1)

1. Why is a client secret in GitHub worse than OIDC for this pipeline?
2. What three values does a federated credential compare, and what happens when one differs?
3. Why does `destroy.yml` pass the typed word through `env:` and not into the `run:` script?
4. Why does `tests/test_workflows.py` accept both `"on"` and `True` as the trigger key?

<details><summary>Answer key (tutor only)</summary>

1. A client secret is long-lived, must be rotated by hand, and works from anywhere it is read (`docs/adr/ADR-001-oidc-over-client-secret.md:17`). OIDC issues a short-lived token per run.
2. Issuer, audience and subject. A different branch, repository or environment gives a different subject, so the login fails. The error names no subject (ADR-001 line 24).
3. Pasting `${{ inputs.confirm }}` into a shell script lets the typed text run as shell code. Through `env:`, the text is only data (`destroy.yml:27-28`, DESIGN section 8).
4. YAML 1.1 reads the bare key `on` as the boolean `True`. GitHub reads it as text. `triggers()` at `tests/test_workflows.py:24-25` handles both.

</details>

## Phase 0: Read and copy

Delivers: you can say what each `uses:` and `run:` line does, and the workflow files sit at the repo root. Done when: you can explain each line, and `ls .github/workflows` at the repo root lists two files.

### Stage 0.1: Read deploy.yml line by line

**Goal:** the learner can explain every block of `deploy.yml`.

**Files the learner creates or edits:** none. The learner keeps notes.

**Reference:** `code/.github/workflows/deploy.yml:1-64`. Blocks: trigger 5-7, permissions 9-11, concurrency 13-15, env 17-23, job 25-28, checkout 30-31, login 33-38, build and push 40-51, update api 53-56, update web 58-59, smoke test 61-64.

**Concepts to look up:** `on: push: branches`, top-level `permissions`, `id-token: write`, `concurrency.group`, `cancel-in-progress`, `env:`, `${{ vars.NAME }}`, `${{ secrets.NAME }}`, `uses:` versus `run:`, `$GITHUB_SHA`, `$GITHUB_ENV`, `timeout-minutes`.

**Concept questions before coding:**
1. What does `permissions: contents: read` stop the job from doing?
2. What is the difference between `uses:` and `run:`?

<details><summary>Answer key (tutor only)</summary>

1. Writing to the repository. The job can read code and must request `id-token: write` to log in with OIDC (`deploy.yml:9-11`).
2. `uses:` runs a published action (`actions/checkout@v4`, `azure/login@v2`). `run:` runs shell commands on the runner.

</details>

**Pseudocode:**
1. Walk the file top to bottom in the blocks listed above.
2. For each block, write one sentence on what it does and why it is there.
3. Name the two `uses:` lines and what each one does.
4. Explain why the build step writes `API_IMAGE` into `GITHUB_ENV` (`deploy.yml:50-51`).

**Learner writes:** notes only. One sentence per block.

**Review checklist (tutor):**
1. The learner names all 12 blocks in order.
2. The learner says `concurrency` never cancels a running deploy (`cancel-in-progress: false`, line 15).
3. The learner explains the tag is `$GITHUB_SHA` (line 44).
4. The learner says where the Azure values come from (secrets and variables), and that none is a password.

**Common mistakes:**
- Taking `${{ }}` for shell. It is replaced by GitHub before the shell runs.
- Thinking `cancel-in-progress: false` means no concurrency. The queue still exists; the running job is not cancelled.
- Missing `id-token: write` in a copied file. Point at `deploy.yml:11`.

**Verify:** the learner answers the two concept questions without help. No command is run. Teardown: nothing changed in Azure. Confirm with `az group exists --name "$AZ_RESOURCE_GROUP"` only if you need to know its state.

**Known reference issues:** `deploy.yml:50-51` writes two values to `GITHUB_ENV` that no later step reads. It is harmless, but a reviewer will ask.

**Recall questions after the stage:**
1. Why is `id-token: write` needed? Must say: the job asks GitHub for an OIDC token.
2. What is `$GITHUB_SHA` used for? Must say: the image tag, so each deploy traces to one commit.
3. What does `concurrency` protect? Must say: two deploys never run at once and a running deploy is never cut off.

<details><summary>Answer points (tutor only)</summary>

1. Login through OIDC.
2. Traceability from the image to the commit (DESIGN N5).
3. The shared lock with a queue, no cancellation.

</details>

**Done when:** the learner explains all 12 blocks.

### Stage 0.2: Read destroy.yml and copy the folder

**Goal:** the workflows are in `<repo root>/.github/workflows/`, and the learner can say what `destroy.yml` does before any login.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` and `destroy.yml` (copies, not edits).

**Reference:** `code/.github/workflows/destroy.yml:1-45` (triggers 5-11, permissions 13-15, concurrency 17-19, check step 26-33, login 35-40, delete 42-45). `code/README.md:7-21` (the copy command and the path note).

**Concepts to look up:** `workflow_dispatch`, `inputs:` with `required` and `type`, `::error::` annotations, `az group delete --yes`, `mkdir -p`, `cp`.

**Concept questions before coding:**
1. Why must the workflow files be at the repo root?
2. Why is the destroy workflow manual?

<details><summary>Answer key (tutor only)</summary>

1. GitHub reads workflows only from `<repo root>/.github/workflows/` (`code/README.md:9`).
2. Deletion cannot be undone, so no push or schedule may trigger it (DESIGN D7).

</details>

**Pseudocode:**
1. From the repo root, create `.github/workflows` with `mkdir -p`.
2. Copy the two `.yml` files from the reference (or the learner's copy) into it with `cp`.
3. List the folder. Confirm the two names.
4. Walk `destroy.yml` and say what happens before the login step.

**Learner writes:** the copy commands in its own shell. No new file.

**Review checklist (tutor):**
1. The files are at `<repo root>/.github/workflows/`, not under `code/`.
2. The learner can say the confirm check runs before the login (line 26 before line 35).
3. The learner knows `workflow_dispatch` only works from the default branch (`docs/PHASES.md:32`).
4. No file was edited to hard-code a value.

**Common mistakes:**
- Copying into `code/.github/`. The workflows never run. Point at the README note.
- Thinking the destroy workflow runs on push. It is manual only.
- Copying the folder but not committing it. The Actions tab stays empty.

**Verify:** `ls .github/workflows` from the repo root lists `deploy.yml` and `destroy.yml`. Teardown: no Azure change in this stage. Check `az group exists --name "$AZ_RESOURCE_GROUP"` matches what you expect.

**Known reference issues:** the reference paths in `deploy.yml:22-23` point to `excersices/AWS-Capstone-Projects/...`. A learner copy in `Capstone-Practice` needs those two values changed (README lines 17-21 say so).

**Recall questions after the stage:**
1. Where does GitHub look for workflows? Must say: `<repo root>/.github/workflows/`.
2. What does the destroy check do first? Must say: compares the typed word with `destroy`, and fails before login.
3. Why is `destroy` a manual trigger? Must say: deletion is irreversible.

<details><summary>Answer points (tutor only)</summary>

1. Only that folder at the repo root.
2. Exits with an error before any Azure call.
3. Accidental triggers must be impossible.

</details>

**Done when:** `ls .github/workflows` lists both files and the learner has explained the check order.

## Phase 1: OIDC trust (extra)

Delivers: an Entra app registration with a federated credential for `main`, and the role assignments. Done when: the federated credential subject and the role list both show the expected values. Entra ID setup may need an approval in your tenant.

### Stage 1.1: App registration and federated credential

**Goal:** an app registration exists, has a service principal, and has one federated credential with the subject `repo:OWNER/REPO:ref:refs/heads/main`.

**Files the learner creates or edits:** a setup script of your own, for example `code/setup/oidc-setup.sh` in the learner folder. The reference has no script for this stage; it is the step this project leaves to you.

**Reference:** `code/README.md:25-26` (setup steps 2 and 3, issuer and audience), `docs/adr/ADR-001-oidc-over-client-secret.md:9-11` (the decision), `docs/DESIGN.md:86` (the federated credential component).

**Concepts to look up:** `az ad app create`, `az ad sp create`, `az ad app federated-credential create --id --parameters` (the JSON fields `name`, `issuer`, `subject`, `audiences`), `az ad app federated-credential list --id --query "[].subject" -o tsv`. Verify flags with `--help`; they are not checked against the CLI in this review.

**Concept questions before coding:**
1. What exactly does the subject claim contain for a push to `main`?
2. Why is the audience `api://AzureADTokenExchange`?

<details><summary>Answer key (tutor only)</summary>

1. `repo:OWNER/REPO:ref:refs/heads/main` (`code/README.md:26`). Renaming the repository or the branch changes it.
2. It is the audience GitHub's OIDC token uses for Entra token exchange (`code/README.md:26`).

</details>

**Pseudocode:**
1. Create the app registration with a name you choose. Record its object ID and client ID in your notes (not in a file in the repo).
2. Create its service principal.
3. Create a federated credential with the issuer `https://token.actions.githubusercontent.com`, the audience above, and the subject for your `OWNER/REPO` and `main`.
4. List the federated credentials and check the subject.

**Learner writes:** the setup script, with the four steps. No secret value; a federated credential needs none.

**Review checklist (tutor):**
1. No client secret is created (`az ad app credential reset` must not appear). That is the point of OIDC (ADR-001).
2. The subject uses the learner's real `OWNER/REPO`, and `ref:refs/heads/main`.
3. The issuer and audience match the README exactly.
4. The learner records IDs outside the repo.

**Common mistakes:**
- `ref:refs/heads/master` on a repo whose default branch is `main`. Login fails.
- A wrong repository name casing. Subjects are exact.
- Creating a client secret out of habit. Point at ADR-001 line 17.

**Verify:** `az ad app federated-credential list --id <app-object-id> --query "[].subject" -o tsv` shows the subject. Teardown: nothing billable. Entra objects have no cost; confirm the p17 group state with `az group exists --name "$AZ_RESOURCE_GROUP"`.

**Known reference issues:** the reference gives no script for this stage. The subject format is written from memory and must be checked on first use.

**Recall questions after the stage:**
1. Which three things does Entra check on the token? Must say: issuer, audience and subject.
2. Why no client secret? Must say: nothing long-lived to leak or rotate.
3. What breaks if the repository is renamed? Must say: the subject no longer matches, so login fails.

<details><summary>Answer points (tutor only)</summary>

1. Issuer, audience, subject.
2. OIDC removes the stored credential (ADR-001).
3. The federated credential must be updated to the new subject.

</details>

**Done when:** the subject list shows exactly `repo:OWNER/REPO:ref:refs/heads/main`.

### Stage 1.2: Role assignments

**Goal:** the service principal holds `Contributor` on the resource group and `AcrPush` on the registry, and nothing wider.

**Files the learner creates or edits:** the same setup script, with the role steps.

**Reference:** `code/README.md:27` (the two roles), `docs/DESIGN.md:87` (components), `docs/DESIGN.md:117` (failure rows).

**Concepts to look up:** `az role assignment create --assignee-object-id --assignee-principal-type ServicePrincipal --role Contributor --resource-group`, `--role AcrPush --scope <registry id>`, `az role assignment list --assignee <client id> --resource-group "$AZ_RESOURCE_GROUP" -o table`.

**Concept questions before coding:**
1. Why `Contributor` on the group and not `Owner`?
2. Why `AcrPush` and not `AcrPull` for this identity?

<details><summary>Answer key (tutor only)</summary>

1. The pipeline updates apps and deletes the group; it does not change role assignments. `Owner` would allow granting roles.
2. The pipeline pushes images (`deploy.yml:48-49`).

</details>

**Pseudocode:**
1. Read the registry ID and the group ID from the p17 resources.
2. Assign `AcrPush` at the registry scope to the service principal.
3. Assign `Contributor` at the group scope to the service principal.
4. List the role assignments for the service principal.

**Learner writes:** the two role steps in the setup script.

**Review checklist (tutor):**
1. Exactly two roles. No `Owner`, no `User Access Administrator`.
2. `AcrPush` is scoped to the registry, not the group.
3. The principal type is `ServicePrincipal`.

**Common mistakes:**
- `AcrPull` only. The push step gets "denied" (`docs/PHASES.md:26`).
- `Contributor` at subscription scope. Works, but wider than needed.
- Assigning before the service principal exists. The create fails.

**Verify:** `az role assignment list --assignee "<client id>" --resource-group "$AZ_RESOURCE_GROUP" -o table` lists `Contributor`. The registry's list lists `AcrPush`. Teardown: role assignments are free; the group state is checked as in stage 1.1.

**Known reference issues:** none in the reference, which gives no script for roles.

**Recall questions after the stage:**
1. What does `AcrPush` add over `AcrPull`? Must say: the right to push images.
2. Why scope roles to resources? Must say: least privilege.
3. What does `Contributor` on the group let the pipeline do? Must say: update apps and delete the group, and not grant roles.

<details><summary>Answer points (tutor only)</summary>

1. Push permission to the registry.
2. The blast radius is the resource, not the subscription.
3. Change resources, not permissions.

</details>

**Done when:** the role list shows both roles at the expected scopes.

## Phase 2: Secrets and variables (extra)

Delivers: three GitHub secrets and four GitHub variables, with names that match the workflows. Done when: the Actions settings list the seven names, and no value is in any file.

### Stage 2.1: The three secrets

**Goal:** `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID` exist as GitHub secrets.

**Files the learner creates or edits:** none in the repo. Values go into GitHub only.

**Reference:** `code/README.md:33-37` (names and use), `code/README.md:43` (no value in any file), `code/.env.example:4-7` (names only).

**Concepts to look up:** GitHub Settings > Secrets and variables > Actions, `${{ secrets.NAME }}`, log masking, `gh secret list` (read-only; verify flags with `--help`).

**Concept questions before coding:**
1. Why are these three values "not passwords"?
2. Why does masking not make a secret safe to print?

<details><summary>Answer key (tutor only)</summary>

1. They identify the app and the tenant. No credential grants access without the OIDC token (README line 35).
2. Masking hides an exact match in logs. A transformed or split value can still leak.

</details>

**Pseudocode:**
1. Open the repository's Actions secrets page.
2. Add `AZURE_CLIENT_ID` with the app's client ID.
3. Add `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`.
4. Check the three names against `deploy.yml:36-38`.

**Learner writes:** the three secrets in GitHub. No file.

**Review checklist (tutor):**
1. The names match `deploy.yml:36-38` and `destroy.yml:38-40` exactly.
2. No value is in a repo file, a notebook shared with others, or a chat message.
3. The learner knows these are IDs, not passwords.

**Common mistakes:**
- `AZURE_CLIENT_SECRET` added. It is not used; the design has no client secret (ADR-001).
- Name typos such as `AZURE_CLIENTID`. The login step reports a missing value.
- Pasting the values into a commit. Check the history.

**Verify:** `gh secret list` (read-only) shows the three names. Pass: names only, no values printed.
Teardown: GitHub secrets cost nothing. No Azure change in this stage.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What is the difference between a secret and a variable here? Must say: the three IDs are secrets; the names are variables.
2. Why does no value go in a file? Must say: a file can be committed and read.
3. What happens with a misspelled name? Must say: the login step reports a missing value.

<details><summary>Answer points (tutor only)</summary>

1. Both are stored by GitHub; the split follows sensitivity and what the workflow reads.
2. Files are copied and shared; GitHub stores them encrypted.
3. The login fails with a missing value.

</details>

**Done when:** `gh secret list` shows the three names.

### Stage 2.2: The four variables

**Goal:** `AZ_RESOURCE_GROUP`, `ACR_NAME`, `API_APP_NAME` and `WEB_APP_NAME` exist as GitHub variables, with the values from p17's `01-env.sh`.

**Files the learner creates or edits:** none in the repo.

**Reference:** `code/README.md:38-41` (names and source), `code/.env.example:9-13` (names only), `code/.github/workflows/deploy.yml:18-21` (how each is read).

**Concepts to look up:** `${{ vars.NAME }}`, GitHub variables versus secrets, `gh variable list` (read-only; verify flags with `--help`).

**Concept questions before coding:**
1. Why are these variables and not secrets?
2. What happens if `API_APP_NAME` names the wrong app?

<details><summary>Answer key (tutor only)</summary>

1. They are names, not credentials. Anyone with read access to the repository could see them anyway (README line 40 says "not secret").
2. Stage 6 would update the wrong app or fail on a missing app. The smoke test then shows the error (`docs/PHASES.md:28`).

</details>

**Pseudocode:**
1. Read the four values from p17's `code/deploy/01-env.sh` (the lines for `RG_NAME`, `ACR_NAME`, `API_APP`, `WEB_APP`).
2. Add each as a GitHub variable. Use the workflow's name on the left: `API_APP_NAME` takes the value of `API_APP`.
3. Check the names against `deploy.yml:18-21`.

**Learner writes:** the four variables in GitHub.

**Review checklist (tutor):**
1. `API_APP_NAME` takes `API_APP`, and `WEB_APP_NAME` takes `WEB_APP`.
2. `AZ_RESOURCE_GROUP` takes `RG_NAME`.
3. No value is a placeholder.

**Common mistakes:**
- Using `API_APP` as the variable name. The workflow reads `API_APP_NAME` (`deploy.yml:20`).
- Copying the placeholder values from `.env.example`.
- Typing the variable with a lowercase name. Variable names are case-sensitive.

**Verify:** `gh variable list` (read-only) shows the four names. Pass: the names and values match p17's names file.
Teardown: no Azure change in this stage.

**Known reference issues:** none.

**Recall questions after the stage:**
1. Why are the names not in the YAML? Must say: one workflow file serves any subscription (DESIGN D5).
2. Which file holds the source values? Must say: p17's `01-env.sh`.
3. What is the test for "no IDs in the files"? Must say: the GUID test in phase 3.

<details><summary>Answer points (tutor only)</summary>

1. The same file works for any environment.
2. p17 `code/deploy/01-env.sh`.
3. `test_no_literal_azure_ids_appear_in_the_workflow_files`.

</details>

**Done when:** `gh variable list` shows the four names with the expected values.

## Phase 3: Offline workflow tests (extra)

Delivers: a test file that reads both workflows with PyYAML and checks their rules. Done when: 11 test cases pass with no network.

### Stage 3.1: Test helpers

**Goal:** the learner writes the module header, the paths, the GUID pattern, and the three helpers `load`, `triggers`, and the step helpers.

**Files the learner creates or edits:** `code/tests/test_workflows.py` (the top part), `code/requirements.txt`.

**Reference:** `code/tests/test_workflows.py:1-33` (docstring 1-5, imports 7-14, `WORKFLOWS` 16, `GUID` 17, `load` 20-21, `triggers` 24-25, `all_steps` 28-29, `login_steps` 32-33). `code/requirements.txt:1-3`.

**Concepts to look up:** `Path(__file__).resolve().parents[1]`, `yaml.safe_load`, `re.compile`, `str.startswith`, `doc["on"] if "on" in doc else doc[True]`, `from __future__ import annotations`.

**Concept questions before coding:**
1. Why is `parents[1]` the right count from `code/tests/`?
2. Why does `triggers()` check two keys?

<details><summary>Answer key (tutor only)</summary>

1. `parents[0]` is `tests/`, `parents[1]` is `code/`. The workflows live under `code/.github/workflows` (`test_workflows.py:16`).
2. PyYAML parses the bare `on` as `True` (YAML 1.1). The check accepts both (`test_workflows.py:3-4`).

</details>

**Pseudocode:**
1. Write the module docstring: PyYAML parses, no network.
2. Import `re`, `Path`, `Any`, `pytest`, `yaml`.
3. Set `WORKFLOWS` to the `.github/workflows` folder under `code/`.
4. Compile the GUID pattern: eight, four, four, four, twelve hex digits.
5. Write `load(name)` that reads a file and calls `yaml.safe_load`.
6. Write `triggers(doc)` that returns the value under `on`, or under `True`.
7. Write `all_steps(doc)` and `login_steps(doc)` that flatten the steps.

**Learner writes:**
- `requirements.txt` with `pyyaml>=6.0` and `pytest>=8.0`.
- The docstring, imports, constants.
- `load`, `triggers`, `all_steps`, `login_steps`.

**Review checklist (tutor):**
1. `WORKFLOWS` ends in `.github/workflows` under `code/`.
2. `triggers` handles both keys.
3. `all_steps` iterates every job's `steps`.
4. `load` uses `encoding="utf-8"`.

**Common mistakes:**
- `parents[2]`, which points above `code/`. Files are not found.
- `doc["on"]` only. Fails with a `KeyError: 'on'` (`docs/PHASES.md:33`).
- Forgetting `safe_load` and using `load` without a Loader. Newer PyYAML requires a Loader.

**Verify:** from the learner's `code/` folder, run `python -m pytest -q --collect-only` (collects, runs nothing). It should report collected tests once the tests exist (stage 3.2).
Teardown: no Azure change. Offline only.

**Known reference issues:** the offline tests were never run (`code/README.md:69`). Treat the first run as the test of the tests.

**Recall questions after the stage:**
1. Why a regular expression for GUIDs? Must say: to catch IDs written into files.
2. Why `safe_load`? Must say: it parses data only, without running Python objects.
3. What does `Path(__file__)` make reliable? Must say: the path does not depend on the current folder.

<details><summary>Answer points (tutor only)</summary>

1. Pattern search over the raw text, independent of YAML.
2. Safe parsing of untrusted or shared files.
3. The location of the file, not the shell's folder.

</details>

**Done when:** the module imports and the helpers exist (collect shows no import error).

### Stage 3.2: The nine test functions

**Goal:** the learner writes the test functions for the rules in DESIGN F6, and 11 cases pass.

**Files the learner creates or edits:** `code/tests/test_workflows.py` (the test functions).

**Reference:** `code/tests/test_workflows.py:36-41` (parse, parametrized), `:44-45` (push to main), `:48-49` (deploy OIDC), `:52-59` (login secret names), `:62-66` (smoke test), `:69-74` (destroy manual and confirm), `:77-78` (destroy OIDC), `:81-88` (destroy order), `:91-95` (no GUIDs, parametrized).

**Concepts to look up:** `@pytest.mark.parametrize`, `assert`, `next(i for i, s in enumerate(steps) if ...)`, `str(step.get("uses", ""))`, `re.search`, `is True`.

**Concept questions before coding:**
1. How many test cases does the file produce, and how?
2. Why does the destroy-order test compare two indexes?

<details><summary>Answer key (tutor only)</summary>

1. Nine functions. Two are parametrized over two files each, so 11 cases (`code/README.md`, DESIGN section 10).
2. It proves the confirm check and the login come before the delete (`test_workflows.py:86-88`).

</details>

**Pseudocode:**
1. Parse test: parametrize over `deploy.yml` and `destroy.yml`; assert a name and jobs exist.
2. Deploy tests: trigger branch is `main`; `id-token` is `write`; one login step with the three secret references; `curl` and `/health` appear in the text.
3. Destroy tests: `workflow_dispatch` present with `confirm` required; `id-token` is `write`; the first step reads `CONFIRM` from `env`; the login index is before the delete index.
4. GUID test: parametrize over both files; the regex finds nothing.

**Learner writes:** the nine test functions with the same names as the reference, in order.

**Review checklist (tutor):**
1. Eleven cases in total when run: parse 2, GUID 2, others 7.
2. The destroy test uses `triggers(doc)`, not `doc["on"]` (`test_workflows.py:72-73`).
3. Each test reads files only. No `az`, no network.
4. The login test asserts exactly one login step.

**Common mistakes:**
- `doc["on"]` in a new test. Fails with a `KeyError` on the boolean key.
- `steps[0]` assumed to be the confirm step in a file that changed.
- `is True` on a value that is a string. Compare the actual YAML type.

**Verify:** from the learner's `code/` folder, `python -m pytest -q` prints `11 passed`. The tests make no network call.
Teardown: no Azure change.

**Known reference issues:** the reference tests were never run. The count of 11 is from reading, not from a run (`code/README.md:66`).

**Recall questions after the stage:**
1. Why parametrize? Must say: the same check on two files without copy-paste.
2. What does the GUID test catch? Must say: an Azure ID typed into a workflow file.
3. Why does the destroy-order test matter? Must say: a delete before the check would run unconfirmed.

<details><summary>Answer points (tutor only)</summary>

1. One test body, many inputs.
2. Literal IDs in committed files.
3. It enforces the safety gate in code.

</details>

**Done when:** `python -m pytest -q` prints `11 passed`.

## Phase 4: Deploy on push (extra)

Delivers: a push to `main` builds, pushes and updates both apps, then smoke-tests `/health`. Done when: the `deploy-inventory` run is green, and the smoke test prints `{"status":"ok"}`.

### Stage 4.1: Trigger, permissions, concurrency and login

**Goal:** the learner's `deploy.yml` has the trigger, the minimal permissions, the concurrency lock, the env block, and the OIDC login step.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (the learner's copy in the learner folder, then copied to the repo root).

**Reference:** `code/.github/workflows/deploy.yml:1-38` (name 3, trigger 5-7, permissions 9-11, concurrency 13-15, env 17-23, job 25-28, checkout 30-31, login 33-38).

**Concepts to look up:** `on: push: branches: [main]`, `permissions`, `concurrency: group, cancel-in-progress`, `env:` with `${{ vars.* }}`, `runs-on: ubuntu-latest`, `timeout-minutes`, `actions/checkout@v4`, `azure/login@v2` inputs `client-id`, `tenant-id`, `subscription-id`.

**Concept questions before coding:**
1. Why does the workflow ask only for `contents: read` and `id-token: write`?
2. Why `cancel-in-progress: false`?

<details><summary>Answer key (tutor only)</summary>

1. Least permissions (DESIGN N4). Nothing else is needed for checkout and OIDC login.
2. A half-done deploy must not be cut off (`deploy.yml:15`, DESIGN N3).

</details>

**Pseudocode:**
1. Name the workflow `deploy-inventory`.
2. Trigger on push to `main` only.
3. Set top-level permissions to `contents: read` and `id-token: write`.
4. Set the concurrency group and `cancel-in-progress: false`.
5. Set env values from `vars.AZ_RESOURCE_GROUP`, `vars.ACR_NAME`, `vars.API_APP_NAME`, `vars.WEB_APP_NAME`, plus `APP_CONTEXT` and `DOCKER_DIR` as paths from the repo root.
6. Write one job with `runs-on`, `timeout-minutes`, checkout, and the login step with the three secrets.

**Learner writes:** the top of `deploy.yml` down to the login step.

**Review checklist (tutor):**
1. The trigger is `push` on `main`, not `pull_request` or every branch.
2. Permissions are exactly the two, at the top.
3. The concurrency group is `inventory-deploy`, matching destroy.
4. The login uses `secrets` for the three IDs.
5. `APP_CONTEXT` and `DOCKER_DIR` point at the learner's real folders from the repo root.

**Common mistakes:**
- `id-token: write` missing. The login step fails with a missing token (`docs/PHASES.md:24`).
- Secrets read through `vars`, or variables through `secrets`.
- Paths relative to the workflow file rather than the repo root.

**Verify:** the YAML parses: `python -c "import yaml,sys; yaml.safe_load(open('.github/workflows/deploy.yml')); print('ok')"` prints `ok`. Parsing only.
Teardown: a parse check changes nothing. End the session with `bash code/deploy/99-teardown.sh` in the p17 folder if its group is up.

**Known reference issues:** `deploy.yml:22-23` paths are repo-root paths for the reference layout (see the stage 0.2 note).

**Recall questions after the stage:**
1. What does the concurrency group do with a second push? Must say: it waits in the queue.
2. Why `timeout-minutes: 30`? Must say: a hung job cannot run forever.
3. Why is the login a step and not a secret file? Must say: OIDC needs no stored credential.

<details><summary>Answer points (tutor only)</summary>

1. Queues behind the first.
2. Bounds the run cost and hangs.
3. The token is requested per run.

</details>

**Done when:** the YAML parses and the learner can name each of the four blocks.

### Stage 4.2: Build, push, update and smoke test

**Goal:** the learner's job builds both images with the SHA tag, pushes them, updates both apps, and smoke-tests `/health`.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (the steps after the login).

**Reference:** `code/.github/workflows/deploy.yml:40-51` (build and push), `:53-56` (API update), `:58-59` (web update), `:61-64` (smoke test). Read the Dockerfiles with `p17 code/deploy/docker/Dockerfile.api` and `Dockerfile.web`.

**Concepts to look up:** `az acr login --name`, `az acr show --query loginServer -o tsv`, `docker build --platform linux/amd64 -f <Dockerfile> -t <tag> <context>`, `docker push`, `$GITHUB_SHA`, `$GITHUB_ENV`, `az extension add --name containerapp --upgrade --yes`, `az containerapp update --image`, `az containerapp show --query properties.configuration.ingress.fqdn -o tsv`, `curl --fail --silent --show-error --retry 5 --retry-delay 10 --retry-all-errors`.

**Concept questions before coding:**
1. Why tag with the commit SHA and not `latest`?
2. Why the `--retry-all-errors` flag on the smoke test?

<details><summary>Answer key (tutor only)</summary>

1. `latest` moves, so a rollback is unclear. A SHA is exactly one commit (DESIGN D3).
2. A cold start returns errors for about a minute; retries cover it (DESIGN section 9).

</details>

**Pseudocode:**
1. Log in to the registry and read the login server.
2. Build the api image with the SHA tag and `--platform linux/amd64`, using `$DOCKER_DIR` and `$APP_CONTEXT`. Build the web image the same way.
3. Push both. Write both image names into `GITHUB_ENV`.
4. Add the containerapp extension. Update the api app with `--image "$API_IMAGE"`.
5. Update the web app with `--image "$WEB_IMAGE"`.
6. Read the api FQDN and call `/health` with the retry flags.

**Learner writes:** the build, push, update and smoke steps.

**Review checklist (tutor):**
1. Tags are `$GITHUB_SHA`, not `latest`.
2. Both builds use `--platform linux/amd64`.
3. Both updates use `--image` only (platform config stays as p17 created it, DESIGN D4).
4. The smoke test runs against `https://` and `/health`, and uses the retry flags.
5. No value is echoed except image names.

**Common mistakes:**
- `API_IMAGE` used in a later step without writing `GITHUB_ENV`. The variable is empty.
- The smoke test on the wrong app (`API_APP` versus `WEB_APP`). Point at `deploy.yml:63`.
- Missing `--retry-all-errors`. A 503 during a cold start fails at once.

**Verify:** push a small README change to `main` (the learner's own copy). Open the run in the Actions tab. Pass: `deploy-inventory` is green, and the smoke step prints `{"status":"ok"}`. Then `az containerapp revision list --name "$API_APP" --resource-group "$AZ_RESOURCE_GROUP" -o table` shows a new active revision.
Teardown: a deploy keeps live apps running. End the session with the teardown rule at the top (`destroy-inventory` on the throwaway environment, or `99-teardown.sh`).

**Known reference issues:** the reference never ran. The smoke test checks only `/health`. A green run does not prove the chat works (DESIGN section 13, question 4).

**Recall questions after the stage:**
1. What does a revision represent? Must say: one deploy of one image configuration.
2. Why update with `--image` only? Must say: the platform config stays as p17 created it.
3. What does a green smoke test not prove? Must say: that the agent answers a chat.

<details><summary>Answer points (tutor only)</summary>

1. The unit of rollback and of traffic.
2. Only the image changes.
3. The health endpoint is liveness, not the agent's behaviour.

</details>

**Done when:** the run is green, the smoke test prints `{"status":"ok"}`, and the learner has recorded the run link.

## Phase 5: Destroy with a typed confirm (extra)

Delivers: a manual destroy that fails on a wrong word before any login, and deletes the group on the right word. Done when: the wrong-word run fails at step 1, and the right-word run deletes a throwaway group.

### Stage 5.1: Confirm check and login

**Goal:** `destroy.yml` has the manual trigger with a required `confirm` input, the check step that reads it through `env:`, and the login step after the check.

**Files the learner creates or edits:** `<repo root>/.github/workflows/destroy.yml` (the learner's copy).

**Reference:** `code/.github/workflows/destroy.yml:5-11` (trigger and input), `:13-15` (permissions), `:17-19` (concurrency), `:26-33` (check), `:35-40` (login).

**Concepts to look up:** `workflow_dispatch`, `inputs:` with `description`, `required: true`, `type: string`, `${{ inputs.confirm }}`, `env:`, `::error::`, `exit 1`.

**Concept questions before coding:**
1. Why does the check run before the login?
2. Why is the typed word read through `env:`?

<details><summary>Answer key (tutor only)</summary>

1. A wrong word must not cause any Azure call (DESIGN F5).
2. The text stays data. Pasting it into the script allows script injection (DESIGN section 8).

</details>

**Pseudocode:**
1. Name the workflow `destroy-inventory`. Trigger only on `workflow_dispatch` with the `confirm` input, required, type string.
2. Set the same minimal permissions as deploy.
3. Set the concurrency group to `inventory-deploy` with `cancel-in-progress: false`.
4. Add a first step with `env:` mapping `CONFIRM` to the input. In `run:`, compare `$CONFIRM` with `destroy`. On mismatch, print an `::error::` message that says nothing was deleted, and `exit 1`.
5. Add the OIDC login step after it.

**Learner writes:** the destroy workflow up to the login step.

**Review checklist (tutor):**
1. The trigger is `workflow_dispatch` only.
2. `confirm` is required.
3. The check reads `$CONFIRM`, set from `env:`, and the comparison is exact.
4. The check step is index 0 and the login comes after it.
5. The concurrency group is the same as deploy's.

**Common mistakes:**
- `${{ inputs.confirm }}` inside the `run:` block. Point at `destroy.yml:27-28`.
- A case-insensitive or trimmed comparison. The reference expects exactly `destroy`.
- The workflow missing from "Run workflow" because it is not on the default branch (`docs/PHASES.md:32`).

**Verify:** the YAML parses (as in stage 4.1). The learner can name the step order: check, login, delete.
Teardown: parsing changes nothing. Use the teardown rule at the top if the group is up.

**Known reference issues:** `destroy.yml:18` shares the deploy group. A destroy waits for a deploy and cannot race it (intended).

**Recall questions after the stage:**
1. What does a wrong word do? Must say: step 1 fails, no login, nothing deleted.
2. Why is the trigger manual? Must say: deletion must never be automatic.
3. Why the same concurrency group? Must say: destroy and deploy must not overlap.

<details><summary>Answer points (tutor only)</summary>

1. Fails before any Azure call.
2. An accidental push cannot delete the group.
3. A destroy during a deploy leaves a half-built environment (DESIGN section 13, question 3).

</details>

**Done when:** the learner can name the order check, login, delete, and the YAML parses.

### Stage 5.2: Delete and the two runs

**Goal:** the delete step runs after login, and the two runs are done on a throwaway environment: one wrong word, one right word.

**Files the learner creates or edits:** `<repo root>/.github/workflows/destroy.yml` (the delete step).

**Reference:** `code/.github/workflows/destroy.yml:42-45` (delete). `code/tests/test_workflows.py:81-88` (the order test).

**Concepts to look up:** `az group delete --name --yes`, `az group exists --name`, `vars.AZ_RESOURCE_GROUP` in a step's `env:`.

**Concept questions before coding:**
1. Which group should the right-word run delete, and why not the main one yet?
2. How do you prove the delete finished?

<details><summary>Answer key (tutor only)</summary>

1. A throwaway group, built from p17 scripts 01 to 06 under other names. The main group is needed for phases 6 and 7 (`docs/PHASES.md:39`). The reference does not describe how to build the throwaway; the learner must set it up.
2. `az group exists --name` prints `false`, and the Actions run is green.

</details>

**Pseudocode:**
1. Add the delete step after login. Read the group name from `vars.AZ_RESOURCE_GROUP` in the step's `env:`.
2. Run `az group delete --name "$AZ_RESOURCE_GROUP" --yes`.
3. Run the wrong-word run first (type `Destroy` or `destr`). Confirm the login step is skipped.
4. Run the right-word run on the throwaway group. Confirm the delete.

**Learner writes:** the delete step.

**Review checklist (tutor):**
1. The delete comes after the login and the check.
2. `--yes` is present.
3. The group name comes from `vars`, not a hard-coded name.
4. The learner records both run links.

**Common mistakes:**
- Running the right word on the main group before phases 6 and 7. The apps are gone.
- Assuming a deleted group returns at once. Azure deletes in the background.
- Forgetting that a push after destroy fails at the update steps because the apps are gone (README line 25).

**Verify:** the wrong-word run shows the check step failing and no login step. The right-word run is green, and `az group exists --name "<throwaway group>"` prints `false` after a few minutes.
Teardown: this stage is the teardown for the throwaway group. Rebuild the main environment from p17 01 to 06 before phase 6.

**Known reference issues:** `docs/PHASES.md:12` says "throwaway environment" without a procedure. The learner needs to define it.

**Recall questions after the stage:**
1. What does the wrong-word run prove? Must say: the gate fails before any Azure login.
2. What does the right-word run prove? Must say: the delete works end to end.
3. Why a throwaway group? Must say: the destroy is irreversible.

<details><summary>Answer points (tutor only)</summary>

1. The check is a real gate.
2. The login and the delete work with the OIDC identity.
3. Irreversible actions need a safe target to rehearse on.

</details>

**Done when:** the wrong-word run failed at step 1 and the throwaway group is confirmed gone.

## Phase 6: Day-2 operations (extra)

Delivers: three exercises: a broken health route caught by the smoke test, a rollback to the previous revision, and log reading. Done when: each exercise has a short written result with the run link.

### Stage 6.1: Break /health on a branch

**Goal:** the smoke test fails when `/health` breaks, and the learner reverts the change.

**Files the learner creates or edits:** the learner's own copy of the p15 API in `excersices/Capstone-Practice/` (on a branch). Do not edit the reference folder.

**Reference:** `code/.github/workflows/deploy.yml:61-64` (smoke test). p15 `app/api.py:61-63` (the `/health` route).

**Concepts to look up:** `git switch -c`, `git revert`, the `curl --fail` behaviour on a 500 or 404, `--retry-all-errors`.

**Concept questions before coding:**
1. What does `curl --fail` do on a 404?
2. Why does the smoke test retry, and when does a retry hide a real failure?

<details><summary>Answer key (tutor only)</summary>

1. It exits with an error, so the step fails (no output on the body).
2. Retries cover a cold start (DESIGN section 9). A persistent failure still fails after the last retry, so a short outage is hidden only if it ends within the retries.

</details>

**Pseudocode:**
1. Create a branch. Change the `/health` route in the learner's API copy to return a wrong status.
2. Push the branch. Confirm the deploy does not run (it deploys only from `main`), so merge into a test branch that runs the workflow, or run the deploy steps locally (decide with the learner).
3. Read the smoke step's failure in the Actions log.
4. Revert the change and confirm the next run is green.

**Learner writes:** the one-line route change on a branch, then the revert.

**Review checklist (tutor):**
1. The change is on a branch, never on `main`, in the learner's folder.
2. The learner can point at the smoke step's exit and the HTTP status.
3. The revert is a commit, not a force-push.

**Common mistakes:**
- Breaking `/health` on `main`. It deploys to live apps.
- Expecting the branch to deploy. The workflow only triggers on `main` (`deploy.yml:7`).
- A retry loop read as a hang. Point at the retry flags.

**Verify:** the smoke step fails with a non-zero exit on the broken build, and the revert run is green. Record both run links.
Teardown: the broken build never reached a live revision if you kept it off `main`. End with the teardown rule at the top.

**Known reference issues:** the reference has no branch-based test run; the exercise needs a decision on how the broken build is tested without touching `main` (DESIGN section 9, phase 6 row).

**Recall questions after the stage:**
1. Why does a smoke test catch this? Must say: `/health` returns an error status.
2. Why revert and not force-push? Must say: history stays intact for the run links.
3. What does `/health` not check? Must say: the agent, the database and the LLM (DESIGN section 13, question 4).

<details><summary>Answer points (tutor only)</summary>

1. The failed status fails the curl step.
2. The history keeps the evidence.
3. Liveness only.

</details>

**Done when:** the failing run and the green revert run are both recorded.

### Stage 6.2: Roll back and read the logs

**Goal:** the learner rolls back by activating the previous revision, and finds a deploy's image tag in the logs.

**Files the learner creates or edits:** the learner's notes.

**Reference:** `code/.github/workflows/deploy.yml:44` (SHA image tag), `:56` (API update). `docs/DESIGN.md:118` (failure row for rollback). `docs/PHASES.md:32` (log command).

**Concepts to look up:** `az containerapp revision list --name --resource-group -o table`, `az containerapp revision activate --name --resource-group --revision` (verify flags with `--help`), `az containerapp logs show --name --resource-group --follow`, the Actions run log for the build step.

**Concept questions before coding:**
1. What is the unit of rollback here, the commit or the revision?
2. Where in the Actions log do you find the image tag?

<details><summary>Answer key (tutor only)</summary>

1. The revision. A revert commit redeploys through the pipeline; activating a previous revision is faster and needs no build (DESIGN N6).
2. The build step's `docker build -t` line shows the tag, which is the SHA (`deploy.yml:44`).

</details>

**Pseudocode:**
1. List the API revisions with their names and active flags.
2. Activate the previous revision with `revision activate`.
3. Call `/health` to confirm the previous revision answers.
4. Read the failing run's logs with the log command for the app. Find the image tag in the build step.
5. Write the result: which revision, which SHA, which run link.

**Learner writes:** notes only.

**Review checklist (tutor):**
1. The learner lists revisions before activating.
2. The learner confirms the active revision after the rollback.
3. The learner states the difference between rollback by revision and rollback by revert.

**Common mistakes:**
- Activating a revision whose image was deleted from the registry.
- Reading the wrong app's logs (API versus web).
- Treating the SHA in the tag as the revision name. They differ.

**Verify:** `az containerapp revision list --name "$API_APP" --resource-group "$AZ_RESOURCE_GROUP" -o table` shows the active flag on the revision you chose.
Teardown: the rollback changes live traffic. End with the teardown rule at the top.

**Known reference issues:** the `revision activate` and `logs show` flags are not checked against the CLI in this review. Use `--help` first.

**Recall questions after the stage:**
1. When is rollback by revision better than revert? Must say: when speed matters and the old image still exists.
2. Where is the image tag recorded? Must say: the build step and the revision.
3. What must stay true for a rollback? Must say: the old image is still in the registry.

<details><summary>Answer points (tutor only)</summary>

1. Speed, no build time.
2. Build log, and the revision's image.
3. The image is kept in ACR (DESIGN section 7 says images accumulate).

</details>

**Done when:** the learner has activated a previous revision, confirmed `/health`, and recorded the image tag.

## Phase 7: Pipeline exercises (extra)

Delivers: a test job that gates the deploy, pinned actions, and a production environment with a reviewer. Done when: a failing test blocks the deploy (red run kept as evidence), and `test_workflows.py` still passes.

### Stage 7.1: Test job, needs, and pinned actions

**Goal:** a `test` job runs the p15 pytest before `deploy`, through `needs:`, and the third-party actions are pinned to commit SHAs.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (the new job and the action lines), `code/tests/test_workflows.py` (if the job list changes).

**Reference:** no test job exists in the reference (DESIGN section 12 item 3). Structure to copy from: `code/.github/workflows/deploy.yml:25-28` (job shape). Action lines: `:31` and `:34`.

**Concepts to look up:** `jobs:` with two keys, `needs: test`, `actions/setup-python@<sha>`, `pytest` in p15's `code/` folder, the commit SHA of an action (from its release page; verify on the day).

**Concept questions before coding:**
1. What does `needs:` do when the test job fails?
2. Why pin to a commit SHA and not `@v4`?

<details><summary>Answer key (tutor only)</summary>

1. The dependent job is skipped. Deploy never starts.
2. A tag can move. A SHA is fixed (DESIGN section 8, open question 4).

</details>

**Pseudocode:**
1. Add a `test` job on `ubuntu-latest` that checks out, sets up Python, installs p15's requirements, and runs `pytest` in p15's `code/` folder.
2. Add `needs: test` to the `deploy` job.
3. Replace `actions/checkout@v4` and `azure/login@v2` with the commit SHA of the same release. Keep the version in a comment.
4. Update the test file if it counts jobs or steps.

**Learner writes:** the test job, the `needs:` line, the pinned action lines.

**Review checklist (tutor):**
1. `deploy` lists `needs: test`.
2. The test job has no Azure login (it needs none).
3. Each pinned action has a comment with its version.
4. `test_workflows.py` still passes (`python -m pytest -q` prints 11 passed or the learner's new count).

**Common mistakes:**
- A SHA copied from the wrong release. Check the action's repository.
- The test job logs in to Azure. It does not need to.
- Forgetting the p15 requirements (`fastapi`, `langgraph`) in the test job.

**Verify:** `python -m pytest -q` in the learner's `code/` folder passes. Push a deliberate failing test in the learner's p15 copy on a branch, and show that `deploy` does not start (keep the red run).
Teardown: the test job uses no Azure resource. End with the teardown rule for any live resources.

**Known reference issues:** the reference has no test job, so this stage is new work and nothing in the reference proves it.

**Recall questions after the stage:**
1. What does `needs:` change in the run graph? Must say: deploy waits for test and is skipped if test fails.
2. Why pin actions? Must say: supply-chain safety; a moved tag can change code.
3. Why no Azure login in the test job? Must say: the tests read files only.

<details><summary>Answer points (tutor only)</summary>

1. Ordering and gating.
2. A fixed commit cannot change under you.
3. Least privilege; the test needs no cloud access.

</details>

**Done when:** the failing-test run is red, `deploy` is skipped, and the offline tests still pass.

### Stage 7.2: production environment with a reviewer

**Goal:** the deploy job runs in a `production` environment that requires a reviewer, and the learner knows the federated credential must change first.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (the `environment:` line), and the setup script from phase 1 (the new federated credential).

**Reference:** `docs/DESIGN.md:141` (open question 2), `docs/adr/ADR-001-oidc-over-client-secret.md:23` (consequence: a second credential).

**Concepts to look up:** `environment:` on a job, required reviewers (repository settings), the subject `repo:OWNER/REPO:environment:production`, `az ad app federated-credential create` (verify flags).

**Concept questions before coding:**
1. What happens to the deploy the moment `environment: production` is added, before a new credential exists?
2. Why does a reviewer gate help?

<details><summary>Answer key (tutor only)</summary>

1. The OIDC subject changes to the environment form. The old credential does not match, so login fails with "no matching federated identity" (`docs/PHASES.md:23`).
2. A person must approve each deploy, which stops a bad push reaching live apps.

</details>

**Pseudocode:**
1. Create the `production` environment in repository settings and add a required reviewer.
2. Add a federated credential with the subject `repo:OWNER/REPO:environment:production`.
3. Add `environment: production` to the deploy job.
4. Push a change to `main`. Approve the waiting deploy.
5. Update the offline test to check the `environment` key, if you add a test for it.

**Learner writes:** the `environment:` line, the new credential, and optionally one test.

**Review checklist (tutor):**
1. The new credential exists before the `environment:` line is pushed.
2. The `main` credential is still present (the test and the push both use it at different times).
3. The reviewer is a real person other than the pusher, if the repository allows it.

**Common mistakes:**
- Adding `environment:` first. The deploy fails on login.
- Creating the credential with the branch subject. It must be the environment subject.
- Expecting the destroy workflow to ask for approval. It does not use the environment (state this as an open question).

**Verify:** a push to `main` pauses at "Waiting for review", and after approval the deploy and the smoke test run green.
Teardown: a waiting job costs nothing; the approved deploy keeps live apps running. End with the teardown rule at the top.

**Known reference issues:** the reference does not include an environment. The destroy workflow has no environment and no reviewer, which is an open decision (DESIGN section 12, item 2).

**Recall questions after the stage:**
1. What is the new subject for the deploy? Must say: `repo:OWNER/REPO:environment:production`.
2. Why keep the `main` credential? Must say: the tests or other jobs may still use it.
3. What does a reviewer gate not protect against? Must say: an approved bad image still reaches live apps.

<details><summary>Answer points (tutor only)</summary>

1. The environment subject.
2. The branch credential is still in use by some flows.
3. A human can approve a bad build; the smoke test and rollback still matter.

</details>

**Done when:** the paused deploy waits for approval and then runs green.

## Phase 8: Ship and retro

Delivers: a retro with three measured deploy durations, the open questions the learner chose, and four interview answers with a critique. Done when: the retro lists the three durations and the answers.

### Stage 8.1: Measure three deploys

**Goal:** three pushes to `main` (or three runs of the deploy) are timed against the N1 target.

**Files the learner creates or edits:** the learner's retro notes.

**Reference:** `docs/DESIGN.md:25` (N1 target, under 10 minutes), `docs/DESIGN.md:129` (live evaluation), `docs/PHASES.md:15` (the retro row).

**Concepts to look up:** the Actions run page (start, end, duration), `gh run list --workflow deploy.yml` (read-only; verify flags), `az containerapp revision list` for the revision name.

**Concept questions before coding:**
1. What counts as the start and the end of a deploy?
2. Why measure three runs and not one?

<details><summary>Answer key (tutor only)</summary>

1. Start at the push (the run's start time), end when the smoke step prints its result.
2. One run includes cold-start noise. Three gives a range (DESIGN section 10).

</details>

**Pseudocode:**
1. Push three small changes to `main`, spaced apart, or re-run the deploy three times.
2. For each run, note the start time, the end time, and the duration.
3. Note the revision name for each run.
4. Compare with the 10-minute target.

**Learner writes:** the three rows in the retro notes: run link, duration, revision name, result.

**Review checklist (tutor):**
1. Three runs, not one.
2. Each row has a run link, a duration, a revision name and a result.
3. The learner states whether each run met the target.

**Common mistakes:**
- Timing from the local push instead of the run start.
- Counting a red run as a deploy.
- Mixing runs from before and after a change.

**Verify:** the three rows exist and each run link opens. Pass: all three results are recorded, whatever they are.
Teardown: the deploys left the apps live. End with the teardown rule at the top.

**Known reference issues:** none. The N1 target is a target, not a measured result.

**Recall questions after the stage:**
1. What is lead time? Must say: time from commit to live.
2. What does a failure rate tell you? Must say: how often a deploy needs attention.
3. Why keep red runs? Must say: they are evidence.

<details><summary>Answer points (tutor only)</summary>

1. Commit to running in production.
2. Delivery quality.
3. Evidence of failure modes.

</details>

**Done when:** three measured rows are in the retro notes.

### Stage 8.2: Retro and the open questions

**Goal:** the learner writes the retro, chooses which open questions to do, and answers the four interview questions.

**Files the learner creates or edits:** the learner's retro notes.

**Reference:** `docs/DESIGN.md:138-145` (open questions 1 to 6), `docs/DESIGN.md:147-156` (interview questions), `docs/PHASES.md:15` (retro row).

**Concepts to look up:** delivery metrics (lead time, deploy duration, change failure rate), the open questions as decisions.

**Concept questions before coding:**
1. Which open question matters most before a team uses this pipeline?
2. What would you measure next month?

<details><summary>Answer key (tutor only)</summary>

1. Usually the identity split (DESIGN open question 1), because one identity can deploy and destroy.
2. Lead time, deploy duration, failure rate, and the number of rollbacks.

</details>

**Pseudocode:**
1. Write the three durations from stage 8.1.
2. Pick the open questions you will do, and say why each one matters.
3. Answer the four interview questions from DESIGN section 13 in your own words.
4. Write a short critique of each answer.
5. Run the teardown rule: destroy the throwaway group and confirm the main group is gone.

**Learner writes:** the retro notes.

**Review checklist (tutor):**
1. The durations match the run pages.
2. At least one open question is chosen, with a reason.
3. The four answers name a real failure mode, not a slogan.
4. The teardown is confirmed with `az group exists --name "$AZ_RESOURCE_GROUP"` printing `false`.

**Common mistakes:**
- A retro that lists features but no measurements.
- Answers that repeat the hints. Ask for the failure they prevent.
- Leaving the group up after the retro.

**Verify:** the retro lists the three durations and the answers. `az group exists --name "$AZ_RESOURCE_GROUP"` prints `false` after teardown.
Teardown: this stage ends the project. Confirm no billable resource is left, and check the next-day cost view.

**Known reference issues:** the reference open questions are unresolved (DESIGN section 12). The Evidence Ledger must list them as untested.

**Recall questions after the stage:**
1. What is change failure rate? Must say: the share of deploys that need a fix or rollback.
2. Which open question would you take first and why? Must say: a reason tied to a risk.
3. What proves the project is finished? Must say: teardown confirmed and the retro written.

<details><summary>Answer points (tutor only)</summary>

1. The share of deploys needing a fix or rollback.
2. Answers vary; the reason must name a risk.
3. Resources gone and the retro written.

</details>

**Done when:** the retro is written, the group is confirmed gone, and the learner has the Evidence Ledger.

## Phase end: Evidence Ledger and senior questions

After the last stage of each phase, the tutor asks the learner to report:
- **Ran & Passed:** the commands and runs the learner ran, with output or run links.
- **Read statically:** the lines reviewed but not executed.
- **Untested:** anything still not run (for example the failing-test red run, the reviewer gate, the throwaway destroy).

Phase 0 interview questions:
1. Why does a workflow file have to be at the repo root?
2. What would a reviewer check first in a workflow file?
3. Which line in `deploy.yml` decides what a push can change?
4. How would you show that a workflow reads no secret value?

<details><summary>Answer hints (tutor only)</summary>

1. GitHub reads workflows only from there (`code/README.md:9`).
2. The `permissions` block and the triggers.
3. `on:` and the `branches` list (`deploy.yml:5-7`).
4. Only `secrets.*` and `vars.*` references appear, never a literal (`test_workflows.py:91-95`).

</details>

Phase 1 interview questions:
1. Why no client secret?
2. What three values does an Entra federated credential check?
3. What breaks if the repository is renamed?
4. Why is `Contributor` on the group enough for the pipeline?

<details><summary>Answer hints (tutor only)</summary>

1. Nothing long-lived to leak or rotate (ADR-001).
2. Issuer, audience and subject.
3. The subject no longer matches; login fails.
4. It can update apps and delete the group, but cannot grant roles.

</details>

Phase 2 interview questions:
1. Why are the Azure IDs secrets when they are not passwords?
2. Why are the four names variables?
3. What does masking in the logs not protect against?
4. Where should a new secret value go, and where should it never go?

<details><summary>Answer hints (tutor only)</summary>

1. They are identifiers; keeping them secret limits attack surface.
2. They are names, not credentials.
3. Transformed or split values can leak.
4. GitHub secrets or Key Vault; never a file or a chat.

</details>

Phase 3 interview questions:
1. Why test workflow files offline?
2. What does the GUID test catch, and what does it miss?
3. Why parametrize the tests?
4. What is the risk of a test that only checks key names?

<details><summary>Answer hints (tutor only)</summary>

1. Fast, no network, catches config mistakes before a push.
2. Literal IDs in files; it misses wrong but valid values.
3. One body, many files.
4. It passes a workflow that does the wrong thing with the right keys.

</details>

Phase 4 interview questions:
1. What does concurrency protect?
2. Why tag with the SHA?
3. What does a green smoke test not prove?
4. What is the difference between CI and CD in this workflow?

<details><summary>Answer hints (tutor only)</summary>

1. Overlapping deploys and cut-off deploys.
2. One commit per image, a clean rollback target.
3. That the agent answers a chat (DESIGN section 13, question 4).
4. CI checks changes (here, the offline tests); CD puts the build in an environment.

</details>

Phase 5 interview questions:
1. Why is the destroy manual?
2. Why does the check run before the login?
3. Why share the concurrency group with deploy?
4. What would you add before a destroy in a team?

<details><summary>Answer hints (tutor only)</summary>

1. Deletion is irreversible (DESIGN D7).
2. A wrong word must not cause an Azure call.
3. A destroy must never race a deploy.
4. An environment with a reviewer and a second identity (DESIGN open questions 1 and 2).

</details>

Phase 6 interview questions:
1. What is the unit of rollback?
2. What does `/health` check?
3. Why revert instead of force-push?
4. What is the cost of a rollback that needs a rebuild?

<details><summary>Answer hints (tutor only)</summary>

1. The revision; the old image must still exist.
2. Liveness of the process, not the agent (DESIGN section 13, question 4).
3. History keeps the evidence.
4. Lead time, and a longer outage.

</details>

Phase 7 interview questions:
1. What does `needs:` change?
2. Why pin actions to SHAs?
3. What does an environment reviewer protect against?
4. Why does the environment change the OIDC subject?

<details><summary>Answer hints (tutor only)</summary>

1. The deploy waits for the test and is skipped when it fails.
2. A moved tag can change code (DESIGN section 8).
3. A human approves each deploy; an approved bad build still gets through.
4. The token carries the environment name, so the subject changes (ADR-001).

</details>

Phase 8 interview questions:
1. What is lead time, and how did you measure it?
2. What is change failure rate?
3. Which open question would you take first?
4. What is the one thing the pipeline still misses?

<details><summary>Answer hints (tutor only)</summary>

1. Commit to live; from the run times.
2. Share of deploys that need a fix or rollback.
3. Usually the identity split (DESIGN open question 1).
4. Agent behaviour after the deploy (DESIGN section 13, question 4).

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase gates (tutor reminders)

- Do not push to `main` until phase 2 is complete. A push without secrets fails at login.
- Keep the destroy run for last, and run the right word only on a throwaway group.
- End every session with the teardown rule at the top.
