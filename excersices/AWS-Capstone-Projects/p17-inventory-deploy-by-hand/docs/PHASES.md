# p17: Deploy it yourself, build phases

Course build text: "The inventory agent running on a container host, then deleted cleanly, then kept running, changed and checked." Phase numbers match the script numbers for phases 1 to 7, so "phase 5" means `05-build-and-push.sh`. Phase 8 runs `99-teardown.sh`. Phase 0 is not scripted. Phase 10 (**extra**) has one script, `10-rotate-secret.sh`, for secret rotation; pause and update stay commands. Phases 9, 11 and 12 (marked **extra**) are commands and checks on the running platform, and they have no scripts. Every phase has a "done when" check you run yourself. None of this has been run.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| 0. Prerequisites (not scripted) | Azure CLI installed. `az login`. Subscription chosen and checked. Docker running. A budget alert created in Cost Management. `psql` installed (needed in phase 7). On Windows, WSL or Git Bash | `az account show --query name -o tsv` prints your subscription. `docker info` works. `command -v psql` prints a path. The budget appears in Cost Management | Budgets before billable resources. Least privilege for your own account. Shell history and `read -rs` | 30 min |
| 1. Names (01-env.sh) | Edit every `REPLACE-ME` value. Export `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME` in your shell. Check `APP_CODE_DIR` finds p15's `code/` folder | `bash -c 'source code/deploy/01-env.sh && require_set && echo ok'` prints `ok`. With a placeholder left, it prints the name and exits 1. `APP_CODE_DIR` ends in `p15-inventory-start-here/code` | Environment variables, placeholders, fail fast, why secrets are not in names, paths from `BASH_SOURCE` | 30 min |
| 2. Resource group and registry (02-resource-group-and-registry.sh) | Register providers. Create the resource group and the Basic registry with the admin user off | `az acr show --name $ACR_NAME --query provisioningState -o tsv` prints `Succeeded` | Resource groups as the cost and cleanup boundary. Registry admin user versus managed identity | 15 min |
| 3. Key Vault and PostgreSQL (03-postgres.sh) | Key Vault with RBAC. Six secrets, written through a temporary file (the two least-privilege passwords are new, 28 Nov). PostgreSQL server (B1ms), firewall rules, database, `database-url` secret for the login `inventory_app` | `az keyvault secret list --vault-name $KV_NAME --query "[].name" -o tsv` shows the four names. `az postgres flexible-server show --resource-group $RG_NAME --name $PG_SERVER --query state -o tsv` prints `Ready` | Secrets in Key Vault, RBAC roles, TLS, firewall rules, connection URL format, `mktemp` and file modes | 30 min (server creation is most of it) |
| 4. Container Apps environment (04-container-apps-env.sh) | Log Analytics workspace (30-day retention). Container Apps environment connected to it | `az containerapp env show --name $ACA_ENV --resource-group $RG_NAME --query properties.provisioningState -o tsv` prints `Succeeded` | Managed platform. Logs as a product. Consumption environment | 15 min |
| 5. Build and push (05-build-and-push.sh) | Build `inventory-api` and `inventory-web` from p15's `code/` with `linux/amd64`. Push both | `az acr repository list --name $ACR_NAME -o tsv` lists both names. `docker image inspect` on the api image shows `linux/amd64` | Image build context, non-root users, `.dockerignore` keeps `.env` out | 30 min |
| 6. Deploy the apps (06-deploy-apps.sh) | One managed identity with `AcrPull` and `Key Vault Secrets User`. `api` on port 8000 with **internal** ingress. `web` on port 7860 with public ingress | `az containerapp show --name $API_APP --resource-group $RG_NAME --query properties.configuration.ingress.external -o tsv` prints `false`. The web URL returns HTTP 200 and shows the chat box. A chat question answers once phase 7 has started the api (phase 9 shows the check from inside) | Managed identity, Key Vault references, internal versus external ingress, scale to zero, secret versus env | 30 min |
| 7. Restart test (07-restart-test.sh) | Check the api is internal. Start it, check its tables, write a marker row with `psql`, record the replicas, restart the revision, check the replica names changed, read the row back once | The script prints `PASS: restart-... survived the restart.`, and `az containerapp show --name $API_APP --resource-group $RG_NAME --query properties.template.scale.minReplicas -o tsv` prints `0` afterwards | Data in PostgreSQL, not in the container. Revision restart and replica change. Exit traps. `PGPASSWORD` | 30 min |
| 8. Teardown and proof (99-teardown.sh) | Type the resource group name. Delete it. Then prove nothing is left (stage 8.3) | `az group exists --name $RG_NAME` prints `false`. The stage 8.3 list checks show nothing for this project. The Cost Management view shows no new daily spend | Cleanup as part of the deploy, soft delete on Key Vault, "prove it" as a habit | 25 min |
| 9. **Extra.** Seed, least-privilege logins, first check and classroom experiment (stages 9.1 to 9.3) | Load p15's fictional seed by hand with the admin login. Run `09-least-privilege.sh` (creates `inventory_app` and `inventory_retention`, the grants from p15). Then ask the five questions. Ask the agent from inside the web container. Change stock with a movement, restart the api, and see the change in the answer Ask the five questions. Ask the agent from inside the web container. Change stock with a movement, restart the api, and see the change in the answer | `psql` shows 12 rows in `products`. The five-minute answers match the numbers in stage 9.2. The inside check returns HTTP 200 with a `tools_called` list | Seeding without copying data into the repo. `az containerapp exec`. Judging model replies by numbers, not wording | 30 min |
| 10. **Extra.** Pause, resume, update and rotate (stages 10.1 to 10.3) | Stop and start PostgreSQL. Roll out a frontend-only and a backend-only change. Rotate `inventory-api-key` with `10-rotate-secret.sh`. Run a second version beside the first | After a pause, `az postgres flexible-server show ... --query state -o tsv` prints `Stopped`. After resume it prints `Ready` and the chat answers. A new image tag produces a new revision name. Script 10 prints `Rotation complete` and the chat still answers | Pause cost (compute stops, storage bills). Revisions and tags. Secret rotation across two apps, and the short 401 window between the restarts | 40 min |
| 11. **Extra.** Troubleshooting method (stage 11.1) | Break one thing on purpose (a wrong secret name in a copy of 06), then use the four questions to find it | You name the failing resource, the revision state, the stop reason and the log line that show the cause, then fix it | Outside-in debugging. Revision state. System versus console logs | 30 min |
| 12. **Extra, design only.** Private networking (stage 12.1) | A one-page design: VNet-integrated environment, PostgreSQL on private access, the private DNS zone, removal of the Azure-services rule. A decision row for DESIGN section 4 | You can draw the path from the web app to PostgreSQL with no public address, and name the two resources you would add. **Reference code not written.** | VNet integration, delegated subnets, private DNS, private endpoints | 30 min |

**Total:** about 4 to 5 hours, of which most is waiting for Azure. Phases 9 to 11 can be done on a different day, as long as phase 8 has not been run.

## Troubleshooting

Use the four questions in phase 11 first. The table below is by symptom.

| Symptom | Likely cause | Fix |
|---|---|---|
| `ERROR: X is still a placeholder` | A `REPLACE-ME` value was not edited in `01-env.sh` | Edit that line, then re-run |
| `AZURE_API_KEY: export AZURE_API_KEY in your shell` | The variable is not exported in this terminal | `export AZURE_API_KEY=...` in the same shell, then re-run 03 or 06 |
| `ERROR: APP_CODE_DIR does not point at p15's code/ folder` | p15 is not beside this project, and `APP_CODE_DIR` is not set | Copy or clone p15 next to this project, or `export APP_CODE_DIR=/path/to/p15-inventory-start-here/code` |
| Registry or Key Vault "name is not available" | Names are global across Azure | Pick another name in `01-env.sh` |
| Key Vault "Forbidden" on secret set, or script 03 retries and fails | The secrets officer role has not applied yet. The Key Vault message is shown above each retry line | Wait two minutes and re-run 03 from the start (or delete the resource group and re-run from 02) |
| `az` says it needs login, or the token expired | The Azure CLI session ended | `az login`, then check `az account show --query name -o tsv` |
| `AuthorizationFailed` or "does not have authorization" | Your user lacks the role for that step | Ask for Contributor on the subscription (or on the resource group), and the Key Vault secrets officer role during setup |
| Server create fails: region, SKU or version not available | Burstable tier or the version is not offered in that region | Choose another `AZ_LOCATION`, or check the offer with `az postgres flexible-server list-skus --location <region>` and change `PG_VERSION` |
| `exec format error` in the container logs | Image built for Apple Silicon (arm64) | Script 05 already uses `--platform linux/amd64`. Re-run 05, then 06 |
| `denied: requested access to the resource is denied` on pull, or `unauthorized` on pull | The identity lacks `AcrPull`, or it has not applied yet | Check the role assignment on the registry. Wait a minute, then re-run 06 |
| `no basic auth credentials` when pushing | The registry login expired | Re-run `az acr login --name $ACR_NAME` (script 05 does this too) |
| Revision fails with a Key Vault reference error | `Key Vault Secrets User` not applied, or wrong identity on the secret | Wait, then re-run 06. Confirm the identity ID matches `identityref` |
| Revision keeps restarting, with a start-up error in the console log | The app crashed at start (for example a bad `DATABASE_URL`) | Phase 11: read the console log for the first traceback line |
| `FAIL: the API revision was not healthy within two minutes` (script 07) | The api did not start, or its probes fail | Read the system log, then the console log (phase 11). Usually the database URL or the secret |
| Chat shows HTTP 401 | The web and api do not hold the same `inventory-api-key` value | Both must reference secret `inventory-api-key`. Re-run 06, then restart both revisions |
| Chat shows HTTP 500 or "server error" | Bad database URL, PostgreSQL stopped, or the model endpoint or key is wrong | Read the logs: `az containerapp logs show --name $API_APP --resource-group $RG_NAME --follow`. If you paused in phase 10, resume |
| Chat shows "could not reach the agent API" | The web app cannot reach the api, or `INVENTORY_API_URL` is wrong | Check `INVENTORY_API_URL` on the web app (it must be `https://` plus the api FQDN). The api has no public address by design |
| `FAIL: marker row not visible before the restart` | Your IP is not in the firewall (it changed) | Add a rule: `az postgres flexible-server firewall-rule create --resource-group $RG_NAME --name $PG_SERVER --rule-name my-ip-2 --start-ip-address <ip> --end-ip-address <ip>` |
| `psql: command not found` | The PostgreSQL client is not installed | On macOS: `brew install libpq`, then `brew link --force libpq`. Open a new terminal |
| `relation "products" does not exist`, or script 07 says `found 0 of 2` | The seed has not run. The api does not create tables (p15 section 7) | Run the seed (stage 9.1), then script 09, then script 07 |
| `password authentication failed for user "inventory_app"` in the api log | Script 09 has not run, or the password in Key Vault does not match the role | Run `09-least-privilege.sh` (it stops if the tables are missing). If the role exists, change its password with the admin login and `ALTER ROLE`, then `kv_set database-url` (stage 10.3) |
| `curl` to the api FQDN fails with "could not resolve" | Expected: the api has internal ingress | Use phase 9's check from inside the web container. Do not make the api public to test it |
| `az containerapp exec` says it is not a terminal, or hangs | The exec session needs an interactive terminal | Run it from a normal terminal window, not from a script or an IDE output pane |
| The api was created before the fix pass, and still answers from the internet | Its ingress is still external. Script 06 stops with the fix command, and script 07 refuses to run | Fix step (stage 6.2): `az containerapp ingress enable --name $API_APP --resource-group $RG_NAME --type internal --target-port 8000` (check the flags with `--help`). If that fails, delete the api (`az containerapp delete --name $API_APP --resource-group $RG_NAME --yes`), then re-run 06 |
| `FAIL: the replica names did not change` (script 07) | The restart was accepted but no new replica started, or the names are the same by coincidence | Run `az containerapp replica list --name $API_APP --resource-group $RG_NAME --revision <active revision>`, then read the system log (phase 11). Run 07 again once |
| Redeploy with the same image tag does nothing | No new revision, because the template did not change | Both update branches of 06 pass `--revision-suffix` now. For an old copy of 06, add `--revision-suffix r<timestamp>` to the `az containerapp update` call |
| Rotation (script 10) stops with "not Healthy and Running" | The new revision did not start. The old version is still enabled, so the app still works | Read the app's system and console logs (phase 11). Fix the cause, then run 10 again. The old version is disabled only after success |
| Chat shows HTTP 401 for a few minutes after a rotation with script 10 | One app restarted, the other did not yet | Expected for the short window. If it lasts, run 10 again with the same secret, then check both apps' revisions |
| `minReplicas` is still 1 after a failed restart test | The exit trap did not run (for example a forced kill) | `az containerapp update --name $API_APP --resource-group $RG_NAME --min-replicas 0 --output none` |
| First request after idle takes 20 to 40 s, or the first page load shows 503 for about a minute | Scale to zero cold start, or the web app's first revision is still starting | Expected. Wait and retry. Measured in script 07 |
| Teardown reports the Key Vault name is still reserved | Soft delete keeps the name for 90 days | Purge only if you need the name back: `az keyvault purge --name $KV_NAME` |
| `az group exists` still prints `true` a minute later | Deletion runs in the background, and network or DNS resources can take minutes | Wait, then check again. If it stays `true` for more than 15 minutes, re-run `az group delete --name $RG_NAME --yes` once |

## Quick reference

Set the variables from `01-env.sh` first (`source code/deploy/01-env.sh`).

| I want to | Command |
|---|---|
| See this project's resource group | `az group show --name $RG_NAME --query "{name:name,state:properties.provisioningState}" -o table` |
| See the web URL | `az containerapp show --name $WEB_APP --resource-group $RG_NAME --query properties.configuration.ingress.fqdn -o tsv` |
| Check the api has no public address | `az containerapp show --name $API_APP --resource-group $RG_NAME --query properties.configuration.ingress.external -o tsv` (prints `false`) |
| See revisions and their state | `az containerapp revision list --name $API_APP --resource-group $RG_NAME --query "[].{name:name,active:properties.active,health:properties.healthState,running:properties.runningState}" -o table` |
| Follow the web log live | `az containerapp logs show --name $WEB_APP --resource-group $RG_NAME --follow --tail 100` |
| Follow the api log live | `az containerapp logs show --name $API_APP --resource-group $RG_NAME --follow --tail 100` |
| See the system log for the api (why a replica stopped) | `az containerapp logs show --name $API_APP --resource-group $RG_NAME --type system --tail 50` (check the flag with `--help`) |
| Pause the database | `az postgres flexible-server stop --resource-group $RG_NAME --name $PG_SERVER` |
| Resume the database | `az postgres flexible-server start --resource-group $RG_NAME --name $PG_SERVER` |
| Roll out a new image | Set a new `IMAGE_TAG` in your shell, build and push (stage 10.2), then `az containerapp update --name $API_APP --resource-group $RG_NAME --image "$ACR_LOGIN/inventory-api:$IMAGE_TAG" --revision-suffix r$(date -u +%Y%m%d%H%M%S)` (`ACR_LOGIN` is `az acr show --name $ACR_NAME --query loginServer -o tsv`). The suffix forces a new revision even when the tag is the same |
| Rotate the inventory API key (both apps) | `bash code/deploy/10-rotate-secret.sh inventory-api-key` (stage 10.3) |
| Rotate the Foundry key (api only) | `export AZURE_API_KEY_NEW=<new key>`, then `bash code/deploy/10-rotate-secret.sh azure-api-key`, then `unset AZURE_API_KEY_NEW` (stage 10.3) |
| Delete this project's group | `bash code/deploy/99-teardown.sh` (types the name first) |

## Running this as a class

Adapted from the course's class plan. Two hours.

**The day before**
- Deploy and delete the whole thing once yourself, in the region your learners will use.
- Check every learner has an Azure account with a budget alert, the Azure CLI, Docker Desktop running, `psql`, and a Foundry key with a spending limit.
- Windows learners: confirm WSL or Git Bash works. PowerShell does not understand the `\` line continuations or `bash`.
- Learners on office networks: Docker image downloads are sometimes blocked. Ask them to run `docker pull python:3.12-slim` at home first (the base image in both Dockerfiles).
- Keep your own deployment running during class, so you can show the finished app in the first five minutes.

**Session plan**

| Time | Activity |
|---|---|
| 0:00 to 0:10 | Show the finished app. Ask: what has to exist for this URL to work? |
| 0:10 to 0:30 | Phase 0 and phase 1 together. While the images build later, explain images, tags and the registry |
| 0:30 to 0:40 | Start phase 5. While it builds, walk through "one request, end to end" from p16 |
| 0:40 to 1:00 | Phases 6 and 7. Everyone posts their web URL in the class chat. The api has no URL, and that is the point |
| 1:00 to 1:15 | The classroom experiment (stage 9.3). Break, and help anyone who is stuck with the four questions (phase 11) |
| 1:15 to 1:35 | Phase 10: a frontend-only change, watch the new revision appear |
| 1:35 to 1:45 | Pause and resume (stage 10.1), and the cost question: what does a forgotten stack cost in a month? |
| 1:45 to 2:00 | Phase 8 and the proof step. Everyone shows the empty verification output before leaving |

## Phase gates

- Do not run a script until the previous phase's "done when" check passes.
- Script 03 is not idempotent. Re-run it only after 99, or with new names.
- Run 99 when you finish. Charges continue while the resources exist. Phases 9 to 12 need the platform up, so run phase 8 only when you are done with them.
- If you paused in phase 10, resume before phase 9 or 7.
