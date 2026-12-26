---
type: bug
description: postUpgradeTasks.fileFilters in .github/renovate.json lists the root uv.lock but not py_packages/agentdev_runtime/uv.lock, so Renovate does not keep a post-upgrade change to that file.
stage: cancelled
severity: low
sources:
- resource: .github/renovate.json
- resource: scripts/renovate-post-upgrade.py
---

# Bug: Renovate's post-upgrade file filters do not include the runtime package's lock file

## Symptom

The `fileFilters` of the post-upgrade task, `scripts/renovate-post-upgrade.py`,
must match each path that a Renovate manager in this repository edits. Renovate
keeps post-upgrade output only where it matches them.
`py_packages/agentdev_runtime/uv.lock` is next to a `pep621` manifest, and lock
file maintenance relocks it, but no filter matches it. A change that the
post-upgrade task makes to this file is not in Renovate's commit.

## Reproduction

1. Read `.github/renovate.json#postUpgradeTasks.fileFilters`.
2. It holds `uv.lock` and `py_packages/*/pyproject.toml`, and no pattern that
   matches `py_packages/agentdev_runtime/uv.lock`.

## Root cause

`.github/renovate.json#postUpgradeTasks.fileFilters` lists the root `uv.lock`
only.

## Resolution

Not fixed: the post-upgrade task and its `fileFilters` are removed.
