---
type: adr
stage: accepted
---

# Pre-commit hooks run their mise tools through mise exec

[ADR-0111](../archive/next-release/adr/0111-toolchain-declared-once-in-mise.md)
links each mise tool into a directory on `PATH`, so a hook that names the bare
tool runs whatever copy that `PATH` finds first. The maintainer decided that
every pre-commit hook whose tool mise installs, uv and Bun included, runs it
through `mise -E dev exec --locked --`. A hook then runs the version `mise.toml`
and `mise.dev.toml` pin wherever it runs, and `--locked` installs a missing tool
only from the lockfiles' URLs, so a hook run never rewrites a lockfile.

## Considered Options

- Run each tool from `PATH`. Rejected: a stale or foreign copy on `PATH` runs
  silently, and a host where the tool is not linked fails the hook.

## Consequences

- The devcontainer image names `/opt/mise/installs`, where it installs the
  toolchain, in `MISE_SHARED_INSTALL_DIRS`. `mise exec` resolves the image's own
  installs from there, so the candidate-image pre-commit job tests them, and
  installs a pinned version the image lacks under the user's writable data
  directory, because the user cannot write `/opt/mise`.
- mise reads only trusted configuration. The devcontainer, a cloud session, CI's
  pre-commit jobs, and Renovate's post-upgrade task each trust the checkout with
  `MISE_TRUSTED_CONFIG_PATHS`; any other host trusts it once with `mise trust`.
  The devcontainer trusts `/workspaces`, the parent of its checkout and of the
  sibling worktrees `git-new-branch` creates.
