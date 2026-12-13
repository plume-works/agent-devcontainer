---
type: adr
stage: proposed
supersedes:
- adr/0107-devcontainer-image-on-plume-devcontainer-base
- adr/0021-configuration-is-documented-variables
---

# The agentdev-devcontainer image serves only this repository

This repository is the home of the `agentdev` and `agentdev-iwe` plugins and of
their knowledge base. The maintainer decided that the `agentdev-devcontainer`
image has one consumer: the Dev Container and the CI jobs of this repository. It
is not a product for other projects, and the maintainer deprecated its use in a
Coder workspace, Remote Control included. The image stays one plain Dockerfile,
`docker/devcontainer/agentdev-devcontainer.Dockerfile`, on
`ghcr.io/plume-works/devcontainer-base`, pinned by tag and digest, with systemd
as PID 1 and the `agentdev-runtime` lifecycle. It is still published to GHCR,
because the descriptor and the CI jobs pull it by digest. It keeps only the
parts that work on the plugins uses. It carries no Xpra desktop, no VirtualGL,
no Playwright, no MCP Inspector, and no egress firewall. No other project
extends the runtime: the image has no hook directories, and the variables that
`agentdev_runtime.settings` declares are not an interface for a consumer.

## Considered Options

- Run the Dev Container of this repository directly on `devcontainer-base`, with
  no image of its own. Rejected by the maintainer: the Dev Container and the CI
  jobs share one prebuilt toolchain and one lifecycle.
- Keep every part of the image. Rejected: the desktop, the browser, the
  firewall, and the hook directories each have tests, pins, and Renovate updates
  to keep, and no work on the plugins uses them.

## Consequences

- `mise.image.toml` goes with VirtualGL. `mise.toml` and `mise.dev.toml` declare
  every tool that the image installs through mise.
- A container that sets `ENABLE_FIREWALL` gets no egress filter.
