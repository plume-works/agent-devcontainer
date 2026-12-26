---
type: adr
stage: accepted
supersedes:
- adr/0050-one-post-upgrade-task-behind-one-script
- adr/0052-renovate-config-validated-at-bot-version
- adr/0053-renovate-self-hosted-as-github-app
---

# The hosted Renovate app updates the pins

The Mend-hosted Renovate app updates this repository's pins, as it does in the
other `plume-works` repositories. It refreshes each lock file and digest in the
commit that bumps the version, but it runs no command of ours. The maintainer
decided that an update that needs one gets a commit from a person or an agent
instead, because few updates need it and running our own bot costs a workflow, a
GitHub App token with write access, and a pinned Renovate release.

## Considered Options

- Run Renovate in our own workflow, with a post-upgrade script that normalizes
  the knowledge base and runs the pre-commit hooks. Rejected: only an iwe bump
  that changes the normalized form needs the script.

## Consequences

- An iwe bump that changes the normalized form fails CI until a commit on its
  branch holds the result of `iwe normalize`, run with the bumped iwe at the
  repository root and in
  `.agents/plugins/agentdev-iwe/skills/iwe-bootstrap/assets`. Renovate stops
  updating a branch that carries such a commit, so iwe has a pull request of its
  own.
- A new pin with a checksum must be one that a Renovate manager or datasource
  updates by itself.
- The hosted app picks its own Renovate release. The `renovate-config-validator`
  hook and `.github/workflows/validate-renovate-config.yml` check
  `.github/renovate.json` at the release that the hook pins, which can differ.
- The validation needs `--no-global`. Without it, the validator accepts global
  options that Renovate ignores in a repository's configuration.
