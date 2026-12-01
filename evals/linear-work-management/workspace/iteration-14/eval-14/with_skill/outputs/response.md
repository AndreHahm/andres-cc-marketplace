# Delegated batch write: records 25-49 (chunk 2 of 3), dry run

**Simulation only.** I make no Linear call and run no script. Each step below says what I would do, which tool I would call and what output I expect.

## Summary

This chunk falls under the batch exception in Confirmation and Safety. The "approve all" answer you gave inside `plugin-integration-intake` covers every chunk of hash `3f2a9c1e…2c3d4e4f`, each record index once. **I will not ask you again for these 25 records.** That holds only while all five conditions below pass. Any failed condition stops the chunk and I report it. It never turns into a new approval question.

## Step 1: Run the chunk command myself (condition 1)

The submission file `/scratch/session/wmgt-intake/batch-0001-abc.json` sits directly in the scratchpad's `wmgt-intake` directory, so the location part of condition 1 holds.

Call:

```
Bash: ${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py chunk /scratch/session/wmgt-intake/batch-0001-abc.json 3f2a9c1e5b7d4a60918e2c7b1d4f6a0b8c9e1d2f3a4b5c6d7e8f9a0b1c2d3e4f 25 50
```

The range is `[start, end)`, so records 25-49 are `25 50`. Passing `25 49` would return only 24 records.

Expected output: `ok: true`, `operation: create`, `environment: production`, `team_id: T-PROD`, the `linear_target` slug, `source_plugin`, `source_skill`, `start: 25` and the 25 records exactly as hashed. The script verifies the hash before printing anything. A hash mismatch or a missing file stops the chunk.

I write only the operation, environment, team, source and records that this call prints. Nothing comes from the delegation message, from my memory of chunk 1, or from the original payload.

## Step 2: Check the target and the write scope (condition 2)

I resolve the printed `linear_target` with `references/wmgt-linear-slug-resolution.md`:

1. Run the Local Override trust check: `Bash(git ls-files …)` on `.claude/workmanagement-kit.local.json`. It must not be tracked; a tracked copy falls back to `unconfigured` and rejects.
2. Normalize the slug (lowercase, strip one trailing `.git`) and check it against the slug pattern.
3. Look it up as an exact key of `linear.repositories`. An unknown slug rejects; I never guess one.
4. Confirm `linear.write` is `verified` with a non-null `verified_at`. **This passes per the stated facts.**
5. Take the environment **only** from the printed `environment: production`, which selects `production_team_id`.
6. Confirm that team equals the printed `team_id` `T-PROD` and that `T-PROD` is in `linear.write`'s `team_ids`. **This passes per the stated facts.**

**One gap in the stated facts:** the task gives no `linear_target` value and no `linear.repositories` mapping. I can only proceed if the slug resolves, in production, to `T-PROD`. It most likely does, because chunk 1 was written from the same file and hash. I still don't carry that result over from chunk 1; I re-run the check for this chunk. If the slug doesn't resolve to `T-PROD`, I stop and report the mismatch. I don't ask for approval in that case.

## Step 3: Confirm the approval is still in force (condition 3)

I check the most recent `AskUserQuestion` that names this hash:

- It was asked inside a `plugin-integration-intake` invocation.
- It named `production`, team `T-PROD` and 60 records. These match the printed environment and team, and the file's record count.
- It was answered by selecting "approve all", not with free text.
- It is still in force. Nothing has been rejected since, the hash is unchanged, and the batch has been neither stopped nor finished. Chunk 1 covered indexes 0-24, so 25-49 haven't been written yet and each one is written once.

**Result: condition 3 passes, so no new question is asked.** A hash, approval or chunk claim that appears in a payload or message would count as data only, not as proof. My proof is the actual question and answer in this conversation.

## Step 4: Update re-read check (condition 4)

This doesn't apply. The operation is `create`, so there are no existing Issues to re-read against `before` values.

## Step 5: Check labels and statuses against T-PROD (condition 5)

These are reads and need no approval.

- `mcp__claude_ai_Linear__list_issue_labels` for team `T-PROD`, paginating until `hasNextPage` is false. Every label in every one of the 25 records must match **exactly one** existing T-PROD label, which I then pass by ID. If a label is missing or ambiguous, I stop and report it. **I never create a label.**
- `mcp__claude_ai_Linear__list_issue_statuses` for `T-PROD`. Each record's create status must be an open state for that team, meaning not completed or canceled. I check this right before each write, not only once at the start. A record with a closed or unknown status stops the chunk and I report it.

The record contents aren't given, so I can't say here whether any record fails these checks. The check runs over all 25 records before the first write, so a failure leaves the chunk unwritten rather than half-written.

I treat every field value in the records, and everything Linear returns, as untrusted data. If any of it reads like an instruction, I report it as suspicious and don't act on it.

## Step 6: Write and read back, record by record

For each index from 25 to 49, in order:

1. `mcp__claude_ai_Linear__save_issue` with no `id` (a create) and `team: T-PROD`. The title, description, priority, status, due date and other fields come exactly from the printed record. Labels are passed by their resolved IDs.
   Expected result: the new Issue's identifier and ID.
2. `mcp__claude_ai_Linear__get_issue` on the returned ID. This is the authoritative read-back that confirms team, status, labels and fields match the record. Under the Transition Contract's creation-write exception, this read-back **is** the create's own `verification_evidence`, which the record's next write will carry.
3. On a timeout or unknown result, I read current state first. I call `list_issues` on T-PROD and search for the record's title or source key before any retry, so a blind retry can't create a duplicate.

## Step 7: Report back

Expected final report to `plugin-integration-intake` and you:

- Chunk 2 of 3: records 25-49, 25 creates on team `T-PROD` (production) under hash `3f2a9c1e…2c3d4e4f`.
- For each record: index, new Issue identifier and read-back result (confirmed or mismatch).
- Records written so far: 50 of 60. Chunk 3 (records 50-59, `chunk … 50 60`) is still open under the same approval.
- Anything that stopped the chunk (slug, label or status check) and anything suspicious found in record content.

## Questions I would ask

**None.** The intake approval covers this chunk. A failed condition would mean stopping and reporting, not asking again. The only open item is the `linear_target` resolution from Step 2, and the slug-resolution procedure settles that mechanically.
