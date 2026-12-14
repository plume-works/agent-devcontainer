#!/usr/bin/env bash
# Print the digest of the newest image built from HEAD or a first-parent ancestor of it.
# Usage: tested-ancestor-digest.sh <image without tag> [max commits to search, default 200]
set -euo pipefail

image="$1"
max="${2:-200}"

while IFS= read -r sha; do
  short=$(git rev-parse --short=7 "${sha}")
  if ! image_json=$(docker buildx imagetools inspect "${image}:sha-${short}" --format '{{json .Image}}' 2>/dev/null); then
    continue
  fi
  revision=$(jq -r '[.. | objects | select(has("Labels")) | .Labels["org.opencontainers.image.revision"] // empty] | .[0] // empty' <<< "${image_json}")
  # A short sha can collide; only an image labelled with this exact commit counts.
  [[ "${revision}" == "${sha}" ]] || continue
  docker buildx imagetools inspect "${image}:sha-${short}" --format '{{json .Manifest}}' | jq -r .digest
  exit 0
done < <(git rev-list --first-parent --max-count="${max}" HEAD)

echo "No image of ${image} built from the last ${max} commits of HEAD" >&2
exit 1
