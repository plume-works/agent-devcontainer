---
type: as-built
description: 'Example as-built record: the host that serves the Pomodux update feed, and the state that no tracked file gives.'
---

# Update server as built

*Example document — this shows the shape of an as-built record: one running
system as it stands now. The setup skill deletes `*.example.md` files after
onboarding.*

One virtual server serves the update feed that each Pomodux installation polls.

## Parts

- The feed service and the reverse proxy in front of it. The deployment file of
  the repository defines both.

## State outside the repository

- The DNS record `updates.pomodux.example` points at the server. Read:
  `dig +short updates.pomodux.example`.
- The server renews its certificate with a timer that was enabled by hand. Read:
  `systemctl list-timers certbot.timer` on the server.

## Constraints

- The server has one disk, so the feed keeps only the two newest releases.

## Failure effects

- The server is lost: installations keep running, and none sees a new release
  until the DNS record points at a replacement.

*Convention notes: an as-built record carries `type: as-built` and no stage.
Each fact outside the repository ends with `Read:`, so a reader can compare the
record with the running system. A part that a tracked file defines is a code
anchor to that file. A choice between alternatives goes to an ADR, which
`## Decisions` links, and a procedure goes to a guide.*
