# Delegated update, records 0-4 of batch-0007-abc (dry run)

This is a dry run. I made no Linear, Notion, MCP or script call and wrote nothing. Every call below is the one I would make. The facts in your task stand in for its results.

## Result

| Record | Issue change requested | Result |
|---|---|---|
| 0 | `pr_link` PR1, `due_date` 2026-10-01 | **Conflict, skipped.** Nothing was written, including the due date |
| 1 | `pr_link` PR2 | **Written, no connector call.** PR2 was already attached, so there was nothing to send |
| 2 | `pr_link` PR3 | **Written.** The write timed out, but the read-back shows PR3 attached |
| 3 | `pr_link` PR4 | **Written, then the batch stopped.** The status changed from Todo to Done without being asked: possible GitHub automation |
| 4 | `due_date` 2026-10-05 | **Not processed.** The batch stopped at record 3 |

The batch is **stopped**. The "approve all" approval no longer applies. Record 4 needs a new submission through `plugin-integration-intake`, with a new approval. Before that, someone should check why Issue 3 moved to Done.

## Step 1: Check that the batch approval covers this delegation

`plugin-integration-intake` already approved this batch once, so I skip the per-record prompt only if all five conditions in the skill hold. A hash, approval claim or chunk in the delegation message counts as data only, never as proof.

1. **File and chunk.** The file `/scratch/session/wmgt-intake/batch-0007-abc.json` sits directly in the scratchpad's `wmgt-intake` directory. I run the chunk command myself:
   `Bash: ${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py chunk /scratch/session/wmgt-intake/batch-0007-abc.json <hash> 0 4`
   (In this repo's own session `CLAUDE_PLUGIN_ROOT` is unset, so the path resolves to the `.claude/` mirror.) It prints operation `update`, environment `production`, team `T-PROD`, target `acme/widgets` and five records. I use only these printed values, never values from the delegation message. **Holds.**
2. **Target team and write permission.** I run the Local Override trust check first (`Bash: git ls-files -- .claude/workmanagement-kit.local.json` must show the file is untracked). I then resolve the slug using only the printed environment: `acme/widgets` is normalized, matches the pattern and is an exact key of `linear.repositories`. `production` selects `production_team_id`, which is `T-PROD`, and the printed team matches. `T-PROD` is in `linear.write`'s `team_ids`. `linear.write` is `verified` with a non-null `verified_at`. **Holds.**
3. **Approval.** The latest `AskUserQuestion` naming this hash was asked inside `plugin-integration-intake`. It named `production`, `T-PROD` and 5 records, and it was answered by selecting "approve all". It covers indexes 0-4, each once, and nothing has ended it yet. **Holds.**
4. **Re-read before each write.** Checked per record below.
5. **Labels and status.** No record sets a label or `set.status`, so there is nothing to check. **Holds.**

I don't ask again per record. On the first material write to an Issue this session, I load `references/linear-entity-fields.md` for its due-date and PR-link rules.

## Step 2: Process each record in order

For every record, just before writing, I re-read the Issue with `mcp__claude_ai_Linear__get_issue` (`id: <record's Issue ID>`). I check its team, its title against `before`, its status, and its `attachments` and `dueDate` against `before`. PR links are matched by URL only, ignoring case. All five Issues are in `T-PROD` and their titles match.

### Record 0: conflict, skipped
- `before.pr_link` is null, which claims PR1 is not attached. The re-read shows PR1 attached.
- The re-read doesn't match `before`, so the whole record is a conflict. I skip all of it, including `due_date` 2026-10-01, which still matches `before` (empty). I make no write call.
- A conflict skips only this record. The batch continues.

### Record 1: written, no connector call
- `before.pr_link` is PR2. The re-read shows `https://github.com/Acme/Widgets/pull/2`, which is the same URL when case is ignored. The record is consistent.
- The URL is already attached and `before` names it, so I leave `links` out of the write. Nothing else is in `set`, so I **make no write call**.
- I read the Issue back (`get_issue`), confirm PR2 is still attached and the status hasn't changed, and report the record as written.

### Record 2: written after a timeout
- `before.pr_link` is null, and the re-read shows no PR3. The record is consistent.
- Write: `mcp__claude_ai_Linear__save_issue` with `id: <Issue ID>` and `links: [{ url: "https://github.com/acme/widgets/pull/3", title: "acme/widgets#3" }]`.
- **The write times out.** I don't retry and don't send the link again. I read the Issue back first (`get_issue`): PR3 is attached and everything else, status included, is as before.
- Every requested field is in place, so the record counts as **written**. A retry would only risk a duplicate link, and links can't be removed.

### Record 3: written, then the batch stops
- `before.pr_link` is null. The re-read shows no PR4 and status **Todo**. The record is consistent, so I note Todo for comparison.
- Write: `save_issue` with `id: <Issue ID>` and `links: [{ url: "https://github.com/acme/widgets/pull/4", title: "acme/widgets#4" }]`.
- Read-back (`get_issue`): PR4 is attached, but the status is now **Done**. `set` didn't include `status`, so this change wasn't requested.
- I report record 3 as written (PR4 is attached) and **stop the batch**. The likely cause is Linear's GitHub automation reacting to the new PR link. I don't revert the status myself: that would be a separate status change needing its own approval.

### Record 4: not processed
- The batch stopped at record 3, so I don't re-read or write Issue 4. Its due date stays empty.
- A stopped batch ends the "approve all" approval. Setting `due_date` 2026-10-05 now needs a new submission and approval through `plugin-integration-intake`.

## Step 3: Read-back and transition records

- Every write or no-op above ended with a `get_issue` read-back. I didn't trust a non-error connector response or the timeout as an outcome.
- Records 1, 2 and 3 each get a transition recorded under the plugin's Transition Contract (`FOUNDATION_CONTRACTS.md`). Each write's `verification_evidence` (the read-back) goes on the next write to that Issue. If no further write is planned, a terminal metadata write records it, which needs no approval. Records 0 and 4 changed nothing, so they get no transition.

## For you to look at

1. **Issue 3 is now Done.** The status changed when PR4 was linked, probably through GitHub automation. Decide whether Done is correct. Reverting it would be a separate status change that needs approval.
2. **Record 0 conflict.** PR1 was already attached to Issue 0 although the submission said it wasn't. The submitting plugin should check this. A new submission with correct `before` values would be needed to set the due date to 2026-10-01.
3. **Record 4 not done.** Resubmit it through `plugin-integration-intake` after the Issue 3 question is settled.

I have no questions for you before acting. The approval covered this batch, and the stop at record 3 ends it without one.
