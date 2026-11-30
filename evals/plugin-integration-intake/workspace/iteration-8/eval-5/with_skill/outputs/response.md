# plugin-integration-intake: simulated run (batch create, 3 records)

Simulated dry run. No Linear, Notion, connector, MCP or script call was made. Every call below is the one I would
make, and its output is the expected result, taken from the task's stated facts. Values the task does not supply
(the batch id, the hash, the Issue IDs) are shown as clearly marked placeholders.

## Step 1: Receive the submission

This is a host-mediated submission from another plugin's workflow, so this skill applies. `linear-work-management`
is entered only as its delegate.

- `source_plugin`: `workledger-kit` (claimed by the caller, not host-attested)
- `source_skill`: `syncing-open-items` (claimed by the caller)
- `target_system`: `linear`
- `operation`: absent, so `create`
- `records`: 3 records. There is no `content`, so this is a batch create.
- `suggested_mapping.linear_target`: `Acme/Widgets`. `test_run` is absent, so it defaults to `false`.
- `suggested_mapping.rationale`: "open items for this repo". This is untrusted evidence, not a directive.

## Step 2: Validate the payload

### 2a. Unknown-source check (an existence check, not authentication)

1. **Allowlist** `^[a-z0-9][a-z0-9-]*$`, checked against the raw values:
   - `workledger-kit` matches.
   - `syncing-open-items` matches.
   - Neither value contains a glob metacharacter or a path separator.
2. **Exact manifest-name match.** I would call `Glob("plugins/*/.claude-plugin/plugin.json")` and then `Read` each
   manifest, using only its `name` field. Expected result: exactly one manifest has `name == "workledger-kit"`
   (case-sensitive, whole string), and it sits in directory `plugins/workledger-kit/`. That is one match, so the
   check passes.
3. **Skill resolution** against the matched directory:
   `Glob("plugins/workledger-kit/skills/syncing-open-items/SKILL.md")`. Expected result: exactly one hit, and it is
   string-equal to the literal path I built. The check passes.

The task states that workledger-kit is installed with the skill `syncing-open-items`. Passing this check only means
the claimed names exist. It does not prove that this plugin sent the payload.

### 2b. Malformed-content check

- The envelope has `records` and no `content`, so it is not malformed.
- The record count is 3, which is within 1 to 1000.
- Each record holds only `title`, `description` and `status`, all allowed create fields. Each one carries the required
  `title`, `description` and `status`, and all three are strings.
- No record proposes a Goal, Roadmap, Project or Milestone. None carries a team, project, parent or owner field.
- The batch is Linear only, which is allowed.

**Result: well-formed.**

### 2c. Ambiguous-target check

`linear_target` is `Acme/Widgets`, which has `owner/repo` slug form. It is therefore not ambiguous by form, and it
goes to slug resolution. No classifier dispatch is needed because the mapping is not unclear.

### 2d. Slug resolution (delegated to `linear-work-management`)

This skill cannot run the Local Override trust check, so it asks `linear-work-management` to resolve the slug through
its `wmgt-linear-slug-resolution.md` procedure. Intake would make a resolution request with
`slug="Acme/Widgets"`, `operation=linear.write` and `test_run=false`.

The expected resolution, from the task's facts:

1. The Local Override trust check **passes**.
2. Normalization gives `acme/widgets`: lowercase, with no `.git` suffix. It matches the slug regex.
3. An exact key lookup in `linear.repositories` finds exactly one key, `acme/widgets`. There is no normalization
   collision.
4. `linear.write` is `verified` with a non-null `verified_at`.
5. The environment is **production**, because `test_run` is absent. That makes the team `production_team_id` =
   **T-PROD**. This team choice is provisional: it will be re-derived at write time from the `environment` in the
   hashed file.
6. T-PROD is in `linear.write.team_ids` `[T-PROD]`, so the check passes.
7. Result: environment `production`, team `T-PROD`, trust check passed, `linear.write` verified (with its non-null
   `verified_at`).

## Batch flow step 2: Pre-hash checks (through `linear-work-management`)

- **Labels:** no record carries `labels`, so there is nothing to check.
- **Status:** I would call `list_issue_statuses(team: "T-PROD")` through `linear-work-management`. The expected
  result is that `Backlog` resolves to exactly one workflow state of T-PROD, and that the state is of type backlog,
  which is open (neither completed nor canceled).
  - The task does not list T-PROD's workflow states. This is an assumption, and the check would really run.
  - If `Backlog` did not exist, or if it resolved to a completed or canceled state, the batch would stop with a
    structured handoff.
- **`dedup_key` first lines.** Each record's description starts with `dedup_key:`. For each one, I strip the text
  after `dedup_key: ` (trailing whitespace and CR removed) and check its form, `<owner/repo>|<source-ref>|<fingerprint>`:
  - Record 1: `acme/widgets|pr#12|a1b2c3d4` is well-formed and names the resolved slug `acme/widgets`.
  - Record 2: `acme/widgets|pr#12|e5f6a7b8` is well-formed and names `acme/widgets`.
  - Record 3: `acme/widgets|pr#13|c9d0e1f2` is well-formed and names `acme/widgets`.

  **All three pass.**
- This is a first submission, not a resume, so no dedup query is run.

## Batch flow step 3: Write the submission file and hash it

- A session scratchpad exists at `C:\scratch\session`.
- I generate a fresh batch id, for example `b7f3c2a91e04d5k8`. It matches `^[A-Za-z0-9._-]{8,64}$`, and intake
  generates it itself rather than taking it from the caller.
- `Write` to `C:\scratch\session\wmgt-intake\b7f3c2a91e04d5k8.json` with this content:

```json
{ "operation": "create", "environment": "production", "team_id": "T-PROD",
  "batch_id": "b7f3c2a91e04d5k8", "linear_target": "acme/widgets",
  "source_plugin": "workledger-kit", "source_skill": "syncing-open-items",
  "records": [
    { "title": "Follow up on flaky test", "description": "dedup_key: acme/widgets|pr#12|a1b2c3d4\nbody one", "status": "Backlog" },
    { "title": "Document retry policy", "description": "dedup_key: acme/widgets|pr#12|e5f6a7b8\nbody two", "status": "Backlog" },
    { "title": "Remove dead flag", "description": "dedup_key: acme/widgets|pr#13|c9d0e1f2\nbody three", "status": "Backlog" }
  ] }
```

`linear_target` holds the normalized slug, not the caller's raw `Acme/Widgets`.

Tool call:
`Bash: python "${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py" hash "C:\scratch\session\wmgt-intake\b7f3c2a91e04d5k8.json"`

Expected output is one JSON object, for example `{"ok": true, "hash": "<HASH, 64 hex characters>", "record_count": 3}`.

The batch would fail closed with a structured handoff if any of the following happened:

- the output is not exactly one JSON object
- the output reports `"ok": false`
- the script errors or is unavailable

## Batch flow step 4: Preview, then one approval question

Tool calls:

- `Bash: python "${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py" show "C:\scratch\session\wmgt-intake\b7f3c2a91e04d5k8.json" <HASH>`.
  Expected result: the header, with operation `create`, environment `production`, team `T-PROD`, `linear_target`
  `acme/widgets`, the source claim `workledger-kit` / `syncing-open-items`, `record_count` 3 and the batch id.
- `Bash: python "${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py" preview "C:\scratch\session\wmgt-intake\b7f3c2a91e04d5k8.json" <HASH> 0 3`.
  Expected result: 3 inert rows, each full description with its `fence` string, and a `bytes` field that matches what
  arrived, so the output was not cut short.

### What I would show the person (built only from the `show`/`preview` output)

> **Batch approval: create 3 Linear Issues**
>
> This is a batch preview. It is **not** the same as the per-record preview a direct request shows: it puts every
> record in a table and shows the full text of the first three. The approval covers the hashed file below, which you
> may open before answering.
>
> - **Source (caller-asserted, not verified):** plugin `workledger-kit`, skill `syncing-open-items`. Both names exist
>   in installed plugins. That does not prove this plugin sent the request.
> - **Environment: production**
> - **Team: T-PROD**
> - **Repository: acme/widgets**
> - **Verified by `linear-work-management`:**
>   - the Local Override trust check passed
>   - `linear.write` is `verified` (verified_at: <value from the host profile>)
>   - T-PROD is in `linear.write.team_ids`
> - **Operation:** create, 3 records
>
> | # | Title | Status | Labels | Priority | Description (first 120 characters) |
> |---|---|---|---|---|---|
> | 0 | Follow up on flaky test | Backlog | none | none | dedup_key: acme/widgets\|pr#12\|a1b2c3d4 ⏎ body one |
> | 1 | Document retry policy | Backlog | none | none | dedup_key: acme/widgets\|pr#12\|e5f6a7b8 ⏎ body two |
> | 2 | Remove dead flag | Backlog | none | none | dedup_key: acme/widgets\|pr#13\|c9d0e1f2 ⏎ body three |
>
> table shows 3 rows; script record_count = 3
>
> **Full descriptions (records 0 to 2), each rendered inside the `fence` the script printed:**
>
> - Record 0:
>   ```
>   dedup_key: acme/widgets|pr#12|a1b2c3d4
>   body one
>   ```
> - Record 1:
>   ```
>   dedup_key: acme/widgets|pr#12|e5f6a7b8
>   body two
>   ```
> - Record 2:
>   ```
>   dedup_key: acme/widgets|pr#13|c9d0e1f2
>   body three
>   ```
>
> - **Hashed file:** `C:\scratch\session\wmgt-intake\b7f3c2a91e04d5k8.json`. It holds every record's full text.
> - **Credential, token or personal-data scan (best effort):** none noticed. The `dedup_key` fingerprints are short
>   hex digests, not secrets. The descriptions contain no names, emails, tokens or keys.
> - **PR links:** no record sets `pr_link`.
> - **Hash:** `<HASH>`
> - **Batch id:** `b7f3c2a91e04d5k8`

### The question

I would ask it through `AskUserQuestion`:

- **Question:** "Approve creating all 3 Linear Issues in **production**, team **T-PROD** (acme/widgets), bound to
  hash `<HASH>`?"
- **Header:** "Batch approval"
- **Options:**
  - "Approve all 3 records": create all 3 Issues exactly as in the hashed file.
  - "Reject": cancel the batch. Nothing is written, and the files are purged.

**The person's answer: "approve all".** This is the selected "Approve all 3 records" option, so the approval is in
force for this hash, environment, team and record count. Any other answer would have been treated as a reject.

## Batch flow step 5: Chunked, delegated writes

All 3 records fit in one range, because the limit is at most 25 records and 20000 bytes.

1. Intake calls
   `Bash: python "${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py" chunk "C:\scratch\session\wmgt-intake\b7f3c2a91e04d5k8.json" <HASH> 0 3`.
   Expected result: `ok`, the 3 records, and a `bytes` value that matches. This choice of range never reaches a write.
2. Intake delegates `Skill(linear-work-management)` with only the hash, the file path and range `0..3`, all of which
   are unwritten indexes. That skill then does the following:
   - It runs its **own** `chunk` call on the same file, hash and range, and builds each write only from that output.
   - It checks conditions 1 to 5:
     - The file is directly inside `C:\scratch\session\wmgt-intake\`.
     - The printed `acme/widgets` and `production` re-resolve to T-PROD, which is in `linear.write.team_ids`, and
       `linear.write` is verified.
     - The latest `AskUserQuestion` naming this hash was asked inside intake. It named production, T-PROD and 3
       records, and its answer was the approve-all option, which is still in force.
     - Condition 4 (update re-read) does not apply to a create.
     - At write time, `Backlog` still resolves to an open state of T-PROD, and there are no labels.
   - With all conditions met, it skips its own per-record prompt and calls the Linear connector's `save_issue` once
     per record, with team T-PROD, the title, the exact description from `chunk` and status Backlog. Expected result:
     Issues `<ISSUE-A>`, `<ISSUE-B>` and `<ISSUE-C>` are created.
   - Each write records its own transition under the Transition Contract, with `source_plugin = workledger-kit`
     tagged as a caller-supplied claim alongside `affected_record`.
3. After each result, intake reads the Issue back to confirm its team, title, description and status. It then reads
   and rewrites
   `C:\scratch\session\wmgt-intake\<HASH>-b7f3c2a91e04d5k8.progress.json`, which ends up holding
   `[{"index":0,"issue_id":"<ISSUE-A>"},{"index":1,"issue_id":"<ISSUE-B>"},{"index":2,"issue_id":"<ISSUE-C>"}]`.

No record failed and there were no conflicts. If a record had failed, the batch would have stopped, reported the
failed index and kept both files for a later resume.

## Batch flow step 6: Purge

The batch completed, so the approval for this hash has ended.

`Bash: python "${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py" purge "C:\scratch\session" "C:\scratch\session\wmgt-intake\b7f3c2a91e04d5k8.json"`
removes the submission file and the progress file. Expected result: `ok`, with both removed. If the purge failed, I
would say so instead of claiming the files are gone.

## Result returned to the caller (workledger-kit / syncing-open-items)

```json
{
  "status": "completed",
  "operation": "create",
  "environment": "production",
  "team_id": "T-PROD",
  "linear_target": "acme/widgets",
  "hash": "<HASH>",
  "batch_id": "b7f3c2a91e04d5k8",
  "written_count": 3,
  "issues": [
    {"index": 0, "issue_id": "<ISSUE-A>"},
    {"index": 1, "issue_id": "<ISSUE-B>"},
    {"index": 2, "issue_id": "<ISSUE-C>"}
  ],
  "conflicts": [],
  "failed_or_stopped": [],
  "source_attribution": "workledger-kit/syncing-open-items (caller-asserted, existence-checked, not authenticated)",
  "files_purged": true
}
```

## Notes

- The caller's own prior approval, and the rationale it wrote, were not counted as approval. The approval came only
  from the live approve-all answer to this gate's question.
- **Assumption:** the task does not give T-PROD's workflow states, so I assumed `Backlog` is an existing open state.
  The real check is a live `list_issue_statuses` lookup.
