---
type: plan
created: 2026-12-13
release: internal
description: Make the review action install the catalog from a clone of the default branch at local scope, and remove the catalog and the agentdev-lib wheel that the image stages.
sources:
- resource: .github/actions/run-claude-responder/action.yml
- resource: py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py
- resource: docker/devcontainer/agentdev-devcontainer.Dockerfile
stage: done
completed: 2026-12-20
---

# Install the review catalog from the default branch

## Context

The image stages a copy of the catalog under `/opt/agentdev`, with a build of
`agentdev-lib`. Only the review job runs that copy
([ADR-0100](../adr/0100-ci-review-runs-the-image-catalog.md)). In the Dev
Container of this repository, the attach phase installs the catalog of the
checkout over it, and each worktree gets its own catalog
([ADR-0057](../../../adr/0057-worktree-catalog-from-in-worktree-marketplace.md)).
The image serves only this repository
([ADR-0116](../../../adr/0116-image-serves-only-this-repository.md)), so the
staged copy is a part of the image that one CI job uses.

The checkout under review declares the marketplace `agent-devcontainer` as the
directory `.` in `.claude/settings.json`. The `Merge Claude settings` step of
the review action merges the user settings, then the project settings, then the
local settings of the checkout, and a later layer wins.

[Switch this repository's AI review to
quill-as-a-service](../../../plans/20261122-switch-agentdev-review-to-quill.md)
removes the review job. Until it ships, the job needs a catalog.

## Approach

The review action clones the default branch and installs the catalog of the
clone with `agentdev-runtime catalog install`, at its default local scope. The
command removes an earlier registration of the same marketplace name first, so
the step works on an image with a staged catalog and on an image without one.
The install writes the entry of the clone to the local settings of the checkout,
which win over the declaration of the checkout in Claude Code and in the
settings merge of the action. The merge does not change. The clone is a
directory source, as the declaration of the checkout is, so the merge of the two
entries gives one valid entry.

Then the image and the create phase stop staging and installing a catalog.
[ADR-0117](../../../adr/0117-ci-review-installs-the-catalog-of-the-default-branch.md)
records the decision.

## Implementation Steps

### Task 1: Install the catalog of the default branch in the review action

**Files:** Modify: `.github/actions/run-claude-responder/action.yml`

- [x] A step after the lifecycle commands clones the default branch of
  `GITHUB_REPOSITORY`, at depth 1, to a directory under `RUNNER_TEMP`, and runs
  `agentdev-runtime catalog install <clone>` in the checkout under review.
- [x] The comments of the lifecycle step and of the new step name ADR-0117 and
  no catalog of the image.

### Task 2: Prove the wiring of the action on a scratch branch

**Closed by:** a run of `.github/workflows/ai-responder.yml` on a scratch branch
whose copy of the action replaces the `Claude Responder` step with a step that
starts `claude -p` with `--output-format stream-json --verbose`, prints the
plugin paths of the `init` event, and runs
`skills/update-branch/agent-code/update-branch --help` from the clone. Its
commits carry no `[skip ci]`, which would skip `ai-responder.yml` too, so the
other workflows run beside it. The scratch branch and its pull request are
deleted after the run.

- [x] The run shows `agentdev` and `agentdev-iwe` loaded from the clone of the
  default branch.
- [x] The run shows the `update-branch` script of the clone exit 0.

### Task 3: Stop staging the catalog in the image

**Files:** Modify: `docker/devcontainer/agentdev-devcontainer.Dockerfile`,
`py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py`,
`py_packages/agentdev_runtime/agentdev_runtime/settings.py`,
`py_packages/agentdev_runtime/agentdev_runtime/catalog.py`,
`py_packages/agentdev_runtime/tests/test_worktree_register.py`,
`scripts/tests/test_agentdev_devcontainer_lifecycle.py`,
`scripts/tests/test_agentdev_devcontainer_image.py`

- [x] The Dockerfile copies no catalog to `/opt/agentdev`, builds no
  `agentdev-lib` wheel, and has no `AGENTDEV_PLUGIN_VERSION`,
  `AGENTDEV_CATALOG_DIR`, or `UV_FIND_LINKS`, and no
  `org.opencontainers.image.version.agentdev` label.
- [x] The create phase installs no catalog.
- [x] `settings.py` declares no `AGENTDEV_CATALOG_DIR`.
- [x] The attach phase of a checkout with no complete catalog prints a message
  that names no staged catalog.
- [x] `test_create_installs_no_catalog` passes.
- [x] `test_attach_installs_nothing_for_an_incomplete_checkout` passes.
- [x] The docstrings and comments of `catalog.py` name no staged catalog and no
  user scope of the image.
- [x] `test_the_image_stages_no_catalog` asserts each absence that its scenario
  gives.
- [x] No other image test reads `AGENTDEV_CATALOG_DIR` or expects `agentdev` in
  the installed plugins of a checkout that has no catalog.

### Task 4: Describe the catalog without the staged copy

**Files:** Modify: `README.md`, `docs/knowledge/data/product.md`,
`.agents/plugins/agentdev/README.md`

- [x] `README.md#the-plugin-catalog` says that the Dev Container of this
  repository installs the catalog of the checkout at each editor attachment, and
  names no staged catalog and no version that the image carries.
- [x] `README.md#pull-request-automation` says that a review uses the catalog of
  the default branch, so a pull request that changes a review skill is reviewed
  by the merged skill.
- [x] `docs/knowledge/data/product.md#constraints` has no entry for a staged
  catalog.
- [x] `## Installing in OpenCode` of the `agentdev` README says that the attach
  phase of the Dev Container of this repository registers the OpenCode bridge of
  the checkout, and names no bridge that the image stages.

### Task 5: Observe a review on an image without the staged catalog

**Closed by:** the first pull request that `ai-responder.yml` reviews after
Renovate moves the image pin of `.github/workflows/ai-responder.yml` to an image
built from this change.

- [x] The log of the run shows the create phase installed no catalog.
- [x] The log of the run shows the catalog step installed the clone of the
  default branch.
- [x] The review reached the pull request as a submitted review.

## Acceptance

### Scenario: The review loads the catalog of the default branch

- **WHEN** the review action runs on a pull request whose checkout changes a
  skill of the catalog
- **THEN** the review session loads `agentdev` and `agentdev-iwe` from the clone
  of the default branch, as that branch is when the job clones it, and not from
  the checkout. On an image that stages a catalog, the install removes the
  staged registration first.
- **Checked at ship:** `.github/actions/run-claude-responder/action.yml`

### Scenario: The create phase installs no catalog

- **WHEN** the create phase runs
- **THEN** it registers no marketplace of the image and installs no plugin of
  the catalog; it still installs each plugin that the project settings enable
  from another marketplace
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_lifecycle.py@test_create_installs_no_catalog`

### Scenario: The attach phase installs nothing for a checkout with no catalog

- **WHEN** the attach phase runs in a checkout that lacks the Claude marketplace
  manifest or the OpenCode bridge
- **THEN** the phase finishes and registers no catalog
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_lifecycle.py@test_attach_installs_nothing_for_an_incomplete_checkout`

### Scenario: The image stages no catalog

- **WHEN** a Dev Container starts on the image
- **THEN** `/opt/agentdev` does not exist, and the environment has no
  `AGENTDEV_CATALOG_DIR` and no `UV_FIND_LINKS`
- **Test:**
  `scripts/tests/test_agentdev_devcontainer_image.py@test_the_image_stages_no_catalog`

## ADRs

[The CI review installs the catalog of the default
branch](../../../adr/0117-ci-review-installs-the-catalog-of-the-default-branch.md)

## Depends on

[Make this repository the home of the
plugins](20261213-repository-is-the-plugin-home.md) removes the hook command
that the review action runs and the settings table that lists
`AGENTDEV_CATALOG_DIR`.

## Verification

``` bash
uv run pytest py_packages/agentdev_runtime scripts/tests/test_agentdev_devcontainer_lifecycle.py
uv run validate_agent_files --recommend . --require-marketplace claude
rg -n "AGENTDEV_CATALOG_DIR|AGENTDEV_PLUGIN_VERSION|UV_FIND_LINKS|staged|stages (the|an) |image's user scope" \
  docker/devcontainer/agentdev-devcontainer.Dockerfile \
  py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py \
  py_packages/agentdev_runtime/agentdev_runtime/settings.py \
  py_packages/agentdev_runtime/agentdev_runtime/catalog.py \
  .github/actions/run-claude-responder/action.yml README.md \
  docs/knowledge/data/product.md .agents/plugins/agentdev/README.md
iwe schema validate
uv run pre-commit run check-anchors
```

The `rg` command prints nothing.

The `devcontainer-acceptance` job of `.github/workflows/ci.yml` runs
`scripts/tests/test_agentdev_devcontainer_image.py` against the image that the
pull request builds.

## Out of scope

- The Claude pre-approval in the create phase.
- The install of the enabled plugins in the create phase (ADR-0096).
- The catalog of each worktree (ADR-0057).
- The removal of the review job, which the quill-as-a-service plan owns.
- A pin of the review catalog to a commit.

## Key references

- `.github/actions/run-claude-responder/action.yml › "name: Run devcontainer lifecycle commands"`
  — the create and start phases; the new step follows it.
- `.github/actions/run-claude-responder/action.yml › "name: Merge Claude settings"`
  — merges the user, project, and local settings in that order; it does not
  change.
- `py_packages/agentdev_runtime/agentdev_runtime/catalog.py@claude` — removes an
  earlier registration of the marketplace name, then adds the root and installs
  its plugins.
- `py_packages/agentdev_runtime/agentdev_runtime/catalog.py@install` — the
  `catalog install <root>` command installs at local scope by default.
- `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@created` — the
  create phase; it installs only the plugins that the project enables from
  another marketplace.
- `py_packages/agentdev_runtime/agentdev_runtime/lifecycle.py@attached` — the
  message for a checkout with no complete catalog.
- `py_packages/agentdev_runtime/agentdev_runtime/settings.py@VARIABLES` — the
  runtime settings table; it declares no `AGENTDEV_CATALOG_DIR`.
- `.github/workflows/ai-responder.yml` — pins the image of the review job.
- `README.md#the-plugin-catalog`, `README.md#pull-request-automation`,
  `docs/knowledge/data/product.md#constraints`,
  `.agents/plugins/agentdev/README.md#installing-in-opencode`.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-20.

- [x] Verify found no CRITICAL problem — correct: Ready to ship:
  data/plans/20261213-review-catalog-from-the-default-branch
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  data/adr/0117-ci-review-installs-the-catalog-of-the-default-branch
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — correct:
  data/archive/next-release/adr/0100-ci-review-runs-the-image-catalog
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-20
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct:
  data/archive/next-release/plans/20261213-review-catalog-from-the-default-branch
