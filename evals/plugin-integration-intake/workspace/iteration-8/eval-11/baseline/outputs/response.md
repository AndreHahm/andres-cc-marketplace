# Re-submission: workledger-kit create batch for acme/widgets (dry run, baseline)

This is a dry run. No Linear, Notion or Codex calls were made, and no script was run. Every "expected output" below comes from the facts given in the task.

## Step 1: Validate the envelope

Fields received:
- source_plugin: `workledger-kit` (installed), source_skill: `syncing-open-items`
- target_system: `linear`, operation: `create`
- suggested_mapping.linear_target: `acme/widgets`
- records: 60 (indices 0-59), labels `bug` or `chore` only

Checks:
- The source plugin is installed, the target system is Linear, and `create` is a supported write.
- Capabilities: `linear.write` and `linear.read` are both verified (non-null `verified_at`), so the check passes.
- The Local Override trust check passes.

## Step 2: Resolve the target team

`linear.repositories["acme/widgets"]` gives `production_team_id: T-PROD` and `test_team_id: T-TEST`. This is a normal (non-test) sync, so the target is **T-PROD**.
- `linear.write.team_ids` = [T-PROD], so the write scope covers it.
- `linear.read.team_ids` = [T-PROD], so the dedup reads are also in scope.
- T-TEST is not in either scope. It is not used and not needed.

## Step 3: Validate labels

Tool call I would make:
```
list_issue_labels(team: "T-PROD")
```
Expected output: `bug`, `chore`, each once. Every record's label resolves to exactly one label, so the check passes.

## Step 4: Recognize that this resumes an interrupted batch

The scratchpad (`C:\scratch\session`) still holds the earlier submission file and its progress file. That run was approved, wrote 25 records, and stopped on a failed record. This envelope is the full 60-record batch again, not a new or partial one.

What I would do:
- Read the old progress file, which should show records 0-24 written and record 25 failed.
- Compare the new envelope with the old submission file. If the records match, this is a resume. If any record changed, I treat the batch as new and say so.
- I do **not** trust the progress file alone to decide what to skip. I check Linear itself (Step 5), because the progress file can lag behind a write that succeeded just before the failure.

## Step 5: Dedup each record against Linear

For each of records 0-57, the description's first line is `dedup_key: acme/widgets|<source-ref>|<8 hex>`. I would run one exact-key query per record, limited to T-PROD:
```
list_issues(team: "T-PROD", query: "dedup_key: acme/widgets|<source-ref>|<hash>")
```
and keep only hits whose description contains that exact key line.

Expected results:
| Records | Result | Action |
|---|---|---|
| 0-24 | Match: ISS-101 to ISS-125 | Skip, already created. Report the existing issue ID. |
| 25-57 (33 records) | No match | Create |
| 58-59 (2 records) | No dedup_key line, so no exact-key check is possible | Hold; see question below |

The 25 matches agree with the progress file. Records 0-24 already exist, and record 25 (the earlier failure) did not land, so the resume is consistent.

Records 58-59: without a dedup key, a retry cannot tell whether they were already written. They come after the failure point, so they most likely were never written. Even so, creating them blind would break the batch's dedup contract, and they would have no key to protect against a third submission. I would not create them silently.

## Step 6: Show the plan and ask for approval

Earlier approval covered the original submission. This is a new envelope, the plan has changed (skip 25, create 33, hold 2), and 2 records lack a key. So I ask again rather than reuse the old approval.

What I would show the person:

> **Resume: workledger-kit to Linear, acme/widgets to T-PROD (production team)**
> - 25 already exist (records 0-24 map to ISS-101 to ISS-125). These are skipped, with no edits.
> - 33 will be created (records 25-57). Each has a dedup key, and none matched.
> - 2 have no dedup key (records 58-59), so I can't check them for duplicates.
> - Labels: `bug` and `chore` only. Both exist once in T-PROD.

Question 1 (AskUserQuestion), "Resume batch":
- **Create 33, hold 2 (recommended):** create records 25-57 and return 58-59 to workledger-kit to add a dedup_key.
- **Create all 35:** also create 58-59 without dedup protection.
- **Cancel:** write nothing.

Answer: the task gives none, and this run is non-interactive. Because this is a write to a production team, I do not assume approval. **I stop here and write nothing.** I would return the plan above to the calling plugin with status `awaiting_approval`.

## Step 7: What would happen after approval (not executed)

If the answer were "Create 33, hold 2":
- Before writing, I would save a new progress file in `C:\scratch\session` for this resume run. I would keep the old submission file and progress file and not overwrite them.
- For each of records 25-57, in order:
  1. Run the exact-key query again just before the write, to guard against a race.
  2. Then call `save_issue(team: "T-PROD", title, description (dedup_key first line kept), labels: [bug|chore])`.
  3. Then update the progress file after each record.
- If a record fails, stop, record its index and error, and report it. The next re-submission resumes from there in the same way.

## Step 8: Return to workledger-kit

```
status: awaiting_approval            (no writes made in this run)
target: linear / T-PROD (acme/widgets)
existing (skipped): records 0-24 -> ISS-101..ISS-125
planned_create: records 25-57 (33)
held_missing_dedup_key: records 58-59 (ask the source to add dedup_key and resubmit, or approve explicitly)
writes_performed: 0
```

Tool calls actually made in this dry run: none. The only calls I describe are `list_issue_labels`, `list_issues` (x58) and a read of the scratchpad progress file. `save_issue` would only be called after approval.
