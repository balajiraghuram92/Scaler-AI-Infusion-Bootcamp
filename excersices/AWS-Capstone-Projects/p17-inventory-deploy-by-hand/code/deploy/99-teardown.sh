#!/usr/bin/env bash
# Usage: bash code/deploy/99-teardown.sh
# Job: delete the whole resource group (apps, registry, vault, database, logs). You must type the name to confirm.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

echo "This deletes resource group $RG_NAME and everything in it. It cannot be undone."
read -r -p "Type the resource group name to confirm: " typed
if [[ "$typed" != "$RG_NAME" ]]; then
  echo "The name did not match. Nothing was deleted." >&2
  exit 1
fi

az group delete --name "$RG_NAME" --yes
echo "Deleted $RG_NAME."
echo "Key Vault $KV_NAME stays in soft delete for 90 days, so its name stays reserved. Purge it only if you need the name back."
