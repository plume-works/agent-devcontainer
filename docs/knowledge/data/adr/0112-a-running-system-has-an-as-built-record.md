---
type: adr
stage: accepted
---

# A running system has an as-built record

The architecture notes mixed decisions, behaviour, findings, and procedures, and
nothing kept them current, so [the single-home
plan](../archive/next-release/plans/20261112-knowledge-base-single-home.md)
retired the type. That left no home for the state of a running system that no
tracked file gives: configuration that was made by hand, or that a device or an
external account holds. An as-built record holds that state, and
`docs/knowledge/schema/as-built.md` admits a statement only when it is true of
the running system today, no tracked file states it, and it is not a choice
between alternatives. Each fact outside the repository ends with where to read
it on the system, so a reader can compare the record with the system. This is
the decision of the maintainer.

## Considered Options

- The architecture type again. Rejected: its definition admitted decisions and
  their rejected alternatives, so a note and an ADR stated the same thing.
- The state in ADRs. Rejected: nobody edits an accepted ADR, and the state of a
  system changes without a new decision.
- No document, and the reader asks the running system. Rejected: a constraint
  and a failure effect are not readable from the system, and a reader does not
  know which hand-made state to look for.

## Consequences

- A change that someone makes by hand, outside a session, leaves the record
  incorrect until a reader runs its `Read:`.
- A plan has a task for each record that its work makes incorrect, so Verify
  checks the edit like any other task.
- A repository whose tracked files define each of its systems has an empty
  `data/as-built.md`.
