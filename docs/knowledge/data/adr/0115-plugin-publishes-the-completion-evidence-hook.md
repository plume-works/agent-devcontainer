---
type: adr
stage: proposed
---

# The plugin publishes the completion evidence hook as a pre-commit hook

The `agentdev-iwe` plugin ships the rule that a commit which ticks a plan task
carries a completion evidence block, so a consuming repository needs the check
that enforces the rule. The completion evidence script is part of the plugin,
and this repository publishes it as a pre-commit hook. A consuming repository
names this repository and one of its commits in its pre-commit configuration.
pre-commit clones that commit and runs the script from the clone. A git hook
runs under Git, not under an agent, so it cannot name a file in the plugin cache
of a harness. This repository runs the same script through a local hook.

## Considered Options

- The plugin ships the script, and nothing connects it to the hooks of a
  consuming repository. Rejected: the path of the plugin cache has a version, is
  different for each harness, and does not exist for a person who commits
  without a harness.
- `/agentdev-iwe:iwe-bootstrap` copies the script into the consuming repository.
  Rejected: each consuming repository then has a copy that no update reaches.

## Consequences

- A consuming repository has two pins: the plugin follows the default branch of
  this repository, and the hook is at the commit that the pre-commit
  configuration names.
- The hook needs `uv` on `PATH`. Its first run builds the environment of the
  script in the pre-commit cache, and needs the network.
- This repository does not use its own published hook list, so only a consuming
  repository and the test of the published hook run it.
