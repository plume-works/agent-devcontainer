---
type: plan
created: 2026-12-13
release: internal
description: Describe this repository as the home of the agentdev and agentdev-iwe plugins, and remove from the image, the runtime, and the graph what served other projects that consumed the image, the Coder workflow, the Xpra desktop, the browser, the egress firewall, and the hook directories.
sources:
- resource: docker/devcontainer/agentdev-devcontainer.Dockerfile
- resource: py_packages/agentdev_runtime/agentdev_runtime/cli.py
- resource: README.md
stage: done
completed: 2026-12-14
---

# Make this repository the home of the plugins

## Context

The maintainer changed the purpose of this repository. It is the home of the
`agentdev` and `agentdev-iwe` plugins and of their knowledge base. It ships no
image for other projects, and the maintainer deprecated the use of the image in
a Coder workspace. The `agentdev-devcontainer` image is still built. Its only
consumer is this repository.

`docs/knowledge/data/product.md` and `README.md` describe an image that other
projects adopt. The image carries an Xpra desktop with VirtualGL, Playwright
with the MCP Inspector, an egress firewall, and hook directories for derived
images. No file under `.agents/` uses one of these parts, and
`.devcontainer/devcontainer.json` sets `ENABLE_FIREWALL` to `false`.

## Approach

One rule decides each file. A thing goes when it exists only for one of the
image parts that
[ADR-0116](../../../adr/0116-image-serves-only-this-repository.md) removes, for
another project that consumes the image, or for the Coder workflow, Remote
Control included. Everything else stays.

- The image and `agentdev_runtime` lose the desktop, the browser, the firewall,
  the hook directories, and the settings table. The image is still built and
  published, because `devcontainer-compose-pins.yml` and the `container:` jobs
  pull it.
- `.devcontainer/devcontainer-init.sh` stops naming the container for Remote
  Control.
- `product.md`, `README.md`, and the plugin READMEs describe the plugin home.
- The graph loses the documents of the Coder workflow and of the firewall.

A helper that loses its last caller goes with that caller.

## Implementation Steps

### Task 1: Remove Xpra and VirtualGL

**Files:** Delete: `docker/devcontainer/systemd/agentdev-xpra.service`,
`py_packages/agentdev_runtime/agentdev_runtime/xpra.py`, `mise.image.toml`,
`mise.image.lock`; Modify:
`docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`py_packages/agentdev_runtime/agentdev_runtime/cli.py`,
`py_packages/agentdev_runtime/agentdev_runtime/health.py`,
`py_packages/agentdev_runtime/agentdev_runtime/doctor.py`,
`py_packages/agentdev_runtime/agentdev_runtime/settings.py`,
`py_packages/agentdev_runtime/tests/test_health_units.py`,
`py_packages/agentdev_runtime/tests/test_settings.py`,
`py_packages/agentdev_runtime/tests/test_runtime_cli.py`,
`scripts/tests/test_environment_health.py`,
`scripts/tests/test_agentdev_devcontainer_image.py`,
`.devcontainer/devcontainer.json`, `.devcontainer/docker-compose.yml`,
`.github/actions/run-claude-responder/action.yml`, `.github/workflows/ci.yml`,
`.github/renovate.json`, `AGENTS.md`

- [x] The Dockerfile installs no Xpra package, no Mesa or Xvfb package, and no
  VirtualGL; it copies and enables no `agentdev-xpra.service`, masks no Xpra
  unit, sets no `DISPLAY`, and exposes no port `14500`.
- [x] `agentdev-runtime` has no `xpra` command, and `settings.py` declares no
  `AGENTDEV_SKIP_XPRA`, `AGENTDEV_XPRA_PORT`, `XPRA_*`, or `DISPLAY` variable.
- [x] `agentdev-runtime health status` prints the core units only, and
  `agentdev-runtime doctor` checks no `xpra` tool, port, or process.
- [x] `.devcontainer/devcontainer.json` has no `forwardPorts` and no
  `portsAttributes`.
- [x] The privileged-mode comment of `.devcontainer/docker-compose.yml`, the
  environment of the review action, the smoke commands of the `dev-container-ci`
  job, and the mise rule of `.github/renovate.json` name no Xpra, no VirtualGL,
  and no `mise.image.toml`.
- [x] `AGENTS.md#tests` has no rule for a test that starts an X display.

### Task 2: Remove Playwright and the MCP Inspector

**Files:** Modify: `docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`.github/workflows/ci.yml`

- [x] The Dockerfile installs no `playwright` and no
  `@modelcontextprotocol/inspector`, sets no `PLAYWRIGHT_BROWSERS_PATH`, and
  carries no `PLAYWRIGHT_VERSION` or `MCP_INSPECTOR_VERSION` argument or label.
- [x] The `dev-container-ci` job runs no `playwright` command.

### Task 3: Remove the egress firewall

**Files:** Delete: `py_packages/agentdev_runtime/agentdev_runtime/firewall.py`,
`py_packages/agentdev_runtime/tests/test_firewall_allowlist.py`,
`scripts/tests/test_agent_runtime_firewall.py`,
`.devcontainer/firewall-allowlist.txt`; Modify:
`docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`docker/devcontainer/systemd/agentdev-bootstrap.service`,
`docker/devcontainer/systemd/docker.service.d/agentdev.conf`,
`py_packages/agentdev_runtime/agentdev_runtime/bootstrap.py`,
`py_packages/agentdev_runtime/agentdev_runtime/cli.py`,
`py_packages/agentdev_runtime/agentdev_runtime/doctor.py`,
`py_packages/agentdev_runtime/agentdev_runtime/settings.py`,
`py_packages/agentdev_runtime/tests/test_bootstrap_environment.py`,
`py_packages/agentdev_runtime/tests/test_settings.py`,
`scripts/tests/test_environment_health.py`, `.devcontainer/devcontainer.json`,
`.dockerignore`, `.github/workflows/ci.yml`

- [x] The root bootstrap ends after it trusts the extra CA: `bootstrap.py`
  imports no firewall module, reads no `ENABLE_FIREWALL`, and locks nothing down
  on an error.
- [x] `agentdev-runtime` has no `firewall` command, `settings.py` declares no
  `ENABLE_FIREWALL` or `FIREWALL_ALLOWLIST` variable, and
  `agentdev-runtime doctor` prints no `runtime firewall` line.
- [x] The Dockerfile installs no `ipset` and no `iptables` of its own, and
  copies no allowlist. The nested engine keeps the `iptables` that the
  `docker-ce` package of the base image depends on.
- [x] `docker.service.d/agentdev.conf` still requires
  `agentdev-bootstrap.service`, and its comment and the description of
  `agentdev-bootstrap.service` name no firewall.
- [x] `.devcontainer/devcontainer.json` sets no `ENABLE_FIREWALL`, and the
  `dev-container-ci` job checks for no `iptables` or `ipset`.
- [x] `test_the_bootstrap_runs_no_firewall_command` passes.

### Task 4: Remove the extension points for other projects

**Files:** Delete: `py_packages/agentdev_runtime/agentdev_runtime/hooks.py`,
`py_packages/agentdev_runtime/tests/test_hooks.py`,
`scripts/tests/fixtures/devcontainer-derived/`; Modify:
`docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py`,
`py_packages/agentdev_runtime/agentdev_runtime/cli.py`,
`py_packages/agentdev_runtime/agentdev_runtime/settings.py`,
`py_packages/agentdev_runtime/README.md`,
`py_packages/agentdev_runtime/tests/test_settings.py`,
`py_packages/agentdev_runtime/tests/test_runtime_cli.py`,
`py_packages/agentdev_runtime/tests/test_attach_catalog_scope.py`,
`py_packages/agentdev_runtime/tests/test_worktree_register.py`,
`scripts/tests/test_agentdev_devcontainer_lifecycle.py`,
`scripts/tests/test_agent_runtime_state.py`,
`scripts/tests/test_agentdev_devcontainer_image.py`,
`.github/actions/run-claude-responder/action.yml`, `.github/workflows/ci.yml`

- [x] The lifecycle phases run no hook: `lifecycle.py` has no `hooks` command
  and no `hooks.run` call, and `settings.py` declares no `AGENTDEV_HOOKS_ROOT`.
- [x] The Dockerfile makes no `/etc/agentdev/hooks` directory, and its comments
  name no consumer descriptor and no derived image.
- [x] `agentdev-runtime` has no `settings` command, `settings.py` has no
  `markdown_table`, and `py_packages/agentdev_runtime/README.md` has no
  `## Settings` section.
- [x] `scripts/tests/test_agentdev_devcontainer_image.py` has no test of a
  derived image, and the `devcontainer-acceptance` job's comment names no
  derived consumer.
- [x] The review action runs no `agentdev-runtime lifecycle hooks` command.
- [x] `test_a_removed_command_is_refused` and
  `test_the_hooks_command_is_refused` pass.
- [x] `test_the_image_carries_no_desktop_browser_firewall_or_hook_directory`
  asserts each absence that its scenario gives.

### Task 5: Stop naming the container for Remote Control

**Files:** Delete: `scripts/tests/test_container_hostname.py`; Modify:
`.devcontainer/devcontainer-init.sh`, `.devcontainer/docker-compose.yml`,
`scripts/tests/test_devcontainer_init.py`

- [x] `.devcontainer/devcontainer-init.sh` writes no `CONTAINER_HOSTNAME` and
  reads no `CODER_WORKSPACE_NAME`.
- [x] The `devcontainer` service of `.devcontainer/docker-compose.yml` has no
  `hostname` key.
- [x] `test_the_init_script_writes_no_container_hostname` passes.

### Task 6: Describe the plugin home in `product.md`

**Files:** Modify: `docs/knowledge/data/product.md`

- [x] `## What is it` has this body, word for word:

  ``` markdown
  The home of the `agentdev` and `agentdev-iwe` plugins for Claude Code and
  OpenCode, and of the IWE knowledge base that records how they are built and
  why. The repository also builds the `agentdev-devcontainer` image on
  `ghcr.io/plume-works/devcontainer-base`; its only consumer is this
  repository's own devcontainer and CI, and it carries only what developing the
  plugins here needs. It is not a product for other projects.
  ```

- [x] `## Users` has this body, word for word:

  ``` markdown
  Two audiences:

  - **This repository's maintainers** — build and evolve the `agentdev` and
    `agentdev-iwe` plugins, the knowledge base, and the devcontainer image they
    develop in.
  - **Projects that install the plugins** — add this repository's plugin
    marketplace to Claude Code or OpenCode to use its agents, skills, and the IWE
    workflow, and name this repository in their pre-commit configuration to run
    the agentdev linter hook.

  Built internal-first for plume-works' own projects: external reuse is welcome
  and supported, but it is not the driver of design decisions — internal needs
  come first.
  ```

- [x] `## Platforms` has this body:

  ``` markdown
  - **Distribution**: the plugins, through this repository's Claude Code plugin
    marketplace (`.claude-plugin/marketplace.json`) and the pre-commit hooks of
    `.pre-commit-hooks.yaml`. `agentdev-lib` is published to PyPI.
  - **The image**: one multi-arch (`linux/amd64` + `linux/arm64`) image on GHCR,
    `agentdev-devcontainer`, for this repository's own Dev Container and CI
    jobs. It is pinned by tag *and* digest (`devcontainer-compose-pins.yml`) and
    kept current by Renovate. Its base, `ghcr.io/plume-works/devcontainer-base`,
    is pinned by tag and digest in
    `docker/devcontainer/agentdev-devcontainer.Dockerfile`.
  - **Host requirement of the Dev Container**: a Docker daemon that can run a
    privileged container: the image runs systemd as PID 1 and its own nested
    Docker engine.
  - **Base OS**: Ubuntu 26.04, with apt pinned to the base image's dated archive
    snapshot.
  - **Deliberately not supported**: the image as a product for other projects;
    GitHub Codespaces; a standalone runtime that serves an agent without an
    editor; a non-container/bare-metal install path.
  ```

- [x] In `## Stack`, these four entries of **Key entry points** replace the
  entries for `.agents/plugins/agentdev/`, the mise files, `.devcontainer/`, and
  `py_packages/agentdev_runtime/`:

  ``` markdown
    - `.agents/plugins/agentdev/` and `.agents/plugins/agentdev-iwe/` — the
      canonical source of the two plugins for Claude Code and OpenCode (agents,
      skills, `bin/` scripts). `.claude-plugin/marketplace.json` publishes them,
      and OpenCode reads them through `.agents/opencode-bridge/`.
    - `mise.toml`, `mise.dev.toml` and their lockfiles — the checksum-pinned
      release tools that `scripts/install-toolchain` installs in the image, on a
      cloud session's host, and on macOS.
    - `.devcontainer/` — the devcontainer descriptor this repository develops
      in.
    - `py_packages/agentdev_runtime/` — the `agentdev-runtime` CLI the image
      installs as a uv tool: the root bootstrap, the health probes, and the
      lifecycle commands. systemd supervises the services.
  ```

- [x] `## Constraints` has no entry for `agentdev-runtime firewall apply`.

### Task 7: Rewrite `README.md` for the plugin home

**Files:** Modify: `README.md`, `.agents/plugins/agentdev/README.md`,
`.agents/plugins/agentdev-iwe/README.md`

The maintainer approved this outline, word for word:

``` markdown
- Intro + "What you get" + Coder paragraph: rewrite around the plugins and the knowledge base.
- Quick start ("Use the image", "Derive a custom image"): drop.
- Services and troubleshooting: trim — drop agentdev-xpra and firewall mentions; keep units, health commands, volumes table.
- Development environment: trim — drop Desktop and Security rows, Playwright/MCP Inspector.
- Upgrading from an image with Codex: drop.
- The plugin catalog, `agentdev`, `agentdev-iwe`, IWE project memory: keep, move to the top; add how a project installs the plugins and the hook.
- Pull-request automation: keep as is (the quill plan changes it).
- Validation and quality: keep.
- Firewall and desktop: drop; keep the privileged-mode warning, moved into Development environment.
- Build and contribute, License: keep.
```

The quill plan is [Switch this repository's AI review to
quill-as-a-service](../../../plans/20261122-switch-agentdev-review-to-quill.md).

- [x] `README.md` starts with this text, before `## The plugin catalog`:

  ``` markdown
  # agent-devcontainer

  The home of the `agentdev` and `agentdev-iwe` plugins for Claude Code and
  OpenCode, and of the IWE knowledge base that records how they are built and
  why.

  ## What you get

  - `agentdev`: skills and agents for git, pull requests, review, CI
    diagnostics, and agent and skill authoring.
  - `agentdev-iwe`: the IWE project-memory workflow, from the exploration of an
    idea to a verified shipment.
  - Pre-commit hooks that other repositories run from this one.
  - `validate_agent_files`, a validator for agents, skills, and plugin
    manifests.

  The repository also builds the `agentdev-devcontainer` image. Its only
  consumer is this repository's own Dev Container and CI. It is not a product
  for other projects.

  ## Install the plugins

  The README of each plugin gives the settings that add this repository's
  marketplace and enable the plugin:
  [`agentdev`](.agents/plugins/agentdev/README.md) and
  [`agentdev-iwe`](.agents/plugins/agentdev-iwe/README.md). The `agentdev-iwe`
  README also gives the pre-commit configuration for its hook.
  ```

- [x] The sections that follow are in the order and the state that the outline
  gives. `## Development environment` holds the privileged-mode warning.

- [x] The `## Installing in Claude Code` section of each plugin README starts
  with the settings for a repository, with no paragraph about the
  `agentdev-devcontainer` image, and `## What it expects` of the `agentdev`
  README names no image that ships the tools.

### Task 8: Remove the graph documents of the Coder workflow and the firewall

**Files:** Delete: `docs/knowledge/data/guides/coder-git-identity.md`,
`docs/knowledge/data/guides/claude-remote-control-setup.md`,
`docs/knowledge/data/someday/host-filesystem-dedup.md`; Move:
`docs/knowledge/data/bugs/remote-control-sessions-get-cloud-prompt.md`,
`docs/knowledge/data/bugs/firewall-docker-hub-cloudfront.md`,
`docs/knowledge/data/bugs/firewall-ipv6-open-without-ip6tables.md` to
`docs/knowledge/data/archive/next-release/bugs/`; Modify:
`docs/knowledge/data/guides.md`, `docs/knowledge/data/someday.md`,
`docs/knowledge/data/bugs.md`, `docs/knowledge/data/glossary.md`,
`docs/user-stories/agent-containers.md`

- [x] `iwe delete` removed the two guides and the someday idea, and their hubs
  hold no link to them.
- [x] The three bugs are at `stage: cancelled` in
  `data/archive/next-release/bugs/`, moved with `iwe rename`, and `data/bugs.md`
  holds no link to them.
- [x] In `data/glossary.md`, **Root bootstrap** names no firewall, and the
  **Allowlist** entry is gone.
- [x] `docs/user-stories/agent-containers.md` keeps `## Developer of agentdev`
  without the Coder story, and has no `## Agentdev user` and no `## Image tree`
  section.

## Acceptance

### Scenario: The runtime refuses the removed commands

- **WHEN** `agentdev-runtime xpra`, `agentdev-runtime firewall`, or
  `agentdev-runtime settings` runs
- **THEN** the command line prints its usage and exits 2
- **Test:**
  `py_packages/agentdev_runtime/tests/test_runtime_cli.py@test_a_removed_command_is_refused`

### Scenario: The lifecycle has no hooks command

- **WHEN** `agentdev-runtime lifecycle hooks attached` runs
- **THEN** the command prints the lifecycle usage and exits 2
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_lifecycle.py@test_the_hooks_command_is_refused`

### Scenario: The root bootstrap applies no firewall

- **WHEN** the root bootstrap runs in a container whose environment sets
  `ENABLE_FIREWALL=true`
- **THEN** it writes the environment file, exits 0, and runs no `iptables` and
  no `ipset` command
- **Test:**
  `py_packages/agentdev_runtime/tests/test_bootstrap_environment.py@test_the_bootstrap_runs_no_firewall_command`

### Scenario: The health status reports the core units only

- **WHEN** `agentdev-runtime health status` runs
- **THEN** it prints one line for each core unit and no line for
  `agentdev-xpra.service`
- **Test:**
  `py_packages/agentdev_runtime/tests/test_health_units.py@test_status_points_at_the_journal_of_a_failed_unit`

### Scenario: The health report passes with no desktop and no firewall

- **WHEN** `agentdev-runtime doctor` runs where no `xpra` tool is installed,
  nothing listens on port `14500`, and `ENABLE_FIREWALL` is `true`
- **THEN** the report prints no `xpra` and no `runtime firewall` line, and ends
  with `Overall: PASS`
- **Test:**
  `scripts/tests/test_environment_health.py@test_a_complete_environment_is_healthy`

### Scenario: The image carries none of the removed parts

- **WHEN** a Dev Container starts on the image
- **THEN** `agentdev-runtime health ready` passes; `xpra`, `vglrun`,
  `playwright`, `mcp-inspector`, and `ipset` are not on `PATH`; no
  `agentdev-xpra.service` user unit exists; and `/etc/agentdev/hooks` does not
  exist
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_image.py@test_the_image_carries_no_desktop_browser_firewall_or_hook_directory`

### Scenario: The init script names no container

- **WHEN** `.devcontainer/devcontainer-init.sh` runs, with or without
  `CODER_WORKSPACE_NAME` in its environment
- **THEN** the `.devcontainer/.env` that it writes has no `CONTAINER_HOSTNAME`
  line
- **Test:**
  `scripts/tests/test_devcontainer_init.py@test_the_init_script_writes_no_container_hostname`

## ADRs

[The agentdev-devcontainer image serves only this
repository](../../../adr/0116-image-serves-only-this-repository.md)

## Depends on

None.

## Verification

``` bash
uv run pytest py_packages/agentdev_runtime scripts/tests/test_agentdev_devcontainer_lifecycle.py \
  scripts/tests/test_environment_health.py scripts/tests/test_agent_runtime_state.py \
  scripts/tests/test_devcontainer_init.py
uv run validate_agent_files --recommend . --require-marketplace claude
test ! -e py_packages/agentdev_runtime/agentdev_runtime/xpra.py
test ! -e py_packages/agentdev_runtime/agentdev_runtime/firewall.py
test ! -e py_packages/agentdev_runtime/agentdev_runtime/hooks.py
test ! -e docker/devcontainer/systemd/agentdev-xpra.service
test ! -e mise.image.toml && test ! -e mise.image.lock
test ! -e .devcontainer/firewall-allowlist.txt
test ! -e scripts/tests/fixtures/devcontainer-derived
test ! -e scripts/tests/test_container_hostname.py
test ! -e docs/knowledge/data/guides/coder-git-identity.md
test ! -e docs/knowledge/data/guides/claude-remote-control-setup.md
test ! -e docs/knowledge/data/someday/host-filesystem-dedup.md
rg -n -i 'xpra|virtualgl|vglrun|playwright|mcp.inspector|firewall|ipset|AGENTDEV_HOOKS_ROOT|/etc/agentdev/hooks|CONTAINER_HOSTNAME|CODER_WORKSPACE_NAME' \
  docker/devcontainer/agentdev-devcontainer.Dockerfile \
  docker/devcontainer/systemd/agentdev-bootstrap.service \
  docker/devcontainer/systemd/docker.service.d/agentdev.conf \
  py_packages/agentdev_runtime/agentdev_runtime/cli.py \
  py_packages/agentdev_runtime/agentdev_runtime/health.py \
  py_packages/agentdev_runtime/agentdev_runtime/doctor.py \
  py_packages/agentdev_runtime/agentdev_runtime/settings.py \
  py_packages/agentdev_runtime/agentdev_runtime/bootstrap.py \
  py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py \
  py_packages/agentdev_runtime/README.md .devcontainer/devcontainer.json \
  .devcontainer/docker-compose.yml .devcontainer/devcontainer-init.sh .dockerignore \
  .github/workflows/ci.yml .github/actions/run-claude-responder/action.yml \
  .github/renovate.json AGENTS.md README.md docs/knowledge/data/product.md \
  docs/knowledge/data/glossary.md docs/user-stories/agent-containers.md
rg -n -F '`agentdev-devcontainer` image' .agents/plugins/agentdev/README.md \
  .agents/plugins/agentdev-iwe/README.md
iwe schema validate
uv run pre-commit run check-anchors
uv run pre-commit run ship-records --all-files
```

The two `rg` commands print nothing.

The `devcontainer-acceptance` job of `.github/workflows/ci.yml` runs
`scripts/tests/test_agentdev_devcontainer_image.py` against the image that the
pull request builds.

## Out of scope

- The catalog that the image stages under `/opt/agentdev`, and the review job
  that runs it. [Install the review catalog from the default
  branch](../../../plans/20261213-review-catalog-from-the-default-branch.md)
  covers them.
- The Claude pre-approval in the create phase.
- The install of the enabled plugins in the create phase (ADR-0096).
- `data/guides/worktree-hooks`: Remote Control still starts worktree sessions in
  a checkout of this repository through the worktree hooks.
- An install path for OpenCode outside the Dev Container of this repository.
- Every other part of the image and of `agentdev_runtime`.

## Key references

- `docker/devcontainer/agentdev-devcontainer.Dockerfile` — the image; the Xpra,
  VirtualGL, Playwright, firewall package, hook directory, and allowlist lines.
- `py_packages/agentdev_runtime/agentdev_runtime/cli.py@PASSTHROUGH` — the
  command table with `xpra` and `firewall`.
- `py_packages/agentdev_runtime/agentdev_runtime/bootstrap.py@run` — ends with
  the firewall call.
- `py_packages/agentdev_runtime/agentdev_runtime/bootstrap.py@main` — reads
  `ENABLE_FIREWALL` and locks egress down on an error.
- `py_packages/agentdev_runtime/agentdev_runtime/doctor.py@services` — the Xpra
  and firewall checks.
- `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@created`,
  `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@ready`,
  `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@attached` — the
  three `hooks.run` calls.
- `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@main` — the
  `hooks` command.
- `.github/workflows/ci.yml#jobs.dev-container-ci` — the smoke commands for
  `xpra`, `iptables ipset`, and `playwright`.
- `.github/workflows/ci.yml#jobs.devcontainer-acceptance` — runs the image
  tests.
- `scripts/tests/test_agentdev_devcontainer_image.py@assert_ready` — asserts the
  Xpra unit state.
- `scripts/tests/test_devcontainer_init.py` — the tests of the init script.
- `README.md#the-plugin-catalog`.
- `.agents/plugins/agentdev/README.md#installing-in-claude-code`,
  `.agents/plugins/agentdev-iwe/README.md#installing-in-claude-code`.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-14.

- [x] Verify found no CRITICAL problem — correct: Ready to ship —
  data/plans/20261213-repository-is-the-plugin-home (commit
  8b98edde80e24ec951a2ec385271b5acc76ed054)
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  data/adr/0116-image-serves-only-this-repository
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — correct:
  data/archive/next-release/adr/0107-devcontainer-image-on-plume-devcontainer-base,
  data/archive/next-release/adr/0021-configuration-is-documented-variables
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-14
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct:
  data/archive/next-release/plans/20261213-repository-is-the-plugin-home
