#!/usr/bin/env bash
# Usage: bash code/deploy/10-rotate-secret.sh inventory-api-key
#        AZURE_API_KEY_NEW=<new key> bash code/deploy/10-rotate-secret.sh azure-api-key
# Job: day-2 rotation of ONE secret in Key Vault, then a new revision of each app that reads it.
#   inventory-api-key: a new random value. The web app AND the api read it, so both are restarted.
#   azure-api-key:     the new Foundry key, taken from your shell. Only the api reads it.
# database-url is not rotated here. Its password is inventory-app-db-password, set by script 09 (stage 10.3 explains why).
# A rotated value is written as a new Key Vault version. The old version is disabled after both apps restart.
# Nothing is printed except names and states. Never type a key on the command line: export it first.
# Flags not verified on the day: `az keyvault secret set-attributes --enabled` and `--revision-suffix`
# on `az containerapp update` (check with --help, list in code/README.md).
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

SECRET="${1:-}"
case "$SECRET" in
  inventory-api-key)
    VALUE="$(openssl rand -hex 32)"   # generated here, never printed
    APPS=("$API_APP" "$WEB_APP")      # both read this secret; a restart of only one makes the other app's calls fail with HTTP 401 until both match
    ;;
  azure-api-key)
    : "${AZURE_API_KEY_NEW:?export AZURE_API_KEY_NEW in your shell first (the new key from Foundry)}"
    VALUE="$AZURE_API_KEY_NEW"
    APPS=("$API_APP")
    ;;
  *)
    echo "Usage: bash code/deploy/10-rotate-secret.sh inventory-api-key | azure-api-key" >&2
    exit 1
    ;;
esac

# Same temporary-file method as 03: the value never appears on the command line.
kv_set() {  # usage: kv_set SECRET_NAME VALUE
  local name="$1" value="$2" tmp status=1
  tmp="$(mktemp)"
  chmod 600 "$tmp"
  printf '%s' "$value" > "$tmp"
  if az keyvault secret set --vault-name "$KV_NAME" --name "$name" --file "$tmp" --output none; then
    status=0
  fi
  rm -f "$tmp"
  return $status
}

# 1. Remember the current version, so it can be disabled once the apps have restarted.
OLD_ID="$(az keyvault secret show --vault-name "$KV_NAME" --name "$SECRET" --query id -o tsv)"

# 2. Write the new version. The Key Vault references in the apps have no version, so they follow the latest one.
kv_set "$SECRET" "$VALUE" || { echo "ERROR: could not write $SECRET. Nothing was restarted." >&2; exit 1; }
unset VALUE
NEW_ID="$(az keyvault secret show --vault-name "$KV_NAME" --name "$SECRET" --query id -o tsv)"
echo "New version written: $NEW_ID"

# 3. New revision per app. A running replica keeps the value it read at start, so a restart is what applies it.
RELOAD="rot$(date -u +%Y%m%d%H%M%S)"
for app in "${APPS[@]}"; do
  az containerapp update --name "$app" --resource-group "$RG_NAME" --revision-suffix "$RELOAD" --output none
done

# 4. Wait until each app's active revision is Healthy and Running.
for app in "${APPS[@]}"; do
  for attempt in $(seq 1 12); do
    health="$(az containerapp revision list --name "$app" --resource-group "$RG_NAME" \
      --query "[?properties.active].properties.healthState | [0]" -o tsv)"
    running="$(az containerapp revision list --name "$app" --resource-group "$RG_NAME" \
      --query "[?properties.active].properties.runningState | [0]" -o tsv)"
    if [[ "$health" == "Healthy" && "$running" == "Running" ]]; then
      echo "$app: Healthy and Running on the new revision."
      break
    fi
    if [[ $attempt -eq 12 ]]; then
      echo "FAIL: $app is not Healthy and Running. The old version stays enabled. Read the logs (phase 11)." >&2
      exit 1
    fi
    echo "$app not ready yet (attempt $attempt of 12). Waiting 10 s."
    sleep 10
  done
done

# 5. Disable the old version, so a leaked old value stops working. Only after both apps are on the new value.
az keyvault secret set-attributes --id "$OLD_ID" --enabled false --output none
echo "Disabled the old version of $SECRET. Rotation complete for: ${APPS[*]}"
