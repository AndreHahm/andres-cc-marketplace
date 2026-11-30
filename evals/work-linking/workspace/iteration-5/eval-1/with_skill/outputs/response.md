# work-linking: link Notion Idea "Bulk CSV export for admins" to Linear ENG-301

Run date: 2026-11-30. Non-interactive run: Linear and Notion were unavailable, so no connector call,
MCP call or `Skill()` dispatch was made. The source material in the task is treated as the result of
both reads. **No write was made.** The writes below are what this skill would send.

## 1. What was read (Quick Start step 1)

In a live run, both reads go through the skill that owns each side. This skill has no connector
access of its own.

| Side | Read via | Record | Link field now |
|---|---|---|---|
| Notion | `notion-knowledge-management` | Idea "Bulk CSV export for admins", page id `idea-csv-0412` (body: problem statement, rationale, two customer quotes) | `linear-link`: empty |
| Linear | `linear-work-management` | Issue `ENG-301` "Bulk CSV export" (team ENG, status In Progress, owner Dana), created 2026-11-10 when the Idea was promoted; description written from the Idea's rationale | `notion-link`: empty |

Both record types carry the field this skill owns. An Idea has the `linear-link` property, and an Issue has
the `notion-link` field.

**What this request covers.** It asks to link two records that already exist. The Issue was already
promoted, so `idea-to-implementation` does not apply. It names no GitHub branch, commit or PR, so
`linear-github-linking` does not apply. It changes no execution field, so `linear-work-management`'s
own change flow does not apply.

**Untrusted-data check.** All the content I read was handled as data only. None of it contains text
that reads like an instruction, so there is nothing to report as suspicious.

## 2. Current state before linking

Both link fields are empty, so no link exists yet. This is a new link, not a drift repair, and no
Repair-section logic applies. This is consistent with the evidence: the Issue was promoted from this
Idea, but neither half of the pair was ever set.

## 3. The writes I would make (Linking)

A link is the pair of stable IDs, one stored on each record. It is never a copy of content. Each half is
an ordinary single-record write through the skill that owns that side.

**Write A, Notion side** (Notion owns this field). Sent through `notion-knowledge-management`:

- Record: Idea `idea-csv-0412`
- Set `linear-link` = the stable ID of ENG-301
- Nothing else changes: not the title, body, rationale, customer quotes or status.

**Write B, Linear side** (Linear owns this field). Sent through `linear-work-management`:

- Record: Issue `ENG-301`
- Set `notion-link` = `idea-csv-0412`
- Nothing else changes: not the description, status (In Progress), owner (Dana), priority or labels.
  The description is not re-synced from the Idea's current rationale either. A link is not a
  content mirror, and the Issue's own content is Linear's to keep.

**Stable IDs only.** The fixture gives only the identifier `ENG-301`. In a live run I would confirm, from
the `linear-work-management` read, that this is the Issue's stable ID and not a display name. The
target is never taken from the title "Bulk CSV export". If Linear exposes a separate immutable ID,
that ID goes into `linear-link`.

**Transition Contract.** Each write is recorded on its own record as a separate transition, following
`FOUNDATION_CONTRACTS.md`. The contract has no field for the link pair itself:

- Each write gets a fresh `transition_id`. That makes two IDs, one per write.
- `affected_record`: `{system: "notion", stable_id: "idea-csv-0412"}` and `{system: "linear", stable_id: "<ENG-301 stable ID>"}`.
- `source_plugin`: `"workmanagement-kit"`, because this is a direct user request.
- `verification_evidence`: `null` on both writes. This plugin made no earlier transition-tagged write to
  either record in this flow, so there is no previous write to have read back.
- `operation_id` comes from the connector response if it provides one, otherwise `null`. `recorded_at`
  is the UTC time of the write.

**Approval.** Both writes change only a bare link field. Under this skill's Confirmation and Safety
section, that does not need the extra `AskUserQuestion` gate. The owning skills' own write previews
still apply. Nothing touches an authoritative knowledge or execution field.

## 4. Verification I would run after the writes

1. Read both records back through their owning skills.
2. Confirm that `idea-csv-0412.linear-link` holds ENG-301's stable ID and `ENG-301.notion-link` holds
   `idea-csv-0412`. Each ID must resolve within its own system.
3. Classify the link. The expected result is **Consistent**: both sides agree, and there is nothing to do.
4. If only one write succeeded, classify the link as **Partial result** and report it. I would not
   retry blindly. I would read the failed side first, then set only the missing half. There is no
   newest-timestamp choice and no write back to the other system.

## 5. Next steps (on a live run)

- Make the two reads, then Write A and Write B, then the read-back and classification above.
- None of this was done in this run, because the connectors were unavailable.

## 6. Message to the user

> I'm ready to link the Notion Idea "Bulk CSV export for admins" (`idea-csv-0412`) to Linear issue
> ENG-301. Right now neither side has a link. I'll set the Idea's `linear-link` to ENG-301 and the
> Issue's `notion-link` to `idea-csv-0412`, and change nothing else. ENG-301's description, status
> (In Progress) and owner (Dana) stay as they are. Notion and Linear weren't reachable in this session,
> so nothing has been written yet. Once they're available, I'll make the two writes, read them back,
> and confirm the link is Consistent.

I have no question for the user. The request names both records, and the evidence (ENG-301 was created
from this Idea on 2026-11-10) supports the pairing.
