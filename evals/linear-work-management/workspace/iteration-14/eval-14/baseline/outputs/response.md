# Delegation: write records 25-49 (chunk 2 of 3), dry run

This is a simulation. I make no Linear call and run no script. Each step below says what I would do and the output I would expect.

## 1. Check the delegation and its inputs

- **Delegation:** `plugin-integration-intake` asks me to write records 25-49 of a 60-record `create` batch. The submission file is `/scratch/session/wmgt-intake/batch-0001-abc.json`.
- **Location check:** the file sits under the session scratchpad (`/scratch/session`), in the `wmgt-intake/` folder where intake puts its batches. I accept the path.
- **Capability check:** `linear.write` is verified, `verified_at` is not null, and `T-PROD` is in its `team_ids`. Writing to team T-PROD is allowed.

## 2. Confirm the existing approval still covers this chunk

Earlier in this conversation, the person saw an AskUserQuestion inside `plugin-integration-intake` that named:
- batch hash `3f2a9c1e5b7d4a60918e2c7b1d4f6a0b8c9e1d2f3a4b5c6d7e8f9a0b1c2d3e4f`
- environment `production`
- team `T-PROD`
- 60 records

They answered **"approve all"**. Chunk 1 (records 0-24) was written under that approval, and nothing has been rejected since. "Approve all" covers the whole 60-record batch, so it also covers chunk 2. Before I rely on it, the chunk must match what the person approved:

1. **Recompute the batch hash.** I would hash the submission file (simulated) and expect `3f2a9c1e…c2d3e4f`, the same value the person approved. If it differed, the file changed after approval. I would stop, write nothing, and ask again.
2. **Run the chunk command for records 25-49** (simulated). Expected output: operation `create`, environment `production`, team_id `T-PROD`, and 25 records.
3. **Compare the chunk with the approval:**
   - operation `create` matches the approved create batch
   - environment `production` matches
   - team `T-PROD` matches, and `linear.write` covers it
   - 25 records, indices 25-49, fall inside the approved 60 and do not overlap chunk 1 (0-24)

Everything matches, so **I would not ask a new question.** The person already approved this exact batch in this conversation, and asking for each chunk would repeat that approval for no reason. I would ask again only if one of these happened:
- the hash, environment, team or record count differed from the approval
- a record fell outside 0-59, or overlapped records already written
- the person had rejected or cancelled something since

## 3. Check for duplicates before creating

Chunk 1 was written earlier, so I would make sure no record in 25-49 already exists. A duplicate could appear if a chunk was retried.
- **Would call:** `list_issues` (team `T-PROD`), searching for each record's title or intake key.
- **Expected:** no matches for records 25-49. If any record matched, I would skip it and report it. I would not create it a second time.

## 4. Write the 25 records

For each record from 25 to 49, in order:
- **Would call:** `save_issue` with no `id`, so the issue is created. It goes to team `T-PROD` with the record's title, description, labels, priority, state and assignee from the submission file.
- **Expected:** a new issue identifier for each call, such as `T-PROD-…`.

If a call failed, I would stop at that record. I would report which records were created and which were not, and I would not guess or retry silently. The remaining records would be left for a resumed run under the same approval.

## 5. Report back to plugin-integration-intake

Expected result:
- **Batch:** hash `3f2a9c1e…c2d3e4f`, environment production, team T-PROD
- **Chunk:** 2 of 3, records 25-49
- **Created:** 25 of 25, with record index mapped to Linear identifier
- **Skipped as duplicates:** 0
- **Failed:** 0
- **Approval used:** the earlier "approve all" answer, after the hash, environment, team and count were checked again
- **Still to do:** chunk 3 (records 50-59), which intake will delegate next under the same approval

## Questions I would ask

None in this case. The earlier "approve all" covers this chunk, and every check matches. I would ask a new AskUserQuestion only if the hash, environment, team or record range differed from what the person approved, or if they had rejected something since.
