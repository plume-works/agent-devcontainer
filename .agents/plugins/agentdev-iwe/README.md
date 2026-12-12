# `agentdev-iwe` — an IWE project-memory workflow for Claude Code and OpenCode

A Claude Code and OpenCode plugin that keeps a repository's project memory in an
[IWE](https://github.com/iwe-org/iwe) knowledge graph under `docs/knowledge/`, and
runs the work recorded there: explore an idea, plan it, implement the plan task by
task, verify the code against it, and ship it.

It is published from [plume-works/agent-devcontainer](https://github.com/plume-works/agent-devcontainer)
next to the `agentdev` plugin, whose git and pull-request skills the workflow calls.
Install both.

## Installing in Claude Code

Inside the `agentdev-devcontainer` image, both plugins are installed at user
scope when the container is created.

Everywhere else, add the marketplace to your repository's `.claude/settings.json`
and enable both plugins:

```json
{
  "extraKnownMarketplaces": {
    "agent-devcontainer": {
      "source": {
        "source": "github",
        "repo": "plume-works/agent-devcontainer"
      }
    }
  },
  "enabledPlugins": {
    "agentdev@agent-devcontainer": true,
    "agentdev-iwe@agent-devcontainer": true
  }
}
```

## Requirements

- [`uv`](https://docs.astral.sh/uv/) on `PATH`: the bundled scripts run through
  `uv run` and import the `agentdev-lib` package from PyPI.
- The `iwe` CLI on `PATH`.

## Starting a knowledge base

Run `/agentdev-iwe:iwe-bootstrap` in a repository with no `docs/knowledge/` yet,
then `/agentdev-iwe:iwe-setup`.

## Checking completion evidence

The workflow needs a completion evidence block in the message of each commit
that ticks a plan task. The `completion-evidence` hook refuses a commit that
ticks a plan task with no block, or that ticks more than one. It is published as
a [pre-commit](https://pre-commit.com/) hook. Add it to the
`.pre-commit-config.yaml` of your repository, with a commit of `main` as `rev`:

```yaml
default_install_hook_types: [pre-commit, commit-msg]
repos:
  - repo: https://github.com/plume-works/agent-devcontainer
    rev: <commit of main>
    hooks:
      - id: completion-evidence
```

Then run `pre-commit install`. The hook runs at the `commit-msg` stage, which
`pre-commit install` installs only when `default_install_hook_types` lists it.
The hook needs `uv` on `PATH`.
