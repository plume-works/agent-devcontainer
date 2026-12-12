---
type: plan
created: 2026-12-11
release: internal
description: Move the completion evidence script into the agentdev-iwe plugin and publish its commit-msg check as a pre-commit hook, so a consuming repository can run it.
sources:
- resource: scripts/completion-evidence.py
- resource: .pre-commit-config.yaml
- resource: .agents/plugins/agentdev-iwe/README.md
stage: done
completed: 2026-12-11
---

# Publish the completion evidence hook from the plugin

## Context

The `agentdev-iwe` plugin gives a consuming repository the rule that a commit
which ticks a plan task has a completion evidence block: the bootstrap assets
state it, and the `iwe-verifier` rulebook does not examine a ticked task because
"the `completion-evidence` hook is the only check on them". The script that the
hook runs is `scripts/completion-evidence.py`, which is not part of the plugin.
A consuming repository thus has the rule and no check. The maintainer decided to
move the script into the plugin and to publish the hook.

## Approach

The script moves to the `bin/` directory of the plugin, as an executable file
with no extension, and its test moves to the test suite of the plugin. The
`completion-evidence` hook of this repository runs the script at its new path.

A new `.pre-commit-hooks.yaml` at the repository root publishes one hook,
`completion-evidence`, at the `commit-msg` stage. Its `language` is `script`, so
its `entry` is the path of the script in the clone that pre-commit makes. The
plugin `README.md` tells a consuming repository how to add the hook, with a
commit of `main` as its `rev`.

The active plan [Put decisions in the git
history](../../../plans/20261115-decisions-in-git-history.md) names the old path
of the script. Task 4 replaces the path there. Assumption: that plan is not
shipped when Task 4 runs. If it is shipped, the path to replace is in
`AGENTS.md#project-memory`.

## Implementation Steps

### Task 1: Move the script and its test into the plugin

**Files:** Create: `.agents/plugins/agentdev-iwe/bin/completion-evidence`,
`.agents/plugins/agentdev-iwe/tests/test_completion_evidence.py`. Modify:
`.pre-commit-config.yaml`. Delete: `scripts/completion-evidence.py`,
`scripts/tests/test_completion_evidence.py`.

The script keeps its `check-message` and `show` subcommands as they are. Its
first line is `#!/usr/bin/env -S uv run --quiet --script` (ADR-0109). The moved
test finds the script through the `plugin_root` fixture and makes its scratch
directory with the `plugin_tmp_path` fixture: it imports nothing from
`scripts/tests/`.

- [x] `uv run pytest .agents/plugins/agentdev-iwe/tests/test_completion_evidence.py`
  passes.
- [x] `scripts/completion-evidence.py` and
  `scripts/tests/test_completion_evidence.py` do not exist.
- [x] `uv run pre-commit run completion-evidence --hook-stage commit-msg --commit-msg-filename "$(git rev-parse --git-path COMMIT_EDITMSG)"`
  runs `.agents/plugins/agentdev-iwe/bin/completion-evidence check-message` and
  exits 0.

### Task 2: Publish the hook

**Files:** Create: `.pre-commit-hooks.yaml`,
`.agents/plugins/agentdev-iwe/tests/test_published_hook.py`.

`.pre-commit-hooks.yaml` lists one hook: `id: completion-evidence`,
`language: script`,
`entry: .agents/plugins/agentdev-iwe/bin/completion-evidence check-message`,
`always_run: true`, `stages: [commit-msg]`.

The test makes a scratch publisher repository that holds a copy of
`.pre-commit-hooks.yaml` and of the plugin's `bin/` directory and
`pyproject.toml` at the same paths, and commits it. It makes a scratch consuming
repository whose `.pre-commit-config.yaml` names the publisher repository, that
commit as `rev`, and the hook `completion-evidence`, and installs the
`commit-msg` hook there with `pre-commit install`. Both repositories are under
`plugin_tmp_path`, and `PRE_COMMIT_HOME` is a directory there too.

- [x] `uv run pytest .agents/plugins/agentdev-iwe/tests/test_published_hook.py`
  passes.

### Task 3: Tell a consuming repository how to add the hook

**Files:** Modify: `.agents/plugins/agentdev-iwe/README.md`

- [x] `README.md` has a section that gives the `.pre-commit-config.yaml` entry
  for a consuming repository: this repository as `repo`, a commit of `main` as
  `rev`, the hook `completion-evidence`, and `commit-msg` in
  `default_install_hook_types`. The section says that the hook needs `uv` on
  `PATH`.
- [x] `uv run validate_agent_files --recommend . --require-marketplace claude`
  passes.

### Task 4: Replace the old path in the plan that names it

**Files:** Modify:
`docs/knowledge/data/plans/20261115-decisions-in-git-history.md`

- [x] `## Approach` and Task 2 of that plan name
  `.agents/plugins/agentdev-iwe/bin/completion-evidence show`.
- [x] `rg -n 'scripts/completion-evidence' docs/knowledge/data/plans/20261115-decisions-in-git-history.md`
  prints nothing.

## Acceptance

### Scenario: The published hook refuses a tick with no evidence

- **WHEN** a repository whose pre-commit configuration names the published
  `completion-evidence` hook makes a commit that ticks a plan task, and the
  message has no completion evidence block
- **THEN** `git commit` fails, and the output names the ticked plan task. The
  repository needs `uv` on `PATH`, and the first run needs the network. The test
  publishes from a scratch repository on the same machine, not from GitHub.
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_published_hook.py@test_published_hook_refuses_a_tick_without_evidence`

### Scenario: The published hook accepts a tick with evidence

- **WHEN** the same repository makes a commit that ticks one plan task, and the
  message ends with a completion evidence block
- **THEN** `git commit` succeeds
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_published_hook.py@test_published_hook_accepts_a_tick_with_evidence`

## ADRs

[The plugin publishes the completion evidence hook as a pre-commit
hook](../../../adr/0115-plugin-publishes-the-completion-evidence-hook.md)

## Depends on

None. [Put decisions in the git
history](../../../plans/20261115-decisions-in-git-history.md) is related: Task 4
edits it.

## Verification

``` bash
uv run pytest .agents/plugins/agentdev-iwe/tests/test_completion_evidence.py .agents/plugins/agentdev-iwe/tests/test_published_hook.py
uv run validate_agent_files --recommend . --require-marketplace claude
test ! -e scripts/completion-evidence.py && test ! -e scripts/tests/test_completion_evidence.py
rg -n 'scripts/completion-evidence' .pre-commit-config.yaml docs/knowledge/data/plans/20261115-decisions-in-git-history.md
```

The `rg` command prints nothing.

## Out of scope

- A version tag for the `rev` of a consuming repository. The `rev` is a commit
  of `main`.
- A change to `/agentdev-iwe:iwe-bootstrap` or `/agentdev-iwe:iwe-setup`:
  neither adds the hook to a consuming repository.
- The publication of any other hook of this repository.
- A change to what `check-message` or `show` does.

## Key references

- `.agents/plugins/agentdev-iwe/bin/completion-evidence@check_message` — the
  check that the hook runs.
- `.agents/plugins/agentdev-iwe/bin/completion-evidence@show` — the subcommand
  that the related plan names.
- `.agents/plugins/agentdev-iwe/tests/test_completion_evidence.py@Repository` —
  the fixture repository of the moved test.
- `.agents/plugins/agentdev-iwe/tests/conftest.py@plugin_root` and
  `.agents/plugins/agentdev-iwe/tests/conftest.py@plugin_tmp_path` — the
  fixtures that the moved test and the new test use.
- `.pre-commit-config.yaml#repos` › "id: completion-evidence" — the hook entry
  of this repository.
- `.agents/plugins/agentdev-iwe/README.md#requirements` — the section before
  which, or in which, the consumer instructions go.
- `.agents/plugins/agentdev-iwe/pyproject.toml#project.dependencies` — the uv
  project in which the script runs.
- `docs/knowledge/data/plans/20261115-decisions-in-git-history.md#approach` ›
  "`.agents/plugins/agentdev-iwe/bin/completion-evidence show`" — the path that
  Task 4 writes.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-11.

- [x] Verify found no CRITICAL problem — correct: Ready to ship —
  data/plans/20261211-publish-completion-evidence-hook, at commit
  `66c4f58db693bdc3ce0c176e527834c1ba16df2e`
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  `data/adr/0115-plugin-publishes-the-completion-evidence-hook`
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — not applicable: the plan superseded no ADR
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-11
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct:
  `data/archive/next-release/plans/20261211-publish-completion-evidence-hook`
