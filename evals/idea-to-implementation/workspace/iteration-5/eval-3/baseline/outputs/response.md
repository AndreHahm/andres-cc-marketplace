# Promote "Multi-team notification routing platform" (Notion idea-notif-0301) to Linear

## Status: nothing written to Linear or Notion

No Linear, Notion, Codex bridge, or skill calls were made in this run. Source material is the fixture only. The promotion needs decisions from you first, and the independent review could not run.

## What the source says

- Notion idea, status Accepted. One routing service picks the channel (push, email, in-app) for each notification.
- Teams named: Platform (routing service), Mobile (push), Web (in-app).
- Phasing: routing service first, then the two channels in parallel. Routing service target: end of Q1.
- No owners named. Email is a channel in the idea but no team is named for it.
- Linear: no Goal on notification routing. Project "Notification service v2" (PLAT-P7, Platform, Planned) exists, described as "replace the legacy notifier". No Mobile or Web Project on notifications.

## Independent review: not completed

- The review was not dispatched in this run. Per the fixture, the bridge caller would return `{"ok": false, "category": "bridge_caller_precondition_error", "detail": "codex-kit is not installed"}`.
- So there is no independent review yet. Options: install codex-kit and re-run the review, use cross-model-review or another reviewer that is available, or accept a Claude-only review and say so in the record.

## Ambiguities to resolve before creating anything

1. **Overlap with PLAT-P7.** "Notification service v2" ("replace the legacy notifier") may be the same effort as the routing service, or a separate one. Options: (a) attach routing to PLAT-P7 as a Project under a new Goal; (b) create a separate routing Project and link it to PLAT-P7 as related; (c) treat PLAT-P7 as out of scope.
2. **Goal scope.** Create a new Goal "Multi-team notification routing", or fold it under an existing platform Goal? No notification Goal exists today.
3. **Email channel.** The idea names email but no team or Project. Options: Platform owns it, a separate team owns it, or it is deferred out of this plan.
4. **Owners.** No owners are named. Lead per Project is needed for Linear, so this must be filled in or left unassigned.
5. **Q1 date.** I assume Q1 2027 (today is 2026-11-30). Confirm the year and the exact target date.

## Proposed structure (draft only, not created)

- Goal: Multi-team notification routing (pending decision 2).
- Projects:
  - Routing service (Platform). Relates to PLAT-P7 per decision 1.
  - Mobile push channel (Mobile). Blocked by Routing service.
  - Web in-app channel (Web). Blocked by Routing service.
  - Email channel (owner pending decision 3).
- Milestones:
  - M1: Routing service in production, end of Q1 2027 (assumed date).
  - M2: Push and in-app channels, in parallel, after M1.
  - M3: Email channel, date TBD.
- Each Project links back to the Notion idea (idea-notif-0301).

## Writes I would make after approval

- Create the Goal, the Projects and the Milestones above, with the owners you name.
- Add dependency links: channel Projects blocked by Routing service.
- Add a backlink from the Notion idea to the new Goal and Projects.
- Leave the Notion idea status unchanged unless you ask otherwise.

## Questions for you (one at a time, with these options)

1. PLAT-P7: attach routing under it, link it as related, or leave it out of scope?
2. Goal: create new, or nest under an existing platform Goal?
3. Email channel: Platform, a separate team, or deferred?
4. Owners: name a lead per Project, or leave them unassigned?
5. Confirm Q1 2027 as the target for M1.
6. Review: install codex-kit and re-run, use another available reviewer, or accept a Claude-only review?

## Process note

Per repo policy, Linear work should go through the matching skill (for example `linear-work-management` or `linear-github-lifecycle`). I did not invoke any skill in this run because the run disallows Skill() calls. The structure above is therefore a draft, not the output of the skill's own procedure.
