---
type: plan
created: 2026-12-18
release: internal
description: Make pr-review's post-review script post as a GitHub App that the repository names in .agentdev.toml, minting a scoped installation token from 1Password, and stop when no token can be had.
sources:
- resource: https://github.com/plume-works/agent-devcontainer/issues/1056
- resource: .agents/plugins/agentdev/skills/pr-review/agent-code/post-review
- resource: .agents/plugins/agentdev/skills/pr-review/references/reporting.md
---

# Post pr-review reviews as a configured review app

## Context

Issue [#1056](https://github.com/plume-works/agent-devcontainer/issues/1056):
`/agentdev:pr-review` run in an operator's session posts its review with the
operator's `gh` login. The review reads as the operator's own, and on the
operator's own pull request GitHub refuses `APPROVE` and `REQUEST_CHANGES` with
HTTP 422, so `references/reporting.md` falls back to `COMMENT`.

The CI review already posts as `plume-works-quill[bot]`
([ADR-0066](../adr/0066-review-app-is-own-github-app.md)):
`.github/actions/run-claude-responder/action.yml` mints the token and passes it
to the unchanged `post-review` as `GH_TOKEN`. A review app's Client ID and
private key sit in one 1Password item of the SSH Key type, whose built-in
`private key` field holds the key. An RS256 JWT signed with that key gets an
installation token only through `Authorization: Bearer`, and an `APPROVED`
review posted with that token counts toward a repository ruleset.

## Approach

A repository opts in with `.agentdev.toml` at its root
([ADR-0120](../adr/0120-repository-settings-of-the-catalog-live-in-agentdev-toml.md)):

``` toml
[pr-review.review-app]
op-vault-id = ""
op-item-id = ""
op-client-id-field = "Client ID"
```

`post-review` reads the table from the top level of the git checkout it runs in.
Without the file or the table, it behaves as today. With the table, it reads
`op://<op-vault-id>/<op-item-id>/<op-client-id-field>` and
`op://<op-vault-id>/<op-item-id>/private key` with `op read`, signs an RS256 JWT
with PyJWT (`iss` the Client ID, `iat` 60 seconds back, `exp` 540 seconds
ahead), and through `curl`, with its headers on standard input, calls
`GET /repos/{repo}/installation` and
`POST /app/installations/{id}/access_tokens` with
`{"repositories": ["<name>"], "permissions": {"pull_requests": "write"}}`. Every
`gh` call from `gh auth status` on then runs with the token as `GH_TOKEN`. The
repository is resolved before minting as it is today, from `--repo` or
`gh repo view`. Any failure to get the token ends the run with
`RESULT=APP_TOKEN_FAILED` (exit 4), naming the failed step, and posts nothing
([ADR-0121](../adr/0121-post-review-posts-as-the-configured-review-app-or-not-at-all.md)).
A file that is not valid TOML, or a table that lacks a key or holds a non-string
value, is a `PREFLIGHT_ERROR`.

## Implementation Steps

### Task 1: Find the permissions a review POST needs

**Closed by:** an operator session that holds the 1Password credentials of the
review app, posting a `COMMENT` review on a pull request of
`anton-matosov/homelab-deployments` with a token minted as `## Approach` gives.

- [ ] A `COMMENT` review posted with a token limited to `pull_requests: write`
  succeeds, or its failure names the missing permission and the permission is
  added to `## Approach` through a plan revision.

### Task 2: Add PyJWT to the plugin's dependencies

**Files:** Modify: `.agents/plugins/agentdev/pyproject.toml`, `uv.lock`

- [x] `[project] dependencies` lists `pyjwt[crypto]`, and `uv lock` records it.

### Task 3: Mint a review-app token in `post-review`

**Files:** Modify:
`.agents/plugins/agentdev/skills/pr-review/agent-code/post-review`; Create:
`.agents/plugins/agentdev/tests/test_post_review_app.py`

- [x] `test_configured_app_posts_with_installation_token` passes.
- [x] `test_jwt_is_signed_by_the_item_key` passes.
- [x] `test_token_is_limited_to_the_repository_and_pull_requests` passes.
- [x] `test_jwt_never_appears_in_curl_arguments` passes.
- [x] `test_without_review_app_table_gh_runs_without_gh_token` passes.
- [x] `test_token_failures_post_nothing` passes, with one case for each of: `op`
  missing from `PATH`, `op read` exiting non-zero, the installation lookup
  failing, and the access-token request failing.
- [x] `test_invalid_review_app_table_is_a_preflight_error` passes, with one case
  for TOML that does not parse and one for a table missing `op-item-id`.
- [x] `post-review -h` lists `APP_TOKEN_FAILED 4` and names `.agentdev.toml`.

### Task 4: Document the review app for the agent and the operator

**Files:** Modify:
`.agents/plugins/agentdev/skills/pr-review/references/reporting.md`,
`.agents/plugins/agentdev/skills/pr-review/SKILL.md`,
`.agents/plugins/agentdev/README.md`

- [ ] The result table of `reporting.md#single-call-script` has an
  `APP_TOKEN_FAILED` row, exit `4`, whose action is **STOP** and report the
  error verbatim, never rerun without the app.
- [ ] The `COMMENT` rule of `reporting.md#verdict` applies only when the review
  posts with the operator's login.
- [ ] `SKILL.md#prerequisites` says that a repository whose `.agentdev.toml` has
  a `[pr-review.review-app]` table posts as that app and needs `op`
  authenticated.
- [ ] `README.md#what-it-expects` shows the `.agentdev.toml` block of
  `## Approach` and names `OP_SERVICE_ACCOUNT_TOKEN` or a signed-in `op` as what
  authenticates it.

### Task 5: Post a review as the app from an opted-in repository

**Closed by:** an operator session that holds the review app's 1Password
credentials, running `/agentdev:pr-review` on an open pull request of
`anton-matosov/homelab-deployments` with a committed `.agentdev.toml`.

- [ ] The review appears under the app's `[bot]` login with the state the
  verdict asked for.

### Task 6: Observe the agent stop when the app token fails

**Closed by:** an operator session running `/agentdev:pr-review` on an open pull
request of `anton-matosov/homelab-deployments` whose `.agentdev.toml` names an
`op-item-id` that does not exist.

- [ ] The session reports `RESULT=APP_TOKEN_FAILED`, and the pull request gains
  no review and no comment from that run.

## Acceptance

### Scenario: A repository with a review app posts as the app

- **WHEN** `.agentdev.toml` at the checkout's top level has a complete
  `[pr-review.review-app]` table and `op` and the GitHub App API answer
- **THEN** `post-review` runs every `gh` call with the minted installation token
  as `GH_TOKEN` and prints `RESULT=SUCCESS`
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_configured_app_posts_with_installation_token`

### Scenario: The JWT is signed by the item's key and names its Client ID

- **WHEN** `post-review` mints a token for a configured review app
- **THEN** the Bearer JWT verifies against the item key's public key with RS256,
  its `iss` is the value of the item's `op-client-id-field`, and `exp` is at
  most 600 seconds after `iat`
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_jwt_is_signed_by_the_item_key`

### Scenario: The token is limited to the reviewed repository

- **WHEN** `post-review` requests the installation token
- **THEN** the request body names only the reviewed repository and the
  permission `pull_requests: write`
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_token_is_limited_to_the_repository_and_pull_requests`

### Scenario: The JWT stays off the command line

- **WHEN** `post-review` calls `curl` for the installation lookup and the token
  request
- **THEN** no `curl` argument contains the JWT; the `Authorization` header
  reaches `curl` on its standard input
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_jwt_never_appears_in_curl_arguments`

### Scenario: A repository without a review app posts as before

- **WHEN** the checkout has no `.agentdev.toml`, or the file has no
  `[pr-review.review-app]` table
- **THEN** `post-review` calls neither `op` nor `curl` and runs `gh` without a
  `GH_TOKEN` of its own
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_without_review_app_table_gh_runs_without_gh_token`

### Scenario: No token means no review

- **WHEN** a review app is configured and `op` is missing or fails, or the
  installation lookup or the token request fails
- **THEN** `post-review` exits 4 with `RESULT=APP_TOKEN_FAILED`, names the
  failed step on stderr, and makes no review POST
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_token_failures_post_nothing`

### Scenario: A broken review-app table is a preflight error

- **WHEN** `.agentdev.toml` does not parse as TOML, or its
  `[pr-review.review-app]` table lacks a key
- **THEN** `post-review` exits 2 with `RESULT=PREFLIGHT_ERROR`, names the
  problem, and calls neither `op` nor `gh api`
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_invalid_review_app_table_is_a_preflight_error`

### Scenario: The agent stops when the app token fails

- **WHEN** `post-review` prints `RESULT=APP_TOKEN_FAILED`
- **THEN** the `pr-review` session reports the error and posts no review in any
  other way
- **Checked at ship:**
  `.agents/plugins/agentdev/skills/pr-review/references/reporting.md#single-call-script`

## ADRs

- [Repository settings of the catalog live in
  `.agentdev.toml`](../adr/0120-repository-settings-of-the-catalog-live-in-agentdev-toml.md)
- [`post-review` posts as the configured review app, or not at
  all](../adr/0121-post-review-posts-as-the-configured-review-app-or-not-at-all.md)

## Verification

- `uv run pytest .agents/plugins/agentdev/tests/test_post_review_app.py .agents/plugins/agentdev/tests/test_post_review.py`
- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review -h`

## Out of scope

- The CI review: `.github/actions/run-claude-responder/action.yml` keeps minting
  its own Quill token (ADR-0066), and this repository commits no
  `.agentdev.toml`.
- The standalone PR comment that `reporting.md#standalone-comment` posts for a
  finding GitHub cannot place inline: the agent posts it with the operator's
  login.
- Secret stores other than 1Password, and enforcing which repositories may
  configure an app.

## Key references

- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review@run` — the
  review flow that gains the config read and the token.
- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review@main` —
  turns a `Stop` into its result code.
- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review@parse_arguments`
  — the option parsing, unchanged.
- `.agents/plugins/agentdev/tests/test_post_review.py@run_script` — the
  `PATH`-stub harness that the new tests follow for `op` and `curl`.
- `.agents/plugins/agentdev/pyproject.toml#project.dependencies` — where PyJWT
  is added.
- `.agents/plugins/agentdev/skills/pr-review/references/reporting.md#single-call-script`
  — the result table the agent follows.
- `.github/actions/run-claude-responder/action.yml` — the CI path that already
  posts as Quill.
