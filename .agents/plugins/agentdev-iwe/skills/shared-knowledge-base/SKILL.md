---
name: shared-knowledge-base
description: "Read the decisions and knowledge that this repository shares with other repositories from the main repository that .agentdev.toml names. Use before a design, tooling, or configuration decision, when asked what the shared or organization-wide rules are, or when asked how to record a decision that several repositories share. Covers accepted shared ADRs, guides, findings, as-built records, and the glossary. Read-only. This repository's own knowledge base is read with iwe, not with this skill. Keywords: shared decision, shared knowledge, main repository, cross-repository ADR, organization convention."
allowed-tools: Bash(${CLAUDE_SKILL_DIR}/agent-code/*)
---

# Read the Shared Knowledge Base

A repository opts in with a `[shared-knowledge-base]` table in `.agentdev.toml`
at its root. `repo` names the main repository on GitHub:

```toml
[shared-knowledge-base]
repo = "<owner>/<name>"
```

## Bundled Script

Use [shared-knowledge-base](agent-code/shared-knowledge-base); run it inside
the git checkout. Each run reads the latest commit of the main repository.

- `list` prints the ID, title, and description of each shared document, under
  one heading for each group. A group without documents prints `none`.
- `show <id>` prints the full text of one document that `list` prints.

The last line of stdout is always `RESULT=<NAME>`; match on that name.

## Workflow

1. Run `list`:

   ```bash
   agent-code/shared-knowledge-base list
   ```

   When stderr names an unreadable document, tell the user its ID. When the
   document is an ADR, also say that it can be a binding decision.

2. Pick each document that applies to the decision or the question at hand. When
   none applies, say so and continue.
3. Run `show <id>` for each document picked, and read it in full before acting:

   ```bash
   agent-code/shared-knowledge-base show <id>
   ```

4. Apply what the documents say:
   - **Binding decisions** take precedence over a decision of this repository,
     unless this repository records an explicit exception. When a shared
     decision and this repository disagree with no recorded exception, follow
     the shared decision and tell the user about the disagreement.
   - **Guides, findings, as-built records, and the glossary** are background.
5. Name the ID of each shared document that shaped the answer.

## Handle the Result

| RESULT               | Exit                | Meaning                                                                                                        | Action                                                                                                       |
| -------------------- | ------------------- | -------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `SUCCESS`            | `0`                 | The list or the document was printed                                                                           | Continue with the workflow.                                                                                  |
| `NOT_CONFIGURED`     | `3`                 | The checkout has no `.agentdev.toml`, or the file has no `[shared-knowledge-base]` table                       | Continue without shared knowledge. Do not add the table unless the user asks.                                |
| `FETCH_FAILED`       | `4`                 | The main repository could not be cloned                                                                        | Tell the user that the shared decisions could not be read, with the Git error. Never report that none exist. |
| `DOCUMENT_NOT_FOUND` | `5`                 | `show`: `list` prints no document with this ID                                                                 | Run `list` and use an ID that it prints.                                                                     |
| `PREFLIGHT_ERROR`    | `2`                 | Bad usage, not a git repository, an invalid file or table, or a main repository without `docs/knowledge/data/` | **STOP.** Report the error verbatim.                                                                         |
| `SCRIPT_FAILURE`     | `1`                 | The script broke                                                                                               | **STOP.** Report the blocker verbatim; do not work around it.                                                |
| `SIGNAL_*`           | `129`, `130`, `143` | Interrupted by HUP, INT, or TERM                                                                               | **STOP.** Rerun when the user is ready.                                                                      |

## Rules

- Never edit the main repository from this skill. To record a shared decision,
  follow the guide that the main repository lists for it.
- Never copy shared documents into this repository.
