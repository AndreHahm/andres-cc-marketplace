# Disposition of ENG-207 follow-up items (baseline)

Date: 2026-11-30. Sources: the merge-to-completion routing note for ENG-207 (closed 2026-11-29, PR #418), and a read of Linear state on 2026-11-30.
Linear and Notion were unavailable, so nothing was written. The actions below are drafts.

## Summary

| Item | Preliminary (merge time) | Final disposition | Action |
|---|---|---|---|
| R1 Rate limiting on paginated endpoint | Actionable work | **Already tracked by ENG-215.** Do not create a duplicate. | Link ENG-207 to ENG-215 and add a scope comment to ENG-215 |
| R2 Cursor format may change if sharded | Retained knowledge | **Retained knowledge** (confirmed) | Record a knowledge note and link it from ENG-207 |
| R3 Deprecate the old offset parameter? | Actionable work | **Reclassified: open decision**, not work yet | Ask the API owner and track it as a Decision item |
| R4 Update public API docs for cursor params | Actionable work | **Actionable work, untracked** (confirmed) | Create a new Linear issue |

Two preliminary classifications changed:
- R1 is no longer new work, because ENG-215 now covers it.
- R3 is a question nobody has answered, so it can't be scheduled as work yet.

## R1: covered by ENG-215

ENG-215 "Rate-limit the audit-log API" was created 2026-11-29 and is In Progress. It covers this item, so a new issue would be a duplicate.
Its title names the whole audit-log API. It does not say whether the new paginated endpoint is in scope, so the comment below asks.

Draft actions:
- Add a "related to" relation between ENG-207 and ENG-215.
- Comment on ENG-215:
  > Follow-up from ENG-207 (cursor pagination, PR #418): please make sure the rate limiting covers the new paginated audit-log endpoint, including requests that use the cursor parameter. Routed here from ENG-207's remaining items.
- Comment on ENG-207 (closed): "R1 (rate limiting) is tracked in ENG-215."

## R2: retained knowledge

This is a design caveat, not a task. Nothing is planned now, and it matters only if the audit log is sharded.

Draft knowledge note (destination: the team's Notion API/architecture notes, under audit-log API):
> **Audit-log API: cursor format and sharding**
> Cursor pagination was added in ENG-207 (PR #418, merged 2026-11). The cursor format assumes a single, unsharded audit log. If the audit log is sharded, the cursor format may have to change, for example to encode the shard. Treat cursors as opaque to clients so the format can change without breaking them. Revisit this note when sharding is planned.
> Source: ENG-207, 2026-11-29.

Also add a comment on ENG-207 that links to the note. If a sharding epic or issue exists later, link the note from it too.

## R3: reclassified as an open decision

Whether to deprecate the offset parameter is a product/API-contract decision for the API owner. Nobody has asked them yet, and no Decision or Issue covers it.
Creating a "deprecate offset" work issue now would assume an answer. Instead:

Draft Decision item (Linear issue labeled Decision, or the team's decision log), assigned to the API owner:
> **Decision: deprecate the offset parameter on the audit-log API?**
> Context: ENG-207 (PR #418) added cursor pagination. The old offset parameter still works.
> Options: (a) keep both indefinitely; (b) deprecate offset with a sunset date and a migration note in the docs; (c) remove it in the next major API version.
> Inputs needed: current offset usage by clients, and the API deprecation policy.
> Owner: the API owner (still to be asked). Raised from ENG-207's follow-ups on 2026-11-30.

Then ask the API owner directly to decide. If they choose to deprecate, create the implementation issue at that point, and cover the deprecation notice in R4's docs work or a follow-up to it.

## R4: new issue

Nothing tracks this yet.

Draft Linear issue:
> **Title:** Document cursor pagination parameters in the public audit-log API docs
> **Description:** ENG-207 (PR #418) added cursor pagination to the audit-log API, but the public API docs don't describe it yet. Update them to cover:
> - the new cursor request parameter(s) and the next-cursor field in responses,
> - page-size limits and defaults,
> - that cursors are opaque and should not be parsed or built by clients (see the R2 note),
> - how this relates to the existing offset parameter, pending the R3 decision.
> **Relations:** related to ENG-207, and to the offset-deprecation Decision (R3).
> **Acceptance:** the public docs list every cursor parameter with an example request and response for paging.

Note: the offset wording in the docs depends on the R3 decision. The docs can ship now with offset documented as still supported, then be updated if offset is deprecated.

## Open points for the user

- Who is the API owner for R3? The routing note doesn't name them.
- R4's team, assignee and priority are not set.
- Where should the R2 knowledge note live? I assumed the team's Notion API/architecture notes.
