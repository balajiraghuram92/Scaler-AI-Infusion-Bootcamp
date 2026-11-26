# p17 Deploy it yourself: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep the answer keys hidden until the learner has answered.

- Learner folder: `excersices/Capstone-Practice/p17-inventory-deploy-by-hand/`. Mirror the reference layout inside it: `code/deploy/`, `code/deploy/docker/`, `code/tests/`. All "Files" paths are relative to the learner folder.
- Reference: `excersices/AWS-Capstone-Projects/p17-inventory-deploy-by-hand/code/`. All "Reference" paths and line numbers are relative to that folder. The reference was never run, so it can be wrong. Check the "Known reference issues" line of each stage before the learner runs anything.
- The app is p15's. Its code is at `excersices/AWS-Capstone-Projects/p15-inventory-start-here/code/` (or the learner's own copy).

**Cost rule (read before every stage).** Billing starts with the first billable resource: the Container Registry (Basic, a daily fee), the PostgreSQL Flexible Server (B1ms, the largest cost, billed hourly while it exists), Log Analytics (per GB ingested), and Key Vault (per operation, small). Container Apps are near free while scaled to zero. Stages 2.2, 3.3, 4.1, 4.2, 6.1 to 6.3 and 7.2 create or run billable resources. Price check on the day: DESIGN section 11 (`docs/DESIGN.md:157-162`) is an estimate.
- Every stage ends with `bash code/deploy/99-teardown.sh` when the learner stops working. Stages before 02 have no group yet, so they end with `az group exists --name "$RG_NAME"`, which must print `false`.
- Teardown deletes the group, so the next session starts again at stage 2.1. Key Vault keeps its name for 90 days after the group is deleted. Before re-running 03, either purge the vault (`az keyvault purge --name "$KV_NAME"`) or change `KV_NAME` in `01-env.sh`.
- Never run 03 twice in one group. Its header says it is not idempotent.

## Module warm-up (once, before Phase 1)

1. Why does every script `source` one names file and call `require_set` before it touches Azure?
2. Why does the API's revision hold `keyvaultref:` and not the secret value?
3. What do `set -euo pipefail` and `-o tsv` each change in a script that calls `az`?
4. Why is one resource group the unit of cost and cleanup?

<details><summary>Answer key (tutor only)</summary>

1. One place for names (no drift between scripts). Placeholders and blanks stop the run before any billable call (`01-env.sh:29-42`).
2. The value stays in Key Vault. The revision stores a reference, and the managed identity reads the value at start. Rotation needs no redeploy (ADR-002, `docs/adr/ADR-002-key-vault-references-not-env-values.md`).
3. `-e` stops on the first failing command, `-u` stops on an unset variable, `pipefail` makes a pipe fail if any part fails. `-o tsv` gives a plain value with no quotes or JSON, so it can go into a variable.
4. Deleting the group removes every resource inside it, so nothing is left billing (DESIGN D8).

</details>

## Phase 0: Prerequisites (not scripted)

Delivers: an Azure subscription you can bill-check, Docker running, and a budget alert. Done when: `az account show --query name -o tsv` prints your subscription, `docker info` works, and the budget is listed in Cost Management.

### Stage 0.1: Subscription and budget

**Goal:** the right subscription is selected and a budget alert exists before anything billable is created.

**Files the learner creates or edits:** none in the repo. Notes go in the learner's own notebook (subscription name, budget amount, alert percentages). No keys or passwords.

**Reference:** `code/README.md:9-14` (what you need first), `docs/PHASES.md:7` (phase 0 row), `docs/DESIGN.md:157-162` (cost estimate).

**Concepts to look up:** `az login`, `az account list`, `az account set --subscription`, `az account show --query name -o tsv`, Cost Management budgets (portal, or `az consumption budget create`; check the flags with `--help`, not verified in this review).

**Concept questions before coding:**
1. What does `az account set` change, and what does `az login` do?
2. Does a budget stop spending? (It alerts. It does not cap.)

<details><summary>Answer key (tutor only)</summary>

1. `az login` signs you in. `az account set` picks the subscription that later commands use. Both are needed; the wrong one bills the wrong account.
2. No. A budget sends alerts. Spend keeps going until resources are deleted. That is why teardown matters.

</details>

**Pseudocode:**
1. Run `az login` in your terminal.
2. List subscriptions with `az account list`, and read the names.
3. Select one with `az account set --subscription <name or id>`.
4. Confirm with `az account show --query name -o tsv`.
5. Create a monthly budget with a low amount and alerts at 80 and 100 percent.

**Learner writes:**
- Notes: the subscription name, the budget amount, the alert percentages.
- Nothing else. There is no code in this stage.

**Review checklist (tutor):**
1. The subscription named in the notes is the one `az account show` prints.
2. The budget exists in Cost Management with at least one alert.
3. The notes contain no key, password or token.
4. `AZ_SUBSCRIPTION_ID` (set in stage 1.1) will be this subscription's ID.

**Common mistakes:**
- Creating the budget after the first resource. Check the order of the notes.
- Selecting a shared work subscription. Compare the name with what the learner expects.
- Pasting `AZURE_API_KEY` into the notes. Tell the learner to delete it.

**Verify:** `az account show --query name -o tsv` prints the intended subscription. The budget is listed under Cost Management > Budgets. Pass: both show the same subscription.
Teardown: nothing is billable yet. Run `az group list --query "[].name" -o tsv` and confirm no group for this project is listed.

**Known reference issues:** none in code. The reference has no budget script. Cost figures are estimates (DESIGN section 11).

**Recall questions after the stage:**
1. What does `az account set` change for later commands? Must say: the default subscription for `az` calls.
2. Why is a budget an alert and not a cap? Must say: spend continues until resources are deleted.
3. Which Azure unit holds all billable resources here? Must say: the resource group (DESIGN section 3).

<details><summary>Answer points (tutor only)</summary>

1. The default subscription for every later `az` command.
2. It only notifies. Only deleting resources stops charges.
3. The resource group, deleted by `99-teardown.sh`.

</details>

**Done when:** the subscription check and the budget check both pass, and the learner has confirmed no project group exists.

### Stage 0.2: Tools check

**Goal:** Azure CLI, Docker and `openssl` answer, and the learner knows the machine's CPU architecture.

**Files the learner creates or edits:** none.

**Reference:** `code/README.md:7-14` (requirements), `code/deploy/05-build-and-push.sh:4` (why `linux/amd64`).

**Concepts to look up:** `docker info`, `docker info --format '{{.OSType}} {{.Architecture}}'`, `uname -m`, `openssl rand -hex 32`, `az version`.

**Concept questions before coding:**
1. Why does script 05 pass `--platform linux/amd64`?
2. Why do scripts use `openssl rand -hex` and not base64 for the database password?

<details><summary>Answer key (tutor only)</summary>

1. Container Apps runs amd64 images. An Apple Silicon machine builds arm64 by default, which fails with `exec format error` in the cloud.
2. Hex uses only letters and digits, so the password needs no URL escaping in `database-url` (`code/deploy/03-postgres.sh:38`).

</details>

**Pseudocode:**
1. Check the Azure CLI answers (`az version`).
2. Check Docker is running (`docker info`).
3. Read the architecture (`uname -m`, and the Docker architecture).
4. Check `openssl` makes a value (`openssl rand -hex 4`). Do not save the output.

**Learner writes:** nothing. Notes: the architecture and the three versions.

**Review checklist (tutor):**
1. The learner says `arm64` or `x86_64` from `uname -m`, and knows script 05 forces amd64 anyway.
2. `docker info` returns server details, not an error.
3. `openssl` output is not saved anywhere.
4. The learner can say why scripts need Docker only in stage 5.2.

**Common mistakes:**
- Docker Desktop installed but not started. `docker info` shows a connection error.
- WSL without Docker Desktop integration. `docker` is missing inside WSL.
- Treating the `openssl` test value as a secret to keep. It is a throwaway.

**Verify:** `docker info --format '{{.OSType}} {{.Architecture}}'` prints `linux` and an architecture. `az version` prints the CLI version. Pass: both answer.
Teardown: nothing billable. Run `az group list --query "[].name" -o tsv` and confirm nothing from this project is listed.

**Known reference issues:** none. The reference README has no "Verify on first install" section (`code/README.md` ends at "Review pass"). Treat the Azure CLI flags in these scripts as unverified until the first run.

**Recall questions after the stage:**
1. Why must the image platform be amd64 on an Apple Silicon machine? Must say: Container Apps runs amd64.
2. What does Docker's `info` check prove? Must say: the Docker daemon is reachable.
3. Why is a random value from `openssl` not written to a file? Must say: it would be a secret at rest; it goes to Key Vault only.

<details><summary>Answer points (tutor only)</summary>

1. The cloud runs amd64, so an arm64 image fails to start.
2. The daemon is running and reachable from this shell.
3. Secrets stay out of files. They go to Key Vault in stage 3.2.

</details>

**Done when:** `docker info` and `az version` both answer, and the learner has named the architecture.

## Phase 1: Names (01-env.sh)

Delivers: one names file with every value set and no secret in it, and a fail-fast check. Done when: the file sources cleanly, no `REPLACE-ME` value is left, and `require_set` prints `ok`.

### Stage 1.1: Fill the names file

**Goal:** `code/deploy/01-env.sh` exports the 16 names the scripts need, with values the learner chose.

**Files the learner creates or edits:** `code/deploy/01-env.sh`.

**Reference:** `code/deploy/01-env.sh:7-22` (the exports). Line 15 is `PG_VERSION`, line 16 is `MY_PUBLIC_IP`, line 22 is `IMAGE_TAG`.

**Concepts to look up:** `export`, shell variable versus environment variable, quoting with `"..."`, Key Vault name rules (3 to 24 letters, digits and hyphens), registry name rules (5 to 50 letters and digits, no hyphens), `AZ_LOCATION` (a region with PostgreSQL and Container Apps quota).

**Concept questions before coding:**
1. Why are names in one file, and not typed into each script?
2. Why must `PG_ADMIN` not be `admin` or `postgres` (`01-env.sh:13`)?

<details><summary>Answer key (tutor only)</summary>

1. Every script reads the same values, so a rename happens once. Re-running the steps with other names needs one edit (DESIGN N4).
2. Those are the common default logins. Azure refuses them for PostgreSQL, and a guessable admin name helps an attacker.

</details>

**Pseudocode:**
1. Start from the reference file's header and the `set -euo pipefail` line (`01-env.sh:5`). Keep the same header comment.
2. Write one `export NAME="value"` line for each of the 16 names. Use the same names as the reference.
3. Keep `PG_DB` and `PG_VERSION` as in the reference, or change `PG_VERSION` after checking the region's offer.
4. Replace each placeholder with a value you chose. Check each name against its length and character rules.
5. Put your public IPv4 address in `MY_PUBLIC_IP`. Do not put any password or key here.

**Learner writes:**
- The shebang line and the header comment.
- `set -euo pipefail`.
- Sixteen `export` lines, in the reference's order.
- Nothing secret.

**Review checklist (tutor):**
1. All 16 names are exported and spelled as in `01-env.sh:7-22`.
2. `ACR_NAME` has only letters and digits. `KV_NAME` is 3 to 24 characters.
3. `PG_ADMIN` is not `admin` or `postgres`.
4. `MY_PUBLIC_IP` is a single IPv4 address.
5. No value looks like a key, password or token.

**Common mistakes:**
- Hyphens in `ACR_NAME`. Spot it by the name's characters, then point at `01-env.sh:10`.
- A name already taken somewhere in Azure. It fails later in 02 or 03. Ask the learner to check with `az acr check-name --name <name>` (verify flags with `--help`).
- `IMAGE_TAG` left as the placeholder. `require_set` will catch it in stage 1.2.

**Verify:** from `excersices/Capstone-Practice/p17-inventory-deploy-by-hand/`, run `bash -c 'source code/deploy/01-env.sh && echo "$ACR_NAME $KV_NAME $RG_NAME"'`. It prints the three names with no `REPLACE-ME`.
Teardown: nothing created. Run `bash -c 'source code/deploy/01-env.sh && az group exists --name "$RG_NAME"'` and confirm it prints `false`.

**Known reference issues:** none in the values. The `APP_CODE_DIR` path is in the next stage.

**Recall questions after the stage:**
1. Why does `ACR_NAME` reject hyphens? Must say: registry names allow only letters and digits.
2. Why do the names live in a file and not in your shell history? Must say: the file is repeatable, and no secret is in it.
3. What does `PG_VERSION` control and why check it on the day? Must say: the offered PostgreSQL versions differ by region.

<details><summary>Answer points (tutor only)</summary>

1. The Azure rule for registry names.
2. Repeatable and reviewable. Secrets are the thing that must never be in a file.
3. The PostgreSQL version Azure offers in the chosen region.

</details>

**Done when:** the verify command prints three names and none is a placeholder.

### Stage 1.2: require_set and the p15 path

**Goal:** `require_set` exits with status 1 and names the first bad variable, and `APP_CODE_DIR` points at a real p15 `code/` folder from the learner's layout.

**Files the learner creates or edits:** `code/deploy/01-env.sh` (the lower part).

**Reference:** `code/deploy/01-env.sh:24-27` (paths), `code/deploy/01-env.sh:29-42` (`require_set`).

**Concepts to look up:** `BASH_SOURCE[0]`, `dirname`, `$( cd ... && pwd )`, indirect expansion `${!name}`, `[[ -z "$v" || "$v" == REPLACE-ME* ]]` (glob match), `exit 1` in a sourced file, `>&2`.

**Concept questions before coding:**
1. Why does `require_set` loop and report every bad name, not just the first?
2. What does `exit 1` do if you `source` the file in your interactive shell?

<details><summary>Answer key (tutor only)</summary>

1. A single run then shows the full list, so the learner fixes all of them at once.
2. It closes the shell itself. That is why the checks run with `bash -c '...'`.

</details>

**Pseudocode:**
1. Compute `DEPLOY_DIR` from `BASH_SOURCE[0]`, so the scripts work from any folder.
2. Compute `DOCKER_DIR` from `DEPLOY_DIR`.
3. Compute `APP_CODE_DIR` for the p15 `code/` folder. Verify the folder exists after the `cd`.
4. Write `require_set()` with a loop over all 16 names. For each name, read the value with `${!name}`.
5. If the value is empty or starts with `REPLACE-ME`, print a message naming the variable (never its value) to stderr, and set a flag.
6. After the loop, `exit 1` if the flag is set.

**Learner writes:**
- The three path lines.
- `require_set()` with the name loop and the flag.

**Review checklist (tutor):**
1. The loop lists all 16 names, the same set as the exports (compare `01-env.sh:31-32`).
2. The placeholder test catches both empty and `REPLACE-ME*`.
3. The error message names the variable and never prints its value.
4. `APP_CODE_DIR` resolves: `ls "$APP_CODE_DIR/app"` shows `api.py`, `db`, `agent`, `core`, `ui.py`.
5. `set -euo pipefail` is still the first executable line.

**Common mistakes:**
- The loop list drifts from the exports. A missing name passes silently. Compare the two lists.
- `[ "$v" == REPLACE-ME ]` matches only the exact text. The reference uses a glob in `[[ ]]`.
- The p15 path is relative to the reference layout. From the learner folder, `../../../` points at `excersices/`, so `p15-inventory-start-here` is missing. The `export` inside `$( )` hides the failure, so the path is empty until `docker build` fails. Fix it by setting `APP_CODE_DIR` to the learner's own p15 copy, or by resolving from the repo root.

**Verify:**
- `bash -c 'source code/deploy/01-env.sh && require_set && echo ok'` prints `ok` when everything is filled.
- With one placeholder left, the same command prints `ERROR: <NAME> is still a placeholder` and `echo $?` gives `1`.
- `bash -c 'source code/deploy/01-env.sh && ls "$APP_CODE_DIR/app"'` lists the p15 app.
Teardown: nothing created. Use `az group exists` as in stage 1.1.

**Known reference issues:**
- `code/deploy/01-env.sh:27` builds `APP_CODE_DIR` from the reference layout. It fails silently from `excersices/Capstone-Practice/`. Set the path for the learner's layout (see the common mistakes).

**Recall questions after the stage:**
1. Why use `${!name}` in the loop? Must say: indirect expansion reads the variable named by `name`.
2. Why does the check run in `bash -c` and not in your shell? Must say: `exit` would close the shell.
3. Why does a failed `$( )` in an `export` not stop `set -e`? Must say: the exit status comes from `export`, which succeeds.

<details><summary>Answer points (tutor only)</summary>

1. It reads the variable whose name is in `name`.
2. The exit ends the shell that sourced the file.
3. `export VAR="$(cmd)"` returns the status of `export`, so `set -e` does not catch the failed `cmd`.

</details>

**Done when:** both verify commands behave as described, and `ls "$APP_CODE_DIR/app"` shows the app.

## Phase 2: Resource group and registry (02-resource-group-and-registry.sh)

Delivers: the resource providers, the resource group, and a Basic registry with the admin user off. Done when: `az acr show --name "$ACR_NAME" --query provisioningState -o tsv` prints `Succeeded`.

### Stage 2.1: Providers and resource group

**Goal:** the five resource providers are registered and `$RG_NAME` exists in `$AZ_LOCATION`.

**Files the learner creates or edits:** `code/deploy/02-resource-group-and-registry.sh` (lines 1 to 15 of the reference's shape).

**Reference:** `code/deploy/02-resource-group-and-registry.sh:4-15`. Lines 8 (subscription), 10-13 (providers), 15 (group).

**Concepts to look up:** `source "$(dirname "$0")/01-env.sh"`, `az account set --subscription`, `az provider register --namespace --wait --output none`, `az group create --name --location`.

**Concept questions before coding:**
1. Why register the providers before creating resources?
2. Why does the provider loop use `--wait`?

<details><summary>Answer key (tutor only)</summary>

1. A new subscription may not have the provider for App, Registry, PostgreSQL, Key Vault or Log Analytics. Creation fails until it is registered.
2. Registration takes time. `--wait` blocks until it completes, so the next command does not race it.

</details>

**Pseudocode:**
1. Write the shebang, a usage comment, and `set -euo pipefail`.
2. Source `01-env.sh` with a path relative to the script (`dirname "$0"`), then call `require_set`.
3. Set the subscription from `$AZ_SUBSCRIPTION_ID`.
4. Loop over the five provider namespaces (App, ContainerRegistry, DBforPostgreSQL, KeyVault, OperationalInsights). Register each with `--wait --output none`.
5. Create the resource group in `$AZ_LOCATION`.

**Learner writes:**
- Shebang, usage comment, `set -euo pipefail`.
- The source line and `require_set`.
- The subscription line.
- A `for provider in ...; do ... done` loop over the five names.
- The `az group create` line.

**Review checklist (tutor):**
1. The five provider names are exact. `Microsoft.DBforPostgreSQL` has the capital letters from `02:11`.
2. The subscription comes from `$AZ_SUBSCRIPTION_ID`, not a pasted GUID.
3. Every `az` call has `--output none`, except where a value is printed.
4. The group uses `$RG_NAME` and `$AZ_LOCATION`.

**Common mistakes:**
- `Microsoft.Postgres` as the provider name. The error says the namespace is unknown. Point at `02:11`.
- Running the script in a shell that has not sourced the names.
- Skipping `require_set`. Then a placeholder reaches Azure.

**Verify:** from `excersices/Capstone-Practice/p17-inventory-deploy-by-hand/`, run `bash code/deploy/02-resource-group-and-registry.sh` (this creates the group). Then `az group exists --name "$RG_NAME"` prints `true`.
Teardown: the group is free by itself. End the stage with `bash code/deploy/99-teardown.sh`, then `az group exists --name "$RG_NAME"` prints `false`.

**Known reference issues:** none for this stage. DESIGN section 9 says 02 is safe to re-run. That is not verified.

**Recall questions after the stage:**
1. Why register providers at all? Must say: a new subscription lacks them, so creation fails.
2. What is the resource group's job here? Must say: the boundary for cost and cleanup.
3. What does `source` do to the names? Must say: it loads them into the current script.

<details><summary>Answer points (tutor only)</summary>

1. Creation of the services fails until the provider is registered.
2. One delete removes everything inside it.
3. It runs the file in the current shell, so the `export` lines take effect.

</details>

**Done when:** `az group exists --name "$RG_NAME"` printed `true` before teardown, and the learner ended the stage with teardown.

### Stage 2.2: Registry with admin off

**Goal:** a Basic Container Registry exists with the admin user disabled, and its login server is printed.

**Files the learner creates or edits:** `code/deploy/02-resource-group-and-registry.sh` (the registry lines).

**Reference:** `code/deploy/02-resource-group-and-registry.sh:16-20`.

**Concepts to look up:** `az acr create --sku Basic --admin-enabled false`, `az acr show --query loginServer -o tsv`, `az acr show --query adminUserEnabled -o tsv`. Admin user versus managed identity (DESIGN D4).

**Concept questions before coding:**
1. Why is the admin user disabled?
2. What does the Basic SKU give up compared with Premium?

<details><summary>Answer key (tutor only)</summary>

1. Admin credentials would be a second long-lived secret to protect. Pulls use the managed identity's `AcrPull` role instead (DESIGN D4).
2. Premium adds private endpoints and geo-replication. Basic is enough for a demo, and it costs less.

</details>

**Pseudocode:**
1. Create the registry in `$RG_NAME` and `$AZ_LOCATION` with the name `$ACR_NAME`.
2. Pass `--sku Basic` and `--admin-enabled false`.
3. Print the login server with `az acr show --query loginServer -o tsv`.

**Learner writes:**
- The `az acr create` command with its four flags (`--name`, `--resource-group`, `--location`, `--sku`, `--admin-enabled`).
- The echo line with the login server.

**Review checklist (tutor):**
1. `--admin-enabled false` is present and exact.
2. No command in the script reads admin credentials (`az acr credential show` must not appear).
3. The name comes from `$ACR_NAME`.
4. The output lines do not print any credential.

**Common mistakes:**
- `--admin-enabled true` copied from a tutorial. Point at `02:17`.
- A registry name with hyphens. The create fails before billing starts. Point at `01-env.sh:10`.
- A different resource group in the create than in `$RG_NAME`.

**Verify:** `az acr show --name "$ACR_NAME" --query provisioningState -o tsv` prints `Succeeded`. `az acr show --name "$ACR_NAME" --query adminUserEnabled -o tsv` prints `false`.
Teardown: the registry bills daily. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:** none in code. The admin-user setting is intentional (D4).

**Recall questions after the stage:**
1. Why is `adminUserEnabled` false? Must say: no second long-lived secret.
2. What is the registry login server used for? Must say: the image name prefix in 05 and 06.
3. What does Basic give up? Must say: private endpoints and geo-replication.

<details><summary>Answer points (tutor only)</summary>

1. Pulls use the identity, so no admin password exists.
2. It is the host part of every image reference.
3. Premium features such as private endpoints.

</details>

**Done when:** both checks print the expected values, and the learner ended with teardown.

## Phase 3: Key Vault and PostgreSQL (03-postgres.sh)

Delivers: a Key Vault with RBAC, four secrets, a PostgreSQL server and database, and the `database-url` secret. Done when: the vault lists four names and the server state is `Ready`.

### Stage 3.1: Key Vault and the officer role

**Goal:** a Key Vault with RBAC on, and the learner's user holds `Key Vault Secrets Officer` on it. The required variables are checked.

**Files the learner creates or edits:** `code/deploy/03-postgres.sh` (lines 1 to 20 of the reference's shape).

**Reference:** `code/deploy/03-postgres.sh:6-12` (strict mode, source, placeholder and variable checks), `code/deploy/03-postgres.sh:14-20` (vault and role).

**Concepts to look up:** `: "${AZURE_API_KEY:?message}"`, `az keyvault create --enable-rbac-authorization true`, `az keyvault show --query id -o tsv`, `az ad signed-in-user show --query id -o tsv`, `az role assignment create --assignee-object-id --assignee-principal-type User --scope`.

**Concept questions before coding:**
1. What does `: "${AZURE_API_KEY:?message}"` do when the variable is unset?
2. Why grant the officer role to yourself, and when should it be removed (DESIGN N5)?

<details><summary>Answer key (tutor only)</summary>

1. It prints the message to stderr and exits. The message names the variable and does not print the value.
2. The learner needs it to write secrets in this stage. Removing it afterwards keeps least privilege (DESIGN section 8).

</details>

**Pseudocode:**
1. Write the header comment, `set -euo pipefail`, the source line, and `require_set`.
2. Add one `:?` check for each of `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`. Give each a message that tells the learner which shell command to run.
3. Create the vault with RBAC enabled, in `$RG_NAME` and `$AZ_LOCATION`.
4. Read the vault ID and your user's object ID.
5. Create the role assignment for `Key Vault Secrets Officer` at the vault scope.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- Three `:?` checks.
- The vault create with `--enable-rbac-authorization true`.
- `KV_ID` and `ME_OBJECT_ID` variables.
- The role assignment.

**Review checklist (tutor):**
1. The three `:?` messages name the variable and do not expand it (no `$AZURE_API_KEY` inside the message).
2. The vault has `--enable-rbac-authorization true`.
3. The role name is `Key Vault Secrets Officer`, exact.
4. The scope is the vault ID (`$KV_ID`), not the resource group.
5. `--assignee-principal-type User` is present.

**Common mistakes:**
- The role at resource-group scope. It works, but it is wider than needed. Point at `03:19-20`.
- Missing `--assignee-principal-type User`. The lookup of the object fails.
- `az ad signed-in-user show` fails when logged in as a service principal. Note it for later.

**Verify:** `az keyvault show --name "$KV_NAME" --query properties.enableRbacAuthorization -o tsv` prints `true`. `az role assignment list --scope "$(az keyvault show --name "$KV_NAME" --query id -o tsv)" --query "[].roleDefinitionName" -o tsv` lists `Key Vault Secrets Officer`.
Teardown: vault costs are per operation and small. End with `bash code/deploy/99-teardown.sh`. If this stage fails halfway, teardown and start again. Do not re-run 03 in the same group.

**Known reference issues:** the script is not idempotent (its header, `03-postgres.sh:5`). It has no check for an existing vault.

**Recall questions after the stage:**
1. What does `:?` do? Must say: it fails with a message when the variable is unset or empty.
2. Why RBAC and not access policies? Must say: one authorization model, with roles scoped to the resource.
3. Why is the officer role temporary? Must say: it is wider than the apps need.

<details><summary>Answer points (tutor only)</summary>

1. Stops the script early, before billing starts.
2. One model for vault, registry and other resources.
3. Writing secrets needs it; the apps do not.

</details>

**Done when:** both verify commands print the expected values.

### Stage 3.2: kv_set and the three generated secrets

**Goal:** `azure-api-key`, `inventory-api-key` and `pg-admin-password` exist in the vault. No value is printed.

**Files the learner creates or edits:** `code/deploy/03-postgres.sh` (the retry helper and three calls).

**Reference:** `code/deploy/03-postgres.sh:22-34` (`kv_set`), `code/deploy/03-postgres.sh:36-38` (the three calls).

**Concepts to look up:** function syntax, `local`, `for attempt in 1 2 3 4 5 6`, `az keyvault secret set --vault-name --name --value --output none`, `openssl rand -hex 32`, `openssl rand -hex 24`, `return 1`.

**Concept questions before coding:**
1. Why does `kv_set` retry? (Role assignments take a minute or two.)
2. Why hex for the password?

<details><summary>Answer key (tutor only)</summary>

1. The officer role from stage 3.1 is not yet effective. Writes fail for a short time (DESIGN section 9).
2. Hex has no characters that need escaping in a URL (`03-postgres.sh:38`).

</details>

**Pseudocode:**
1. Define `kv_set` with two parameters, the secret name and the value. Store them in `local` variables.
2. Loop six attempts. Call `az keyvault secret set` for the name and value. On success, `return 0`.
3. On failure, print an attempt message to stderr and `sleep 20`. After six failures, print an error and `return 1`.
4. Call `kv_set` for `azure-api-key` with `$AZURE_API_KEY`.
5. Call `kv_set` for `inventory-api-key` with `openssl rand -hex 32`, and for `pg-admin-password` with `openssl rand -hex 24`.

**Learner writes:**
- The `kv_set` function (six attempts, 20 seconds apart).
- Three `kv_set` calls with the exact secret names.

**Review checklist (tutor):**
1. Six attempts and a 20-second sleep (`03:25-30`).
2. The three secret names match exactly: `azure-api-key`, `inventory-api-key`, `pg-admin-password`.
3. No `echo` or `printf` prints a value.
4. The learner has decided on `2>/dev/null` (see known issues). Ask why it is there.
5. `local` is used for the function's variables.

**Common mistakes:**
- A secret name typo. Stage 6.2 then fails with a Key Vault reference error. Compare with `06:31-32`.
- Printing `$value` in an error message.
- `2>/dev/null` hides the real reason for a failed write. The error shown is only the retry message.

**Verify:** `az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv` lists `azure-api-key`, `inventory-api-key` and `pg-admin-password`. Do not run `secret show` where logs are shared.
Teardown: end with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- `03-postgres.sh:26` sends stderr to `/dev/null`, so the real Key Vault error is never shown. Ask the learner to decide whether to show the last error.
- ADR-002 (Consequences): `az keyvault secret set --value` puts the value on the command line, visible in the process list on a shared machine.

**Recall questions after the stage:**
1. Why retry the write? Must say: the role takes a minute or two to apply.
2. What is the cost of `2>/dev/null`? Must say: a real error is hidden.
3. Where do the generated values go? Must say: only into Key Vault, never printed.

<details><summary>Answer points (tutor only)</summary>

1. Eventual consistency of role assignments.
2. The learner cannot tell a permission error from a bad name.
3. Key Vault only.

</details>

**Done when:** the vault lists three names and no value appeared in the output.

### Stage 3.3: PostgreSQL server, firewall and database-url

**Goal:** a PostgreSQL Flexible Server exists in state `Ready`, with a firewall rule for your IP and one for Azure services, a database named `$PG_DB`, and the `database-url` secret. This stage starts the largest charge in the project.

**Files the learner creates or edits:** `code/deploy/03-postgres.sh` (lines 40 to 62 of the reference's shape).

**Reference:** `code/deploy/03-postgres.sh:40-46` (server), `code/deploy/03-postgres.sh:48-50` (firewall), `code/deploy/03-postgres.sh:52-58` (database and URL), `code/deploy/03-postgres.sh:60-62` (output).

**Concepts to look up:** `az postgres flexible-server create --tier Burstable --sku-name Standard_B1ms --storage-size 32 --public-access --admin-user --admin-password --version --yes`, `az postgres flexible-server firewall-rule create --start-ip-address --end-ip-address`, `az postgres flexible-server db create`, `az postgres flexible-server show --query fullyQualifiedDomainName -o tsv`, the URL form `postgresql+psycopg://user:password@host:5432/db?sslmode=require`, `unset`.

**Concept questions before coding:**
1. What does the firewall rule from `0.0.0.0` to `0.0.0.0` allow?
2. Why does the URL go straight to Key Vault and not to a variable you print?

<details><summary>Answer key (tutor only)</summary>

1. It admits every Azure service. Any tenant's service can reach the port and try the password. This is the known weakness (DESIGN section 8, section 12 item 2).
2. The URL contains the password. Writing it to Key Vault directly keeps it out of output and logs.

</details>

**Pseudocode:**
1. Read `pg-admin-password` from Key Vault into `PG_PASSWORD` with `--query value -o tsv`.
2. Create the server with `$PG_SERVER`, `$PG_ADMIN`, `$PG_VERSION`, Burstable B1ms, 32 GB, and `--public-access "$MY_PUBLIC_IP"`, with `--yes`.
3. Create the firewall rule `allow-azure-services` with the range `0.0.0.0` to `0.0.0.0`.
4. Create the database `$PG_DB`.
5. Read the server's FQDN. Build the URL with `sslmode=require` and call `kv_set database-url`.
6. `unset PG_PASSWORD`. Echo the server name. List the secret names.

**Learner writes:**
- The `PG_PASSWORD` read.
- The server create with all its flags.
- The Azure-services firewall rule.
- The database create.
- `PG_FQDN`, the `database-url` call, `unset`.
- The output lines (server name and secret list).

**Review checklist (tutor):**
1. `--public-access` uses `$MY_PUBLIC_IP`, and the learner knows what happens when the IP changes.
2. The URL includes `?sslmode=require`.
3. `database-url` is written through `kv_set`, never echoed.
4. `unset PG_PASSWORD` is present.
5. The line matches the test in `tests/test_scripts.py:41`: no literal `password=` assignment.
6. The learner has read the comment at `03-postgres.sh:48`. It cites "DESIGN D10", which does not exist (see known issues).

**Common mistakes:**
- The region has no B1ms offer. Point the learner to `az postgres flexible-server list-skus --location <region>` (`docs/PHASES.md:27`).
- The URL without `sslmode=require`. The app's TLS requirement fails.
- The IP changed since 03. Stage 7.2 fails with the firewall message.

**Verify:** `az postgres flexible-server show --resource-group "$RG_NAME" --name "$PG_SERVER" --query state -o tsv` prints `Ready`. `az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv` lists four names.
Teardown: this stage bills while the server exists. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- `03-postgres.sh:48` says "See DESIGN D10". p17's DESIGN has decisions D1 to D8 only. The item meant is DESIGN section 12 item 2, or p15 D10 (open question 2).
- The app connects as the PostgreSQL admin login (`03-postgres.sh:57`, DESIGN section 8 review, open item 5, p15 open items table).
- Secret values are argv-visible through `kv_set` (ADR-002).

**Recall questions after the stage:**
1. What does `sslmode=require` protect? Must say: the connection is encrypted in transit.
2. Why does the app use the admin login here? Must say: the reference's shortcut, flagged as open item 5.
3. Why is the Azure-services rule a risk? Must say: any Azure tenant's service can reach the server.

<details><summary>Answer points (tutor only)</summary>

1. Encryption in transit between the app and the server.
2. Simplicity. A least-privilege role is the next step.
3. It widens the reachable surface beyond your own network.

</details>

**Done when:** the server is `Ready`, the vault lists four names, and the learner ended with teardown.

## Phase 4: Container Apps environment (04-container-apps-env.sh)

Delivers: a Log Analytics workspace (30-day retention) and a Container Apps environment connected to it. Done when: the environment's `provisioningState` is `Succeeded`.

### Stage 4.1: Log Analytics workspace

**Goal:** a workspace with 30-day retention exists, and its customer ID and shared key are in shell variables only.

**Files the learner creates or edits:** `code/deploy/04-container-apps-env.sh` (lines 1 to 15 of the reference's shape).

**Reference:** `code/deploy/04-container-apps-env.sh:8` (extension), `code/deploy/04-container-apps-env.sh:10-15` (workspace and keys).

**Concepts to look up:** `az extension add --name containerapp --upgrade --yes`, `az monitor log-analytics workspace create --retention-time 30`, `workspace show --query customerId -o tsv`, `workspace get-shared-keys --query primarySharedKey -o tsv`.

**Concept questions before coding:**
1. Why 30 days of retention?
2. Why does the shared key stay in a shell variable and not in a file?

<details><summary>Answer key (tutor only)</summary>

1. Enough time to debug a failed deploy, with less ingestion cost than a long period (DESIGN section 3, Log Analytics row).
2. A file would be a secret at rest. A variable lives only in the shell session.

</details>

**Pseudocode:**
1. Write the header, strict mode, source and `require_set`.
2. Add the containerapp extension with `--upgrade --yes`.
3. Create the workspace with `$LA_NAME` and 30 days of retention.
4. Read the customer ID into `LA_CUSTOMER_ID`.
5. Read the primary shared key into `LA_SHARED_KEY`.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- The extension line.
- The workspace create.
- The two reads.

**Review checklist (tutor):**
1. Retention is 30 (`--retention-time 30`).
2. The shared key is the primary one.
3. The shared key is not echoed or saved.
4. The commands use `--resource-group "$RG_NAME"` and `--workspace-name "$LA_NAME"`.

**Common mistakes:**
- Using `secondarySharedKey`. It works, but the header says primary.
- Forgetting `--resource-group`. The command errors about a missing argument.
- Printing `LA_SHARED_KEY` to check it.

**Verify:** `az monitor log-analytics workspace show --resource-group "$RG_NAME" --workspace-name "$LA_NAME" --query retentionInDays -o tsv` prints `30`.
Teardown: Log Analytics bills per GB ingested, which is small here. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What does retention control? Must say: how long the logs are kept, and so what they cost.
2. Why is the key in a variable? Must say: no secret at rest.
3. What is the workspace for? Must say: container logs (`az containerapp logs show` reads them).

<details><summary>Answer points (tutor only)</summary>

1. The retention period, and the storage cost of the logs.
2. Keeps the secret out of files.
3. Container logs for the apps in this environment.

</details>

**Done when:** retention reads `30` and the learner ended with teardown.

### Stage 4.2: Container Apps environment

**Goal:** the environment `$ACA_ENV` exists, is connected to the workspace, and the shared key is unset.

**Files the learner creates or edits:** `code/deploy/04-container-apps-env.sh` (lines 17 to 21 of the reference's shape).

**Reference:** `code/deploy/04-container-apps-env.sh:17-21`.

**Concepts to look up:** `az containerapp env create --logs-workspace-id --logs-workspace-key`, `unset`, the Consumption environment (no workload profile flags).

**Concept questions before coding:**
1. What is an environment, and what does an app run inside it?
2. What does `unset LA_SHARED_KEY` protect?

<details><summary>Answer key (tutor only)</summary>

1. The shared host for the apps: networking, logs and scale. Apps are created inside it in stage 6.2.
2. It removes the key from the shell's memory after its last use.

</details>

**Pseudocode:**
1. Create the environment with `$ACA_ENV`, `$RG_NAME` and `$AZ_LOCATION`.
2. Pass the workspace customer ID for `--logs-workspace-id`, and the shared key for `--logs-workspace-key`.
3. `unset LA_SHARED_KEY`.
4. Echo which environment and workspace were created.

**Learner writes:**
- The `az containerapp env create` line with both logs flags.
- `unset LA_SHARED_KEY`.
- The echo line.

**Review checklist (tutor):**
1. `--logs-workspace-id` gets the customer ID (`LA_CUSTOMER_ID`), not the resource ID.
2. `unset` runs after the create.
3. No workload profile flags are mixed in (this is the Consumption environment).
4. The echo line prints names only.

**Common mistakes:**
- The resource ID in place of the customer ID. Point at `04:12-13`.
- Environment creation takes several minutes. The learner thinks it hangs.
- An old containerapp extension. Stage 4.1 `--upgrade` fixes it.

**Verify:** `az containerapp env show --name "$ACA_ENV" --resource-group "$RG_NAME" --query properties.provisioningState -o tsv` prints `Succeeded`.
Teardown: the environment is cheap when idle. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What does Consumption mean for cost? Must say: pay per use, with scale to zero.
2. Why is the customer ID needed, not the resource ID? Must say: the CLI flag expects the customer ID.
3. What does `unset` do? Must say: removes the variable from the shell.

<details><summary>Answer points (tutor only)</summary>

1. Idle cost is near zero, and the apps can scale to zero.
2. The flag's contract.
3. Removes the secret from the environment of the shell.

</details>

**Done when:** `provisioningState` is `Succeeded` and the learner ended with teardown.

## Phase 5: Build and push (05-build-and-push.sh)

Delivers: two Dockerfiles, and both images in the registry. Done when: `az acr repository list --name "$ACR_NAME" -o tsv` lists both names, and the api image is `linux/amd64`.

### Stage 5.1: The two Dockerfiles

**Goal:** `code/deploy/docker/Dockerfile.api` and `code/deploy/docker/Dockerfile.web` exist, each with the right requirements file, command and port.

**Files the learner creates or edits:** `code/deploy/docker/Dockerfile.api`, `code/deploy/docker/Dockerfile.web`.

**Reference:** `code/deploy/docker/Dockerfile.api:1-20` (`FROM` line 2, `requirements.txt` lines 10-11, `COPY app/` line 13, user lines 15-17, `EXPOSE` line 19, `CMD` line 20). `code/deploy/docker/Dockerfile.web:1-20` (`requirements-ui.txt` lines 11-12, comment line 10, `COPY app/` line 14, user lines 16-17, `EXPOSE` line 19, `CMD` line 20). The build context's ignore file is p15's `code/.dockerignore:1-9`.

**Concepts to look up:** `FROM python:3.12-slim`, `ENV`, `WORKDIR`, `COPY`, `RUN pip install -r`, `useradd --system --uid 10001`, `USER`, `EXPOSE`, exec-form `CMD`, `uvicorn app.api:create_app --factory`, `python -m app.ui`, Docker layer caching.

**Concept questions before coding:**
1. Why copy `requirements` before the app code?
2. Why does the web image not need the database libraries?

<details><summary>Answer key (tutor only)</summary>

1. Docker caches layers. The dependency layer stays cached while only app code changes.
2. The UI calls the API over HTTP and never imports database code (`p15 requirements-ui.txt:1`).

</details>

**Pseudocode:**
1. For each file: `FROM python:3.12-slim`, the three `ENV` settings, `WORKDIR /srv`.
2. Copy the matching requirements file first, then `pip install -r`.
3. Copy `app/` into the image.
4. Create a non-root user with uid 10001, then switch to it.
5. `EXPOSE` the port and set the `CMD`. The api runs uvicorn on 8000. The web runs `python -m app.ui` on 7860.

**Learner writes:**
- `Dockerfile.api` with the api requirements, `CMD` and port 8000.
- `Dockerfile.web` with `requirements-ui.txt`, `CMD` and port 7860.

**Review checklist (tutor):**
1. The api uses `requirements.txt`. The web uses `requirements-ui.txt`.
2. Both create a non-root user and switch to it before `CMD`.
3. The ports match `06-deploy-apps.sh` targets (8000 and 7860, `06:49` and `06:71`).
4. Neither file copies `.env`.
5. The `CMD` for the api uses `--factory`.

**Common mistakes:**
- Copying `.env` into the image. The p15 `.dockerignore` blocks it only if the build context is p15's `code/`.
- The wrong port. The apps then show no ingress response.
- Shell-form `CMD`. Signals are not passed to the process.

**Verify:** `grep -n "^CMD\|^EXPOSE" code/deploy/docker/Dockerfile.api code/deploy/docker/Dockerfile.web` shows the two lines for each file.
Teardown: nothing billable yet. Confirm with `az group exists --name "$RG_NAME"`, which prints `true` if stage 4.2 is still up. End with `bash code/deploy/99-teardown.sh` at the end of the session.

**Known reference issues:** the reference `Dockerfile.web` comment (line 10) was corrected in review. The reference README has no "Verify on first install" section.

**Recall questions after the stage:**
1. Why a non-root user? Must say: limits what a compromised process can change.
2. Why exec-form `CMD`? Must say: the process receives signals directly.
3. What does `EXPOSE` do? Must say: documents the port; it does not publish it.

<details><summary>Answer points (tutor only)</summary>

1. Least privilege inside the container.
2. Stop and restart signals reach the app.
3. Documentation only; ingress is set in 06.

</details>

**Done when:** both `CMD` and `EXPOSE` lines match the reference for each file.

### Stage 5.2: Build and push

**Goal:** `inventory-api:$IMAGE_TAG` and `inventory-web:$IMAGE_TAG` are in the registry, and the api image is `linux/amd64`.

**Files the learner creates or edits:** `code/deploy/05-build-and-push.sh`.

**Reference:** `code/deploy/05-build-and-push.sh:9-10` (login), `:12-13` (image names), `:16-17` (builds), `:18-19` (push), `:21-22` (echo).

**Concepts to look up:** `az acr show --query loginServer -o tsv`, `az acr login --name`, `docker build --platform linux/amd64 -f <Dockerfile> -t <tag> <context>`, `docker push`, `docker image inspect --format '{{.Os}}/{{.Architecture}}'`.

**Concept questions before coding:**
1. What does `-f` select, and what does the last argument select?
2. Why is the build context the p15 folder and not this one (DESIGN F3)?

<details><summary>Answer key (tutor only)</summary>

1. `-f` picks the Dockerfile. The last argument is the context: the files the build can `COPY`.
2. The app lives in p15. Copying it here would make two copies that drift apart.

</details>

**Pseudocode:**
1. Source `01-env.sh` and call `require_set`.
2. Read the login server into `LOGIN_SERVER`. Run `az acr login --name "$ACR_NAME"`.
3. Build the two image names as `$LOGIN_SERVER/inventory-api:$IMAGE_TAG` and `.../inventory-web:...`.
4. Build the api image with `--platform linux/amd64`, the api Dockerfile from `$DOCKER_DIR`, and `$APP_CODE_DIR` as context. Do the same for web.
5. Push both. Echo both names.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- The login server and `az acr login`.
- Two image name variables.
- Two `docker build` lines.
- Two `docker push` lines and two echo lines.

**Review checklist (tutor):**
1. Both builds have `--platform linux/amd64`.
2. The context is `$APP_CODE_DIR`, the last argument. Check that the variable resolves (stage 1.2).
3. Each Dockerfile is the one for its image.
4. The tags use `$IMAGE_TAG`, not `latest`.
5. No `docker login` with a password appears.

**Common mistakes:**
- Context is the p17 folder. The build then has no `app/` and fails at `COPY`.
- Missing `--platform` on Apple Silicon. The cloud shows `exec format error`.
- Docker not running. `docker build` fails at once.

**Verify:** `az acr repository list --name "$ACR_NAME" -o tsv` lists `inventory-api` and `inventory-web`. `docker image inspect "$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)/inventory-api:$IMAGE_TAG" --format '{{.Os}}/{{.Architecture}}'` prints `linux/amd64`.
Teardown: the build runs on your machine. The registry holds the images and bills daily. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- The reference was never built. The first build may find the `APP_CODE_DIR` problem (stage 1.2).
- The p15 `.dockerignore` (lines 1-9) must be in the build context.

**Recall questions after the stage:**
1. Why does the image need a platform flag? Must say: the cloud runs amd64.
2. What does `docker push` need? Must say: a login to the registry (`az acr login`).
3. Why a tag from `IMAGE_TAG`? Must say: each revision points at a known image.

<details><summary>Answer points (tutor only)</summary>

1. The CPU architecture of the target.
2. An authenticated session with the registry.
3. A named version the app can roll back to.

</details>

**Done when:** both repository names are listed and the api image reports `linux/amd64`.

## Phase 6: Deploy the apps (06-deploy-apps.sh)

Delivers: one managed identity with two roles, the api app and the web app. Done when: `/health` returns `{"status":"ok"}` and the web URL shows the chat box.

### Stage 6.1: Managed identity and roles

**Goal:** one user-assigned identity holds `AcrPull` on the registry and `Key Vault Secrets User` on the vault.

**Files the learner creates or edits:** `code/deploy/06-deploy-apps.sh` (lines 1 to 26 of the reference's shape).

**Reference:** `code/deploy/06-deploy-apps.sh:9-10` (checks), `:12-15` (lookups), `:17-26` (identity, roles, wait).

**Concepts to look up:** `az identity create`, `az identity show --query id -o tsv`, `--query principalId`, `az role assignment create --assignee-object-id --assignee-principal-type ServicePrincipal --role AcrPull --scope`, `sleep`.

**Concept questions before coding:**
1. Why one identity for both apps?
2. Why wait 60 seconds after the role assignments?

<details><summary>Answer key (tutor only)</summary>

1. One identity with two roles is the least privilege the apps need (DESIGN N5). Two identities would double the things to audit.
2. Role assignments take time to apply (ADR-002, Consequences). Starting an app too early fails with a pull or Key Vault error.

</details>

**Pseudocode:**
1. Header, strict mode, source, `require_set`.
2. Check the two LLM variables with `:?` (`06:9-10`).
3. Read the registry ID, the vault ID and the vault URI (`properties.vaultUri`, which ends with a slash).
4. Create the identity with `$IDENTITY_NAME`. Read its ID and its principal ID.
5. Assign `AcrPull` at the registry scope. Assign `Key Vault Secrets User` at the vault scope. Both use `--assignee-principal-type ServicePrincipal`.
6. Print a message and `sleep 60`.

**Learner writes:**
- The checks, lookups, identity create and two reads.
- The two role assignments.
- The wait with its message.

**Review checklist (tutor):**
1. Exactly two roles. No `Contributor` and no `Owner`.
2. Each role is scoped to its resource (ACR ID, vault ID).
3. The principal type is `ServicePrincipal`.
4. `KV_URI` comes from `properties.vaultUri`.
5. The script creates no secrets here.

**Common mistakes:**
- `Key Vault Administrator` in place of `Key Vault Secrets User`. It is wider than needed.
- Role at resource-group scope. Works, but wider.
- No wait, so the revision fails with a Key Vault reference error (stage 6.2).

**Verify:** `az role assignment list --assignee "$(az identity show --resource-group "$RG_NAME" --name "$IDENTITY_NAME" --query principalId -o tsv)" --all -o table` lists `AcrPull` and `Key Vault Secrets User`.
Teardown: the identity is free. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- Re-running 06 re-creates the role assignments. Azure may refuse a duplicate, and `set -e` then stops the script. DESIGN section 9 says 06 is safe to re-run, and the reference README says this is not verified. Test it on a throwaway group before you rely on it.

**Recall questions after the stage:**
1. Why a managed identity and not a key in the app? Must say: no long-lived secret to store or rotate.
2. What does `AcrPull` allow? Must say: pulling images only.
3. Why is `Key Vault Secrets User` enough for the apps? Must say: they read secrets; they never write them.

<details><summary>Answer points (tutor only)</summary>

1. Azure supplies the credential and rotates it.
2. Read-only access to images.
3. The apps need read only.

</details>

**Done when:** the role list shows both roles and the learner ended with teardown.

### Stage 6.2: The api container app

**Goal:** `$API_APP` runs the api image on external ingress, port 8000, scaling between 0 and 1 replica, with secrets read by reference.

**Files the learner creates or edits:** `code/deploy/06-deploy-apps.sh` (lines 28 to 53 of the reference's shape).

**Reference:** `code/deploy/06-deploy-apps.sh:29-33` (secrets), `:34-40` (env), `:42-51` (create or update), `:52-53` (FQDN).

**Concepts to look up:** `keyvaultref:<vault URI>secrets/<name>,identityref:<identity ID>`, `az containerapp create --secrets --env-vars --ingress external --target-port --min-replicas --max-replicas --registry-server --registry-identity --user-assigned`, `secretref:`, bash arrays and `"${ARRAY[@]}"`, `az containerapp show` as an existence test.

**Concept questions before coding:**
1. Why does the revision hold a reference and not the value?
2. What does scale to zero cost in latency?

<details><summary>Answer key (tutor only)</summary>

1. The value stays in Key Vault. Rotation means a new version and a restart, not a redeploy (ADR-002).
2. The first request after idle waits 20 to 40 seconds for a cold start (DESIGN D6).

</details>

**Pseudocode:**
1. Build a secrets array with three `name=keyvaultref:...,identityref:...` entries: `database-url`, `azure-api-key`, `inventory-api-key`.
2. Build an env array: `DATABASE_URL`, `AZURE_API_KEY` and `INVENTORY_API_KEY` as `secretref:` entries; `AZURE_HAIKU_ENDPOINT` and `AZURE_HAIKU_MODEL_NAME` as plain values.
3. If the app exists (`az containerapp show` succeeds), update its image. Otherwise create it with ingress, ports, replicas, registry, identity and both arrays.
4. Read its FQDN.

**Learner writes:**
- The secrets array (three entries).
- The env array (five entries).
- The create-or-update branch.
- The FQDN read.

**Review checklist (tutor):**
1. `identityref` is the user-assigned identity's ID, not its principal ID.
2. The three secret names match stage 3.2 exactly.
3. The env variable names match what p15 reads (`DATABASE_URL`, `AZURE_API_KEY`, `INVENTORY_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`; see p15 `app/core/config.py:36` and `app/core/llminfo.py:27`).
4. `--target-port 8000`, `--min-replicas 0`, `--max-replicas 1`.
5. No secret value is written in the file.

**Common mistakes:**
- A secret name typo. The revision fails with a Key Vault reference error.
- `secretref:` names one that is not in `--secrets`.
- Port 8080 in `--target-port`. The api listens on 8000.

**Verify:** `az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.configuration.ingress.targetPort -o tsv` prints `8000`. Then `curl -s "https://$(az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.configuration.ingress.fqdn -o tsv)/health"` prints `{"status":"ok"}` (retry once after a cold start).
Teardown: the api bills only while awake. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- The first `/health` call waits for the database tables to be created at startup (p15 `app/api.py:47` and `:56`).

**Recall questions after the stage:**
1. What does `identityref` identify? Must say: the identity that reads the secret.
2. Why secrets and plain env values side by side? Must say: secrets by reference, non-secret settings plain.
3. What does `--max-replicas 1` limit? Must say: one replica, so cost and scale are bounded.

<details><summary>Answer points (tutor only)</summary>

1. The managed identity that Key Vault checks.
2. Only what is secret needs the reference.
3. Scale and cost ceiling; the app is not built for many replicas.

</details>

**Done when:** `/health` returns `{"status":"ok"}` and the learner ended with teardown.

### Stage 6.3: The web app and the chat check

**Goal:** `$WEB_APP` runs the web image on port 7860, calls the api over HTTPS with the same key, and the chat box answers.

**Files the learner creates or edits:** `code/deploy/06-deploy-apps.sh` (lines 55 to 78 of the reference's shape).

**Reference:** `code/deploy/06-deploy-apps.sh:56-58` (secrets), `:59-62` (env), `:64-73` (create or update), `:74-75` (FQDN), `:77-78` (echo). p15 `app/ui.py:19-31` (sends `X-API-Key`), `:41` (reads the URL and key), `:49-50` (port).

**Concepts to look up:** `INVENTORY_API_URL=https://<fqdn>`, `secretref:`, the `X-API-Key` header, `PORT` default 7860.

**Concept questions before coding:**
1. Why must the web and the api hold the same key?
2. Why does the web app get only one secret?

<details><summary>Answer key (tutor only)</summary>

1. The api rejects a missing or wrong `X-API-Key` with 401 (p15 `app/api.py:39-42`). Both must read the same secret.
2. Least privilege. The UI never touches the database or the LLM key.

</details>

**Pseudocode:**
1. Build a secrets array with one entry: `inventory-api-key`, a keyvaultref.
2. Build an env array: `INVENTORY_API_URL` as `https://` plus the api FQDN, and `INVENTORY_API_KEY` as a `secretref:`.
3. Create or update the web app on port 7860, using the web image.
4. Read the web FQDN and echo both URLs.

**Learner writes:**
- The web secrets array (one entry).
- The web env array (two entries).
- The create-or-update branch for the web app.
- The FQDN read and the two echo lines.

**Review checklist (tutor):**
1. The web app references only `inventory-api-key`. No database or LLM secret.
2. `INVENTORY_API_URL` starts with `https://` and uses the api FQDN.
3. `--target-port 7860`.
4. The api's secret name is the same as in 6.2.
5. The echo lines print URLs only.

**Common mistakes:**
- A different secret name for the web app. The chat returns 401.
- The URL without `https://`. The UI cannot reach the api.
- The api FQDN read before the api exists. Run 06 in order.

**Verify:** `curl -s -o /dev/null -w "%{http_code}\n" "https://<web FQDN>"` prints `200`. Open the web URL in a browser and ask a stock question. The reply names a tool. It may say "not found" until the seed is loaded (known issue).
Teardown: the apps bill only while awake. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- No seed is loaded into the Azure database (DESIGN section 12 item 6). "Not found" replies are expected until you load it by hand.

**Recall questions after the stage:**
1. Why does a wrong key give a 401 and not a 500? Must say: the api checks the header before the agent runs (`app/api.py:39-42`).
2. Why does the web app not need `DATABASE_URL`? Must say: it calls the api over HTTP.
3. Why is the URL built from the FQDN and not a fixed name? Must say: Azure assigns it.

<details><summary>Answer points (tutor only)</summary>

1. The key check runs first, in the dependency.
2. The UI only calls the API.
3. The FQDN comes from the environment at creation.

</details>

**Done when:** the web URL returns 200, the chat box answers, and the learner ended with teardown.

## Phase 7: Restart test (07-restart-test.sh)

Delivers: a script that writes a marker row, restarts the api revision, and reads the row back. Done when: it prints `PASS: restart-... survived the restart.`

### Stage 7.1: Helpers and the wake-up wait

**Goal:** the script reads the api FQDN and the password, creates a token, defines `run_sql` and `wait_for_health`, and waits for `/health`.

**Files the learner creates or edits:** `code/deploy/07-restart-test.sh` (lines 1 to 38 of the reference's shape).

**Reference:** `code/deploy/07-restart-test.sh:7-8` (source and checks), `:10-11` (extensions), `:13-16` (FQDN, password, token), `:18-22` (`run_sql`), `:24-35` (`wait_for_health`), `:37-38` (the wake call).

**Concepts to look up:** `az postgres flexible-server execute --name --admin-user --admin-password --database-name --querytext`, `az extension add --name rdbms-connect`, `date -u +%Y%m%dT%H%M%SZ`, `seq 1 12`, `curl --fail --silent --show-error`, `local attempt`, `exit 1` in a function.

**Concept questions before coding:**
1. Why does `run_sql` capture output into a variable?
2. Why does the health loop allow about two minutes?

<details><summary>Answer key (tutor only)</summary>

1. The caller can search the text for the token. Errors show on stderr, not in the captured text.
2. Cold start is 20 to 40 seconds (DESIGN D6). Twelve tries of ten seconds leave room for a slow first start.

</details>

**Pseudocode:**
1. Header, strict mode, source, `require_set`.
2. Add the `containerapp` and `rdbms-connect` extensions with `--upgrade --yes`.
3. Read the api FQDN. Read `pg-admin-password` into `PG_PASSWORD`.
4. Build the token as `restart-` plus a UTC timestamp.
5. Define `run_sql` to call `az postgres flexible-server execute` with the server, admin, password, database and `$1` as the query.
6. Define `wait_for_health` as a loop of 12 `curl --fail` attempts, sleeping 10 seconds each. After the loop, print FAIL to stderr and `exit 1`.
7. Call `wait_for_health` as step 0, with an echo line.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- Two extension lines.
- The FQDN and password reads, and the token.
- `run_sql` and `wait_for_health`.
- The step-0 echo and call.

**Review checklist (tutor):**
1. The password is read into a variable only, and never echoed.
2. `run_sql` takes the query from `$1` and passes `--querytext`.
3. `wait_for_health` uses `curl --fail`, so a 500 counts as not ready.
4. The health loop exits 1 after the last attempt.
5. The token contains no secret.

**Common mistakes:**
- Missing `curl --fail`. An error page counts as healthy.
- `rdbms-connect` not added. The `execute` command is not recognised (`docs/PHASES.md:35`).
- `seq` bounds wrong, so the loop runs once.

**Verify:** `bash -n code/deploy/07-restart-test.sh` prints nothing and exits 0. It checks syntax and runs nothing.
Teardown: this stage does not create resources. End with `bash code/deploy/99-teardown.sh` if the group still exists.

**Known reference issues:**
- `run_sql` passes the admin password on the command line (ADR-002 argv limit).
- The script uses the PostgreSQL admin login (open item 5).

**Recall questions after the stage:**
1. Why does the health wait come before the marker write? Must say: the api creates the tables at startup.
2. Why is `curl --fail` needed? Must say: without it an error page passes.
3. What does the token prove? Must say: nothing by itself; it makes the marker unique.

<details><summary>Answer points (tutor only)</summary>

1. The tables do not exist until the api has started (p15 `app/api.py:47`).
2. HTTP errors must count as failures.
3. It identifies this run's row.

</details>

**Done when:** `bash -n` passes and the learner has explained the wait loop.

### Stage 7.2: Marker row, restart, read back

**Goal:** the script writes a marker product and movement, reads it back before the restart, restarts the active revision, waits, reads it again, and prints PASS or FAIL.

**Files the learner creates or edits:** `code/deploy/07-restart-test.sh` (lines 40 to 67 of the reference's shape).

**Reference:** `code/deploy/07-restart-test.sh:40-44` (inserts), `:46-50` (check before), `:52-55` (restart), `:57-58` (wait), `:60-67` (check after). Models: p15 `app/db/models.py:19-27` (Product), `:30-37` (StockMovement).

**Concepts to look up:** `INSERT ... ON CONFLICT (sku) DO NOTHING`, foreign key `stock_movements.sku` to `products.sku`, `az containerapp revision list --query "[?properties.active].name | [0]" -o tsv`, `az containerapp revision restart --revision`, `[[ "$x" == *"$TOKEN"* ]]`.

**Concept questions before coding:**
1. Why must the product row exist before the movement row?
2. Why check before the restart as well as after?

<details><summary>Answer key (tutor only)</summary>

1. The foreign key requires it (p15 `app/db/models.py:34`).
2. The before check proves the write landed. Without it, a missing row could look like a restart failure, or a test could pass for the wrong reason.

</details>

**Pseudocode:**
1. Insert the product `RST-001` with all six columns, `ON CONFLICT (sku) DO NOTHING`.
2. Insert a movement for `RST-001` with `qty_change` 1 and `reason` set to the token.
3. Query the movement by reason. If the token is not in the output, print FAIL with a firewall hint to stderr and `exit 1`.
4. Read the active revision name. Restart it with `--revision`.
5. Call `wait_for_health`.
6. Query again. If the token is there, print `PASS: <token> survived the restart.`. Otherwise print FAIL to stderr and `exit 1`.

**Learner writes:**
- The two inserts, with output discarded.
- The before check and its FAIL branch.
- The revision read and the restart.
- The wait call.
- The after check, with its PASS and FAIL branches.

**Review checklist (tutor):**
1. The product insert has six columns: `sku`, `name`, `supplier`, `unit_cost`, `reorder_point`, `order_quantity` (p15 `app/db/models.py:22-27`).
2. The movement insert has `sku`, `qty_change`, `reason`.
3. Both FAIL branches go to stderr and `exit 1`.
4. The restart passes `--revision`, not only the app name.
5. The PASS line contains the token.

**Common mistakes:**
- A missing column such as `name`. The insert fails.
- The restart without the revision name. The command errors.
- `reason` longer than 64 characters (p15 `models.py:36`). The token is 24, so this is only a risk if the learner changes the prefix.

**Verify:** `bash code/deploy/07-restart-test.sh` prints `PASS: restart-... survived the restart.` and `echo $?` prints `0`. If the before check fails, check the firewall rule for `MY_PUBLIC_IP` (`docs/PHASES.md:33`).
Teardown: the restart and the running apps and database bill while they run. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- A first run on an empty database waits for table creation (stage 7.1).
- The script leaves the marker rows in place. That is by design, but they show in product lists.

**Recall questions after the stage:**
1. What does the restart test prove? Must say: the row is in PostgreSQL, not in the container.
2. What does it not prove? Must say: backups, high availability, or a restore.
3. Why use a token in `reason`? Must say: it finds this run's row only.

<details><summary>Answer points (tutor only)</summary>

1. The state survives a revision restart because it is outside the container.
2. Durability settings, recovery, failover.
3. Unique per run, so old rows do not confuse the check.

</details>

**Done when:** the script prints PASS with exit code 0, and the learner ended with teardown.

## Phase 8: Teardown (99-teardown.sh)

Delivers: a teardown that deletes the whole group only after the learner types its name. Done when: `az group exists --name "$RG_NAME"` prints `false`.

### Stage 8.1: Typed confirmation

**Goal:** the script shows what it will delete, reads a typed name, and stops without deleting when the name does not match.

**Files the learner creates or edits:** `code/deploy/99-teardown.sh` (lines 1 to 13 of the reference's shape).

**Reference:** `code/deploy/99-teardown.sh:1-6` (header, source, checks), `:8` (warning), `:9-13` (read and compare).

**Concepts to look up:** `read -r -p`, `[[ "$typed" != "$RG_NAME" ]]`, `>&2`, `exit 1`.

**Concept questions before coding:**
1. Why an exact match and not a yes or no?
2. Why `read -r`?

<details><summary>Answer key (tutor only)</summary>

1. The learner must read and type the target, which blocks a stray keypress (DESIGN section 9, teardown row).
2. Without `-r`, backslashes in the input are interpreted.

</details>

**Pseudocode:**
1. Header, strict mode, source, `require_set`.
2. Print that the group and everything in it will be deleted, and that this cannot be undone.
3. Read a typed line into `typed`.
4. If it differs from `$RG_NAME`, print that nothing was deleted to stderr, and `exit 1`.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- The warning and the prompt.
- The comparison and the exit.

**Review checklist (tutor):**
1. The comparison is exact, with `!=` inside `[[ ]]`.
2. The mismatch exits 1 before any `az` call.
3. The message says nothing was deleted.
4. `require_set` runs first, so a placeholder name cannot match.

**Common mistakes:**
- Using `-eq` or `==` loosely. Check against `99:10`.
- The `az group delete` written above the check.
- No `require_set`. An empty `RG_NAME` could match an empty input.

**Verify:** run `bash code/deploy/99-teardown.sh` and type a wrong name. It prints `The name did not match. Nothing was deleted.` and exits 1. Then `az group exists --name "$RG_NAME"` still prints `true` if the group exists.
Teardown: this stage deletes nothing. The next stage ends the project.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What does a wrong name do? Must say: exit 1, nothing deleted.
2. Why `require_set` here? Must say: a placeholder name must never match.
3. Why does the script print the warning first? Must say: the learner sees the target before typing.

<details><summary>Answer points (tutor only)</summary>

1. Exit 1 with no Azure call.
2. Stops an empty or placeholder match.
3. Shows the target before the decision.

</details>

**Done when:** the wrong-name run exits 1 without deleting.

### Stage 8.2: Delete and confirm zero

**Goal:** after a matching name, the group is deleted, and the learner can prove it.

**Files the learner creates or edits:** `code/deploy/99-teardown.sh` (lines 15 to 17).

**Reference:** `code/deploy/99-teardown.sh:15` (`az group delete --yes`), `:16` (echo), `:17` (Key Vault soft-delete note).

**Concepts to look up:** `az group delete --name --yes`, `az group exists --name`, Key Vault soft delete (90 days), `az keyvault purge --name`.

**Concept questions before coding:**
1. Why is the group the teardown unit?
2. Why does the Key Vault name survive the delete?

<details><summary>Answer key (tutor only)</summary>

1. It is the single boundary that holds every billable resource (DESIGN D8).
2. Soft delete keeps the name reserved for 90 days. Purge is a separate, deliberate step.

</details>

**Pseudocode:**
1. After the name matches, delete the group with `--yes`.
2. Echo that the group was deleted.
3. Echo the Key Vault soft-delete note with the vault name.

**Learner writes:**
- The delete line.
- The two echo lines.

**Review checklist (tutor):**
1. The delete comes after the comparison.
2. `--yes` is present, so the command does not ask a second time.
3. The script does not purge the vault. Purge is a manual choice.
4. The note names the vault.

**Common mistakes:**
- The check passes but the learner expects an instant delete. It runs in the background (`docs/PHASES.md:38`).
- Re-running 03 after teardown fails on the reserved vault name. Purge or rename.

**Verify:** after the run, `az group exists --name "$RG_NAME"` prints `false`. Wait several minutes if it prints `true`. The next day, Cost Management shows no new daily spend for the group (DESIGN section 10).
Teardown: this stage is the teardown. Record the result in your notes.

**Known reference issues:** none.

**Recall questions after the stage:**
1. Why is `az group exists` the proof? Must say: it reads the group's state directly.
2. Why does the Key Vault name stay reserved? Must say: soft delete.
3. What does the next-day cost view prove? Must say: no charges continue.

<details><summary>Answer points (tutor only)</summary>

1. The state is read from Azure, not inferred from the command's output.
2. Soft delete keeps the name for 90 days.
3. Charges stopped.

</details>

**Done when:** `az group exists` prints `false` and the learner has noted the next-day cost check.

## Phase end: Evidence Ledger and senior questions

After the last stage of each phase, the tutor asks the learner to report:
- **Ran & Passed:** the verify commands the learner ran, with output.
- **Read statically:** the lines reviewed but not executed.
- **Untested:** anything still unrun (for example the role re-run in 6.1, and the Azure-services firewall).

Phase 0 interview questions:
1. Why set a budget before the first billable resource?
2. How would you show a team that a test subscription is clean?
3. Which role would you give the person who runs these scripts, and why not Owner?
4. What would you share with a teammate, and what would you never share?

<details><summary>Answer hints (tutor only)</summary>

1. An alert does not cap spend; the first resource can bill before anyone notices.
2. The group's absence and the next-day cost view (DESIGN section 10).
3. Contributor on the group, Key Vault officer only during setup (DESIGN N5).
4. The names file without values; never keys, passwords or vault contents.

</details>

Phase 1 interview questions:
1. Why put names in one file?
2. Why fail before touching Azure?
3. Where should a secret be typed, and why not in this file?
4. How would you check name availability for a team with many engineers?

<details><summary>Answer hints (tutor only)</summary>

1. One source, repeatable (DESIGN N4).
2. A half-created environment still bills.
3. Key Vault, ADR-002.
4. Check before create; a naming convention with an owner prefix.

</details>

Phase 2 interview questions:
1. Why is the resource group the cost boundary?
2. Why disable the registry admin user?
3. When would you choose Premium for the registry?
4. What is the risk of a single shared subscription for a team?

<details><summary>Answer hints (tutor only)</summary>

1. One delete removes every child resource.
2. No second long-lived secret (D4).
3. Private endpoints and geo-replication.
4. Blast radius and mixed billing.

</details>

Phase 3 interview questions:
1. Why RBAC on the vault?
2. What is the risk of the Azure-services firewall rule, and what is the next step?
3. Why is the app's admin login a problem?
4. Why is script 03 not idempotent, and how would you fix that?

<details><summary>Answer hints (tutor only)</summary>

1. One authorization model across resources.
2. Any tenant's service can reach the port; next step is a private endpoint (DESIGN section 13 Q4).
3. Least privilege (open item 5).
4. Check for existing names before create.

</details>

Phase 4 interview questions:
1. What does the environment give the apps?
2. Consumption or dedicated: what changes?
3. How long should logs be kept?
4. How would you rotate the workspace key?

<details><summary>Answer hints (tutor only)</summary>

1. Shared networking, logs and scale.
2. Cost model and scale to zero.
3. Debugging window against ingestion cost.
4. Regenerate, then update the environment.

</details>

Phase 5 interview questions:
1. Why build from p15's folder and not copy the app?
2. Why does the cloud need amd64 images?
3. Why a non-root user in the image?
4. How would you make builds reproducible?

<details><summary>Answer hints (tutor only)</summary>

1. One source of truth (DESIGN F3).
2. The Container Apps host architecture.
3. Limits what a compromised process can do.
4. Pinned base image digest and pinned dependency versions (the requirements use `>=` ranges).

</details>

Phase 6 interview questions:
1. What does scale to zero cost?
2. Why reference secrets instead of storing values?
3. Why is the web app's secret set narrower?
4. What is a revision, and what happens on an update?

<details><summary>Answer hints (tutor only)</summary>

1. The cold start (D6).
2. Rotation without redeploy (ADR-002).
3. Least privilege; the UI never touches the database.
4. A new image makes a new revision; the basis for rollback in p18.

</details>

Phase 7 interview questions:
1. What does the restart test prove, and what does it not?
2. Why check before the restart?
3. Why use the admin login and an IP rule for this test?
4. How would you run this test in a pipeline?

<details><summary>Answer hints (tutor only)</summary>

1. Durability of the row; not backups or failover.
2. A PASS must mean the write was real.
3. The firewall weakness and the simplest path.
4. p18, with secrets from the platform, not from files.

</details>

Phase 8 interview questions:
1. What does forgetting teardown for a month cost?
2. Why does a vault name survive deletion?
3. Why a typed name and not a yes or no?
4. What proves teardown worked?

<details><summary>Answer hints (tutor only)</summary>

1. PostgreSQL B1ms billing (DESIGN section 11).
2. Soft delete, 90 days.
3. The learner reads the target.
4. `az group exists` prints `false`, and the next-day cost view.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase gates (tutor reminders)

- Do not run a script until the previous phase's "done when" passes.
- Script 03 is not idempotent. Re-run it only after teardown, with a purged or new vault name.
- End every session with the teardown stage's command. Charges continue while the resources exist.
