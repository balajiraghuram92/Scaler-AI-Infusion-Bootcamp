#!/usr/bin/env bash
# Usage: bash code/deploy/06-deploy-apps.sh
# Job: create one managed identity with two roles, then the api and web container apps.
# Every secret is a Key Vault reference. No secret value is written in this file.
# The api has internal ingress: only apps in the same Container Apps environment (the web app) can call it.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

: "${AZURE_HAIKU_ENDPOINT:?export AZURE_HAIKU_ENDPOINT in your shell first}"
: "${AZURE_HAIKU_MODEL_NAME:?export AZURE_HAIKU_MODEL_NAME in your shell first}"

LOGIN_SERVER="$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)"
ACR_ID="$(az acr show --name "$ACR_NAME" --query id -o tsv)"
KV_ID="$(az keyvault show --name "$KV_NAME" --query id -o tsv)"
KV_URI="$(az keyvault show --name "$KV_NAME" --query properties.vaultUri -o tsv)"   # ends with a slash

# 1. One user-assigned identity for both apps. Two roles only: pull images, read secrets.
az identity create --resource-group "$RG_NAME" --name "$IDENTITY_NAME" --location "$AZ_LOCATION" --output none
IDENTITY_ID="$(az identity show --resource-group "$RG_NAME" --name "$IDENTITY_NAME" --query id -o tsv)"
IDENTITY_PRINCIPAL="$(az identity show --resource-group "$RG_NAME" --name "$IDENTITY_NAME" --query principalId -o tsv)"
az role assignment create --assignee-object-id "$IDENTITY_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$ACR_ID" --output none
az role assignment create --assignee-object-id "$IDENTITY_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "Key Vault Secrets User" --scope "$KV_ID" --output none
echo "Waiting 60 s for the role assignments to apply."
sleep 60

# 2. The API. Internal ingress on port 8000: reachable from apps in this environment only, never from the internet.
#    Scale 0 to 1. Re-running this script on an existing app updates its image and two plain settings.
#    An api created before the ingress fix has external ingress. The update branch stops with a fix command (see stage 6.2).
API_SECRETS=(
  "database-url=keyvaultref:${KV_URI}secrets/database-url,identityref:${IDENTITY_ID}"
  "azure-api-key=keyvaultref:${KV_URI}secrets/azure-api-key,identityref:${IDENTITY_ID}"
  "inventory-api-key=keyvaultref:${KV_URI}secrets/inventory-api-key,identityref:${IDENTITY_ID}"
)
API_ENV=(
  "DATABASE_URL=secretref:database-url"
  "AZURE_API_KEY=secretref:azure-api-key"
  "INVENTORY_API_KEY=secretref:inventory-api-key"
  "AZURE_HAIKU_ENDPOINT=$AZURE_HAIKU_ENDPOINT"
  "AZURE_HAIKU_MODEL_NAME=$AZURE_HAIKU_MODEL_NAME"
)

# A new revision suffix on every update forces a new revision, so the same image tag (v1 again) still rolls out.
# Without it, Container Apps sees no template change and keeps the old revision.
REVISION_SUFFIX="r$(date -u +%Y%m%d%H%M%S)"

if az containerapp show --name "$API_APP" --resource-group "$RG_NAME" >/dev/null 2>&1; then
  # Fix step for an api created before the ingress fix (external ingress). Its update would keep the public address.
  EXTERNAL="$(az containerapp show --name "$API_APP" --resource-group "$RG_NAME" \
    --query properties.configuration.ingress.external -o tsv)"
  if [[ "$EXTERNAL" == "true" ]]; then
    echo "ERROR: $API_APP has external ingress (created before the ingress fix). Make it internal first:" >&2
    echo "  az containerapp ingress enable --name $API_APP --resource-group $RG_NAME --type internal --target-port 8000" >&2
    echo "  (check the flags with --help first). Then re-run 06. Stage 6.2 has the check." >&2
    exit 1
  fi
  az containerapp update --name "$API_APP" --resource-group "$RG_NAME" \
    --image "$LOGIN_SERVER/inventory-api:$IMAGE_TAG" --revision-suffix "$REVISION_SUFFIX" \
    --set-env-vars "AZURE_HAIKU_ENDPOINT=$AZURE_HAIKU_ENDPOINT" "AZURE_HAIKU_MODEL_NAME=$AZURE_HAIKU_MODEL_NAME" \
    --output none
else
  az containerapp create --name "$API_APP" --resource-group "$RG_NAME" --environment "$ACA_ENV" \
    --image "$LOGIN_SERVER/inventory-api:$IMAGE_TAG" \
    --registry-server "$LOGIN_SERVER" --registry-identity "$IDENTITY_ID" --user-assigned "$IDENTITY_ID" \
    --ingress internal --target-port 8000 --min-replicas 0 --max-replicas 1 \
    --secrets "${API_SECRETS[@]}" --env-vars "${API_ENV[@]}" --output none
fi
API_FQDN="$(az containerapp show --name "$API_APP" --resource-group "$RG_NAME" \
  --query properties.configuration.ingress.fqdn -o tsv)"

# 3. The web UI. Public ingress on port 7860. It calls the API over HTTPS, inside the environment, with the same key.
WEB_SECRETS=(
  "inventory-api-key=keyvaultref:${KV_URI}secrets/inventory-api-key,identityref:${IDENTITY_ID}"
)
WEB_ENV=(
  "INVENTORY_API_URL=https://${API_FQDN}"
  "INVENTORY_API_KEY=secretref:inventory-api-key"
)

if az containerapp show --name "$WEB_APP" --resource-group "$RG_NAME" >/dev/null 2>&1; then
  az containerapp update --name "$WEB_APP" --resource-group "$RG_NAME" \
    --image "$LOGIN_SERVER/inventory-web:$IMAGE_TAG" --revision-suffix "$REVISION_SUFFIX" --output none
else
  az containerapp create --name "$WEB_APP" --resource-group "$RG_NAME" --environment "$ACA_ENV" \
    --image "$LOGIN_SERVER/inventory-web:$IMAGE_TAG" \
    --registry-server "$LOGIN_SERVER" --registry-identity "$IDENTITY_ID" --user-assigned "$IDENTITY_ID" \
    --ingress external --target-port 7860 --min-replicas 0 --max-replicas 1 \
    --secrets "${WEB_SECRETS[@]}" --env-vars "${WEB_ENV[@]}" --output none
fi
WEB_FQDN="$(az containerapp show --name "$WEB_APP" --resource-group "$RG_NAME" \
  --query properties.configuration.ingress.fqdn -o tsv)"

echo "API (internal only, no public address): $API_FQDN"
echo "Chat UI: https://$WEB_FQDN"
