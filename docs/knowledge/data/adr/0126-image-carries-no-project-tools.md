---
type: adr
stage: proposed
supersedes:
- adr/0111-toolchain-declared-once-in-mise
- adr/0036-validator-built-from-build-context
- adr/0056-validate-agent-files-ships-on-its-own
---

# The checkout installs its own tools, and the image carries only the runtime

The `agentdev-devcontainer` image serves only this repository, so a tool baked
into it is a second copy that waits for an image build and a digest bump before
the checkout can use it. The maintainer decided that the image carries no tool
that the checkout declares. `mise.toml` still declares the tools that the
catalog runs, `mise.dev.toml` the binaries that the hooks run, and their
lockfiles the checksums. `scripts/install-toolchain` installs them wherever the
repository is checked out: in a Dev Container during the create and attach
phases, in a CI job as a step, and on a cloud session's host.
`validate_agent_files` stays a separately released package, whose tests use no
fixture of this repository, and it runs from the checkout with `uv run`. The one
program of this repository in the image is `agentdev-runtime`, because the root
bootstrap runs it at boot, before the checkout's uv exists.

## Considered Options

- Keep the tools in the image. Rejected by the maintainer: the image serves only
  this checkout, which already pins them.
- Put mise's shims on `PATH` instead of linking the binaries. Rejected: a shim
  finds a version only below a directory that declares one, and tests and
  catalog scripts run `uv` from other directories.
- Run `agentdev-runtime` from the checkout too. Rejected: the boot of the
  container would then depend on a mounted, working checkout.

## Consequences

- The first start of a home volume and each CI job that runs in the image
  download the tools. A Dev Container keeps them on its home volume, so a
  rebuild downloads only what changed.
- Every worktree in one container finds the tools of the opened checkout on
  `PATH`. The hooks still run each worktree's own versions, because
  [ADR-0114](0114-hooks-run-mise-tools-through-mise-exec.md) stays in force,
  without the image's shared installs.
- A new hook that runs a mise tool needs one pull request, not an image first.
- Renovate's mise manager bumps a version and runs `mise lock` in the same
  commit, so nobody refreshes a checksum by hand.
- A Linux host without mise gets the release that `scripts/install-toolchain`
  pins, checked against the digests that the script commits. When Renovate bumps
  that release, `scripts/renovate-post-upgrade.py` refreshes the digests, so its
  pull request shows them for review.
- The image and [ADR-0116](0116-image-serves-only-this-repository.md) stay: the
  Dev Container and the CI jobs share one operating system and one lifecycle.
