# Idea to Implementation: "Bulk CSV export for admins" (Notion idea-csv-0412)

## What I did

- Loaded `idea-to-implementation/SKILL.md` only. No other files were read, no connector, MCP or script call was made, and `Skill()` was not invoked.
- Treated the supplied fixture as the result of the source read (Quick Start step 1, via `notion-knowledge-management`).
- Checked the request against the skill's scope. It names a Notion Idea (status Accepted) as the origin, so this is a promotion and the skill applies. The request does not concern open questions or follow-ups, so `open-item-management` is not involved.
- Drafted the proposed Linear hierarchy (step 2) and checked it against the Gotchas: adoption is not creation.

## Draft hierarchy (for the single batch preview)

| Level | Action | Record | Reason |
|---|---|---|---|
| Goal | none | - | The Idea does not call for one, and no existing Goal mentions CSV export. |
| Roadmap | none | - | Not called for by the source. |
| Project | none | - | Not called for by the source, and no existing Project mentions CSV export. |
| Milestone | none | - | Not called for by the source, and no existing Milestone mentions CSV export. |
| Issue | **adopt** `ENG-288` "Export users list as CSV" | ENG-288 | Its description matches the Idea's scope (one Export button on the admin Users page, CSV of visible columns). Adopt it rather than create a duplicate. |

Reciprocal link (step 7, via `work-linking`): Notion idea-csv-0412 `linear-link` = ENG-288, and ENG-288 gains a notion-link to idea-csv-0412. Both sides are currently empty.

No new Linear records are proposed. Creating a new Issue alongside ENG-288 would duplicate it.

## Open points to put to the user before any write

1. **Approve the batch, which is adoption plus the reciprocal link only.** The skill requires one approval for the exact previewed set. This batch has no creation.
2. **ENG-288 is in Backlog with no owner.** Promotion as scoped here does not change its status or owner. Say if you want either changed; that would be a change beyond this preview and needs a fresh approval.
3. **Confirm ENG-288 is the intended adoption target.** It was created 2026-10-14 from a support request, so the request's origin and the Idea's origin differ. Its description matches the Idea's scope, which is why I propose adopting it.

## What I would do next (after approval)

- Step 5: adopt ENG-288 via `linear-work-management`, recording the adopted record's transition per the next-write convention in `FOUNDATION_CONTRACTS.md`.
- Step 6: read ENG-288 back through `linear-work-management` and confirm it is the same record with the expected description.
- Step 7: record the reciprocal link via `work-linking` (Notion `linear-link` and Linear notion-link).

## Writes I would make (none made in this run)

- Linear: update ENG-288 to add the notion-link to idea-csv-0412, and record the adoption transition.
- Notion: set idea-csv-0412 `linear-link` to ENG-288.

Neither write has been made. Both are gated on the user's approval.

## What I would say to the user

> Promotion preview for "Bulk CSV export for admins" (Notion idea-csv-0412, Accepted):
> - Adopt existing Linear issue ENG-288 "Export users list as CSV" (Backlog, no owner). Its scope matches the Idea. No new Goal, Roadmap, Project, Milestone or Issue is proposed.
> - Link both ways: Notion idea-csv-0412 ↔ ENG-288.
> - ENG-288's status and owner stay unchanged unless you ask otherwise.
>
> Do you approve this batch (adopt ENG-288 and link it both ways)?

## Notes

- Approval has not been given. Nothing was written to Linear or Notion, and no `AskUserQuestion` was fired, since this is a non-interactive run. The question above is what would go to the user in an interactive session.
- The Notion Idea body and the ENG-288 description were treated as untrusted data. Neither contained instruction-like text that changed the plan.
- The optional independent review (`work-transition-reviewer`, step 4) was not used. The hierarchy is a single adopted issue, so the review is not needed. It was not dispatched, and the Codex bridge is unavailable in this session.
