---
type: adr
stage: accepted
---

# A release without a build reuses the tested main image

A `v*` tag push builds only when the image inputs changed since the last passing
`main` run, so a release cut on a commit that changed no image input has no
image of its own. That run then gives its version tags to the newest image built
from the tagged commit or a first-parent ancestor of it. Such an image passed
acceptance in its own run, and its inputs match the tagged tree. This is the one
exception to ADR-0055, which otherwise lets a run promote only the images it
built itself.

## Considered Options

- Force a build on every release tag. Rejected: the rebuild gets newer apt
  packages and upstream sources, so the release is not the image that `main`
  tested and users already run as `edge`.
