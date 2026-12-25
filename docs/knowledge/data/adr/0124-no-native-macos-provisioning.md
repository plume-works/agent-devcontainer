---
type: adr
stage: accepted
---

# The catalog is not provisioned natively on macOS

Nobody runs the catalog on a Mac outside the devcontainer, and proving a native
bootstrap needs a macOS runner that a required check then waits for. The
maintainer decided that the repository ships no macOS bootstrap and runs no
macOS CI job. This removes the macOS host from
[ADR-0111](../archive/next-release/adr/0111-toolchain-declared-once-in-mise.md),
whose decision stays in force for the devcontainer image and for a cloud
session's host.
