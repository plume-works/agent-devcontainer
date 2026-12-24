---
type: plan
stage: done
created: 2026-12-23
completed: 2026-12-23
release: internal
description: Remove the nine hub documents, their schema, the hub-order check, and every instruction that maintains them, from this repository's graph and from the agentdev-iwe catalog.
sources:
- resource: docs/knowledge/schema/hubs.md
- resource: .agents/plugins/agentdev-iwe/bin/hub-order
- resource: docs/knowledge/data/adr/0009-graph-layout-avoids-merge-conflicts.md
---

# Remove the hubs from the knowledge graph

## Context

Each document type has a hub, a hand-kept list of its live documents.
`docs/knowledge/AGENTS.md#conventions` already tells agents to select documents
by `type` and frontmatter, and the only catalog step that reads a hub for its
content is the release cut of `iwe-shipper`, for which `data/releases/` gives
the same pages. Agents mostly touch hubs to maintain them, and the repository
owner does not browse them. The hubs hold no state of their own: membership
follows from the folder, and state from the frontmatter of each document.

## Approach

Delete the hubs and everything that defines, checks, or maintains them, in this
repository and in the scaffold that `/agentdev-iwe:iwe-bootstrap` installs.
`.iwe` and the files that this plan edits in `docs/knowledge/` outside `data/`
are links into that scaffold, so one edit changes both. `data/index.md` keeps
only the trackers. `iwe find --filter '{type: <type>}'` and the folder listing
replace a hub.

The `hub-order` check goes first, because it reads `[schemas.hub]` and fails
without it. `ship-records` keeps the current Ship review structure as an earlier
one, so each archived plan stays valid. `/agentdev-iwe:iwe-weekly` and the audit
mode of `iwe-verifier` stop reading the orphan count, which has no meaning in a
graph without hubs.

## Implementation Steps

### Task 1: Remove the `hub-order` check

**Files:** Delete: `.agents/plugins/agentdev-iwe/bin/hub-order`,
`.agents/plugins/agentdev-iwe/tests/test_hub_order.py`; Modify:
`.pre-commit-hooks.yaml`, `.pre-commit-config.yaml`,
`.github/workflows/validate-knowledge-base.yml`,
`.agents/plugins/agentdev-iwe/README.md`,
`.agents/plugins/agentdev-iwe/tests/test_published_hook.py`

- [x] The script and its test file are gone, and no hook, workflow step, README
  passage, or test fixture names `hub-order`.
- [x] `test_published_hook.py` passes with the `hub-order` entry, `HUB_CONFIG`,
  and `HUB` removed.

### Task 2: Remove the hubs from the scaffold

**Files:** Delete: `.iwe/schemas/hub.yaml`, and `adr.md`, `as-built.md`,
`backlog.md`, `bugs.md`, `findings.md`, `guides.md`, `plans.md`, `releases.md`,
and `someday.md` in
`.agents/plugins/agentdev-iwe/skills/iwe-bootstrap/assets/docs/knowledge/data/`;
Modify: `.iwe/config.toml`, `data/index.md` of the scaffold,
`.agents/plugins/agentdev-iwe/skills/iwe-bootstrap/references/scaffold.md`,
`.agents/plugins/agentdev-iwe/tests/test_iwe_bootstrap.py`

- [x] `test_installed_graph_has_the_single_home_layout` asserts that an
  installed workspace binds no `hub` schema and that its `data/` holds only
  `glossary.md`, `index.md`, and `product.md` as files.
- [x] That test fails before the removal.
- [x] The nine hubs, `hub.yaml`, the `[schemas.hub]` binding, and the comments
  about hubs in `config.toml` are gone.
- [x] The index of the scaffold lists only the product document and the
  glossary, with no empty section.
- [x] `scaffold.md` describes trackers and no hubs.
- [x] `test_iwe_bootstrap.py` and `test_iwe_seed.py` pass.

### Task 3: Remove the hubs from this repository's graph

**Files:** Delete: `adr.md`, `as-built.md`, `backlog.md`, `bugs.md`,
`findings.md`, `guides.md`, `plans.md`, `releases.md`, and `someday.md` in
`docs/knowledge/data/`; Modify: `docs/knowledge/data/index.md`,
`docs/knowledge/data/glossary.md`,
`docs/knowledge/data/plans/20261122-switch-agentdev-review-to-quill.md`

- [x] `iwe delete` removed the nine hubs.
- [x] `data/index.md` lists only the product document and the glossary, with no
  empty section and no leftover text of a removed link.
- [x] The glossary has no **Hub** entry.
- [x] Task 8 of the plan `20261122-switch-agentdev-review-to-quill`, when that
  plan is still active, does not name `docs/knowledge/data/backlog.md`.
- [x] `iwe schema validate` passes.

### Task 4: Remove hubs from the knowledge base instructions

**Files:** Delete: `docs/knowledge/schema/hubs.md` and its target in the
scaffold; Modify: `docs/knowledge/AGENTS.md`, `docs/knowledge/SCHEMA.md`,
`docs/knowledge/README.md`, and `adrs.md`, `archive.md`, `as-built.md`,
`backlog-tasks.md`, `bugs.md`, `fields-every-type-carries.md`, `findings.md`,
`guides.md`, `index-file.md`, `plans.md`, `releases.md`, and `someday-ideas.md`
in `docs/knowledge/schema/`

- [x] No type document has a `Hub:` line.
- [x] `schema/archive.md` moves a closed document with no hub step.
- [x] `schema/index-file.md` says that the index lists the trackers and changes
  only when a tracker is added or removed.
- [x] `docs/knowledge/AGENTS.md` files a document with no hub step.
- [x] The cheatsheet of `docs/knowledge/AGENTS.md` has no command on a hub key.
- [x] `SCHEMA.md`, `README.md`, and `schema/fields-every-type-carries.md` name
  no hub.

### Task 5: Drop the hub condition from the Ship review

**Files:** Modify: `.agents/plugins/agentdev-iwe/bin/ship-records`,
`.agents/plugins/agentdev-iwe/tests/test_ship_records.py`,
`.agents/plugins/agentdev-iwe/agents/iwe-ship-reviewer.agent.md`

- [x] The last item of the current structure reads "The plan and every bug that
  it completed are in the archive" in the script, the rulebook, and the test
  text.
- [x] The structure that ends with "and no hub links them" is one of
  `EARLIER_STRUCTURES` in the script.
- [x] The rulebook describes that structure as an earlier one.
- [x] `test_hub_ship_review_passes` checks a review in that earlier structure
  and passes.
- [x] The Superseded ADRs and Archive checks of the rulebook have no hub
  condition.
- [x] `ship-records` passes on every document under
  `docs/knowledge/data/archive/`.

### Task 6: Remove the hub steps from the skills and agents

**Files:** Modify: `iwe-planner.agent.md`, `iwe-implementer.agent.md`,
`iwe-shipper.agent.md`, and `iwe-verifier.agent.md` in
`.agents/plugins/agentdev-iwe/agents/`; `iwe-capture/SKILL.md`,
`iwe-explore/SKILL.md`, and `iwe-setup/SKILL.md` in
`.agents/plugins/agentdev-iwe/skills/`

- [x] Plan, Capture, Explore, Setup, and Implement file a document with no link
  step.
- [x] Ship and its cancel operation archive a document with no link removal.
- [x] The release cut reads `data/releases/` and writes no link to the page.
- [x] The promotion of a someday idea in `iwe-capture` is a rename and a
  frontmatter change, with no link edit.

### Task 7: Stop reading the orphan count

**Files:** Modify: `.agents/plugins/agentdev-iwe/skills/iwe-weekly/SKILL.md`,
`.agents/plugins/agentdev-iwe/agents/iwe-verifier.agent.md`

- [x] `iwe-weekly` and the audit mode of `iwe-verifier` take dangling links from
  `iwe stats` and ignore its orphans.

### Task 8: Update the migration task for consumers

**Files:** Modify: `docs/knowledge/data/backlog/migrate-earlier-iwe-scaffold.md`

- [x] The task tells a consumer to remove its hubs, their binding, and the
  `hub-order` hook, in place of adding the findings and guides hubs.
- [x] The task says to compare each hub section with the frontmatter of its
  members first, and to record an order that is deliberate as `rank`.
- [x] The task covers a consumer that has the current layout with hubs, not only
  the earlier scaffold.

## Acceptance

### Scenario: A new workspace has no hubs

- **WHEN** `/agentdev-iwe:iwe-bootstrap` installs a workspace
- **THEN** `.iwe/config.toml` binds no `hub` schema, and `data/` holds no list
  of the documents of a type
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_iwe_bootstrap.py@test_installed_graph_has_the_single_home_layout`

### Scenario: The `hub-order` hook is no longer published

- **WHEN** a repository moves its `rev` of this repository to a commit with this
  change and still lists the `hub-order` hook
- **THEN** pre-commit reports that the hook does not exist, until the repository
  removes the entry
- **Checked at ship:** `.pre-commit-hooks.yaml`

### Scenario: A Ship review does not mention hubs

- **WHEN** a Ship review ends with the item "The plan and every bug that it
  completed are in the archive"
- **THEN** `ship-records` accepts it; a repository that pins `ship-records` at
  an earlier `rev` rejects it until it moves the `rev`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_ship_records.py@test_well_formed_ship_review_passes`

### Scenario: An earlier Ship review stays valid

- **WHEN** an archived plan has a Ship review whose last item ends with "and no
  hub links them"
- **THEN** `ship-records` accepts it
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_ship_records.py@test_hub_ship_review_passes`

### Scenario: Filing a document edits no list

- **WHEN** Capture files a bug or a backlog task
- **THEN** it writes that document and adds no link to it in a different
  document
- **Checked at ship:**
  `.agents/plugins/agentdev-iwe/skills/iwe-capture/SKILL.md`

### Scenario: The weekly digest does not report orphans

- **WHEN** `/agentdev-iwe:iwe-weekly` reports the health of the graph
- **THEN** it reports schema violations and dangling links, and no orphans
- **Checked at ship:** `.agents/plugins/agentdev-iwe/skills/iwe-weekly/SKILL.md`

## ADRs

[The graph has no hubs, and a query lists the documents of a
type](../../../adr/0125-graph-has-no-hubs.md)

## Verification

- `uv run pytest .agents/plugins/agentdev-iwe/tests/test_published_hook.py .agents/plugins/agentdev-iwe/tests/test_iwe_bootstrap.py .agents/plugins/agentdev-iwe/tests/test_iwe_seed.py .agents/plugins/agentdev-iwe/tests/test_ship_records.py`
  passes.

- `iwe normalize` changes no file, and `iwe schema validate` exits 0.

- `find docs/knowledge/data -name '*.md' -print0 | xargs -0 .agents/plugins/agentdev-iwe/bin/ship-records`
  exits 0.

- `.agents/plugins/agentdev-iwe/bin/check-anchors` exits 0.

- This search finds only the earlier Ship review structures in
  `iwe-ship-reviewer.agent.md`:

  ``` bash
  A=.agents/plugins/agentdev-iwe
  K=docs/knowledge
  grep -niE 'hub-order|\bhubs?\b' .iwe/config.toml \
    .pre-commit-config.yaml .pre-commit-hooks.yaml \
    .github/workflows/validate-knowledge-base.yml \
    $K/{AGENTS,SCHEMA,README}.md $K/data/{index,glossary}.md \
    $K/schema/{adrs,archive,as-built,backlog-tasks,bugs}.md \
    $K/schema/{fields-every-type-carries,findings,guides}.md \
    $K/schema/{index-file,plans,releases,someday-ideas}.md \
    $A/README.md $A/skills/iwe-bootstrap/references/scaffold.md \
    $A/skills/iwe-bootstrap/assets/docs/knowledge/data/index.md \
    $A/skills/iwe-{capture,explore,setup,weekly}/SKILL.md \
    $A/agents/iwe-{planner,implementer,shipper}.agent.md \
    $A/agents/iwe-{verifier,ship-reviewer}.agent.md
  ```

## Out of scope

- The graphs of other repositories. Each one removes its own hubs when it takes
  the new catalog, as [Migrate a repository that consumed the earlier IWE
  scaffold](../../../backlog/migrate-earlier-iwe-scaffold.md) describes.
- Archived documents, release pages, and findings that mention hubs.
- Any replacement for the hubs: no generated list and no new command.

## Key references

- `.agents/plugins/agentdev-iwe/bin/ship-records@check_plan` — accepts a review
  that matches the current structure or an earlier one.
- `.agents/plugins/agentdev-iwe/skills/iwe-bootstrap/agent-code/bootstrap-iwe@required_files`
  — takes the files that a workspace needs from the scaffold, so it needs no
  edit.
- `.agents/plugins/agentdev-iwe/tests/test_published_hook.py@test_published_graph_hook_refuses_a_broken_graph`
  — runs each hook in `GRAPH_HOOKS`, which has the `hub-order` entry.
- `docs/knowledge/schema/archive.md#archive` — the procedure that closes a
  document.
- `docs/knowledge/AGENTS.md#conventions` — selects documents by `type`, not by
  hub.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-23.

- [x] Verify found no CRITICAL problem — correct: Ready to ship, zero CRITICAL,
  at commit `c313cf03fce6c3ddd543800e276be8365f8b5786`
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  `data/adr/0125-graph-has-no-hubs`
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — correct:
  `data/archive/next-release/adr/0009-graph-layout-avoids-merge-conflicts`
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-23
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct: `data/archive/next-release/plans/20261223-remove-hubs`
