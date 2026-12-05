---
type: plan
created: 2026-12-04
release: internal
description: Remove the completion-evidence-push pre-push hook and its check-push subcommand, so the commit-msg hook alone checks completion evidence.
sources:
- resource: scripts/completion-evidence.py
- resource: .pre-commit-config.yaml
stage: done
completed: 2026-12-05
---

# Drop the completion evidence push hook

## Context

[ADR-0093](../adr/0093-completion-evidence-in-the-commit-message.md) has two
hooks enforce the completion evidence rules: `completion-evidence` at
`commit-msg` and `completion-evidence-push` at `pre-push`. Every commit already
passes the `commit-msg` hook, so the `pre-push` hook checks the same commits a
second time on each push. The maintainer decided to remove it.

## Approach

Remove the `completion-evidence-push` hook from `.pre-commit-config.yaml`, the
`check-push` subcommand, its `check_push` function, and its sentence in the
module docstring from `scripts/completion-evidence.py`, and the `check-push`
tests and their helper from `scripts/tests/test_completion_evidence.py`. The
module docstring points at ADR-0113 instead of ADR-0093. `check-message` and
`show` stay as they are. The `pre-push` stage stays in `default_stages` and in
the installed hook types, because other hooks run there.

## Implementation Steps

### Task 1: Remove the `check-push` hook and subcommand

**Files:** Modify: `.pre-commit-config.yaml`, `scripts/completion-evidence.py`,
`scripts/tests/test_completion_evidence.py`

- [x] `rg -n 'check-push|check_push|completion-evidence-push' .pre-commit-config.yaml scripts/completion-evidence.py scripts/tests/test_completion_evidence.py`
  prints nothing.
- [x] `rg -n 'ADR-[0-9]+' scripts/completion-evidence.py` prints one line, and
  that line reads `See ADR-0113.`
- [x] `uv run pytest scripts/tests/test_completion_evidence.py` passes.

## Acceptance

### Scenario: A push runs no completion evidence check

- **WHEN** `git push` sends a commit that ticks a plan task
- **THEN** no completion evidence hook runs at `pre-push`; the `commit-msg` hook
  `completion-evidence` is the only check, and it saw the commit when the commit
  was made. An amend that ticks a second plan task in a commit that already
  ticks one, and a commit made with `--no-verify`, reach the remote unchecked.
- **Checked at ship:** `.pre-commit-config.yaml`

## ADRs

[The commit-msg hook alone checks completion
evidence](../../../adr/0113-commit-msg-hook-alone-checks-completion-evidence.md)

## Verification

- `rg -n 'check-push|check_push|completion-evidence-push' .pre-commit-config.yaml scripts/completion-evidence.py scripts/tests/test_completion_evidence.py`
  prints nothing.
- `rg -n 'ADR-[0-9]+' scripts/completion-evidence.py` prints only
  `See ADR-0113.`
- `uv run pytest scripts/tests/test_completion_evidence.py` passes.
- `uv run scripts/completion-evidence.py --help` lists `check-message` and
  `show` only.

## Out of scope

- The `pre-push` stage of the other hooks, `default_stages`, and the hook types
  that the runtime and a cloud session install.
- A check that closes the amend gap.

## Key references

- `.pre-commit-config.yaml#repos` › "id: completion-evidence" — the `commit-msg`
  hook that stays; the `completion-evidence-push` hook followed it.
- `scripts/completion-evidence.py` › "See ADR-0113." — the module docstring's
  ADR reference.
- `scripts/completion-evidence.py@main` — the parser, which registers
  `check-message` and `show`.
- `scripts/completion-evidence.py@check_message` — the `commit-msg` check that
  stays.
- `scripts/tests/test_completion_evidence.py@Repository` — the test helper class
  that held `check_push`.

## Ship review

`iwe-ship-reviewer` did this review on 2026-12-05.

- [x] Verify found no CRITICAL problem — correct: Ready to ship —
  data/plans/20261204-drop-completion-evidence-push-hook (commit bb244a13)
- [x] Every ADR that the plan proposed is `stage: accepted` — correct:
  data/adr/0113-commit-msg-hook-alone-checks-completion-evidence
- [x] Every ADR that the plan superseded is `stage: superseded` and in the
  archive — correct:
  data/archive/next-release/adr/0093-completion-evidence-in-the-commit-message
- [x] The plan is `stage: done` with `completed` and no `rank` — correct:
  2026-12-05
- [x] Every bug in `release` is `stage: done` with no `rank` — not applicable:
  `release` lists no bug
- [x] Every bug in `release` has a `## Fix` that links this plan — not
  applicable: `release` lists no bug
- [x] The plan and every bug that it completed are in the archive, and no hub
  links them — correct:
  data/archive/next-release/plans/20261204-drop-completion-evidence-push-hook
