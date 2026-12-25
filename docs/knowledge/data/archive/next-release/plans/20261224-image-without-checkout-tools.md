---
type: plan
created: 2026-12-24
release: internal
description: Remove from the agentdev-devcontainer image every tool, package, and setting that the base image or the checkout supplies, and install the checkout's tools when a Dev Container or a CI job starts.
sources:
- resource: docker/devcontainer/agentdev-devcontainer.Dockerfile
- resource: py_packages/agentdev_runtime/agentdev_runtime/project.py
- resource: scripts/install-toolchain
- resource: https://github.com/plume-works/images/pull/240
- resource: https://github.com/plume-works/images/pull/277
- resource: https://github.com/plume-works/agent-devcontainer/issues/1061
stage: done
completed: 2026-12-25
---

# Remove from the image what the checkout and the base image supply

## Context

The `agentdev-devcontainer` image serves only this repository
([ADR-0116](../../../adr/0116-image-serves-only-this-repository.md)), yet it
carries a second copy of what the checkout declares and packages that its base
image supplies or that nothing here uses. From plume-works/images#240 on, the
base image carries no uv and no Bun: a repository installs its own tools from
its `mise.toml`.

The maintainer decided that the image carries no mise tool, no apt package of
its own, no `validate_agent_files`, no Docker daemon configuration, and no
second git credential setup. `agentdev-runtime` stays in the image.

## Approach

The checkout installs its tools with the script that a cloud session already
uses, `scripts/install-toolchain`. `agentdev-runtime project sync` runs it
before `uv sync` and links the binaries into `~/.local/bin`. The create phase,
the attach phase, and a manual `project sync` all go through that function, so a
changed `mise.toml` takes effect at the next attach. A repeated install leaves a
link that is already right alone, because an attach can run while agents use the
tools. mise keeps its installs under the home, which is a volume. `~/.local/bin`
comes first on the image's `PATH`, so the checkout's version of a tool wins over
the base image's. The base image's own `mise install` lifecycle commands do not
run here: they are in its `devcontainer.metadata` label, which the label of this
image replaces.

A CI job that runs in the image runs the same script in a step of its own, into
`/usr/local/bin`, because the job runs as root and GitHub changes its `HOME`.
The runtime and the CI jobs change before the image does. They work with an
image that still carries the tools, so Tasks 1 to 3 do not wait for a new
digest.

The image build still needs uv, to install `agentdev-runtime`. It mounts the
pinned `docker.io/astral/uv` image for that one step, so no uv stays in the
image.

The locale becomes `C.UTF-8`, which Ubuntu carries without the `locales`
package.

The base image takes over the limits of `daemon.json`: from
plume-works/images#277 on, its own copy has the same log rotation and the same
build cache cap. The copy of this repository goes only after the pinned base
image has them, so the nested engine keeps its limits throughout.

## Implementation Steps

### Task 1: Install the checkout's tools before uv sync

**Files:** Modify: `py_packages/agentdev_runtime/agentdev_runtime/project.py`,
`py_packages/agentdev_runtime/tests/test_project_sync.py`,
`py_packages/agentdev_runtime/README.md`, `scripts/install-toolchain`,
`scripts/tests/test_install_toolchain.py`

- [x] `project.sync` runs the checkout's `scripts/install-toolchain` with
  `MISE_ENV=dev` and the directory `.local/bin` of the home, before `uv sync`.
- [x] When the script exits with a status other than 0, `project.sync` raises a
  `ProjectError` that names the toolchain install, and does not run `uv sync`.
- [x] When the checkout has no `scripts/install-toolchain`, `project.sync`
  raises the same error and does not run `uv sync`.
- [x] `agentdev-runtime project sync` prints a `ProjectError` on stderr and
  exits 1, as the lifecycle commands already do.
- [x] `scripts/install-toolchain` does not touch a link that already points at
  the installed binary.
- [x] `py_packages/agentdev_runtime/README.md` says that `project sync` installs
  the checkout's tools.

### Task 2: Leave the git credential helper to the base image

**Files:** Modify: `py_packages/agentdev_runtime/agentdev_runtime/git.py`,
`py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py`,
`py_packages/agentdev_runtime/agentdev_runtime/cli.py`,
`scripts/tests/test_agentdev_devcontainer_lifecycle.py`,
`scripts/tests/test_agent_runtime_state.py`; Delete:
`scripts/tests/test_setup_gh_credential_helper.py`

- [x] `git.credential_helper`, its `git credential-helper` subcommand, its call
  in `lifecycle.ready`, and its tests are gone.

### Task 3: Install the tools in the CI jobs that run in the image

**Files:** Modify: `.github/workflows/ci.yml`,
`.github/workflows/primary-checks.yml`, `.github/workflows/renovate.yml`,
`.github/workflows/validate-renovate-config.yml`,
`scripts/renovate-post-upgrade.py`

- [x] The jobs `candidate-pre-commit` of `ci.yml` and `pre-commit` of
  `primary-checks.yml` run `scripts/install-toolchain /usr/local/bin` with
  `MISE_ENV=dev` after the checkout and before `uv sync`.
- [x] The jobs `renovate` of `renovate.yml` and `validate` of
  `validate-renovate-config.yml` run `scripts/install-toolchain /usr/local/bin`
  after the checkout and before the first step that uses `bunx`.
- [x] The comments in these workflows and in `scripts/renovate-post-upgrade.py`
  that say the image supplies the tools say that the checkout does.

### Task 4: The pinned base image carries the SSH client

**Closed by:** the Renovate pull request that moves the
`ghcr.io/plume-works/devcontainer-base` digest in
`docker/devcontainer/agentdev-devcontainer.Dockerfile` to a build that has
plume-works/images#240. The image has no uv and no Bun after Task 5 only when
the base image has none. Task 7 stops installing `openssh-client`, so the base
image must supply it.

- [x] `docker run --rm --entrypoint bash <pinned base image> -c 'command -v ssh ssh-keygen'`
  prints both paths.

### Task 5: Build the image without the mise tools

**Files:** Modify: `docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`.dockerignore`, `.github/workflows/ci.yml`, `.github/renovate.json`,
`mise.dev.toml`, `scripts/tests/test_agentdev_devcontainer_image.py`

- [x] The Dockerfile has no `install-toolchain` step and no
  `MISE_SHARED_INSTALL_DIRS`, and `.dockerignore` lets no `mise*` file and no
  `scripts/install-toolchain` into the build context.
- [x] The `agentdev-runtime` install step mounts uv from a build stage on
  `docker.io/astral/uv`, pinned by tag and digest, at a path outside `PATH`.
- [x] The `uv` group in `.github/renovate.json` matches `docker.io/astral/uv`,
  so one pull request moves every uv pin.
- [x] `/home/dev/.local/bin` is the first entry of the image's `PATH`.
- [x] The direct-consumer fixture gets this repository's `mise.toml`,
  `mise.lock`, `mise.dev.toml`, `mise.dev.lock`, and `scripts/install-toolchain`
  when `Consumer` creates its workspace, because the create phase of the fixture
  needs uv and pre-commit.
- [x] The two image tests that `## Acceptance` names exist.
- [x] In `ci.yml`, the paths filter still lists `mise*.toml` and `mise*.lock`,
  under the comment for the devcontainer suite and its environment.
- [x] The comment in `mise.dev.toml` names the Dev Container and CI jobs, not
  the image.

### Task 6: Take validate_agent_files out of the image

**Files:** Modify: `docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`.dockerignore`, `.github/workflows/ci.yml`, `.pre-commit-config.yaml`,
`py_packages/validate_agent_files/pyproject.toml`

- [x] The Dockerfile has no `validate_agent_files` install, no
  `VALIDATE_AGENT_FILES_VERSION`, and no label for it, and `.dockerignore` does
  not let the package into the build context.
- [x] The `dev-container-ci` job of `ci.yml` does not check for the image's
  copy.
- [x] The comments in `ci.yml` and `.pre-commit-config.yaml` do not say that the
  image carries `validate_agent_files`, and the one that points at ADR-0056
  points at ADR-0126.

### Task 7: Drop the apt packages and the locale setup

**Files:** Modify: `docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`scripts/tests/test_agentdev_devcontainer_image.py`

- [x] The Dockerfile has no `apt-get` step, no locale generation, and no
  timezone setup. It sets `LANG` and `LC_ALL` to `C.UTF-8` and does not set
  `LANGUAGE`.
- [x] The locale test that `## Acceptance` names exists.

### Task 8: The pinned base image limits container logs and build cache

**Closed by:** the Renovate pull request that moves the
`ghcr.io/plume-works/devcontainer-base` digest in
`docker/devcontainer/agentdev-devcontainer.Dockerfile` to a build that has
plume-works/images#277.

- [x] `docker run --rm --entrypoint cat <pinned base image> /etc/docker/daemon.json`
  prints the `log-opts` and `builder.gc` values of
  `docker/devcontainer/daemon.json`.

### Task 9: Leave the Docker daemon configuration to the base image

**Files:** Delete: `docker/devcontainer/daemon.json`; Modify:
`docker/devcontainer/agentdev-devcontainer.Dockerfile`

- [x] The Dockerfile neither copies `daemon.json` nor creates `/etc/docker`.

### Task 10: Describe the image as it is

**Files:** Modify: `README.md`, `docs/knowledge/data/product.md`, `mise.toml`,
`scripts/install-toolchain`, `scripts/renovate-post-upgrade.py`,
`.claude/startup.py`, `.github/renovate.json`

- [x] `README.md` and `product.md` say that the checkout installs its tools and
  that `agentdev-runtime` is the one program of this repository in the image.
- [x] Each comment or description in these files that points at ADR-0111 points
  at ADR-0126.

### Task 11: Renovate works in the published image

**Closed by:** the first `Renovate` run on `main` that updates a branch after
the `agentdev-devcontainer` digest moves to an image built from Task 9.

- [x] The log of that run shows `scripts/renovate-post-upgrade.py` finishing
  without an error, which needs uv and mise on the job's `PATH`. The status of
  the run is not the check while [the Bun version
  bug](../../../bugs/renovate-run-fails-on-bun-node-version.md) is open.

## Acceptance

### Scenario: A sync installs the checkout's tools first

- **WHEN** `agentdev-runtime project sync` runs in a checkout that has
  `scripts/install-toolchain`
- **THEN** the script runs with `MISE_ENV=dev` and the home's `.local/bin`, and
  `uv sync` runs after it
- **Test:**
  `py_packages/agentdev_runtime/tests/test_project_sync.py@test_sync_installs_the_toolchain_before_uv_runs`

### Scenario: A failed tool install stops the sync

- **WHEN** `scripts/install-toolchain` fails, or the checkout has no such script
- **THEN** `agentdev-runtime project sync` names the toolchain install on
  stderr, exits 1, and does not run `uv sync`
- **Test:**
  `py_packages/agentdev_runtime/tests/test_project_sync.py@test_a_failed_toolchain_install_stops_the_sync`

### Scenario: A repeated install leaves the links alone

- **WHEN** `scripts/install-toolchain` runs again with no changed version
- **THEN** it replaces no link in the target directory
- **Test:**
  `scripts/tests/test_install_toolchain.py@test_a_repeated_install_replaces_no_link`

### Scenario: The start phase sets up no git credential helper

- **WHEN** the start phase runs with `--no-wait`
- **THEN** it trusts the checkout and applies the agent policy, and does nothing
  else
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_lifecycle.py@test_a_start_told_not_to_wait_runs_the_start_steps`

### Scenario: The image carries no tool that the checkout declares

- **WHEN** a container of the image starts without a checkout
- **THEN** `uv`, `bun`, `pre-commit`, `shellcheck`, `iwe`, `hadolint`, and
  `validate_agent_files` are not on its `PATH`, and `agentdev-runtime` is
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_image.py@test_the_image_carries_no_tool_the_checkout_declares`

### Scenario: A Dev Container runs the checkout's tools from any directory

- **WHEN** the create phase has finished in a new Dev Container
- **THEN** `uv` and `gh`, run from `/tmp`, come from the mise installs under
  `/home/dev`, also when the base image has its own copy
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_image.py@test_the_checkout_tools_win_from_any_directory`

### Scenario: The image has a working UTF-8 locale

- **WHEN** a shell in the image runs `locale`
- **THEN** `LANG` and `LC_ALL` are `C.UTF-8`, and no warning about a missing
  locale is on stderr
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_image.py@test_the_image_locale_is_utf8`

### Scenario: The nested engine runs with the base image's configuration

- **WHEN** a Dev Container starts from the image without this repository's
  `daemon.json`
- **THEN** the runtime becomes ready and the nested engine builds an image
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_image.py@test_a_direct_consumer_gets_the_managed_runtime_without_lifecycle_scripts`

### Scenario: A CI job in the image installs the checkout's tools

- **WHEN** a job that runs in the image starts
- **THEN** it installs the tools with `scripts/install-toolchain` before the
  first step that uses one
- **Checked at ship:** `.github/workflows/ci.yml`,
  `.github/workflows/primary-checks.yml`, `.github/workflows/renovate.yml`,
  `.github/workflows/validate-renovate-config.yml`

## ADRs

- [ADR-0126](../../../adr/0126-image-carries-no-project-tools.md)

## Verification

- `uv run pytest py_packages/agentdev_runtime scripts/tests/test_agentdev_devcontainer_lifecycle.py scripts/tests/test_agent_runtime_state.py scripts/tests/test_install_toolchain.py scripts/tests/test_cloud_startup.py scripts/tests/test_renovate_post_upgrade.py`
- `mise -E dev exec --locked -- hadolint docker/devcontainer/agentdev-devcontainer.Dockerfile`
- `mise -E dev exec --locked -- actionlint .github/workflows/ci.yml .github/workflows/primary-checks.yml .github/workflows/renovate.yml .github/workflows/validate-renovate-config.yml`
- `git grep -nE "apt-get|install-toolchain|MISE_|VALIDATE_AGENT_FILES|daemon\.json|en_US" -- docker/devcontainer/agentdev-devcontainer.Dockerfile .dockerignore`
  prints nothing.
- `git grep -nE "ADR-0111|ADR-0036|ADR-0056" -- README.md mise.toml mise.dev.toml scripts/install-toolchain scripts/renovate-post-upgrade.py .claude/startup.py .github/renovate.json .github/workflows/ci.yml .github/workflows/primary-checks.yml .github/workflows/renovate.yml .github/workflows/validate-renovate-config.yml docker/devcontainer/agentdev-devcontainer.Dockerfile .pre-commit-config.yaml`
  prints nothing.
- The image tests need the built image and a Docker daemon that runs privileged
  containers. The `devcontainer-acceptance` job of `ci.yml` runs them on the
  image that the implementation pull request builds.

## Out of scope

- Moving the Claude setup units or the root bootstrap to plume-works/images, and
  the parts of `agentdev-runtime` that such a move would make redundant.
- Running `agentdev-runtime` from the checkout.
- Caching the tools between CI jobs.
- Pinning the `pyyaml` range of `agentdev-runtime`: [its own
  bug](../../../bugs/runtime-dependencies-not-pinned.md) covers it.
- The Docker volumes, privileged mode, and the `docker.service` drop-in, which
  stay as they are.

## Key references

- `docker/devcontainer/agentdev-devcontainer.Dockerfile` — the image build.
- `py_packages/agentdev_runtime/agentdev_runtime/project.py@sync` — gains the
  toolchain install; the create phase, the attach phase, and `project sync` call
  it.
- `py_packages/agentdev_runtime/agentdev_runtime/project.py@prepare` — syncs,
  then registers the hooks, which need `pre-commit` from the toolchain.
- `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@created` — the
  create phase.
- `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@ready` — the start
  phase.
- `py_packages/agentdev_runtime/agentdev_runtime/bootstrap.py@write_environment_file`
  — hands the image's `PATH` to the create phase's unit.
- `scripts/install-toolchain@main` — installs and links the tools.
- `.github/renovate.json#packageRules` › "astral-sh/uv" — the uv group.
- `scripts/tests/test_agentdev_devcontainer_image.py@Consumer` — creates the
  fixture workspace.
- `.github/workflows/ci.yml#jobs.candidate-pre-commit` — gains the toolchain
  install.
- `.github/workflows/ci.yml#jobs.dev-container-ci` — loses the check for the
  image's `validate_agent_files`.
- `.github/workflows/primary-checks.yml#jobs.pre-commit` — gains the toolchain
  install.
- `.github/workflows/renovate.yml#jobs.renovate` — gains the toolchain install.
- `.github/workflows/validate-renovate-config.yml#jobs.validate` — gains the
  toolchain install.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-25.

- [x] Verify found no CRITICAL problem — correct: **Ready to ship**:
  `data/plans/20261224-image-without-checkout-tools` (zero CRITICAL), at commit
  `de1c56ca521776c1224aec05683e7c9e29953d9f`
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  `data/adr/0126-image-carries-no-project-tools`
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — correct:
  `data/archive/next-release/adr/0111-toolchain-declared-once-in-mise`,
  `data/archive/next-release/adr/0036-validator-built-from-build-context`,
  `data/archive/next-release/adr/0056-validate-agent-files-ships-on-its-own`
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-25
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct:
  `data/archive/next-release/plans/20261224-image-without-checkout-tools`
