---
type: adr
stage: proposed
supersedes:
- adr/0009-graph-layout-avoids-merge-conflicts
---

# The graph has no hubs, and a query lists the documents of a type

Parallel pull requests each write project state into the graph, so a spot that
many pull requests edit turns parallel work into merge conflicts. A state change
therefore edits only the work item's own file, and the build order is a `rank`
query rather than a file. A hub, a hand-kept list of the live documents of one
type, repeats what the folder and the frontmatter already hold, and each
document that opens or closes edits it. Agents can find documents with
`iwe find` or a folder listing, and the repository owner does not browse the
hubs. So the graph has no hubs: the folder and the `type` field are the only
record of membership.

## Considered Options

- Keep hubs as flat lists sorted by key. Rejected: they give a browsable list
  that is seldom read, and they cost an edit for each document, a check of the
  order, and conflicts between members that sort next to each other.
- Generate hubs from frontmatter. Rejected: it adds a generator to maintain for
  a list that a query already gives.
- A merge driver, or a merge queue. Rejected: GitHub ignores the merge drivers
  of `.gitattributes`, and a queue cannot enqueue a pull request that conflicts.
- A roadmap file or `after:` dependencies as the build order. Rejected: work
  ships from the head of the sequence, so parallel ships edit adjacent lines,
  and dependencies leave independent work without an order.

## Consequences

- Ranks step by 100, and an inserted item takes the midpoint of its neighbours,
  so an insertion edits no other item. Only a reorder pull request renumbers.
- Most live documents have no incoming link, so the orphan count of `iwe stats`
  says nothing about the health of the graph.
- `data/index.md` lists only the trackers, so filing a document never edits it.
