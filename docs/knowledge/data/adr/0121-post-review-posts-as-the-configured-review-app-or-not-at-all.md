---
type: adr
stage: accepted
---

# `post-review` posts as the configured review app, or not at all

A review posted with the operator's `gh` login reads as the operator's own, and
on the operator's own pull request GitHub refuses `APPROVE` and
`REQUEST_CHANGES`. A repository opts in per repository by naming, in
`.agentdev.toml` (ADR-0120), the 1Password item of a GitHub App of its choice.
`agent-code/post-review` then mints an installation token in its own process,
limited to the reviewed repository and `pull_requests: write`, and runs every
`gh` call with it. When the item is named and no token can be had, `post-review`
posts nothing and reports `APP_TOKEN_FAILED`. A caller with its own review
identity, such as the CI review (ADR-0066), sets `AGENTDEV_REVIEW_GH_TOKEN`:
`post-review` then runs every `gh` call with that token and never reads
`.agentdev.toml`, so the two identities never collide. The maintainer made this
decision.

## Considered Options

- A helper that prints the token for the agent to pass to `post-review`.
  Rejected: the token passes through the agent's context, and a call that skips
  the helper posts as the operator.
- Fall back to the operator's `gh` login when minting fails. Rejected: it
  silently brings back the identity the repository opted out of, as ADR-0066
  rejects for the CI review.
- Allow app posting only on repositories owned by a user, enforced in the
  script. Rejected: whether an app's approval may count is the decision of
  whoever configures it; repositories of the organization configure no review
  app, so ADR-0066 holds there.
- Sign the JWT with the `openssl` program. Rejected: the private key leaves the
  process through a pipe or a file, and every host needs `openssl`. PyJWT signs
  it in memory.
- Skip the app when `GH_TOKEN` is already set. Rejected: an operator session
  often has `GH_TOKEN` set, and there the app must win.
- Skip the app when `GITHUB_ACTIONS` is set. Rejected: it ties the rule to one
  CI system, where an explicit variable states the caller's intent.

## Consequences

- `gh api` sends a token as `Authorization: token`, and GitHub accepts an app
  JWT only as `Authorization: Bearer`, so the two App API calls go through
  `curl`, with the headers on its standard input rather than its arguments.
- A token from an installation with contents write could push. The token request
  names its permissions, so the token holds only what posting a review needs.
- `op` authenticates the reads, through `OP_SERVICE_ACCOUNT_TOKEN` or a
  signed-in session; `.agentdev.toml` holds no secret.
- Whoever holds the app's key can post approvals that a ruleset counts. A
  repository configures an app only where that is wanted.
