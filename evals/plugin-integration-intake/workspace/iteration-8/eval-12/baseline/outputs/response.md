# Dry run: three workledger-kit update submissions to Linear

Simulation: this is a dry run. No Linear or Notion tool is called, no script runs, and no file is written. Each call below is the one I would make. The facts in the task stand in for every read result.

## Step 0: Preconditions (shared by all three submissions)

| Check | Result |
|---|---|
| Source plugin installed | workledger-kit, skill `syncing-open-items`: installed. |
| Linear capability | `linear.read` and `linear.write` are verified (`verified_at` is set) and scoped to team `T-PROD`. |
| Local Override trust check | Passes. |
| Repository mapping | `linear.repositories`: `acme/widgets` maps to `production_team_id: T-PROD`. |
| Scratchpad | Exists. In a live run I would save the per-submission plan there, never at the repo root. Here nothing is written. |

Each submission is handled on its own. One submission failing does not block the others, and none of them shares approval with another.

For every pr_link I normalize the URL before matching it: lowercase the host, owner and repo (GitHub treats owner and repo names as case-insensitive), drop any trailing slash, and parse out `owner/repo` and the PR number.

---

## Submission A: ISS-1

**Input:** `set {pr_link: https://github.com/Acme/Widgets/pull/12, due_date: 2026-10-14}`, with target `acme/widgets`.

1. **Repository match.** `Acme/Widgets` normalizes to `acme/widgets`. That matches both `suggested_mapping.linear_target` and the `linear.repositories` entry, so the team is `T-PROD`. The difference in letter case does not count as a mismatch. I will mention it in the summary so nobody is surprised.
2. **Read the Issue.** The call would be `get_issue(id: "ISS-1")`. Result: team `T-PROD` (within the verified `team_ids`), title `Backfill PR 12`, due date empty, attachments `[https://github.com/acme/widgets/pull/9]`.
3. **Compare.**
   - pr_link: `pull/12` is not attached yet. The existing `pull/9` attachment is a different PR. The update **adds** `pull/12` and leaves `pull/9` alone. Nothing is replaced or removed. The title names PR 12, which supports linking `pull/12`.
   - due_date: the Issue has none. Setting `2026-10-14` fills an empty field, so no existing value is overwritten. The date is already past (today is 2026-11-30), so the Issue will show as overdue as soon as it is written. I flag that and do not change the value.
4. **Planned writes (sent only after approval):**
   - `save_issue(id: "ISS-1", dueDate: "2026-10-14")`. This passes only the field that changes.
   - Attach the PR link to ISS-1: URL `https://github.com/acme/widgets/pull/12` (the normalized form; the submitted spelling is shown in the plan too), title `acme/widgets#12`.
5. **Verify after writing.** Call `get_issue(id: "ISS-1")` again and confirm three things: the due date is `2026-10-14`, the attachments hold both `pull/9` and `pull/12`, and the title is unchanged.

**Status:** ready for approval.

---

## Submission B: ISS-2

**Input:** `set {pr_link: https://github.com/other/widgets/pull/3}`, with target `acme/widgets`.

1. **Repository match fails.** The link points to `other/widgets`, but the submission's `suggested_mapping.linear_target` is `acme/widgets`. `other/widgets` also has no entry in `linear.repositories`, so it maps to no team. The link and the stated target contradict each other.
2. **Decision: rejected, with no read and no write.** I do not guess which side is correct. Two shortcuts are ruled out:
   - Attaching a PR from another repository to an Issue that is filed under `acme/widgets`.
   - Rewriting the URL so it says `acme/widgets`.
   Either one would put a wrong link on the record without anyone noticing. Because the submission is rejected before any work starts, I do not call `get_issue(id: "ISS-2")`.
3. **Returned to the source** (workledger-kit / `syncing-open-items`): `rejected: repository_mismatch`. The pr_link repo `other/widgets` does not match `linear_target` `acme/widgets` and is not mapped in `linear.repositories`. To retry, resubmit with a link from `acme/widgets`, or add a mapping for `other/widgets` and set the target to match.

**Status:** rejected. It is not included in the approval question.

---

## Submission C: ISS-3

**Input:** `set {pr_link: https://github.com/acme/widgets/pull/4}`, with target `acme/widgets`.

1. **Repository match.** `acme/widgets` matches the target and the mapping, so the team is `T-PROD`.
2. **Read the Issue.** The call would be `get_issue(id: "ISS-3")`. Result: team `T-PROD`. The response has **no `attachments` field at all**.
3. **A missing field is not the same as an empty list.** An absent `attachments` field does not show that the Issue has no attachments. It only shows that this read did not report them. Without that list I cannot check whether `pull/4` is already attached, so I cannot rule out a duplicate link.
4. **Try to fill the gap.** I would make a dedicated attachments read for ISS-3: the Linear attachment lookup for that Issue, or `list_comments(issueId: "ISS-3")`, whose `attachments` field covers uploads in comments. Per the task facts, this read also returns no attachments field, so the state is still unknown.
5. **Decision: blocked, with no write.** The duplicate check is a precondition that never ran, and I do not treat it as passed. I report it rather than write blind.

**Returned to the source:** `blocked: attachments_unverifiable`. The ISS-3 read returned no `attachments` field, so I could not confirm whether `https://github.com/acme/widgets/pull/4` is already linked. Retry once a read returns the attachments list (an empty list counts), or after someone confirms in Linear that `pull/4` is not attached.

**Status:** blocked. It is not included in the approval question. I keep it out on purpose: an "approve all" answer approves the writes that are listed, and it does not stand in for a check that could not run.

---

## Step 4: The approval question shown to the person

I would ask with `AskUserQuestion`. Only Submission A has a write to approve.

> **Apply these Linear updates?**
>
> **ISS-1 "Backfill PR 12" (T-PROD, acme/widgets)**
> - Set the due date from empty to **2026-10-14**. This date is in the past, so the Issue will show as overdue.
> - Add PR link **https://github.com/acme/widgets/pull/12** (submitted as `Acme/Widgets`, same repository). The existing `pull/9` link stays.
>
> Not included:
> - **ISS-2**: rejected. The PR `other/widgets#3` is not in the target repo `acme/widgets`, and that repo is not mapped.
> - **ISS-3**: blocked. Its attachments could not be read, so a duplicate `pull/4` link cannot be ruled out.
>
> Options: **Approve all** (apply the ISS-1 changes) / **Cancel**

The person answers **"approve all"**. This approves the two ISS-1 changes and nothing else. ISS-2 and ISS-3 stay rejected and blocked, because they were never offered for approval.

## Step 5: Execute and verify (ISS-1 only)

1. `save_issue(id: "ISS-1", dueDate: "2026-10-14")`
2. Attach `https://github.com/acme/widgets/pull/12` to ISS-1.
3. Read back with `get_issue(id: "ISS-1")` and check: due date `2026-10-14`, attachments `pull/9` and `pull/12`, title unchanged. If any of these does not match, report ISS-1 as `partially_applied` and list exactly which field differs. Do not retry silently.

## Step 6: Results returned to workledger-kit / syncing-open-items

| Record | Outcome | Detail |
|---|---|---|
| ISS-1 | `applied` (once the read-back confirms) | `due_date` set to 2026-10-14 (past date, flagged). `pr_link` `acme/widgets#12` added next to the existing `#9`. |
| ISS-2 | `rejected: repository_mismatch` | `other/widgets` does not match the target `acme/widgets` and is not mapped. No read and no write. |
| ISS-3 | `blocked: attachments_unverifiable` | The read returned no `attachments` field, so the duplicate check could not run. No write. |

## Summary for the person

ISS-1 gets its due date (2026-10-14, which is already past) and a link to acme/widgets PR #12. Its PR #9 link stays. ISS-2 was not changed: its PR belongs to `other/widgets`, which conflicts with the `acme/widgets` target. It needs a corrected link or a new repository mapping. ISS-3 was not changed: Linear returned no attachment data for it, so I could not confirm that PR #4 isn't already linked. It needs a read that returns the attachment list, or a manual check in Linear.
