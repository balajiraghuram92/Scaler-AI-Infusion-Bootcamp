#!/usr/bin/env bash
# Usage: bash code/deploy/03-postgres.sh
# Job: create the Key Vault that holds every secret, then the PostgreSQL Flexible Server and its database.
# Export these in your shell first (never save them in a file): AZURE_API_KEY, AZURE_HAIKU_ENDPOINT, AZURE_HAIKU_MODEL_NAME.
# Not idempotent: if the names already exist, change them in 01-env.sh or run 99-teardown.sh first.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

: "${AZURE_API_KEY:?export AZURE_API_KEY in your shell. It goes to Key Vault, never into a file.}"
: "${AZURE_HAIKU_ENDPOINT:?export AZURE_HAIKU_ENDPOINT in your shell first}"
: "${AZURE_HAIKU_MODEL_NAME:?export AZURE_HAIKU_MODEL_NAME in your shell first}"

# 1. Key Vault with Azure RBAC. Grant yourself the secrets officer role so you can write secrets.
az keyvault create --name "$KV_NAME" --resource-group "$RG_NAME" --location "$AZ_LOCATION" \
  --enable-rbac-authorization true --output none
KV_ID="$(az keyvault show --name "$KV_NAME" --query id -o tsv)"
ME_OBJECT_ID="$(az ad signed-in-user show --query id -o tsv)"
az role assignment create --role "Key Vault Secrets Officer" --assignee-object-id "$ME_OBJECT_ID" \
  --assignee-principal-type User --scope "$KV_ID" --output none

# Role assignments take a minute or two to apply. kv_set retries until writes are allowed.
# The value goes through a temporary file (mode 600), not the command line, so other users cannot read it in ps.
# Errors are shown: each failed attempt prints the Key Vault message above the retry line.
kv_set() {  # usage: kv_set SECRET_NAME VALUE
  local name="$1" value="$2" attempt tmp status=1
  tmp="$(mktemp)"
  chmod 600 "$tmp"
  printf '%s' "$value" > "$tmp"
  for attempt in 1 2 3 4 5 6; do
    if az keyvault secret set --vault-name "$KV_NAME" --name "$name" --file "$tmp" --output none; then
      status=0
      break
    fi
    echo "Key Vault not ready for writes (attempt $attempt of 6). Waiting 20 s." >&2
    sleep 20
  done
  rm -f "$tmp"
  if [[ $status -ne 0 ]]; then
    echo "ERROR: could not write secret $name to $KV_NAME." >&2
  fi
  return $status
}

kv_set azure-api-key "$AZURE_API_KEY"
kv_set inventory-api-key "$(openssl rand -hex 32)"   # random key for POST /chat; never printed
kv_set pg-admin-password "$(openssl rand -hex 24)"   # hex keeps the connection URL free of escape characters
kv_set inventory-app-db-password "$(openssl rand -hex 24)"        # the api's login, inventory_app (script 09 creates it)
kv_set inventory-retention-db-password "$(openssl rand -hex 24)"  # the retention job's login (script 09)

# 2. PostgreSQL Flexible Server (Burstable B1ms). Your IP is allowed at create time.
PG_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name pg-admin-password --query value -o tsv)"
# Known residual (DESIGN section 8, ADR-002): this one flag takes the password on the command line, because the
# Azure CLI has no stdin or file option for it. Every other place reads secrets from Key Vault or a variable.
az postgres flexible-server create \
  --resource-group "$RG_NAME" --name "$PG_SERVER" --location "$AZ_LOCATION" \
  --admin-user "$PG_ADMIN" --admin-password "$PG_PASSWORD" \
  --version "$PG_VERSION" --tier Burstable --sku-name Standard_B1ms --storage-size 32 \
  --public-access "$MY_PUBLIC_IP" --yes --output none

# 3. Let Azure services (the Container Apps) reach the server. This rule admits every Azure service.
#    See DESIGN section 12, open question 2 (private networking is the fix).
az postgres flexible-server firewall-rule create --resource-group "$RG_NAME" --name "$PG_SERVER" \
  --rule-name allow-azure-services --start-ip-address 0.0.0.0 --end-ip-address 0.0.0.0 --output none

# 4. The database, and the database-url secret. The api connects as inventory_app, not as the admin (least privilege,
#    p15's scripts/least_privilege.sql). Script 09 creates that login after the seed, because its grants need the tables.
#    The URL holds a password, so it goes to Key Vault through kv_set (by file, never printed).
az postgres flexible-server db create --resource-group "$RG_NAME" --server-name "$PG_SERVER" \
  --database-name "$PG_DB" --output none
PG_FQDN="$(az postgres flexible-server show --resource-group "$RG_NAME" --name "$PG_SERVER" \
  --query fullyQualifiedDomainName -o tsv)"
APP_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name inventory-app-db-password --query value -o tsv)"
kv_set database-url "postgresql+psycopg://inventory_app:${APP_PASSWORD}@${PG_FQDN}:5432/${PG_DB}?sslmode=require"
unset PG_PASSWORD APP_PASSWORD

echo "PostgreSQL server: $PG_FQDN"
echo "Secret names in $KV_NAME (values are not printed):"
az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv
