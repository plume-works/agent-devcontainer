#!/usr/bin/env bash
set -euo pipefail

script_dir=$(dirname "${BASH_SOURCE[0]}")

if [[ -f "$script_dir/local.env" ]]; then
    cp -f "$script_dir/local.env" "$script_dir/.env"
else
    rm -f "$script_dir/.env"
    touch "$script_dir/.env"
fi

# Claude's credentials outlive every Compose project and are shared only by containers
# remapped to the same host UID and GID; docker-compose.yml declares the volume external.
auth_volume="agentdev-agents-auth-$(id -u)-$(id -g)"
docker volume create "$auth_volume" >/dev/null
echo "AGENTDEV_AUTH_VOLUME=$auth_volume" >> "$script_dir/.env"

gitdir=$(realpath "$(git rev-parse --git-common-dir)")
echo "GIT_REPO=$gitdir" >> "$script_dir/.env"

LOCAL_WORKSPACE_FOLDER=$(realpath "$script_dir/..")
{
    echo "LOCAL_WORKSPACE_FOLDER=$LOCAL_WORKSPACE_FOLDER"
    # Compose has no equivalent of devcontainer.json's ${localWorkspaceFolderBasename},
    # so export it here. It must stay in sync with `workspaceFolder` in
    # devcontainer.json, which is /workspaces/${localWorkspaceFolderBasename}.
    echo "WORKSPACE_BASENAME=$(basename "$LOCAL_WORKSPACE_FOLDER")"
} >> "$script_dir/.env"

# The CA of a proxy that intercepts TLS, for the runtime to trust; see ADR-0024.
# Always written, empty when the host names none, so Compose bind-mounts a file.
extra_ca="$script_dir/.extra-ca.crt"
: > "$extra_ca"
if [[ -n "${AGENTDEV_EXTRA_CA_CERTS:-}" ]]; then
    if [[ ! -r "$AGENTDEV_EXTRA_CA_CERTS" ]]; then
        echo "devcontainer-init: AGENTDEV_EXTRA_CA_CERTS=$AGENTDEV_EXTRA_CA_CERTS is not readable" >&2
        exit 1
    fi
    cat "$AGENTDEV_EXTRA_CA_CERTS" > "$extra_ca"
fi
