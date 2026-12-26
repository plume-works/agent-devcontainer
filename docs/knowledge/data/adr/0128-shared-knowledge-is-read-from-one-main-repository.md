---
type: adr
stage: proposed
---

# Shared knowledge is read from one main repository on each lookup

Some decisions bind several repositories, and an agent works in any of them: in
a standalone clone, in a worktree, or in a checkout nested in another
repository. The maintainer decided that these decisions live in the IWE
knowledge base of one main repository, and that each other repository names it
in `.agentdev.toml`
([ADR-0120](0120-repository-settings-of-the-catalog-live-in-agentdev-toml.md)).
A skill of `agentdev-iwe` clones the default branch of the main repository on
each lookup, prints the answer, and deletes the clone. A repository then always
sees the current decisions, and no file on disk depends on where it is checked
out. A shared decision takes precedence over a decision of the repository,
unless the repository records an explicit exception.

## Considered Options

- A Git submodule in each repository. Rejected: it pins a commit, so each new
  decision needs a change in every repository, a new worktree has an empty
  submodule, and `git worktree remove` refuses a worktree with an initialized
  one.
- A vendored copy in each repository. Rejected: each decision then needs a
  synchronization pull request in every repository.
- A manifest in each repository that checks out the main repository. Rejected: a
  nested checkout then holds a second copy of the main repository, and nothing
  refreshes a copy.
- Instructions in the `AGENTS.md` of each repository that tell an agent where to
  find the main repository. Rejected: each repository then maintains rules about
  checkout layouts.
- A hosted knowledge base such as GitKB. Rejected: each checkout needs its own
  setup and login, and the documents leave the IWE graph.

## Consequences

- A lookup needs the network. When the main repository cannot be read, the agent
  has no shared decisions and must say so.
- A repository that names a main repository is bound by its decisions. No other
  list of bound repositories exists.
