#!/usr/bin/env bash
# Usage: bash code/deploy/07-restart-test.sh
# Job: prove the data lives in PostgreSQL, not in the container.
#   0. wake the API (its startup creates the tables), 1. write a marker row, 2. restart the API revision,
#   3. wait for /health, 4. read the marker row back. Prints PASS or FAIL. Exits 1 on FAIL.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

az extension add --name containerapp --upgrade --yes --output none
az extension add --name rdbms-connect --upgrade --yes --output none

API_FQDN="$(az containerapp show --name "$API_APP" --resource-group "$RG_NAME" \
  --query properties.configuration.ingress.fqdn -o tsv)"
PG_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name pg-admin-password --query value -o tsv)"
TOKEN="restart-$(date -u +%Y%m%dT%H%M%SZ)"

run_sql() {  # usage: OUTPUT="$(run_sql "SQL")". Captures output, so grep does not break the pipe.
  az postgres flexible-server execute \
    --name "$PG_SERVER" --admin-user "$PG_ADMIN" --admin-password "$PG_PASSWORD" \
    --database-name "$PG_DB" --querytext "$1"
}

wait_for_health() {
  local attempt
  for attempt in $(seq 1 12); do
    if curl --fail --silent --show-error "https://$API_FQDN/health" >/dev/null 2>&1; then
      return 0
    fi
    echo "API not answering yet (attempt $attempt of 12). Waiting 10 s."
    sleep 10
  done
  echo "FAIL: /health did not answer within two minutes." >&2
  exit 1
}

echo "0. Waking the API so its startup creates the tables"
wait_for_health

echo "1. Writing marker row $TOKEN"
run_sql "INSERT INTO products (sku, name, supplier, unit_cost, reorder_point, order_quantity)
         VALUES ('RST-001', 'Restart test marker (fictional)', 'Fictional Test Supplier', 0.01, 0, 1)
         ON CONFLICT (sku) DO NOTHING" >/dev/null
run_sql "INSERT INTO stock_movements (sku, qty_change, reason) VALUES ('RST-001', 1, '$TOKEN')" >/dev/null

BEFORE="$(run_sql "SELECT reason FROM stock_movements WHERE reason = '$TOKEN'")"
if [[ "$BEFORE" != *"$TOKEN"* ]]; then
  echo "FAIL: marker row not visible before the restart. Check the firewall rule for MY_PUBLIC_IP." >&2
  exit 1
fi

echo "2. Restarting the active API revision"
REVISION="$(az containerapp revision list --name "$API_APP" --resource-group "$RG_NAME" \
  --query "[?properties.active].name | [0]" -o tsv)"
az containerapp revision restart --name "$API_APP" --resource-group "$RG_NAME" --revision "$REVISION" --output none

echo "3. Waiting for /health after the restart"
wait_for_health

echo "4. Reading the marker row back from PostgreSQL"
AFTER="$(run_sql "SELECT reason FROM stock_movements WHERE reason = '$TOKEN'")"
if [[ "$AFTER" == *"$TOKEN"* ]]; then
  echo "PASS: $TOKEN survived the restart."
else
  echo "FAIL: $TOKEN is gone after the restart." >&2
  exit 1
fi
