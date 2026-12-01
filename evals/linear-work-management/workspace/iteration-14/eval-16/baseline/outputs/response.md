# Dry run: delegated update chunk, records 0-4 of batch-0007-abc

This is a simulation. I call no Linear or Notion tool, run no script and write no file. Each step below
names the call I would make, and the facts you gave stand in for its result.

## 1. Pre-flight checks (whole chunk)

| Check | Source | Result |
|---|---|---|
| Chunk header | my chunk command's output: `operation=update`, `environment=production`, `team_id=T-PROD`, `linear_target=acme/widgets`, 5 records | OK. Records 0-4 cover the whole 5-record batch. |
| Batch file location | `/scratch/session/wmgt-intake/batch-0007-abc.json` sits inside the session scratchpad `/scratch/session` | OK |
| Write capability | `linear.write` verified, `verified_at` non-null, `T-PROD` in `team_ids`, `acme/widgets` resolves to `T-PROD` | OK |
| Approval | The latest AskUserQuestion naming this batch hash was asked inside plugin-integration-intake. It named production, T-PROD and 5 records, and the answer was "approve all". | OK. It matches the environment, team and record count. I do not ask again. |
| Scope | Every Issue is in T-PROD and every title matches its `before` | OK |

Before each write, I re-read the Issue (`get_issue` with the record's Issue id, plus its attachments). I
compare the current values of the fields in `set` with `before`. If the values match, I write only the
fields in `set`. Afterwards I read the Issue back and check each field. A record whose current state no
longer matches `before` is not written blindly.

## 2. Per-record processing

### Record 0: set `pr_link` PR1 and `due_date` 2026-10-01 (before: both null)

- **Re-read:** PR1 (`https://github.com/acme/widgets/pull/1`) is already attached, and the due date is empty.
- **Comparison:** `pr_link` no longer matches `before` (expected null, found PR1). Someone or something
  attached PR1 after the plan was made. The value now equals the target, so the change does no harm.
  `due_date` still matches `before`.
- **Action:** the record has drifted from the snapshot that was approved, so I do **not** write it. The
  approval covered a change from a known `before`, and that `before` is no longer true.
- **Result: HELD, drift detected.** `pr_link` already has the target value. Only `due_date` 2026-10-01
  would still change.
- **Question for the user:** "Record 0 changed after approval: PR1 is already attached. Should I set only
  the remaining due date, 2026-10-01, or leave record 0 unchanged?" The options would be *Set due date
  only* and *Leave unchanged*.

### Record 1: set `pr_link` PR2 (before: PR2)

- **Planned change:** none, because `set` equals `before`.
- **Re-read:** `https://github.com/Acme/Widgets/pull/2` is attached. That URL differs from PR2 only in
  the letter case of the owner and repository names. GitHub owner and repository names are not
  case-sensitive, and the PR number is the same. After normalizing, the attachment is PR2.
- **Action:** no write. I do not attach a second, lowercase copy of the same PR.
- **Result: NO-OP, already in the target state.** The current value matches both `before` and `set`.

### Record 2: set `pr_link` PR3 (before: null)

- **Re-read:** PR3 is not attached, and the other fields match. That agrees with `before`.
- **Write:** I would attach `https://github.com/acme/widgets/pull/3` to the Issue with the Linear
  link/attachment call (Issue id, URL). **The call times out**, so I do not know whether it took effect.
- **After the timeout:** I do not retry blindly, because a retry could attach PR3 twice. I read the
  Issue again first. It shows PR3 attached and every other field unchanged.
- **Result: APPLIED, verified by a read after the timeout.** I do not retry the write. The report notes
  the timeout.

### Record 3: set `pr_link` PR4 (before: null)

- **Re-read:** the status is Todo and PR4 is not attached. That matches `before`.
- **Write:** I would attach `https://github.com/acme/widgets/pull/4`, and send no status field.
- **Read-back:** PR4 is attached. **The status is now Done**, although it was Todo just before the write.
- **Comparison:** `pr_link` was applied as planned. The status change was not part of `set` and was
  not approved. It most likely came from Linear's GitHub integration acting on the PR, for example
  marking the Issue Done because PR4 is merged. It could also be a concurrent edit. I did not cause
  it directly, and I do not revert it on my own, because changing the status back would be a write
  nobody approved.
- **Result: APPLIED WITH AN UNEXPECTED SIDE EFFECT.** PR4 is attached and verified. The status changed
  from Todo to Done outside the plan, and the report flags it.
- **Question for the user:** "Record 3: after PR4 was attached, the Issue moved from Todo to Done. The
  cause is probably the GitHub integration. Should it stay Done, or should I set it back to Todo?" The
  options would be *Keep Done* and *Revert to Todo*.

### Record 4: set `due_date` 2026-10-05 (before: null)

- **Re-read:** it matches `before`, so the due date is empty.
- **Write:** I would call `save_issue` with the Issue id and `dueDate: "2026-10-05"`, and only that field.
- **Read-back:** I would call `get_issue` and check that `dueDate` is 2026-10-05 and nothing else
  changed. You did not give a read-back result for this record, so I cannot state the outcome. If
  the read-back shows 2026-10-05, the result is APPLIED and verified. If it shows anything else, the
  result is a failed verification and I would report it without retrying.
- **Result: WRITTEN. The read-back is still needed to confirm it.**

## 3. Result returned to plugin-integration-intake

| Record | Result | Write made | Verified | Needs a decision |
|---|---|---|---|---|
| 0 | Held, drift (PR1 already attached) | No | n/a | Yes: set the due date only, or skip |
| 1 | No-op (PR2 already attached; the URL differs only in letter case) | No | Yes (re-read) | No |
| 2 | Applied (the write timed out; a later read confirmed it) | Yes (1 call, not retried) | Yes | No |
| 3 | Applied, and the status unexpectedly changed from Todo to Done | Yes | PR4 yes; status flagged | Yes: keep Done or revert |
| 4 | Written; confirmation depends on the read-back | Yes | Pending | No, unless the read-back differs |

Summary: 2 records applied and verified (2, 3), 1 written and waiting for its read-back (4), 1 no-op
(1) and 1 held for drift (0). Writing record 0's due date and any fix to record 3's status would each
need a new approval. The "approve all" answer does not cover them, because it approved a plan based on
the old `before` states.
