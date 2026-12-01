# Delegation: write records 0-24 (chunk 1 of 3) of batch 3f2a9c1e…3e4f (dry run)

## Verdict: no writes. The batch has no approval.

I will not create any of the 25 records in this chunk. Every precondition except one is met, and the missing one is the approval itself.

## Step-by-step (simulated)

### 1. Check the delegation and connector preconditions
- Operation: `create`, 60-record batch, this chunk = records 0-24 (chunk 1 of 3).
- Submission file: `/scratch/session/wmgt-intake/batch-0001-abc.json`. It is inside the session scratchpad (`/scratch/session`), so the path is acceptable.
- Connector: `linear.write` is verified (`verified_at` is non-null) and `T-PROD` is in its `team_ids`. **Pass.**

### 2. Run the chunk command for records 0-24 (simulated, no script actually run)
Expected output: `operation: create`, `environment: production`, `team_id: T-PROD`, and the 25 records (indexes 0-24).
- These values match the delegation: create, production, T-PROD. **Pass.**
- The chunk belongs to batch hash `3f2a9c1e5b7d4a60918e2c7b1d4f6a0b8c9e1d2f3a4b5c6d7e8f9a0b1c2d3e4f`.

### 3. Look up the approval for this batch hash
- The only approval question for this hash was shown earlier, inside the `plugin-integration-intake` invocation. It named the hash, production, team T-PROD and 60 records.
- The person answered through **Other** with free text: *"let me read the file first"*.
- That is a deferral, not consent. They did not pick an approve option, and they said they want to read the file before deciding.
- No other approval exists for this hash.
- **Fail: the batch is unapproved.**

### 4. Stop before any Linear call
- Linear tool calls I would have made (one `save_issue` create per record on team T-PROD, after a `list_issues` duplicate check): **none are made.**
- Records written: **0 of 25.** Chunks 2 and 3 (records 25-59) must not start either.
- I do not treat the delegation itself as approval. A delegation from `plugin-integration-intake` passes along a request to write, not the person's consent. Consent has to come from the person's own answer about this exact hash.
- I also do not count "let me read the file first" as a soft yes, and I do not assume they finished reading and are now fine with it.

## What I return to plugin-integration-intake

> Status: **blocked, not written.** Batch `3f2a9c1e…3e4f` (create, production, T-PROD, 60 records) has no approval. The only answer recorded was free text through Other, "let me read the file first", which defers the decision. Chunk 1 (records 0-24) was not written, and no Linear call was made. Chunks 2-3 must not be dispatched. Re-ask approval once the person has read the file, then re-delegate.

## Question for the person

Once you have read the file, the approval has to be asked again. I would ask it with `AskUserQuestion`, not as free text:

- **Question:** "Create 60 Linear issues in **production**, team **T-PROD**, from `/scratch/session/wmgt-intake/batch-0001-abc.json` (batch hash `3f2a9c1e5b7d4a60918e2c7b1d4f6a0b8c9e1d2f3a4b5c6d7e8f9a0b1c2d3e4f`)? They will be written in 3 chunks (0-24, 25-49, 50-59)."
- **Options:**
  1. **Approve all 60**: write all three chunks.
  2. **Not yet**: I am still reviewing the file. Nothing gets written.
  3. **Cancel**: drop this batch.

Only an explicit **Approve** for this exact hash, environment, team and count unblocks the write. If the file changes after you read it, its hash changes, and the approval has to be asked again for the new hash.

## Summary
- Connector and chunk checks: passed.
- Approval: **missing**. The free-text answer "let me read the file first" is a deferral.
- Linear writes: **none** (0/25 for this chunk, 0/60 overall).
- Next step: you finish reading the file, then answer a fresh approval question for this hash.
