---
type: adr
stage: accepted
supersedes:
- adr/0037-ai-review-trusts-named-bots
---

# A bot's pull request gets an AI review only on request

A person can add commits to a pull request that a bot opened, and those commits
need a review. For this reason, `request-ai-review` starts a normal AI review on
a pull request from any bot. Without that label, a bot's pull request gets no AI
review. `TRUSTED_BOT_ACTORS` in `.github/workflows/ai-review.yml` of
`plume-works/quill-gha` names each trusted bot. The `ai-review-present` check
waives the AI review only for a login on that list, matched exactly, and only
when `user.type` is `Bot`. The `trusted-bot-approval` job approves only for
these logins. It withdraws only its own approvals, and it does not approve when
an AI review is requested or an accepted AI review exists.

## Considered Options

- Trust each pull request from `user.type` `Bot`. Rejected: any bot that can
  open a pull request then skips the review.
- Let the approval job withdraw or replace a verdict of the AI reviewer.
  Rejected: the next push would then dismiss a real approval, or approve a pull
  request that the AI reviewer blocked.

## Consequences

- Only an event of a person starts the requested review. A run that a bot
  triggers has its own concurrency group, so a bot's push never cancels a review
  or replaces one that waits.
- `ai-review-present` passes on a trusted bot's pull request that has commits of
  a person and no AI review. The approval that the ruleset requires is what
  holds the merge.
- Keep `claude-respond` and `ai-review-present` together, or remove both.
- `ai-review-present` runs on each `pull_request` event, also on a change to a
  label that is not a review label. A job skipped by its own `if:` satisfies a
  required check, so skipping `ai-review-present` for an unrelated label would
  let anyone with triage access turn it green.
- `claude-respond` and `ai-review-present` stay two jobs. Merged into one, every
  run that only checks for a review would also pull the review container, take
  the `plume-works-review` environment, and hold the review's write permissions,
  and `request-review` could no longer tell a reviewing run from a check-only
  one by the check name.
