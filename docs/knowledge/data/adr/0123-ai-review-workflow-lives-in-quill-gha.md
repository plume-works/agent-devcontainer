---
type: adr
stage: proposed
supersedes:
- adr/0117-ci-review-installs-the-catalog-of-the-default-branch
- adr/0122-ci-review-managed-settings-are-the-only-rule-source
---

# The AI review workflow lives in plume-works/quill-gha

The AI review workflow, its actions, and its managed settings live in the public
repository `plume-works/quill-gha` as a reusable workflow. A repository's
`.github/workflows/ai-responder.yml` holds only the triggers and one job that
calls that workflow at a pinned commit, so a repository calls the review instead
of copying it. The review job runs in `ghcr.io/plume-works/core`, pinned by
digest, and installs the agentdev catalog of the commit that the workflow pins
in `AGENTDEV_COMMIT`. It runs no Dev Container lifecycle command, because the
review runs nothing from the checkout. The managed settings stay the review's
only rule source: `dontAsk` mode, auto and bypass mode off,
`allowManagedHooksOnly`, `allowManagedPermissionRulesOnly`, and
`--setting-sources user`. A pull request in a calling repository changes the
review only by moving the caller's pin; a pull request in
`plume-works/quill-gha` reviews itself with its own version (ADR-0067). The
maintainer made this decision. It is the review for repositories that
quill-as-a-service (ADR-0101) does not serve yet.

## Considered Options

- A copy of the workflow in each repository. Rejected: the copies drift.
- The `agentdev-devcontainer` image as the review's container. Rejected: it
  brings a development toolchain and lifecycle that a review never runs.
- The catalog of the calling repository's default branch. Rejected: the review's
  skills would then depend on which repository calls it.
- `secrets: inherit` in the caller. Rejected: it passes every secret of the
  calling repository, and the review needs three.

## Consequences

- GitHub names a called job's check `<caller job> / <called job>`. The callers
  name their job `review`, so the required check is
  `review / ai-review-present`, and `request-review` accepts a responder check
  whose name ends in `/ Claude PR Review Responder`.
- A calling repository holds the `plume-works-review` environment with the
  secrets `CLAUDE_CODE_OAUTH_TOKEN`, `QUILL_APP_CLIENT_ID`, and
  `QUILL_APP_PRIVATE_KEY`, has the Quill App installed, names its caller file
  `ai-responder.yml`, grants the called jobs their permissions, and passes the
  three secrets to the workflow by name. GitHub gives a called job an empty
  environment secret when the caller does not pass it.
- `TRUSTED_BOT_ACTORS`, the list of trusted bots of ADR-0037, is in the `env` of
  `.github/workflows/ai-review.yml` in `plume-works/quill-gha`, so a calling
  repository does not set it.
- A catalog change reaches a review only after Renovate moves `AGENTDEV_COMMIT`
  in `plume-works/quill-gha` and then the caller's pin.
- The allow list names `agent-code/` scripts under
  `/__w/_temp/agentdev-catalog`, so the workflow clones the catalog there.
- The allow list depends on Claude Code's built-in read-only checks, which move
  with the core image, and names scripts of the catalog at `AGENTDEV_COMMIT`. A
  test in `plume-works/quill-gha` replays the permission probes against the
  pinned image and that catalog on every change.
- A command that Claude Code does not treat as read-only, such as `awk`, is
  refused. `allowManagedPermissionRulesOnly` drops `--allowedTools` rules, so
  the review starts no MCP server.
