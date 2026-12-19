---
type: adr
stage: accepted
---

# Repository settings of the catalog live in `.agentdev.toml`

A repository that uses the catalog sets a per-repository behaviour of a skill in
`.agentdev.toml` at its root, under a table named after the skill, such as
`[pr-review.review-app]`. The script that needs a setting reads the file at the
top level of the git checkout it runs in; a checkout without the file or the
table keeps the default behaviour. The file holds references, never secrets. The
maintainer made this decision.

## Considered Options

- `.agentdev.yml`. Rejected: the Python standard library reads TOML through
  `tomllib` and has no YAML reader, so every script that reads the file would
  need a YAML dependency.
- A command-line option of each script, such as `--as-app`. Rejected: the agent
  must pass it on every call, and a call that omits it silently takes the
  default.
