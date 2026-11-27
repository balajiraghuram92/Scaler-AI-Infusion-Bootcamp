#!/usr/bin/env bash
# Usage: bash code/deploy/05-build-and-push.sh
# Job: build the api and web images from p15's code/ folder and push them to the registry. Needs Docker running.
# --platform linux/amd64 matters on Apple Silicon: Container Apps runs amd64 images.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

if [[ ! -d "${APP_CODE_DIR:-}/app" ]]; then
  echo "ERROR: APP_CODE_DIR does not point at p15's code/ folder (no app/ folder found). Set it in 01-env.sh or export it." >&2
  exit 1
fi

LOGIN_SERVER="$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)"
az acr login --name "$ACR_NAME"

API_IMAGE="$LOGIN_SERVER/inventory-api:$IMAGE_TAG"
WEB_IMAGE="$LOGIN_SERVER/inventory-web:$IMAGE_TAG"

# The build context is the p15 app folder. The Dockerfiles come from this project.
docker build --platform linux/amd64 -f "$DOCKER_DIR/Dockerfile.api" -t "$API_IMAGE" "$APP_CODE_DIR"
docker build --platform linux/amd64 -f "$DOCKER_DIR/Dockerfile.web" -t "$WEB_IMAGE" "$APP_CODE_DIR"
docker push "$API_IMAGE"
docker push "$WEB_IMAGE"

echo "Pushed $API_IMAGE"
echo "Pushed $WEB_IMAGE"
