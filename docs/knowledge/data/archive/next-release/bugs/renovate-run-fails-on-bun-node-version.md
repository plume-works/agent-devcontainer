---
type: bug
description: Each Renovate workflow run ends red although Renovate does its work, because Bun reports a Node.js version that the pinned Renovate release does not support.
stage: cancelled
severity: medium
sources:
- resource: .github/workflows/renovate.yml
- resource: .pre-commit-config.yaml
- resource: https://registry.npmjs.org/renovate/44.257.6
---

# Bug: each Renovate run ends red because Bun reports an unsupported Node.js version

## Symptom

The `Renovate` workflow ends with a failure on `main`, although Renovate
finishes the repository and opens its pull requests. A run that fails for a real
reason looks the same as a run that did its work.

## Reproduction

1. In the devcontainer image, run `bun -e 'console.log(process.versions.node)'`.
   Bun 1.4.5 prints `26.3.0`.
2. Read `engines.node` of Renovate 44.257.6 in the npm registry. It is
   `^24.11.0 || ^26.13.0`, which excludes 26.3.0.
3. Read the log of a `Renovate` run. It has an error about the Node.js version,
   then `Repository finished`, and the process exits with status 1.

## Root cause

`.github/workflows/renovate.yml#jobs.renovate` runs Renovate with `bunx`, so
Renovate reads the Node.js version that Bun reports. Renovate logs an error when
that version is outside its `engines.node` range, and it exits with status 1
when a run logged an error.

## Resolution

Not fixed: the workflow that ran Renovate with Bun is removed, and the hosted
app updates the pins.
