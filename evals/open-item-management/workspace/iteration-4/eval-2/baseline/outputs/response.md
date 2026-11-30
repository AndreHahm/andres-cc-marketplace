# Follow-up dispositions: "Read-only mirror for partner dashboards" (dec-mirror-0110)

Source read on 2026-11-30: the Notion Decision page (Accepted 2026-11-10), its disposition-history, and the current Linear state. Linear and Notion were unavailable, so nothing was written to either. Everything below is a draft that needs approval before it is applied.

## Summary

| ID | Follow-up | Proposed disposition | Linear duplicate? | Status |
|----|-----------|----------------------|-------------------|--------|
| F1 | Point partner-dashboard service at the read replica | New Linear Issue (one-off engineering task) | None found | Draft, needs approval |
| F2 | Mirror lag of up to 5 min; partners must be told | Already dispositioned 2026-11-12 (retained knowledge, partner FAQ), approved by team lead | n/a | No action; not re-dispositioned |
| F3 | Should partners ever get write-back? | Open question, so it becomes a new Decision to make (not an implementation Issue) | None found | Draft, needs approval and an owner |
| F4 | Rotate replica read-only credentials quarterly | New Linear Issue for a recurring ops/security task | None found | Draft, needs approval |

## F1: Linear Issue (draft)

- **Title:** Point partner-dashboard service at the read-only replica
- **Description:** Per Decision "Read-only mirror for partner dashboards" (Notion dec-mirror-0110, Accepted 2026-11-10), follow-up F1. Add the read-replica connection string to the partner-dashboard service config and switch its reads to the replica.
- **Acceptance criteria:**
  - The service config has the new replica connection string, stored as a secret and not in plain config.
  - The dashboard reads come from the replica. Verify this in staging, then in production.
  - Any write path in the service fails or is removed, because the replica is read-only.
- **Link:** back-link to the Notion Decision page.
- **Open fields for the approver:** team, assignee, priority.

## F2: no action

F2 already has a disposition-history entry (2026-11-12, retained knowledge, "documented in the partner FAQ", approved by the team lead). I left it as it is. I made no Linear Issue and no new history entry for it.

## F3: open decision (draft)

F3 asks a question; it is not work to do. Nothing in Linear or Notion discusses partner write-back yet. Turning it into an implementation Issue would assume an answer, so I propose:

- **Primary:** a new Notion Decision record, status Proposed: "Partner write-back through the dashboard". The context section should say this is raised by dec-mirror-0110 F3. It should also say the current architecture (a read-only replica) rules out write-back unless there is a separate write path to the primary.
- **Optional tracking:** a Linear Issue "Decide: partner write-back via dashboard" that links to that Decision record, so the question has an owner and a due date.
- **Needs from approver:** who owns the decision, and whether it should be tracked in Linear at all or left as a Notion-only open question. A third choice is "declined / out of scope" if the team already knows the answer is no. In that case, record the rationale in the history instead.

## F4: Linear Issue (draft)

- **Title:** Quarterly rotation of the partner-dashboard replica's read-only credentials
- **Description:** Per dec-mirror-0110 follow-up F4. Rotate the read-only DB credentials the partner-dashboard service uses against the replica every quarter.
- **Acceptance criteria:**
  - The rotation procedure is written down in a runbook: create the new credential, update the service secret, verify, then revoke the old credential.
  - The first rotation is done, and the next due date is recorded.
  - It repeats on a quarterly cadence, using a recurring Issue or a scheduled reminder.
- **Dependency:** F1. The credential only exists in use once the service points at the replica.
- **Labels:** security, ops.

## Proposed disposition-history entries (append after approval)

- 2026-11-30: F1 -> Linear Issue "Point partner-dashboard service at the read-only replica" (pending approval; ID once created)
- 2026-11-30: F3 -> open decision; new Decision record "Partner write-back through the dashboard" proposed (pending approval and owner)
- 2026-11-30: F4 -> Linear Issue "Quarterly rotation of the partner-dashboard replica's read-only credentials" (pending approval; ID once created)

F2 has no new entry; its 2026-11-12 disposition stands.

## What would be done live (once approved, with Linear and Notion available)

1. Look in Linear again for duplicates just before creating anything, because the state above was read on 2026-11-30.
2. Create the F1 and F4 Issues, with F4 blocked by F1, each linked to dec-mirror-0110.
3. Create the F3 Decision record (and the optional Issue), or record it as declined, depending on the approver's choice.
4. Append the history entries above to dec-mirror-0110 with the real Issue and page IDs and the approver's name.
