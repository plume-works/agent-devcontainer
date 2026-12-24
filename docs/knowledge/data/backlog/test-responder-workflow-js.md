---
type: task
created: 2026-09-19
stage: pending
priority: medium
description: Give the responder workflow's inline github-script logic executable regression coverage, which no test harness in this repository currently reaches.
sources:
- resource: https://github.com/plume-works/quill-gha/blob/main/.github/workflows/ai-review.yml
- resource: .agents/plugins/agentdev/tests/
- resource: https://github.com/plume-works/agent-devcontainer/pull/163
rank: 1500
---

# Test the responder workflow's inline JavaScript

[`.github/workflows/ai-review.yml`](https://github.com/plume-works/quill-gha/blob/main/.github/workflows/ai-review.yml)
in `plume-works/quill-gha` carries logic in `actions/github-script` blocks that
no test reaches: the checkout ref and the label state, the authorization of the
triggering actor, the prompt that the review receives, and the calls that
approve or dismiss a trusted-bot approval. The decisions that these blocks take
from `review-gate.js` have tests in `review-gate.test.js`.

No harness loads a workflow file, extracts a `script:` block, or runs it against
a synthetic `context`, so a regression in the inline logic surfaces only as a
wrong review on a real pull request.

## What to do

Decide the boundary first, because it determines whether this is a test task or
a refactor:

- **Extract, then test.** Move each `script:` body into a module beside
  `review-gate.js`, and test it with `bun test`. Costs a layer of indirection in
  the workflow; buys ordinary unit tests.
- **Test in place.** Parse the workflow YAML, pull the `script:` string, and
  evaluate it against a stubbed `context`, `core`, and `github`. No production
  change, but the harness owns a copy of the action's contract and drifts when
  that contract moves.

Whichever is chosen, the cases worth covering are: a fork head that sets no
checkout ref, an actor without write access, a failed permission lookup, a
trusted-bot pull request with a foreign push whose earlier approval is
dismissed, and a second run that finds its own approval.

## Why it is not urgent

The logic is small, and real reviews exercise it. What is missing is the
regression half: nothing re-runs a check of it when someone edits the workflow
next.
