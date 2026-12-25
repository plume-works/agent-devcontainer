# agent-devcontainer

The home of the `agentdev` and `agentdev-iwe` plugins for Claude Code and
OpenCode, and of the IWE knowledge base that records how they are built and
why.

## What you get

- `agentdev`: skills and agents for git, pull requests, review, CI
  diagnostics, and agent and skill authoring.
- `agentdev-iwe`: the IWE project-memory workflow, from the exploration of an
  idea to a verified shipment.
- Pre-commit hooks that other repositories run from this one.
- `validate_agent_files`, a validator for agents, skills, and plugin
  manifests.

The repository also builds the `agentdev-devcontainer` image. Its only
consumer is this repository's own Dev Container and CI. It is not a product
for other projects. `agentdev-runtime` is the one program of this repository in
the image. The checkout installs its own tools, such as uv and Bun, with
`scripts/install-toolchain`: in the Dev Container when it is created and at each
editor attachment, and in each CI job that runs in the image.

## Install the plugins

The README of each plugin gives the settings that add this repository's
marketplace and enable the plugin:
[`agentdev`](.agents/plugins/agentdev/README.md) and
[`agentdev-iwe`](.agents/plugins/agentdev-iwe/README.md). The `agentdev-iwe`
README also gives the pre-commit configuration for its hook.

## The plugin catalog

The repository is its own plugin marketplace. It publishes two plugins, `agentdev`
and `agentdev-iwe`; a project enables either or both. OpenCode loads every published
plugin through the OpenCode bridge in `.agents/opencode-bridge/`. The plugins'
bundled scripts run through `uv run` and share the `agentdev-lib` package, published
to PyPI from `py_packages/agentdev_lib/`.

The Dev Container of this repository installs the catalog of the checkout at each
editor attachment, and each worktree installs its own.

### `agentdev`

`agentdev` 8.0.0 is a cross-agent plugin for Claude Code and OpenCode. It covers:

- Git commits, branch updates, merges, and conflict resolution.
- Pull-request creation, synchronization, review, feedback resolution, and merging.
- GitHub Actions and CodeQL diagnostics.
- Formatting, linting, and semantic-refactor auditing.
- Agent and skill authoring.
- Docker-backed execution through the project devcontainer.

Skills use the `/agentdev:<name>` namespace, including `/agentdev:pr-open`,
`/agentdev:pr-review`, and `/agentdev:pr-merge`. See the
[catalog README](.agents/plugins/agentdev/README.md) for standalone installation
instructions and contributor guidance.

### `agentdev-iwe`

`agentdev-iwe` 3.0.0 is the complete IWE project-memory workflow described in
[IWE project memory](#iwe-project-memory). Its skills use the `/agentdev-iwe:<name>`
namespace, such as `/agentdev-iwe:iwe-plan`.

## IWE project memory

IWE stores product context, architecture, specifications, plans, and releases as
a Markdown knowledge graph. The `agentdev-iwe` plugin's `iwe-*` skills
provide a complete workflow over it.

Plan checkboxes carry traceable evidence, and behavior-changing plans state their
intended contract before implementation. Machine-managed dependency pins can be
masked from map freshness checks without hiding structural source changes.

Consumers adopting IWE receive a schema-valid seed without inheriting this
publisher repository's project knowledge.

## Services and troubleshooting

systemd runs every service. At each start, `agentdev-bootstrap.service` runs as root
before the Docker engine: it hands the container's environment to the other units,
prepares the home, workspace, and shared auth volume, and trusts an extra CA.
`docker.service` comes from the base image and requires the bootstrap.
`agentdev-created.service` runs the create phase once per container as `dev`.

- `agentdev-runtime health status` prints each unit's state and, for a failed one,
  the `journalctl` command that shows its log. The image healthcheck runs
  `agentdev-runtime health ready`.
- `systemctl status agentdev-bootstrap agentdev-created docker` shows the units;
  `journalctl -u <unit> -b` shows a unit's log.
- systemd restarts a failed engine; a failed bootstrap or create phase stays failed
  until the container restarts, and the start phase reports it.

Tools run as `dev`, with passwordless `sudo`. The devcontainer CLI changes its UID and
GID to the host user's.

| Path                     | Volume                                 | Holds                                                   |
| ------------------------ | -------------------------------------- | ------------------------------------------------------- |
| `/home/dev`              | `agentdev-home-<devcontainerId>`       | Configuration, sessions, uv cache, and project venvs    |
| `/var/lib/docker`        | `dind-var-lib-docker-<devcontainerId>` | The nested engine, including its image store            |
| `/var/lib/containerd`    | `dind-var-lib-containerd-<id>`         | The nested engine's containerd content                  |
| `/var/lib/agentdev/auth` | `agentdev-agents-auth-<uid>-<gid>`     | Claude Code logins shared by the host user's containers |

## Development environment

| Area        | Included tools and capabilities                                        |
| ----------- | ---------------------------------------------------------------------- |
| Python      | `uv`, system Python, and `pre-commit`                                  |
| JavaScript  | Bun                                                                    |
| Agents      | Claude Code and OpenCode                                               |
| Quality     | Ruff, ShellCheck, Zizmor, Prettier, Hadolint, Gitleaks, and Actionlint |
| GitHub      | Git, Git LFS, and `gh`                                                 |
| Containers  | Docker CE, Buildx, and Compose under systemd                           |
| Credentials | Shared agent authentication                                            |

Python commands run through `uv run`. Python environments, agent state, and pre-commit
environments persist across container rebuilds and remain isolated per worktree. Authentication is shared so opening another worktree does not
require signing in again.

The supplied devcontainer runs in privileged mode for nested Docker. Use it only with
trusted repositories and container contents.

## Pull-request automation

The optional `ai-responder.yml` workflow performs Claude-powered pull request reviews. It calls
the reusable workflow of `plume-works/quill-gha` at a pinned commit; the
[quill-gha README](https://github.com/plume-works/quill-gha#readme) describes how a repository
calls it.
It runs only on pull request events; no comment starts it. Its merge gate stays pending
while review runs and requires an accepted AI review.

Security gates prevent the responder from checking out or executing untrusted fork
code and restrict reviews to pull request events from actors with write access. Reviews use the
catalog commit that `plume-works/quill-gha` pins, so a change to a review skill reaches reviews
when Renovate moves that pin and then the pin in `ai-responder.yml`.
To request another review after new work lands, add the `request-ai-review` label; the
workflow removes it when the review finishes. While the `block-ai-reviews` label is on, no
review runs, requested ones included; removing it runs a waiting request.

Reviews and trusted-bot approvals post as the `plume-works-quill` GitHub App, the only
reviewer the merge gate accepts. Consumers must register and install a GitHub App and
create the `plume-works-review` environment holding the `CLAUDE_CODE_OAUTH_TOKEN`,
`QUILL_APP_CLIENT_ID`, and `QUILL_APP_PRIVATE_KEY` secrets, and create the
`request-ai-review` and `block-ai-reviews` labels before enabling the workflow.

Pull-request descriptions record only closed checks, each with its evidence,
under `Verification`; an open check goes to the user, never into the
description. Repository-specific additions belong in
`.github/pr-description-guidance.md`.

## Validation and quality

`validate_agent_files` 1.0.0 validates agents, skills, prompts, plugin manifests,
marketplace metadata, references, and plugin layout. Repository discovery respects
`.gitignore`, while explicitly named files remain directly validatable.
`--recommend` enables warning-level guidance and `--errors-only` suppresses it.

Pre-commit is the single lint and formatting gate: CI runs the same hooks in the
pinned devcontainer image, alongside the validator suites, knowledge-base gates,
and image builds.

## Build and contribute

Build the image from the repository root:

```bash
docker buildx build \
  -f docker/devcontainer/agentdev-devcontainer.Dockerfile \
  -t local/agentdev-devcontainer .
```

Install dependencies and run the primary repository checks:

```bash
uv sync --all-groups
uv run validate_agent_files --recommend . --require-marketplace claude
uv run pytest
```

The independently released validator must also pass outside the publisher project:

```bash
cd py_packages/validate_agent_files
uv run --isolated --extra dev pytest
```

The canonical plugin source is
[`.agents/plugins/agentdev/`](.agents/plugins/agentdev/). Repository
conventions live in [AGENTS.md](AGENTS.md).

## License

MIT — see [LICENSE](LICENSE).
