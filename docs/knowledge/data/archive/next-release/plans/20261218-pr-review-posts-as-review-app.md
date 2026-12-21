---
type: plan
stage: done
created: 2026-12-18
completed: 2026-12-19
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
([ADR-0066](../../../adr/0066-review-app-is-own-github-app.md)):
`.github/actions/run-claude-responder/action.yml` mints the token and passes it
to the unchanged `post-review` as `GH_TOKEN`. A review app's Client ID and
private key sit in one 1Password item of the SSH Key type, whose built-in
`private key` field holds the key. An RS256 JWT signed with that key gets an
installation token only through `Authorization: Bearer`, and an `APPROVED`
review posted with that token counts toward a repository ruleset.

## Approach

A repository opts in with `.agentdev.toml` at its root
([ADR-0120](../../../adr/0120-repository-settings-of-the-catalog-live-in-agentdev-toml.md)):

``` toml
[pr-review.review-app]
op-vault-id = ""
op-item-id = ""
op-client-id-field = "Client ID"
```

`post-review` reads the table from the top level of the git checkout it runs in.
When `AGENTDEV_REVIEW_GH_TOKEN` is set, every `gh` call runs with it as
`GH_TOKEN` and `.agentdev.toml` is not read; the CI review action sets it to its
own app token. Without it, the file, or the table, it posts with the caller's
`GH_TOKEN` or `gh` login and calls neither `op` nor `curl`. With the table, it
reads `op://<op-vault-id>/<op-item-id>/<op-client-id-field>` and
`op://<op-vault-id>/<op-item-id>/private key` with `op read`, signs an RS256 JWT
with PyJWT (`iss` the Client ID, `iat` 60 seconds back, `exp` 540 seconds
ahead), and through `curl`, with its headers on standard input, calls
`GET /repos/{repo}/installation` and
`POST /app/installations/{id}/access_tokens` with
`{"repositories": ["<name>"], "permissions": {"pull_requests": "write"}}`. Every
`gh` call from `gh auth status` on then runs with the token as `GH_TOKEN`. The
repository is resolved before minting, with or without the table, from `--repo`,
else from `gh repo view` with the operator's login, else from the GitHub URL
(`https://github.com/<owner>/<name>`, `git@github.com:<owner>/<name>`, or
`ssh://git@github.com/<owner>/<name>`, with or without `.git`) of a git remote:
`origin` when it is the only remote, else `upstream` when one of several remotes
has that name, else `origin`. With none of these, the run ends with
`GH_CALL_FAILED` and mints nothing. Any failure to get the token ends the run
with `RESULT=APP_TOKEN_FAILED` (exit 4), naming the failed step, and posts
nothing
([ADR-0121](../../../adr/0121-post-review-posts-as-the-configured-review-app-or-not-at-all.md)).
A file that is not valid TOML, or a table that lacks a key or holds a non-string
value, is a `PREFLIGHT_ERROR`.

## Implementation Steps

### Task 1: Find the permissions a review POST needs

**Closed by:** an operator session that holds the 1Password credentials of the
review app, posting a `COMMENT` review on a pull request of
`anton-matosov/homelab-deployments` with a token minted as `## Approach` gives.

- [x] A `COMMENT` review posted with a token limited to `pull_requests: write`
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

- [x] The result table of `reporting.md#single-call-script` has an
  `APP_TOKEN_FAILED` row, exit `4`, whose action is **STOP** and report the
  error verbatim, never rerun without the app.
- [x] The `COMMENT` rule of `reporting.md#verdict` applies only when the review
  posts with the operator's login.
- [x] `SKILL.md#prerequisites` says that a repository whose `.agentdev.toml` has
  a `[pr-review.review-app]` table posts as that app and needs `op`
  authenticated.
- [x] `README.md#what-it-expects` shows the `.agentdev.toml` block of
  `## Approach` and names `OP_SERVICE_ACCOUNT_TOKEN` or a signed-in `op` as what
  authenticates it.

### Task 5: Post a review as the app from an opted-in repository

**Closed by:** an operator session that holds the review app's 1Password
credentials, running `/agentdev:pr-review` on an open pull request of
`anton-matosov/homelab-deployments` with a committed `.agentdev.toml`.

- [x] The review appears under the app's `[bot]` login with the state the
  verdict asked for.

### Task 6: Observe the agent stop when the app token fails

**Closed by:** an operator session running `/agentdev:pr-review` on an open pull
request of `anton-matosov/homelab-deployments` whose `.agentdev.toml` names an
`op-item-id` that does not exist.

- [x] The session reports `RESULT=APP_TOKEN_FAILED`, and the pull request gains
  no review and no comment from that run.

### Task 7: Resolve the repository with `gh` before a git remote

**Files:** Modify:
`.agents/plugins/agentdev/skills/pr-review/agent-code/post-review`,
`.agents/plugins/agentdev/tests/test_post_review_app.py`

- [x] `test_repository_comes_from_gh_repo_view` passes, with an `origin` remote
  that names a fork.
- [x] `test_repository_falls_back_to_git_remote` passes, with one case for each
  URL form `## Approach` names, one for `origin` beside `upstream`, and one for
  `origin` beside another remote.
- [x] `test_unresolved_repository_posts_nothing` passes, with one case for no
  remote, one for a single remote not named `origin`, one for two remotes named
  neither `origin` nor `upstream`, and one for an `origin` not on GitHub.

### Task 8: Let a caller's review token override the review app

**Files:** Modify:
`.agents/plugins/agentdev/skills/pr-review/agent-code/post-review`,
`.agents/plugins/agentdev/tests/test_post_review_app.py`,
`.github/actions/run-claude-responder/action.yml`

- [x] `test_review_token_env_skips_review_app` passes, with one case for a valid
  table and one for a file that does not parse.
- [x] `test_without_review_app_gh_uses_the_callers_gh_token` passes.
- [x] The `Claude Responder` step of the CI review action sets
  `AGENTDEV_REVIEW_GH_TOKEN` to its app token.

## Acceptance

### Scenario: A repository with a review app posts as the app

- **WHEN** `.agentdev.toml` at the checkout's top level has a complete
  `[pr-review.review-app]` table and `op` and the GitHub App API answer
- **THEN** `post-review` runs every `gh` call from `gh auth status` on with the
  minted installation token as `GH_TOKEN` and prints `RESULT=SUCCESS`
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_configured_app_posts_with_installation_token`

### Scenario: `gh repo view` names the repository before a git remote

- **WHEN** `--repo` is not given and `gh repo view` answers
- **THEN** `post-review` uses the repository `gh repo view` names, resolved
  before minting, even when the `origin` remote names a fork
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_repository_comes_from_gh_repo_view`

### Scenario: Without `gh repo view`, a git remote names the repository

- **WHEN** `--repo` is not given and `gh repo view` fails
- **THEN** `post-review` uses the GitHub URL of `origin` when it is the only
  remote, of `upstream` when one of several remotes has that name, and of
  `origin` among several otherwise
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_repository_falls_back_to_git_remote`

### Scenario: An unresolved repository posts nothing

- **WHEN** `--repo` is not given, `gh repo view` fails, and no remote that those
  rules pick has a GitHub URL
- **THEN** `post-review` exits 3 with `RESULT=GH_CALL_FAILED`, says to pass
  `--repo`, and calls neither `op` nor the review POST
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_unresolved_repository_posts_nothing`

### Scenario: A caller's review token overrides the review app

- **WHEN** `AGENTDEV_REVIEW_GH_TOKEN` is set
- **THEN** `post-review` runs every `gh` call with it as `GH_TOKEN`, calls
  neither `op` nor `curl`, and does not read `.agentdev.toml`, even one that
  does not parse
- **Test:**
  `.agents/plugins/agentdev/tests/test_post_review_app.py@test_review_token_env_skips_review_app`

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

### Scenario: A repository without a review app posts with the operator's login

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
  `.agentdev.toml`](../../../adr/0120-repository-settings-of-the-catalog-live-in-agentdev-toml.md)
- [`post-review` posts as the configured review app, or not at
  all](../../../adr/0121-post-review-posts-as-the-configured-review-app-or-not-at-all.md)

## Verification

- `uv run pytest .agents/plugins/agentdev/tests/test_post_review_app.py .agents/plugins/agentdev/tests/test_post_review.py`
- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review -h`

## Out of scope

- Minting the CI review's token:
  `.github/actions/run-claude-responder/action.yml` keeps minting its own Quill
  token (ADR-0066), and this repository commits no `.agentdev.toml`.
- The standalone PR comment that `reporting.md#standalone-comment` posts for a
  finding GitHub cannot place inline: the agent posts it with the operator's
  login.
- Secret stores other than 1Password, and enforcing which repositories may
  configure an app.

## Key references

- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review@run` — the
  review flow that gains the config read and the token.
- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review@current_repo`
  — the `gh repo view` lookup that runs first when `--repo` is absent.
- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review@git_remote_repo`
  — the git-remote fallback when `gh repo view` cannot answer.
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

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-19.

- [x] Verify found no CRITICAL problem — correct: Ready to ship:
  data/plans/20261218-pr-review-posts-as-review-app
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  data/adr/0120-repository-settings-of-the-catalog-live-in-agentdev-toml,
  data/adr/0121-post-review-posts-as-the-configured-review-app-or-not-at-all
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — not applicable: the plan superseded no ADR
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-19
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct:
  data/archive/next-release/plans/20261218-pr-review-posts-as-review-app
