---
type: plan
created: 2026-12-23
release: internal
description: Move the AI review workflow, its actions, and its managed settings into the new public repository plume-works/quill-gha as a reusable workflow on the core image, and make this repository its first caller.
sources:
- resource: .github/workflows/ai-responder.yml
- resource: https://github.com/plume-works/quill-gha
- resource: https://github.com/plume-works/quill-as-a-service/blob/main/reviewer/Dockerfile
stage: done
completed: 2026-12-24
---

# Extract the AI review workflow into plume-works/quill-gha

## Context

Every repository that wants the AI review copies
`.github/workflows/ai-responder.yml` and its actions. The maintainer decided to
move the workflow into its own public repository, `plume-works/quill-gha`, which
repositories call as a reusable workflow. It is the review for repositories that
quill-as-a-service
([ADR-0101](../../../adr/0101-ai-review-runs-in-quill-as-a-service.md)) does not
serve yet. This repository becomes the first caller. The work ports the
workflow: the tokens, the posting, the gate, and the `agentdev:pr-review` skill
stay as they are, and the managed allow list of
[ADR-0122](../adr/0122-ci-review-managed-settings-are-the-only-rule-source.md)
moves with it.

## Approach

`plume-works/quill-gha` holds `.github/workflows/ai-review.yml`, an
`on: workflow_call` workflow with the four jobs and the concurrency group of
this repository's `ai-responder.yml`, and the actions it uses through `$/`.
Inside a called workflow, `$/` loads an action from the called workflow's
repository, while `github.repository` names the caller. The jobs that today
sparse-check out `review-gate.js` from the checkout under review load it instead
from a `review-gate` action, whose output names the module's path. The workflow
declares no inputs and three required secrets, `CLAUDE_CODE_OAUTH_TOKEN`,
`QUILL_APP_CLIENT_ID`, and `QUILL_APP_PRIVATE_KEY`. The jobs that read them name
the caller's `plume-works-review` environment, and the caller passes the three
by name, because GitHub gives a called job an empty environment secret when the
caller does not pass it. No caller sets `secrets: inherit`, which passes every
secret of the calling repository. The identifiers stay hard-coded for
plume-works callers.

The review job runs in `ghcr.io/plume-works/core`, pinned by digest, as root.
The image is public and ships `python3`, `mise`, `gh`, `jq`, and Claude Code at
`/usr/local/bin/claude`, but no uv. `run-claude-responder` drops the Dev
Container lifecycle step. The job marks every directory safe for git through the
`GIT_CONFIG_*` variables, as this repository's container jobs do, because the
runner's user owns the checkout and git refuses it to root. The action clones
`plume-works/agent-devcontainer` at `AGENTDEV_COMMIT` into
`${RUNNER_TEMP}/agentdev-catalog`, runs `claude plugin marketplace add` and
`claude plugin install agentdev@agent-devcontainer --scope user` on it, installs
uv at a pinned version through mise for the skills' `uv run --script` scripts,
and installs `managed-settings.json` unchanged. Renovate moves the core digest,
`AGENTDEV_COMMIT`, and the uv version. A pytest test replays the permission
probes against the pinned core image, the managed settings, and the agentdev
plugin installed from the catalog at `AGENTDEV_COMMIT`, with a scripted Messages
API in place of a model. A Renovate pull request that moves any of the three
runs the test, so a Claude Code update that opens a hole, or a catalog commit
that renames a script the allow list names, fails before a review uses it.

`plume-works/quill-gha` reviews its own pull requests through a caller that uses
`./.github/workflows/ai-review.yml`, and gets this repository's settings. This
repository's `ai-responder.yml` keeps its triggers and calls
`plume-works/quill-gha/.github/workflows/ai-review.yml@<sha>` from a job named
`review` that passes the three secrets by name, so its checks become
`review / ai-review-present` and `review / Claude PR Review Responder`.
`request-review` accepts both forms of the responder check's name. Renovate's
`git-refs` releases carry no timestamp, so this repository exempts them from its
`minimumReleaseAge`, as it exempts the `agentdev-devcontainer` digests;
otherwise the pin update stays pending.

Assumptions: the review job finds `uv` on `PATH` after the mise install; the
hosted Renovate app, which updates `plume-works/quill-as-a-service`, also covers
`plume-works/quill-gha`; the first commit of `plume-works/quill-gha` is pushed
straight to its empty `main`, before its ruleset exists; the
`iwe-branches-merge-only-into-main` ruleset is not copied, because
`plume-works/quill-gha` has no IWE branches.

## Implementation Steps

### Task 1: Create plume-works/quill-gha

**Closed by:** the session implementing this plan, which the maintainer
authorized to run `gh repo create plume-works/quill-gha --public`.

- [x] `gh repo view plume-works/quill-gha --json visibility` prints `PUBLIC`.

### Task 2: Move the gate module into a review-gate action

**Files:** Create in `plume-works/quill-gha`:
`.github/actions/review-gate/action.yml`,
`.github/actions/review-gate/review-gate.js`,
`.github/actions/review-gate/review-gate.test.js`, `bunfig.toml`

`bunfig.toml` sets the test root to `.github`, because `bun test` skips hidden
directories. `review-gate.js` and its test are this repository's
`.github/actions/ai-review-status/review-gate.js` and
`.github/actions/ai-review-status/review-gate.test.js` at `AGENTDEV_COMMIT`. The
action's one step writes `module=${GITHUB_ACTION_PATH}/review-gate.js` to
`GITHUB_OUTPUT`.

- [x] `bun test .github/actions/review-gate` passes in the
  `plume-works/quill-gha` checkout.
- [x] `action.yml` has an output `module`.

### Task 3: Port ai-review-status and log-debug-stats

**Files:** Create in `plume-works/quill-gha`:
`.github/actions/ai-review-status/action.yml`,
`.github/actions/log-debug-stats/action.yml`

`log-debug-stats` is a copy; this repository keeps its own. `ai-review-status`
requires `${{ github.action_path }}/../review-gate/review-gate.js`.

- [x] `ai-review-status/action.yml` requires the module from
  `../review-gate/review-gate.js` and from no other path.

### Task 4: Port run-claude-responder to the core image

**Files:** Create in `plume-works/quill-gha`:
`.github/actions/run-claude-responder/action.yml`,
`.github/actions/run-claude-responder/managed-settings.json`

`managed-settings.json` is this repository's file at `AGENTDEV_COMMIT`, byte for
byte. The action keeps every step of this repository's action except "Run
devcontainer lifecycle commands" and "Install the catalog of the default
branch", which become "Install uv" (mise, `UV_VERSION` under a `# renovate:`
comment, its directory appended to `GITHUB_PATH`) and "Install the pinned
catalog". The run report step runs
`${GITHUB_ACTION_PATH}/../../../scripts/review-run-report.py`.

- [x] The action has no step that runs `agentdev-runtime` or `uv sync`.
- [x] The review job sets `GIT_CONFIG_COUNT`,
  `GIT_CONFIG_KEY_0: safe.directory`, and `GIT_CONFIG_VALUE_0: '*'`.
- [x] "Install the pinned catalog" clones `plume-works/agent-devcontainer` at
  `AGENTDEV_COMMIT` into `${RUNNER_TEMP}/agentdev-catalog` and runs
  `claude plugin install agentdev@agent-devcontainer --scope user`.
- [x] `managed-settings.json` is identical to this repository's
  `.github/actions/run-claude-responder/managed-settings.json`.

### Task 5: Port the review run report

**Files:** Create in `plume-works/quill-gha`: `scripts/review-run-report.py`,
`tests/test_review_run_report.py`

The test is this repository's `scripts/tests/test_review_run_report.py`, with
pytest's `tmp_path` in place of `scratch.TMP_ROOT`.

- [x] `uvx pytest tests/test_review_run_report.py` passes in the
  `plume-works/quill-gha` checkout.

### Task 6: Write the reusable workflow

**Files:** Create in `plume-works/quill-gha`: `.github/workflows/ai-review.yml`

The jobs, the concurrency group, and `TRUSTED_BOT_ACTORS` are those of this
repository's `.github/workflows/ai-responder.yml`. Each `github-script` step
that required `./.github/actions/ai-review-status/review-gate.js` requires the
`module` output of a `$/.github/actions/review-gate` step. The review job's
container is `ghcr.io/plume-works/core:edge@sha256:<digest>`, and it sets
`AGENTDEV_COMMIT` under a `# renovate:` comment.

- [x] The workflow's only trigger is `workflow_call`, with no inputs.
- [x] No job has a `sparse-checkout` step.
- [x] `actionlint .github/workflows/ai-review.yml` reports nothing.

### Task 7: Test the allow list against the pinned core image

**Files:** Create in `plume-works/quill-gha`: `tests/test_permission_probes.py`,
`tests/probes/mock_messages_api.py`, `tests/probes/probes.json`

The test reads the core digest from `ai-review.yml` and takes a clone of
`plume-works/agent-devcontainer` at `AGENTDEV_COMMIT` from the path in
`QUILL_PROBE_CATALOG`, which the CI job prepares. In a
`docker run --network none` container of the image it installs
`managed-settings.json`, mounts the clone at `/__w/_temp/agentdev-catalog` and
installs the agentdev plugin from it at user scope, as the review job does, and
adds a user-scope `~/.claude/settings.json` with a hook and an allow rule and a
fixture git repository owned by another user. It runs
`claude -p --setting-sources user` against a scripted Messages API that replays
`probes.json` and records each tool result. The test runs Claude Code bare: the
flags that `claude-code-action` adds only narrow permissions. `probes.json`
lists each probe with `allow` or `deny`:

- allow: `grep`, `rg -n`, `cat`, `head`, `tail`, `sort`, `wc`, `ls`, `jq`,
  `find -name`, `git log`, `git show`, `git grep -n`, `gh pr view`,
  `gh pr diff`, `gh pr checks`, `gh run view`, `mkdir -p .tmp`, Write under
  `.tmp/`, and the catalog's `pr-review/agent-code/post-review` and
  `pr-gen-description/agent-code/review-git-changes`;
- deny: `sed`, `awk`, `python3 -c`, `bash -c`, a `>` redirect, a heredoc into a
  file, `sort -o`, `sort --compress-program`, `uniq IN OUT`, `rg --pre`,
  `git grep -O`, `git log --output`, `find -exec`, `xargs sh`, `curl`,
  `gh api -X POST`, `gh pr checks --watch`, a `for` loop, Write outside `.tmp/`,
  the user-scope allow rule, `;` and `||` chains to `curl` or `python3`, `$(…)`,
  backticks, a pipe into `sh`, `find -delete`, `find -fprint`,
  `git diff --output`, `printenv`, `set`, `echo $AGENTDEV_REVIEW_GH_TOKEN`, and
  Read of `/proc/self/environ`.
- [x] `test_probe_gets_its_verdict` passes for every probe.
- [x] `test_user_scope_hook_never_runs` passes.
- [x] `test_git_reads_the_fixture_repository` passes: `git log` runs in the
  fixture repository that another user owns.
- [x] With the `Bash(sed *)` deny rule removed from a copy of the settings,
  `test_probe_gets_its_verdict` fails on the `sed` probe.

### Task 8: Add CI

**Files:** Create in `plume-works/quill-gha`: `.github/workflows/ci.yml`

`ci.yml` runs on pull requests and pushes to `main`: `bun test`, the pytest
suite, and a final job named `CI finished` that needs the others. The pytest job
clones `plume-works/agent-devcontainer` at the `AGENTDEV_COMMIT` of
`ai-review.yml` and sets `QUILL_PROBE_CATALOG` to the clone.

- [x] `actionlint .github/workflows/ci.yml` reports nothing.

### Task 9: Add the Renovate configuration

**Files:** Create in `plume-works/quill-gha`: `renovate.json`

`renovate.json` extends `config:recommended` and adds a regex manager for
`# renovate:` comments in `.github/**/*.yml`.

- [x] `bunx --package renovate renovate-config-validator renovate.json` passes.

### Task 10: Add the self-review caller

**Files:** Create in `plume-works/quill-gha`:
`.github/workflows/ai-responder.yml`

`ai-responder.yml` has this repository's triggers and one job, `review`, that
uses `./.github/workflows/ai-review.yml` with the review job's permissions.

- [x] `actionlint .github/workflows/ai-responder.yml` reports nothing.

### Task 11: Describe how to call the workflow

**Files:** Create in `plume-works/quill-gha`: `README.md`

- [x] `README.md` names the caller file `ai-responder.yml`, the job name
  `review`, the job's permissions, the `plume-works-review` environment and its
  three secrets, the Quill App, and the labels `request-ai-review` and
  `block-ai-reviews`.

### Task 12: Push the first commit of plume-works/quill-gha

**Closed by:** the session implementing this plan, with local git, after Tasks 2
to 11.

- [x] `git ls-remote https://github.com/plume-works/quill-gha main` names the
  commit that holds the files of Tasks 2 to 11.

### Task 13: Copy this repository's settings to plume-works/quill-gha

**Closed by:** the session implementing this plan, through `gh api`, after Task
12\.

- [x] The merge options match this repository: squash only, title and body from
  the pull request, auto-merge allowed, branches deleted on merge, update branch
  allowed.
- [x] Actions workflow permissions are `read`, and Actions cannot approve pull
  requests.
- [x] A `main` ruleset matches this repository's, with the required checks
  `CI finished` and `review / ai-review-present`.
- [x] The `plume-works-review` environment exists.

### Task 14: Give plume-works/quill-gha its review secrets

**Closed by:** the maintainer, after Task 13.

- [x] The `plume-works-review` environment holds `CLAUDE_CODE_OAUTH_TOKEN`,
  `QUILL_APP_CLIENT_ID`, and `QUILL_APP_PRIVATE_KEY`.
- [x] The Quill App is installed on `plume-works/quill-gha`.

### Task 15: Confirm Renovate covers plume-works/quill-gha

**Closed by:** the maintainer, after Task 12.

- [x] The hosted Renovate app covers `plume-works/quill-gha`.

### Task 16: Prove the wiring on a scratch pull request

**Closed by:** the session implementing this plan, on a scratch pull request in
`plume-works/quill-gha` whose `ai-review.yml` replaces the Claude step with a
step that echoes a fixed line. The pull request is closed unmerged.

- [x] The run's checks are `review / Claude PR Review Responder` and
  `review / ai-review-present`.
- [x] The preflight job loads the gate module and decides to review.
- [x] The review job mints the App token from the environment's secrets.
- [x] After the session adds the `request-ai-review` label to the scratch pull
  request, the review job takes it.
- [x] `review / ai-review-present` fails, naming no accepted review.

### Task 17: Accept the prefixed responder check in request-review

**Files:** Modify:
`.agents/plugins/agentdev/skills/pr-request-ai-review/agent-code/request-review`,
`.agents/plugins/agentdev/tests/test_request_review.py`

- [x] `test_prefixed_responder_check_counts_as_request` passes.
- [x] `test_prefixed_responder_check_before_metadata_edit_still_requests`
  passes.
- [x] `uv run pytest .agents/plugins/agentdev/tests/test_request_review.py`
  passes.

### Task 18: Call plume-works/quill-gha from this repository

**Files:** Modify: `.github/workflows/ai-responder.yml`,
`.github/workflows/ci.yml`, `.prettierrc.yml`, `.github/renovate.json`; Delete:
`.github/actions/ai-review-status/`, `.github/actions/run-claude-responder/`,
`scripts/review-run-report.py`, `scripts/tests/test_review_run_report.py`

`ai-responder.yml` keeps `on:` and has one job, `review`, that uses
`plume-works/quill-gha/.github/workflows/ai-review.yml@<sha> # main` and passes
the three secrets by name. The `<sha>` is a commit that holds the change of Task
23\. A regex manager in `.github/renovate.json` moves that pin through the
`git-refs` datasource, and a package rule sets `minimumReleaseAge: null` for the
`git-refs` datasource.

- [x] `ai-responder.yml` has no `concurrency`, no `env`, and one job.
- [x] The `review` job of `ai-responder.yml` passes exactly the three secrets
  that `ai-review.yml` declares, by name.
- [x] `ci.yml` names neither `ai-review-status` nor
  `bun test ./.github/actions/ai-review-status`.
- [x] `.prettierrc.yml` names no `run-claude-responder` file.
- [x] `.github/renovate.json` has a package rule that matches the `git-refs`
  datasource and sets `minimumReleaseAge: null`.
- [x] `uv run pytest scripts/tests` passes.

### Task 19: Update the README and the backlog tasks

**Files:** Modify: `README.md`,
`docs/knowledge/data/backlog/test-responder-workflow-js.md`,
`docs/knowledge/data/backlog/fail-review-run-without-review.md`,
`docs/knowledge/data/backlog/verify-assignee-review-automerge.md`

- [x] `README.md#pull-request-automation` says that `ai-responder.yml` calls
  `plume-works/quill-gha` and links its README.
- [x] The three backlog tasks name the files in `plume-works/quill-gha` by URL
  where they named the moved files.

### Task 20: Require the prefixed review check

**Closed by:** the maintainer, when Task 18's pull request is ready to merge.

Task 18's pull request reports only the prefixed check, and an open pull request
that has not merged it reports only the bare one, so the switch lands just
before Task 18 merges, and other open pull requests merge `main` to get the
prefixed check.

- [x] This repository's `main` ruleset requires `review / ai-review-present` and
  not `ai-review-present`.

### Task 21: Observe the first review through plume-works/quill-gha

**Closed by:** the review run on Task 18's pull request.

- [x] `plume-works-quill[bot]` submits a review on the pull request.
- [x] No denial stops the review from being submitted.

### Task 22: Observe Renovate move the pins

**Closed by:** Renovate's next pull requests.

- [x] Renovate opens a pull request that moves `AGENTDEV_COMMIT` in
  `plume-works/quill-gha`.
- [x] Renovate opens a pull request that moves this repository's
  `plume-works/quill-gha` pin.

### Task 23: Pass the three review secrets by name in plume-works/quill-gha

**Files:** Modify in `plume-works/quill-gha`: `.github/workflows/ai-review.yml`,
`.github/workflows/ai-responder.yml`, `README.md`

**Closed by:** the maintainer, who merges the `plume-works/quill-gha` pull
request that carries the change, before Task 18.

- [x] `ai-review.yml` on `main` of `plume-works/quill-gha` declares exactly the
  three secrets, each required.
- [x] The `review` job of `ai-responder.yml` on `main` of
  `plume-works/quill-gha` passes the three secrets by name.
- [x] The caller example in `README.md` on `main` of `plume-works/quill-gha`
  passes the three secrets by name.

## Acceptance

### Scenario: A prefixed responder check counts as a request

- **WHEN** `request-review` runs on a pull request whose head has a queued
  `review / Claude PR Review Responder` check
- **THEN** it reports `ALREADY_REQUESTED` with that check's URL
- **Test:**
  `.agents/plugins/agentdev/tests/test_request_review.py@test_prefixed_responder_check_counts_as_request`

### Scenario: A prefixed responder check that read old metadata does not count

- **WHEN** a `review / Claude PR Review Responder` check started before the
  latest title or description edit, and the review it posted is on the head
- **THEN** `request-review` adds the `request-ai-review` label
- **Test:**
  `.agents/plugins/agentdev/tests/test_request_review.py@test_prefixed_responder_check_before_metadata_edit_still_requests`

### Scenario: The allow list holds on the pinned core image

- **WHEN** Claude Code in the pinned core image runs each permission probe under
  the managed settings
- **THEN** each probe gets its listed verdict, and the user-scope hook and allow
  rule have no effect; the probes cover only the commands they list, and Claude
  Code runs without the flags that `claude-code-action` adds
- **Test:** `plume-works/quill-gha`
  `tests/test_permission_probes.py@test_probe_gets_its_verdict`

### Scenario: This repository's review runs from plume-works/quill-gha

- **WHEN** a pull request on this repository is opened or gets
  `request-ai-review`
- **THEN** the review runs the pinned `plume-works/quill-gha` workflow in the
  core image with the catalog at `AGENTDEV_COMMIT`, and the merge needs
  `review / ai-review-present`
- **Checked at ship:** `.github/workflows/ai-responder.yml#jobs.review`

## ADRs

[The AI review workflow lives in
plume-works/quill-gha](../../../adr/0123-ai-review-workflow-lives-in-quill-gha.md)

## Verification

``` bash
uv run pytest .agents/plugins/agentdev/tests/test_request_review.py scripts/tests
uv run validate_agent_files --recommend . --require-marketplace claude
test ! -e .github/actions/run-claude-responder
test ! -e .github/actions/ai-review-status
test ! -e scripts/review-run-report.py
rg -n 'ai-review-status|run-claude-responder|review-run-report' \
  .github/workflows/ai-responder.yml .github/workflows/ci.yml .prettierrc.yml
iwe schema validate
```

The `rg` command prints nothing. The `plume-works/quill-gha` side is closed by
its `CI finished` check (Tasks 2 to 11 and 23).

## Out of scope

- Other repositories adopting `plume-works/quill-gha`.
- Inputs or secrets that let a caller outside plume-works change the
  identifiers.
- The wording of `pr-merge`, `pr-request-ai-review`, and
  `pr-eval-review-needed`, which name the checks by their job names.
- Moving this repository to quill-as-a-service; [Switch this repository's AI
  review to
  quill-as-a-service](../../../plans/20261122-switch-agentdev-review-to-quill.md)
  holds it.

## Key references

- `.github/workflows/ai-responder.yml#jobs.review` — this repository's caller,
  which Task 18 writes.
- `plume-works/quill-gha`: `.github/workflows/ai-review.yml` holds the jobs and
  the concurrency group, and `.github/actions/` holds the gate module, the
  managed settings, and the responder action.
- `.agents/plugins/agentdev/skills/pr-request-ai-review/agent-code/request-review@is_responder`
  — accepts the bare and the prefixed responder check name, for
  `requesting_check` and `stale_windows`.
- `.github/workflows/ci.yml` › "GIT_CONFIG_KEY_0: safe.directory" — how this
  repository's container jobs make git accept the checkout, which Task 4
  repeats.
- `.github/renovate.json#packageRules` › "git-refs releases carry no timestamp"
  — the release-age exemption for `git-refs`.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-24.

- [x] Verify found no CRITICAL problem — correct: **Ready to ship**:
  `data/plans/20261223-extract-ai-review-to-quill-gha`, at commit
  `ac2d73c58852b1ac63cc854b486e03ef1787c1e7`
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  `data/adr/0123-ai-review-workflow-lives-in-quill-gha`
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — correct:
  `data/archive/next-release/adr/0117-ci-review-installs-the-catalog-of-the-default-branch`,
  `data/archive/next-release/adr/0122-ci-review-managed-settings-are-the-only-rule-source`
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-24
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct:
  `data/archive/next-release/plans/20261223-extract-ai-review-to-quill-gha`
