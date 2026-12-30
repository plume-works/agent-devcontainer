# `agentdev-iwe` — an IWE project-memory workflow for Claude Code and OpenCode

A Claude Code and OpenCode plugin that keeps a repository's project memory in an
[IWE](https://github.com/iwe-org/iwe) knowledge graph under `docs/knowledge/`, and
runs the work recorded there: explore an idea, plan it, implement the plan task by
task, verify the code against it, and ship it.

It is published from [plume-works/agent-devcontainer](https://github.com/plume-works/agent-devcontainer)
next to the `agentdev` plugin, whose git and pull-request skills the workflow calls.
Install both.

## Installing in Claude Code

Add the marketplace to your repository's `.claude/settings.json` and enable both
plugins:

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
- The `iwe` CLI on `PATH`. `shared-knowledge-base` does not need the `iwe`
  CLI.

## Starting a knowledge base

Run `/agentdev-iwe:iwe-bootstrap` in a repository with no `docs/knowledge/` yet,
then `/agentdev-iwe:iwe-setup`.

## Sharing a knowledge base between repositories

One main repository can hold the decisions and knowledge that several
repositories share. Name it in `.agentdev.toml` at the root of each repository
that shares them:

```toml
[shared-knowledge-base]
repo = "plume-works/agent-main"
```

`repo` is a GitHub `<owner>/<name>` whose default branch has a knowledge base
under `docs/knowledge/`. The table binds the repository to the accepted
decisions of the main repository: they take precedence over its own decisions,
unless it records an explicit exception. An agent reads them with the
`/agentdev-iwe:shared-knowledge-base` skill, which gets the latest commit on
each lookup.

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

## Checking the knowledge graph

More hooks enforce rules that the schema documents of the knowledge base
state. Add them under the same `repo` and `rev` as `completion-evidence`:

```yaml
repos:
  - repo: https://github.com/plume-works/agent-devcontainer
    rev: <commit of main>
    hooks:
      - id: completion-evidence
      - id: ship-records
      - id: banned-frontmatter-keys
      - id: check-anchors
      - id: shared-ranks
```

- `ship-records` checks the Ship review of a plan, that a done plan has no
  unticked task, the `## Fix` section of a done bug, the links of a release
  page, and that each work item and ADR is inside or outside
  `docs/knowledge/data/archive/` as its stage needs.
- `banned-frontmatter-keys` checks that no document under
  `docs/knowledge/data/` sets `status`, `generated`, or `verified`.
- `check-anchors` checks that no document under `docs/knowledge/data/` records
  a line number, and that each code anchor resolves in a guide, an as-built
  document, an open bug or task, and the `## Key references` of an active plan.
  It does not read `data/archive/`: archived records are neither re-verified
  nor maintained.
  It runs on every commit, because a rename in any file can break an anchor.
  A back-ticked `name@ref` span that is not an anchor, such as an e-mail
  address or an SSH destination, goes in `docs/knowledge/check-anchors-ignore.yml`.
  This YAML file maps a file path, relative to the repository root, to the list
  of spans to skip in that file. Write each span without its back-ticks:

  ```yaml
  docs/knowledge/data/as-built/hypervisor.md:
    - root@pam
    - user@192.0.2.10
  ```

  A listed span is skipped only in its own file. The hook reports an entry that
  skips no unresolved anchor. A line-number reference is never skipped.

- `shared-ranks` prints the work items that share a `rank`. Equal ranks are
  valid, so it never fails.

A commit runs each hook on the documents it changes. To check the whole graph
in CI, run each hook over every file:

```sh
pre-commit run ship-records --all-files
pre-commit run banned-frontmatter-keys --all-files
pre-commit run check-anchors --all-files
pre-commit run shared-ranks --all-files
```

These hooks also need `uv` on `PATH`.
