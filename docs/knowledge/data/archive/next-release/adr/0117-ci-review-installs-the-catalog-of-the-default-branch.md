---
type: adr
stage: superseded
supersedes:
- adr/0100-ci-review-runs-the-image-catalog
---

# The CI review installs the catalog of the default branch

A pull request that changes `pr-review` must not be reviewed by its own version:
a skill that grades its own rules finds only the cases those rules create. So
the review does not run the catalog of the checkout under review.
`.github/actions/run-claude-responder/action.yml` clones the default branch of
this repository and installs the catalog of that clone with
`agentdev-runtime catalog install`, at local scope. The image stages no catalog.
The checkout under review declares the same marketplace name as the directory
`.` in `.claude/settings.json`. The local settings of the checkout win over that
declaration, in Claude Code and in the settings merge of the action, so the
review loads the clone. A changed skill reviews pull requests from the merge
that puts it on the default branch.

## Considered Options

- An install at user scope. Rejected: the settings merge of the action puts the
  declaration of the checkout over the entry of the user settings, so the merge
  would need a rule for marketplace entries.
- The catalog staged in the image, as ADR-0100 decided. Rejected: the image then
  carries a catalog, an `agentdev-lib` wheel, and their tests for one CI job.
- This repository as a GitHub marketplace source. Rejected: a plugin script then
  fetches `agentdev-lib` from PyPI, which is behind the default branch from the
  merge of a version bump until its release. A clone runs its own copy. The
  settings merge of the action also joins a GitHub entry with the directory
  entry of the checkout into an entry that Claude Code ignores.
- A commit pin that Renovate moves. Rejected: one more Renovate rule, and a pull
  request for each move.
- The catalog of the pull request. Rejected for the reason in the first
  paragraph.

## Consequences

- A container job runs no image entrypoint and no Dev Container lifecycle
  command, so the action runs the create and start phases itself, and the attach
  phase's project sync without its catalog install.
- `claude-code-action` merges its `settings` input into the user settings one
  level deep, so the action deep-merges the user, project, and local settings
  first.
- A container job applies neither the `containerEnv` nor the `mounts` of
  `devcontainer.json`, so the job sets `DEV_WORKSPACE_FOLDER` and
  `UV_PROJECT_ENVIRONMENT`, and makes `/root/.claude`, before the create phase.
- A merge to the default branch changes the skills of the next review.
- The image carries no build of `agentdev-lib`. A checkout and the clone run
  their own copy, and an installed plugin fetches the package from PyPI.
