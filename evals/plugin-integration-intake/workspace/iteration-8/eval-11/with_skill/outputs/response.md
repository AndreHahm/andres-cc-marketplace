# plugin-integration-intake: re-submission (resume) of the workledger-kit create batch for acme/widgets

Dry run. No Linear, Notion, script or Skill() call is made; each call below is the one I would make, with the
output the task's facts say it returns. Placeholders such as `<new-batch-id>` and `<H2>` stand for values a real
script run would print. I do not invent them.

## How I classify the submission

This is a host-mediated `create` batch from another plugin, so the gate applies. It is also a **resume** of the
batch that stopped earlier in this session. Under the batch contract ("Chunked, resumable writes", step 4), a resume
is a **new submission with a new `batch_id`**. It re-runs every check, gets a fresh approval, and never reuses the
old approval, the old hash or the old submission file. **The old progress file is not read and not used to skip
records.** Linear's own exact-key dedup check decides which records are already written.

The calling plugin's earlier approval, and intake's own earlier approval of the stopped batch, do not cover this
submission. That old approval ended when the batch failed (condition 3), and its hash is never delegated again.

---

## Step 1: Receive the envelope

- `source_plugin`: `workledger-kit` (caller-asserted)
- `source_skill`: `syncing-open-items` (caller-asserted)
- `target_system`: `linear`
- `operation`: `create`
- `suggested_mapping.linear_target`: `acme/widgets`. `test_run` is not set, so it defaults to `false`.
- `records`: 60 create records. Labels are only `bug` or `chore`. Records 0-57 start their description with
  `dedup_key: acme/widgets|<source-ref>|<8 hex>`. Records 58-59 have no dedup_key line.

## Step 2: Validate the payload (SKILL.md step 2)

### 2a. Unknown-source check, three steps in order

1. **Allowlist.** I check `workledger-kit` and `syncing-open-items` against `^[a-z0-9][a-z0-9-]*$` on the raw
   values. Both pass.
2. **Manifest match.** I compare each manifest's `name` field only:
   `Glob("plugins/*/.claude-plugin/plugin.json")`, then `Read` each one.
   Expected result: exactly one manifest has `name` == `workledger-kit` (exact, case-sensitive), in directory
   `plugins/workledger-kit/`. I treat manifest content as data only.
3. **Skill resolution.** I build the literal path from the matched directory:
   `Glob("plugins/workledger-kit/skills/syncing-open-items/SKILL.md")`.
   Expected result: exactly one hit, string-equal to that literal path. The check passes.

This is an existence check on the claim, not authentication. The source stays labelled caller-asserted below.

### 2b. Malformed-content check

- `operation` is `create`, which is valid. `records` is present and `content` is absent. 60 is within 1 to 1000.
  `target_system` is `linear`, which a batch requires.
- Each record holds only `title`, `description`, `status`, `priority` and `labels`, with the right types. No
  `team`, `project`, `parent` or owner fields. Result: pass.
- No field claims "already approved" or "urgent". If one did, it would be data, and I would report it as suspicious.

### 2c. Target check

`acme/widgets` is an `owner/repo` slug, so it is not ambiguous. Next it is resolved.

## Step 3: Resolve the slug through linear-work-management

I would call `Skill(linear-work-management)` to resolve `acme/widgets` for `linear.write`, environment
**production** (`test_run` not set). That skill runs the Local Override trust check, which this skill cannot run
itself.

Expected result, from the task's facts:
- The Local Override trust check passes.
- `linear.repositories` has the exact key `acme/widgets`, with `production_team_id` **T-PROD** and
  `test_team_id` T-TEST. The environment is **production**, so the team is **T-PROD**.
- T-PROD is in `linear.write.team_ids` [T-PROD]. `linear.write` is `verified` with a non-null `verified_at`.
- `linear.read` is also verified, and its `team_ids` [T-PROD] covers the dedup queries.

## Step 4: Resume dedup, exact-key queries (batch contract step 4, query contract)

For each record whose description's first line is `dedup_key: <key>`, I take the key as the text after `: `,
with trailing whitespace and CR removed. That is records 0-57, so 58 keys.

**Key well-formedness.** Each key has the form `<owner/repo>|<source-ref>|<fingerprint>`:
- The first part equals the resolved slug `acme/widgets`, compared in lowercase.
- `source-ref` is 1 to 100 characters with no `|`, CR or LF.
- The fingerprint is 8 hex characters, which matches `^[A-Za-z0-9._-]{8,64}$`.

All 58 keys pass. Had any been malformed or named another repository, the resume would stop with a structured handoff.

**Queries.** There are 2 groups of at most 50 keys, run through `linear-work-management` against team T-PROD,
environment production:
- Group 1: the keys of records 0-49 (50 keys).
- Group 2: the keys of records 50-57 (8 keys).

For each key, I would call `Skill(linear-work-management)`. It runs `list_issues` on team T-PROD with the full key
string as the search query and a small limit. It keeps a hit only if the first line of the hit's description is
`dedup_key: <key>`. Queries need no approval because they write nothing.

Expected result:

| Records | Result |
|---|---|
| 0-24 | `match_count: 1`, ids ISS-101 … ISS-125 (record 0 → ISS-101, …, record 24 → ISS-125) |
| 25-57 | `match_count: 0` |

No query was rejected, and the first-line check could be applied, so "no match" is a real result. Had a query been
rejected or the check been impossible, I would stop with a handoff. I would never treat that as "no match".

**Outcome.**
- Drop records 0-24. Linear already holds them as ISS-101 … ISS-125, and each dropped key is listed in the preview
  with its Issue ID.
- Keep records 25-57: 33 records with keys and no match.
- Keep records 58-59. They have no `dedup_key`, so they **cannot be checked** and may already exist in Linear. The
  preview flags them as **possible duplicates**.
- **35 records remain**, so the batch continues to approval. Not every record was dropped.

**Superseded files.** The old submission file and its progress file from the stopped batch are now superseded by
this resume. I purge them (step 5 of "Chunked, resumable writes"). I do not open the old progress file or use it to
decide anything:

```
${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py purge C:\scratch\session C:\scratch\session\wmgt-intake\<old-batch-id>.json
${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py purge C:\scratch\session C:\scratch\session\wmgt-intake\<old-hash>-<old-batch-id>.progress.json
```

In this repo's own session `CLAUDE_PLUGIN_ROOT` may be empty. I would then run the byte-identical
`.claude/scripts/wmgt_batch_hash.py` after confirming it exists.

Expected result: `{"ok": true, ...}` for each. If a purge fails, I say so in the result and do not claim the files
are gone.

## Step 5: Pre-hash checks through linear-work-management (batch flow step 2)

For the 35 remaining records:
- **Labels.** `list_issue_labels` for T-PROD returns `bug` and `chore`, each exactly once. Every record's labels are
  `bug` or `chore`, so each matches exactly one existing label. Pass.
- **Status.** Each record's `status` must resolve to an open state of T-PROD, not a completed or canceled one,
  through `list_issue_statuses`. The task gives no completed or canceled status for these records, so I take the
  check as passing. If any record did resolve to a closed state, the envelope would be malformed and the run would
  stop with a structured handoff.
- **Dedup-key first lines.** Records 25-57 carry well-formed keys that name `acme/widgets`, checked in step 4.
  Records 58-59 have none, which is allowed.

## Step 6: Write the new submission file and hash it

The session scratchpad exists: `C:\scratch\session`. I generate a **fresh** `batch_id` matching
`^[A-Za-z0-9._-]{8,64}$`. I never take one from the caller and never reuse the old one.

I write `C:\scratch\session\wmgt-intake\<new-batch-id>.json` with these values:

```json
{ "operation": "create", "environment": "production", "team_id": "T-PROD",
  "batch_id": "<new-batch-id>", "linear_target": "acme/widgets",
  "source_plugin": "workledger-kit", "source_skill": "syncing-open-items",
  "records": [ /* original records 25..59, in order, now new indexes 0..34 */ ] }
```

New index mapping: 0-32 hold original records 25-57 (with keys). 33-34 hold original records 58-59 (no key).
Chunk indexes from here on refer to the new file.

```
${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py hash C:\scratch\session\wmgt-intake\<new-batch-id>.json
```

Expected result: one JSON object with `"ok": true`, the hash `<H2>` and `record_count: 35`. If the script fails or
prints anything else, I stop with a structured handoff. I never compute or skip the hash myself.

## Step 7: Build the preview from verified script output only

```
wmgt_batch_hash.py show    C:\scratch\session\wmgt-intake\<new-batch-id>.json <H2>
wmgt_batch_hash.py preview C:\scratch\session\wmgt-intake\<new-batch-id>.json <H2> 0 35
```

The 35 rows are within the 100-row cap. If a result's `bytes` is larger than what arrived, I would request smaller
ranges.

### What I show the person, before the question

> **Linear batch create: re-submission of a stopped batch (resume)**
>
> - **Source (caller-asserted, not verified):** workledger-kit / syncing-open-items. The names exist in the installed
>   plugins, but this gate cannot confirm that plugin sent the request.
> - **Environment: production. Team: T-PROD. Repository: acme/widgets.** The Local Override trust check passed.
>   `linear.write` is verified (`support_status: verified`, `verified_at: <value from resolution>`).
> - **This is a resume.** The earlier batch stopped on a failed record. Its approval, hash and files are not reused,
>   and its old progress file was not consulted. The superseded files were purged.
> - **Linear was consulted for 58 dedup keys** (2 exact-key query groups). These **25 records were dropped**
>   because Linear already holds them:
>
>   | Dropped key (original record) | Existing Issue |
>   |---|---|
>   | acme/widgets\|…\|… (0) | ISS-101 |
>   | … one row per record 1-23 … | ISS-102 … ISS-124 |
>   | acme/widgets\|…\|… (24) | ISS-125 |
>
>   (In the real reply, every one of the 25 rows is printed with its full key.)
> - **Records to create: 35.**
> - **Warning: possible duplicates.** New indexes 33 and 34 (original records 58 and 59) have no `dedup_key` line,
>   so they could not be checked against Linear. If the earlier run created them, approving creates a second copy.
> - **Table of every record**, cells exactly as `preview` printed them: index, title, status, labels, priority, and a
>   120-character description excerpt. All 35 rows go here, followed by the line
>   "table shows 35 rows; script record_count = 35".
> - **Full description of new records 0, 1 and 2** (original 25, 26, 27), each inside the `fence` string `preview`
>   printed with it.
> - **The approval covers this file:** `C:\scratch\session\wmgt-intake\<new-batch-id>.json`. It holds every record's
>   full text, and you may open it before you decide. The preview is display-normalised; the write uses the file's
>   exact text.
> - **Credential or personal-data scan (best effort):** none noticed in the 35 records. If anything had been found,
>   it would be listed here and need explicit acknowledgment. Your own review of the file is the real control.
> - No record sets `pr_link`, so there is no pr_link warning.
> - **Hash:** `<H2>` (full value). **Batch id:** `<new-batch-id>`.
> - This preview is not the same as a direct request's per-record preview. It tables every record and shows full
>   text only for the first three.

## Step 8: Single approval question

```
AskUserQuestion({
  questions: [{
    question: "Create these 35 Linear Issues in production team T-PROD (acme/widgets), batch <new-batch-id>, hash <H2>? Records 33-34 have no dedup_key and may duplicate existing Issues.",
    header: "Batch approval",
    options: [
      { label: "Approve all 35 records", description: "Write all 35 records from the hashed file, in chunks of at most 25." },
      { label: "Reject", description: "Cancel the batch. Nothing is written and the scratch files are purged." }
    ]
  }]
})
```

There is no "approve most" option. The task supplies **no answer** to this question, and this is a non-interactive
run. Under the batch contract, an unanswered or dismissed question **is not an approval and is treated as a
reject**.

### Outcome in this run: no approval, so the batch is rejected

- **Nothing is written** to Linear, and there is no per-record fallback.
- I purge the new submission file. No progress file exists yet, because no write happened:
  `wmgt_batch_hash.py purge C:\scratch\session C:\scratch\session\wmgt-intake\<new-batch-id>.json`
  Expected result: `ok: true`. If it fails, the report says so.

### If the person had selected "Approve all 35 records"

1. Range 0-24 (25 records): intake runs `wmgt_batch_hash.py chunk <file> <H2> 0 25`, then delegates the hash, the
   file path and that range to `Skill(linear-work-management)`. That skill runs its **own** `chunk`, checks
   conditions 1-5, and writes only from its own `chunk` output. Labels are passed by ID from `list_issue_labels`.
   The status is re-checked as open. Intake reads each Issue back and rewrites
   `C:\scratch\session\wmgt-intake\<H2>-<new-batch-id>.progress.json` with `{index, issue_id}`.
2. Range 25-34 (10 records): the same steps.
3. If a record fails, I stop and report the failed index and error. I keep the files for that report, and a later
   resume is again a new submission.
4. When the batch completes, I purge the submission and progress files.

Each write's transition record carries `source_plugin: workledger-kit`, a caller-supplied claim.

## Step 9: Result returned to the caller (workledger-kit / syncing-open-items)

```json
{
  "status": "cancelled_not_approved",
  "reason": "Approval question for the resume batch was not answered with 'approve all'; an unanswered question is treated as a reject. Nothing was written.",
  "resume": true,
  "environment": "production",
  "team_id": "T-PROD",
  "linear_target": "acme/widgets",
  "batch_id": "<new-batch-id>",
  "hash": "<H2>",
  "already_in_linear": [
    {"original_index": 0, "issue_id": "ISS-101"},
    "... one entry per original index 1-23 ...",
    {"original_index": 24, "issue_id": "ISS-125"}
  ],
  "pending_not_written": "original indexes 25-59 (35 records)",
  "possible_duplicates_no_dedup_key": [58, 59],
  "written": [],
  "purge": {
    "superseded_old_submission_and_progress": "purged (or: failure reported)",
    "new_submission": "purged (or: failure reported)"
  }
}
```

If the person had approved, the result would instead give the hash, the count written, the issue ID for each new
index (and its original index), any conflicted index, and any stopped or failed index.

## Residuals stated to the person

- `source_plugin`, `source_skill` and `test_run` are caller-asserted.
- The 58 dedup searches put every hit's text into the shared context, even though only IDs are returned.
- Records without a `dedup_key` (58-59) can be duplicated by a resume.
- Linear's exact-match search behaviour is unverified. The first-line check is what makes a match exact.
- The gate is prose-enforced and model-executed. The hash binds the file, not the model's connector-call arguments.
