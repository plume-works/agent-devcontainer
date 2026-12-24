---
type: adr
stage: superseded
supersedes:
- adr/0117-ci-review-installs-the-catalog-of-the-default-branch
---

# The CI review's managed settings are its only rule source

The review reads a pull request's code and text with an App token in its
environment, so no settings, plugin, or skill that the checkout declares may set
the review's permissions, hooks, or skills. The workflow and its actions still
come from the commit under review (ADR-0067). A pull request that changes
`pr-review` must not be reviewed by its own version either. So
`.github/actions/run-claude-responder/action.yml` clones the default branch,
installs that clone's catalog at user scope, and runs Claude with
`--setting-sources user`. It installs
`.github/actions/run-claude-responder/managed-settings.json` as managed
settings. That file sets `dontAsk` mode, turns off auto and bypass mode, and
sets `allowManagedHooksOnly` and `allowManagedPermissionRulesOnly`. The allow
list names only what Claude Code's built-in read-only checks do not cover: the
`gh` reads, writes under `./.tmp/`, and `pr-review`'s `agent-code/` scripts in
the clone. Commands such as `grep`, `cat`, `sort`, and read-only `git` run
through those checks, which refuse their write and exec flags. The maintainer
made this decision.

## Considered Options

- A deny list of runners, as before. Rejected: it refuses only the runners it
  names.
- `Bash(<command> *)` allow rules for each read command. Rejected: such a rule
  skips Claude Code's flag checks. `awk`, `sort`, `uniq`, `git grep`, and
  `git --output` then wrote files or ran programs.
- Merging the checkout's `.claude/settings.json` into the session's settings.
  Rejected: the pull request then sets the review's permissions and hooks.
- The catalog of the pull request. Rejected for the reason in the first
  paragraph.

## Consequences

- A command that Claude Code does not treat as read-only, such as `awk`, is
  refused. A rule that allows one must not match arguments that write or run a
  program.
- `allowManagedPermissionRulesOnly` drops `--allowedTools` rules, so the review
  starts no MCP server.
- The review job sets `AGENTDEV_SKIP_ENABLED_PLUGINS`, so the create phase of
  ADR-0096 installs no plugin that the checkout enables. With the managed-only
  keys, a plugin that is installed anyway gets no hook and no tool grant.
- A container job runs no image entrypoint and no Dev Container lifecycle
  command, so the action runs the create and start phases itself, and the attach
  phase's project sync without its catalog install.
- A container job applies neither the `containerEnv` nor the `mounts` of
  `devcontainer.json`, so the action sets `DEV_WORKSPACE_FOLDER` and
  `UV_PROJECT_ENVIRONMENT`, and makes `/root/.claude`, before the create phase.
- A merge to the default branch changes the skills of the next review.
