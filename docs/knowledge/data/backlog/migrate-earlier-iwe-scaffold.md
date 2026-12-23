---
type: task
description: Move a consumer workspace bootstrapped from the earlier iwe-bootstrap scaffold to the single-home layout — findings, guides, the archive, plain-text release pages, and no architecture type, released field, or data/log.md.
stage: pending
priority: medium
created: 2026-11-12
sources:
- resource: .agents/plugins/agentdev-iwe/skills/iwe-bootstrap/assets/
- resource: docs/knowledge/data/plans/20261112-knowledge-base-single-home.md
---

# Migrate a repository that consumed the earlier IWE scaffold

A repository that ran `/agentdev-iwe:iwe-bootstrap` before the single-home
layout holds `data/architecture/`, `data/log.md`, the `okf-log` schema,
`released` fields on done plans, release pages that link features, and closed
plans, bugs, tasks, and features listed in their hubs. The current scaffold and
the workflow rulebooks write the new layout, so once such a consumer updates the
catalog its graph is checked against rules it does not meet.

A consumer that already has the single-home layout can still have hubs. It needs
only the steps about hubs and about the `rev` of the hooks.

The work: give each consumer a migration path —

- copy the new `.iwe/` bindings and schemas: `finding`, `guide`, the archive
  globs, and no `okf-log`;
- remove the hubs (`data/plans.md`, `data/bugs.md`, …) with `iwe delete`, their
  `[schemas.hub]` binding, `.iwe/schemas/hub.yaml`,
  `docs/knowledge/schema/hubs.md`, and the `hub-order` hook entry, and list only
  the trackers in `data/index.md`;
- move the `rev` of the published hooks and the catalog in one change, because
  each `ship-records` accepts only the Ship reviews that its own catalog writes
  or an earlier one wrote;
- fold each architecture note into the owning spec's `## Rationale`, a finding,
  or a guide;
- move each closed document to `data/archive/<release>/<folder>/` by the release
  that took it, and drop `released`;
- replace each release-page link with its text, and delete `data/log.md`.

Before a hub is removed, its sections are compared with the `stage` and
`priority` of each member, and a mismatch is settled in the frontmatter. The
order of a list that is deliberate, and not the order of filing, is recorded as
`rank`.

The plan decides the form of the migration.
