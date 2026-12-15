---
type: adr
stage: accepted
supersedes:
- adr/0083-anchors-not-line-numbers
---

# Live text names places by anchors; archived records keep their line numbers

The maintainer does not permit a line number in committed text outside
`docs/knowledge/data/archive/`. An anchor stays correct until its target is
renamed or removed, and then it stops resolving rather than silently pointing
elsewhere, so it carries no date stamp. A finished record in the archive keeps
the line numbers it was written with: a consuming repository archives records
written before the rule, and removing a number loses what the record said, while
converting it to an anchor states something the record never verified, or is
impossible when the file is gone. The `check-anchors` hook runs on each commit
with no path filter, because a code rename anywhere can break a live anchor. A
live anchor is an anchor that the check resolves: in the `## Key references` of
an active plan, in an open bug or task, in an as-built document, or in a guide.

## Considered Options

- Line numbers with a date. Rejected: the date tells the reader how much to
  trust the number, but it does not keep the number correct.
- Anchors planted in the target files, such as `<a id>` or `anchor:` comments.
  Rejected: each reference would edit the file that it points at, while a symbol
  or a heading already identifies the place.
- A per-file exemption from the line-number check in the ignore list of
  `check-anchors`. Rejected: an adopting repository would list every archived
  record that predates the rule, and the archive scope is the same exemption
  with no list to keep.

## Consequences

- Agents that read an archived record can copy a line number from it; the check
  still rejects one in any document outside the archive.
- The check resolves only live anchors. The tasks of a plan name code that does
  not exist yet, and a closed document can name code that a later change
  removed.
- Only the catalog instructions control the anchors in chat reports, code
  comments, and pull request bodies.
