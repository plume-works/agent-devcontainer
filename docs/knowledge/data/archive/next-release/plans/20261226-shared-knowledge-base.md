---
type: plan
description: Add a skill to agentdev-iwe that lists and shows the shared knowledge of the main repository that .agentdev.toml names.
created: 2026-12-26
release: internal
stage: done
completed: 2026-12-27
---

# Read a shared knowledge base from any repository

## Context

`plume-works/agent-main` holds the decisions and knowledge that several
repositories share, in an IWE knowledge base. An agent that works in one of
those repositories has no way to find them. The repository can be a standalone
clone, a worktree, or a checkout nested in `agent-main`, so a path on disk does
not lead to the shared documents.

## Approach

A new skill, `/agentdev-iwe:shared-knowledge-base`, has one bundled script,
`shared-knowledge-base`. A repository opts in with a table in `.agentdev.toml`
at its root
([ADR-0120](../../../adr/0120-repository-settings-of-the-catalog-live-in-agentdev-toml.md)):

```toml
[shared-knowledge-base]
repo = "plume-works/agent-main"
```

`repo` is a GitHub `<owner>/<name>` and the only setting. The script reads the
table from the top level of the git checkout it runs in. It clones the default
branch of `https://github.com/<owner>/<name>` with `--depth 1` into a system
temporary directory, with `GIT_TERMINAL_PROMPT=0`, reads `docs/knowledge/data/`
there, prints the answer, and deletes the clone
([ADR-0128](../../../adr/0128-shared-knowledge-is-read-from-one-main-repository.md)).
It parses the frontmatter with the plugin's `pyyaml` dependency and does not
need the `iwe` CLI.

The script has two commands:

- `list` prints `REPO` and `COMMIT`, then one section for each group, in this
  order: binding decisions (`adr/`, only `stage: accepted`), guides (`guides/`),
  findings (`findings/`), as-built records (`as-built/`), and the glossary
  (`glossary.md`). A group with no document prints `none`. Each document is one
  line: its ID, its H1, and its `description` when it has one.
- `show <id>` prints `REPO` and `COMMIT`, then the full text of one document
  that `list` prints.

An ID is the path of the document below `docs/knowledge/data/`, without `.md`,
such as `guides/record-a-shared-decision`. Plans, bugs, backlog tasks, someday
ideas, releases, the archive, and ADRs at another stage are never listed or
shown.

A document that cannot be read, that is not UTF-8 text, or whose frontmatter is
not a YAML mapping, is unreadable. The script leaves it out, names it on stderr,
and answers from the other documents with the result that they give.

| RESULT               | Exit | Meaning                                                                                                        |
| -------------------- | ---- | -------------------------------------------------------------------------------------------------------------- |
| `SUCCESS`            | `0`  | The answer was printed                                                                                         |
| `NOT_CONFIGURED`     | `3`  | The checkout has no `.agentdev.toml`, or the file has no `[shared-knowledge-base]` table                       |
| `FETCH_FAILED`       | `4`  | The main repository could not be cloned                                                                        |
| `DOCUMENT_NOT_FOUND` | `5`  | `show`: `list` prints no document with this ID                                                                 |
| `PREFLIGHT_ERROR`    | `2`  | Bad usage, not a git repository, an invalid file or table, or a main repository without `docs/knowledge/data/` |

An agent can load the skill on its own. The skill tells it to treat accepted
decisions as binding unless its repository records an explicit exception, and
the other groups as background.

Assumptions: the script reads only repositories on GitHub, over HTTPS, with the
Git credentials that the machine already has. A run that a signal ends can leave
its temporary clone behind.

## Implementation Steps

### Task 1: Read the setting of the repository

**Files:** Create:
`.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/agent-code/shared-knowledge-base`,
`.agents/plugins/agentdev-iwe/tests/shared_knowledge_base_fixtures.py`,
`.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_config.py`

The fixtures build a main repository in the scratch directory and send
`https://github.com/` to it with `url.<base>.insteadOf`, set through the
`GIT_CONFIG_COUNT` environment variables of the script under test.

- [x] `test_unconfigured_checkout_is_reported` passes, with one case for no
  `.agentdev.toml` and one for a file without the table.
- [x] `test_invalid_table_is_a_preflight_error` passes, with one case for each
  of: TOML that does not parse, `shared-knowledge-base` that is not a table, a
  table without `repo`, a `repo` that is not a string, and a `repo` that is not
  `<owner>/<name>`.

### Task 2: List the shared documents

**Files:** Modify:
`.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/agent-code/shared-knowledge-base`;
Create: `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py`

- [x] `test_list_groups_documents_with_decisions_first` passes.
- [x] `test_list_prints_none_for_an_empty_group` passes.
- [x] `test_list_leaves_out_decisions_that_are_not_accepted` passes.
- [x] `test_list_leaves_out_work_items` passes, with one case for each of: a
  plan, a bug, a backlog task, a someday idea, a release, and an archived ADR at
  `stage: accepted`.
- [x] `test_list_reads_the_latest_commit` passes: a decision committed to the
  main repository between two runs is in the second list.
- [x] `test_list_deletes_its_clone` passes.
- [x] `test_unreachable_main_repository_is_fetch_failed` passes.
- [x] `test_main_repository_without_knowledge_base_is_a_preflight_error` passes.
- [x] `test_list_names_an_unreadable_document` passes, with one case for each
  of: text that is not UTF-8, frontmatter that is not YAML, and frontmatter that
  is not a mapping.

### Task 3: Show one shared document

**Files:** Modify:
`.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/agent-code/shared-knowledge-base`;
Create: `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_show.py`

- [x] `test_show_prints_the_full_document` passes.
- [x] `test_show_refuses_an_id_that_list_does_not_print` passes, with one case
  for each of: an unknown ID, an ADR at `stage: proposed`, a plan, and an ID
  that climbs out of `docs/knowledge/data/` with `..`.
- [x] `test_show_prints_a_document_beside_an_unreadable_one` passes.

### Task 4: Write the skill

**Files:** Create:
`.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/SKILL.md`

- [x] The `description` says to use the skill before a design, tooling, or
  configuration decision, and the frontmatter has no `disable-model-invocation`.
- [x] The workflow runs `list`, then `show` for each document that applies to
  the decision at hand.
- [x] The skill says that an accepted shared decision takes precedence over a
  decision of the repository unless the repository records an explicit
  exception, and that the other groups are background.
- [x] The result table has each row of the table in `## Approach` and the shared
  `SCRIPT_FAILURE` and `SIGNAL_*` results. `NOT_CONFIGURED` continues without
  shared knowledge. `FETCH_FAILED` tells the user that the shared decisions
  could not be read, and never reports that none exist.
- [x] The skill says to tell the user the ID of each document that the script
  names as unreadable, and that an unreadable ADR can be a binding decision.

### Task 5: Document the setting

**Files:** Modify: `.agents/plugins/agentdev-iwe/README.md`

- [x] A section `## Sharing a knowledge base between repositories` names the
  skill, says that the table binds the repository to the accepted decisions of
  the main repository, and shows this block:

  ```toml
  [shared-knowledge-base]
  repo = "plume-works/agent-main"
  ```

- [x] `## Requirements` says that `shared-knowledge-base` does not need the
  `iwe` CLI.

### Task 6: Observe an agent use the skill

**Closed by:** an operator session in a git checkout whose `.agentdev.toml`
names `plume-works/agent-main`, with this version of `agentdev-iwe` enabled,
asked how to record a decision that several repositories share, without the name
of the skill.

- [x] The session loads `/agentdev-iwe:shared-knowledge-base`.
- [x] The session answers from the guide `guides/record-a-shared-decision`.

## Acceptance

### Scenario: An agent lists the shared knowledge

- **WHEN** `list` runs in a checkout whose table names a main repository that
  has accepted decisions, guides, findings, as-built records, and a glossary
- **THEN** it prints each document with its ID and title, the accepted decisions
  first under a heading that calls them binding, and exits 0 with
  `RESULT=SUCCESS`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_list_groups_documents_with_decisions_first`

### Scenario: A group without documents is named as empty

- **WHEN** the main repository has no document in a group
- **THEN** `list` prints `none` under the heading of that group
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_list_prints_none_for_an_empty_group`

### Scenario: A decision that is not in force is not listed

- **WHEN** an ADR of the main repository has a `stage` other than `accepted`
- **THEN** `list` does not print it
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_list_leaves_out_decisions_that_are_not_accepted`

### Scenario: Work in progress of the main repository is not listed

- **WHEN** the main repository has plans, bugs, backlog tasks, someday ideas,
  releases, or archived documents
- **THEN** `list` prints none of them
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_list_leaves_out_work_items`

### Scenario: A new shared decision is visible at the next lookup

- **WHEN** a decision reaches the default branch of the main repository after an
  earlier lookup
- **THEN** the next `list` prints it, with no action in the repository of the
  caller
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_list_reads_the_latest_commit`

### Scenario: A lookup leaves no clone

- **WHEN** a run ends without a signal
- **THEN** its temporary clone is deleted
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_list_deletes_its_clone`

### Scenario: An agent reads one shared document

- **WHEN** `show` runs with an ID that `list` prints
- **THEN** it prints the full text of that document and exits 0 with
  `RESULT=SUCCESS`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_show.py@test_show_prints_the_full_document`

### Scenario: An ID outside the list is refused

- **WHEN** `show` runs with an ID that `list` does not print
- **THEN** it prints no document and exits 5 with `RESULT=DOCUMENT_NOT_FOUND`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_show.py@test_show_refuses_an_id_that_list_does_not_print`

### Scenario: A repository that did not opt in is unaffected

- **WHEN** the checkout has no `.agentdev.toml`, or the file has no
  `[shared-knowledge-base]` table
- **THEN** the script clones nothing and exits 3 with `RESULT=NOT_CONFIGURED`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_config.py@test_unconfigured_checkout_is_reported`

### Scenario: An invalid setting stops the lookup

- **WHEN** `.agentdev.toml` does not parse, or its table has no `repo` of the
  form `<owner>/<name>`
- **THEN** the script clones nothing, names the problem on stderr, and exits 2
  with `RESULT=PREFLIGHT_ERROR`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_config.py@test_invalid_table_is_a_preflight_error`

### Scenario: A main repository that cannot be read is not an empty one

- **WHEN** the clone fails
- **THEN** the script prints no document list, keeps the error of Git on stderr,
  and exits 4 with `RESULT=FETCH_FAILED`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_unreachable_main_repository_is_fetch_failed`

### Scenario: A main repository without a knowledge base stops the lookup

- **WHEN** the main repository has no `docs/knowledge/data/`
- **THEN** the script names the repository on stderr and exits 2 with
  `RESULT=PREFLIGHT_ERROR`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_main_repository_without_knowledge_base_is_a_preflight_error`

### Scenario: An unreadable document does not stop the lookup

- **WHEN** a document of a listed group cannot be read, is not UTF-8 text, or
  its frontmatter is not a YAML mapping
- **THEN** `list` prints the other documents, names the ID of the unreadable one
  on stderr, and exits 0 with `RESULT=SUCCESS`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py@test_list_names_an_unreadable_document`

### Scenario: An agent reads a document beside an unreadable one

- **WHEN** `show` runs with an ID that `list` prints, and another document is
  unreadable
- **THEN** it prints the full text of the document and exits 0 with
  `RESULT=SUCCESS`
- **Test:**
  `.agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_show.py@test_show_prints_a_document_beside_an_unreadable_one`

### Scenario: The agent applies a shared decision

- **WHEN** an accepted shared decision and a decision of the repository disagree
- **THEN** the skill tells the agent to follow the shared decision, unless the
  repository records an explicit exception
- **Checked at ship:**
  `.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/SKILL.md`

### Scenario: The agent reports a failed lookup

- **WHEN** the script ends with `RESULT=FETCH_FAILED`
- **THEN** the skill tells the agent to tell the user that the shared decisions
  could not be read, and never to report that none exist
- **Checked at ship:**
  `.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/SKILL.md`

### Scenario: The agent continues in a repository that did not opt in

- **WHEN** the script ends with `RESULT=NOT_CONFIGURED`
- **THEN** the skill tells the agent to continue without shared knowledge
- **Checked at ship:**
  `.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/SKILL.md`

### Scenario: The agent reports an unreadable document

- **WHEN** the script names a document as unreadable
- **THEN** the skill tells the agent to tell the user its ID, and that an
  unreadable ADR can be a binding decision
- **Checked at ship:**
  `.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/SKILL.md`

## ADRs

- [ADR-0128: Shared knowledge is read from one main repository on each
  lookup](../../../adr/0128-shared-knowledge-is-read-from-one-main-repository.md)

## Verification

- `uv run pytest .agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_config.py .agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_list.py .agents/plugins/agentdev-iwe/tests/test_shared_knowledge_base_show.py`
  passes.
- `uv run validate_agent_files --recommend . --require-marketplace claude`
  passes.
- `.agents/plugins/agentdev-iwe/skills/shared-knowledge-base/agent-code/shared-knowledge-base --help`
  lists each result of the table in `## Approach` with its exit code.

## Out of scope

- The rollout: the table, the enabled plugin, and an `AGENTS.md` line in each
  repository that shares the knowledge base, and the scope wording of
  `plume-works/agent-main`.
- Writing to the shared knowledge base from another repository.
- Search in the shared documents.
- A main repository outside GitHub, or a knowledge base at another path.

## Key references

- `.agents/plugins/agentdev/skills/pr-review/agent-code/post-review@review_app`
  — the existing reader of an `.agentdev.toml` table.
- `.agents/plugins/agentdev-iwe/skills/iwe-branch-name/agent-code/iwe-branch-name`
  — a script of this plugin with two or more commands that follows the result
  contract.
- `py_packages/agentdev_lib/agentdev_lib/skill_common.py@run_tool` — runs a
  command without raising.
- `py_packages/agentdev_lib/agentdev_lib/skill_common.py@require_git_repo` —
  returns the top level of the checkout.
- `py_packages/agentdev_lib/agentdev_lib/result_codes.py@run` — prints the
  `RESULT` line.
- `.agents/plugins/agentdev-iwe/tests/iwe_git_fixtures.py@outcome` — the exit
  code and `RESULT` pair that the tests assert.
- `.agents/plugins/agentdev-iwe/tests/conftest.py@plugin_tmp_path` — the scratch
  directory of a test.
- `.agents/plugins/agentdev-iwe/pyproject.toml#project.dependencies` — has
  `pyyaml`.
- `.agents/plugins/agentdev-iwe/README.md#requirements` — the section that Task
  5 edits.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-27.

- [x] Verify found no CRITICAL problem — correct: Ready to ship:
  `data/plans/20261226-shared-knowledge-base`
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  `data/adr/0128-shared-knowledge-is-read-from-one-main-repository`
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — not applicable: the plan superseded no ADR
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-27
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive — correct:
  `data/archive/next-release/plans/20261226-shared-knowledge-base`
