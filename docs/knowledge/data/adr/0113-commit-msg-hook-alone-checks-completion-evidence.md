---
type: adr
stage: accepted
supersedes:
- adr/0093-completion-evidence-in-the-commit-message
---

# The commit-msg hook alone checks completion evidence

The evidence for a ticked plan task is a completion evidence block in the
message of the commit that ticks the plan task. The diff of that commit shows
which plan task it ticks, so the block names no task. A commit ticks one plan
task at most. Only the `commit-msg` hook enforces the two rules, as each commit
is made; no `pre-push` hook checks them again. Every commit already passes the
`commit-msg` hook, so a second check of the same commits at push adds a run on
each push and catches only an amend. A hook never reads the command line of a
Git command. The plan carries no `- **Evidence:**` line.

## Considered Options

- The evidence line in the plan. Rejected: the line is in the squash commit, but
  the line does not connect to the code change of its task. The commit message
  connects to that change, and `git log` and `git blame` find it.
- One block that names a task number. Rejected: the diff already shows the plan
  task, and a number can be incorrect.
- Many ticks in one commit. Rejected: one block cannot tell which text belongs
  to which plan task, and a find-and-replace can tick each plan task in a file.
- A `pre-push` hook that checks each pushed commit against its parent. Rejected:
  it repeats the `commit-msg` check on every commit for the sake of an amend.
- A CI check of each commit of a pull request. Rejected: the failure is on a
  pushed commit, and only an amend or a rebase can correct it. This repository
  does not permit a rewrite of pushed history.

## Consequences

- The `commit-msg` hook compares the index with `HEAD`, so during an amend it
  sees only the change that the amend adds. An amend that ticks a second plan
  task in a commit that already ticks one passes, and that commit carries two
  ticks and one block.
- After the squash merge, the commits of a pull request with their blocks are
  only at `refs/pull/<N>/head` on GitHub. The `show` subcommand of the
  completion evidence script reads them from there.
- The hook does not stop a commit that uses `--no-verify`. `show` then prints no
  evidence for its tick.
