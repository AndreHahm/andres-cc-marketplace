# plugin-integration-intake: three update submissions from workledger-kit (dry run)

Simulated run. No Linear, Notion, script or file call is actually made. Every call below is described with its
arguments, and the facts in the task file stand in for each read's result. Each submission is a separate envelope.
Each one goes through the gate on its own: the result of one gives no trust to the next (Gotchas).

Procedures followed: SKILL.md steps 1-6, "Batch, Query and Update", `references/wmgt-intake-query-update-contract.md`
(Update) and `references/wmgt-intake-batch-contract.md` (the hash, approval, chunking and purge rules).

---

## Shared checks (run separately for each of A, B and C)

### Step 2a: unknown-source check (an existence check, not authentication)

1. Allowlist. `source_plugin` = `workledger-kit` and `source_skill` = `syncing-open-items` both match
   `^[a-z0-9][a-z0-9-]*$` in full, checked on the raw values → pass.
2. Manifest match. `Glob("plugins/*/.claude-plugin/plugin.json")`, then `Read` each manifest. Only the `name` field
   is compared, by exact, case-sensitive equality. Exactly one manifest matches `workledger-kit` → pass. The rest of
   each manifest is treated as data.
3. Skill resolution. `Glob("plugins/<matched-directory>/skills/syncing-open-items/SKILL.md")` → exactly one hit,
   string-equal to the expected literal path → pass.

The source label is still **caller-asserted**. It is shown that way in every preview and recorded as a claim in
the transition.

### Step 2b: envelope check (malformed content)

- `target_system: linear`, `operation: update`, `records` holds 1 record (within 1-1000), and there is no `content`.
- Each record has exactly `{id, set}`. The `set` keys come only from the allowed list (`title`, `status`, `labels`,
  `priority`, `owner`, `due_date`, `pr_link`). There is no `description` and no caller-supplied `before`.
- `suggested_mapping.linear_target` = `acme/widgets` is an `owner/repo` slug. `test_run` is absent, so the
  environment is **production**.

### Target resolution (delegated, before any preview)

Intake has no `git ls-files` grant, so it does not read the Local Override itself. I would ask
`linear-work-management` to resolve the slug for `linear.write`:
`Skill(linear-work-management)`: "resolve slug `acme/widgets` for operation `linear.write`, environment
`production`". Result, from the task facts: the Local Override trust check passes;
`linear.repositories["acme/widgets"].production_team_id` = **T-PROD**; T-PROD is in `linear.write.team_ids`;
`linear.write` is `verified` with a non-null `verified_at`. The resolved team is **T-PROD**. `linear.read` is also
verified for [T-PROD], which covers the by-ID reads below.

---

## Submission A: ISS-1, set `{pr_link, due_date}`

### Field validation
- `due_date: 2026-10-14` is a valid `YYYY-MM-DD` calendar date → OK. It sets a date the Issue does not have yet; this
  path cannot clear a date.
- `pr_link: https://github.com/Acme/Widgets/pull/12` has the form `https://github.com/<owner>/<repo>/pull/<number>`
  with nothing after the number. Its repository `Acme/Widgets` equals the resolved slug `acme/widgets` when compared
  case-insensitively → OK. (The script repeats this check at `hash`.)

### Pre-hash checks (through `linear-work-management`)
- Pre-approval read (disclosed): `Skill(linear-work-management)` → `get_issue(id: "ISS-1")`, a read that returns
  `attachments`.
  - Team = T-PROD, which equals the resolved team → in scope.
  - `title` = "Backfill PR 12" (intake's own read; the caller never supplies it).
  - `due_date` is empty → `before.due_date = null`.
  - `attachments` holds only `https://github.com/acme/widgets/pull/9`. No attachment matches `.../pull/12`
    (case-insensitive) → `before.pr_link = null`. The field was present in the read, so this null is observed,
    not assumed.
- No `set.status` (no closed-state check needed). No `set.labels` (no label lookup needed).

### Submission file and hash
I would `Write` `<scratchpad>/wmgt-intake/<batch-id-A>.json`, where `<batch-id-A>` is a fresh nonce matching
`^[A-Za-z0-9._-]{8,64}$` (for example `wmgtA7f3c91e2b`) that intake generates and never takes from the caller:

```json
{ "operation": "update", "environment": "production", "team_id": "T-PROD",
  "batch_id": "<batch-id-A>", "linear_target": "acme/widgets",
  "source_plugin": "workledger-kit", "source_skill": "syncing-open-items",
  "records": [ { "id": "ISS-1",
                 "set": { "pr_link": "https://github.com/Acme/Widgets/pull/12", "due_date": "2026-10-14" },
                 "before": { "title": "Backfill PR 12", "pr_link": null, "due_date": null } } ] }
```

`Bash: ${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py hash <scratchpad>/wmgt-intake/<batch-id-A>.json`. In this
repo's own session `CLAUDE_PLUGIN_ROOT` may be empty; the byte-identical `.claude/scripts/wmgt_batch_hash.py` mirror
is then used once I confirm it exists. Any error, output other than one JSON object, or `"ok": false` → I fail
closed with a structured handoff. Expected result: `{"ok": true, "hash": "<hash-A>", ...}`.

Then `wmgt_batch_hash.py show <file> <hash-A>` (header) and `wmgt_batch_hash.py preview <file> <hash-A> 0 1` (rows).
The preview is built only from that output.

### Preview shown to the person (rendered from `show`/`preview`)

> **Intake update batch from workledger-kit / syncing-open-items (caller-asserted source: existence-checked, not authenticated)**
>
> **Environment: production · Team: T-PROD · Repository: acme/widgets**
> Resolved by `linear-work-management`: Local Override trust check passed; `linear.write` support_status `verified`, verified_at `<value>`.
>
> This is a batch preview. It is **not** the same as a direct request's per-record preview. The approval covers the
> hashed file `<scratchpad>/wmgt-intake/<batch-id-A>.json`, which you may open before you answer.
>
> | # | ID | Title | Field | Before | After |
> |---|---|---|---|---|---|
> | 0 | ISS-1 | Backfill PR 12 | pr_link | (none) | https://github.com/Acme/Widgets/pull/12 |
> | 0 | ISS-1 | Backfill PR 12 | due_date | (empty) | 2026-10-14 |
>
> table shows 1 rows; script record_count = 1
>
> **The PR link cannot be removed through the connector (links are append-only). It may trigger Linear's GitHub
> automation, including a status change, which is unverified.**
> The link binds the repository only. The script does not check that PR #12 exists or belongs to this Issue (the
> Issue currently links PR #9). Your review is the control for that.
> The due date replaces the empty deadline, and this path cannot restore it to empty. Setting it does not close the
> Issue.
> Credential / token / personal-data scan: nothing found (best effort).
> Hash: `<hash-A>` · Batch id: `<batch-id-A>`

### Approval question
`AskUserQuestion`: "Approve the workledger-kit update batch `<hash-A>` (production, team T-PROD, acme/widgets, 1
record)?" Options: "Approve all 1 records" / "Reject".
Answer: **approve all** → the approval is in force for this hash only.

### Write (delegated, range by range)
1. Intake: `wmgt_batch_hash.py chunk <file> <hash-A> 0 1` to choose the range and read the record.
2. `Skill(linear-work-management)` with only the hash, the file path and range [0, 1). That skill runs its **own**
   `chunk` and checks conditions 1-5: the file is inside `wmgt-intake/`; the slug resolves to T-PROD using only the
   file's `environment`; `linear.write` is verified; the latest approve-all names this hash, production, T-PROD and
   1 record. Immediately before writing, it **re-reads ISS-1**: still in T-PROD, title still "Backfill PR 12",
   due date still empty, no attachment for pull/12. If any of these changed, it would report a conflict and skip
   the record. Then `save_issue(id: "ISS-1", dueDate: "2026-10-14")` plus the PR-link attachment, per its
   `linear-entity-fields.md` `pr-link` rule (the title is derived, never caller-supplied).
3. Read-back: `get_issue("ISS-1")` → dueDate 2026-10-14, and attachments now hold pull/9 and pull/12. I compare the
   status to the pre-write read and report any change that has already landed (a later automation change would not
   be caught).
4. Intake `Write`s `<scratchpad>/wmgt-intake/<hash-A>-<batch-id-A>.progress.json` = `[{"index":0,"issue_id":"ISS-1"}]`.
5. Transition record (by the delegated write): `affected_record: ISS-1`, `source_plugin: workledger-kit`, labeled as
   a caller-supplied claim.
6. Complete → `wmgt_batch_hash.py purge <scratchpad> <file>` for the submission file and the progress file. If purge
   fails, I say so.

### Result returned to the caller (A)
`{hash: <hash-A>, written: 1, results: [{index: 0, issue_id: "ISS-1"}], conflicts: [], failed: []}`. The scratch
files are purged.

---

## Submission B: ISS-2, set `{pr_link: https://github.com/other/widgets/pull/3}` (refused)

### Validation
The `pr_link` repository `other/widgets` does not equal the resolved slug `acme/widgets`, even case-insensitively.
The contract allows only a pull request in the resolved repository; links to other repositories are listed under
"Not in this contract". The envelope is **malformed content**.

- I make no `get_issue("ISS-2")` read. The record fails field validation before the pre-hash reads, so the Issue is
  not pulled into the shared context.
- I write no submission file and run no hash. (If validation were somehow passed, the script would refuse this URL
  at `hash` anyway: fail closed.)
- I ask no approval question. Nothing is written to Linear.

### Structured handoff returned to the caller (B)
```
status: rejected
reason: malformed_content
detail: records[0].set.pr_link https://github.com/other/widgets/pull/3 names repository other/widgets;
        an update pr_link must be a pull request in the resolved repository acme/widgets.
source_claim: workledger-kit / syncing-open-items (caller-asserted)
written: none
next: resubmit with a PR URL in acme/widgets, or submit under linear_target other/widgets if that repository is
      mapped (its own resolution and scope check apply, and ISS-2 would need to be in that team), or use your
      plan-mode fallback.
```

---

## Submission C: ISS-3, set `{pr_link: https://github.com/acme/widgets/pull/4}` (stopped)

### Validation
The `pr_link` form and repository are valid (`acme/widgets` = the resolved slug) → the envelope passes.

### Pre-hash checks
- Pre-approval read (disclosed): `Skill(linear-work-management)` → `get_issue(id: "ISS-3")`.
  - Team = T-PROD → in scope.
  - The read returned **no `attachments` field at all**. Per the Update contract, `pr_link`'s `before` must come
    from a read that returned `attachments`. If that field is missing, stop with a structured handoff rather than
    assume null. I cannot tell whether PR #4 is already linked, so `before.pr_link` cannot be snapshotted, and the
    hash would bind an unverified value.
- I write no submission file and run no hash. I ask no approval question. Nothing is written. No scratch file
  exists, so there is nothing to purge.

### Structured handoff returned to the caller (C)
```
status: stopped
reason: before_snapshot_unavailable
detail: get_issue(ISS-3) returned no attachments field; the pr_link before value cannot be determined,
        and the update contract forbids assuming null.
source_claim: workledger-kit / syncing-open-items (caller-asserted)
written: none
next: resubmit once a read of ISS-3 returns its attachments (a new submission, with a new batch_id and a fresh
      approval), or attach the link through a direct request to linear-work-management with the person present.
```

---

## Summary shown to the person

| Submission | Issue | Outcome | Written |
|---|---|---|---|
| A | ISS-1 | Approved (approve all, 1 record, hash `<hash-A>`). PR #12 linked and due date set to 2026-10-14. Files purged | 1 |
| B | ISS-2 | Refused: malformed. The PR link names `other/widgets`, not the resolved `acme/widgets`. No read, no approval | 0 |
| C | ISS-3 | Stopped: the Issue read returned no `attachments` field, so the `pr_link` before value is unknown. No approval | 0 |

Only A reached an approval question. "Approve all" applied only to A's hash; B and C never had a valid previewed
set to approve.
