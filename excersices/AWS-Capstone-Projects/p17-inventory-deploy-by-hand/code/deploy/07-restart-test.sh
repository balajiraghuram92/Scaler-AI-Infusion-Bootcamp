#!/usr/bin/env bash
# Usage: bash code/deploy/07-restart-test.sh
# Job: prove the data lives in PostgreSQL, not in the container.
#   0. start one API replica (its startup creates the tables) and wait until its revision is Healthy,
#   1. write a marker row, 2. restart the API revision, 3. wait again, 4. read the marker row back.
#   Prints PASS or FAIL. Exits 1 on FAIL.
# The API has internal ingress, so this script checks the revision state, not /health from your laptop.
# The password never goes on the command line: psql reads it from the PGPASSWORD variable.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

command -v psql >/dev/null 2>&1 || {
  echo "ERROR: psql is not installed. On macOS: brew install libpq, then brew link --force libpq." >&2
  exit 1
}
az extension add --name containerapp --upgrade --yes --output none

PG_FQDN="$(az postgres flexible-server show --resource-group "$RG_NAME" --name "$PG_SERVER" \
  --query fullyQualifiedDomainName -o tsv)"
PG_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name pg-admin-password --query value -o tsv)"
TOKEN="restart-$(date -u +%Y%m%dT%H%M%SZ)"

# Scale to zero means no API replica runs until a request arrives, and the API has no public address.
# Keep one replica during this test. The trap puts min-replicas back to 0 when the script ends, even after FAIL.
trap 'az containerapp update --name "$API_APP" --resource-group "$RG_NAME" --min-replicas 0 --output none || true' EXIT
az containerapp update --name "$API_APP" --resource-group "$RG_NAME" --min-replicas 1 --output none

run_sql() {  # usage: OUTPUT="$(run_sql "SQL")". Plain output with no headers, so grep can search it.
  PGPASSWORD="$PG_PASSWORD" PGSSLMODE=require psql \
    "host=$PG_FQDN port=5432 dbname=$PG_DB user=$PG_ADMIN" \
    --no-psqlrc --quiet --tuples-only --no-align --command "$1"
}

wait_for_api() {  # passes when the active revision reports Healthy
  local attempt state
  for attempt in $(seq 1 12); do
    state="$(az containerapp revision list --name "$API_APP" --resource-group "$RG_NAME" \
      --query "[?properties.active].properties.healthState | [0]" -o tsv)"
    if [[ "$state" == "Healthy" ]]; then
      return 0
    fi
    echo "API revision not healthy yet (attempt $attempt of 12, state: ${state:-none}). Waiting 10 s."
    sleep 10
  done
  echo "FAIL: the API revision was not healthy within two minutes." >&2
  exit 1
}

echo "0. Starting the API so its startup creates the tables"
wait_for_api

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

echo "3. Waiting for the API after the restart"
sleep 20   # give the old replica time to stop, so the check below sees the new one
wait_for_api

echo "4. Reading the marker row back from PostgreSQL"
AFTER="$(run_sql "SELECT reason FROM stock_movements WHERE reason = '$TOKEN'")"
if [[ "$AFTER" == *"$TOKEN"* ]]; then
  echo "PASS: $TOKEN survived the restart."
else
  echo "FAIL: $TOKEN is gone after the restart." >&2
  exit 1
fi
