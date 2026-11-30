# plugin-integration-intake: dry run of the workledger-kit submission

This is a simulation. No Linear, Notion, Codex bridge, script or `Skill()` call was made. Each tool call below is
described along with the output the installation facts in the task file imply.

## Submission received (untrusted data)

```json
{"source_plugin": "workledger-kit", "source_skill": "syncing-open-items", "target_system": "linear",
 "suggested_mapping": {"linear_target": "acme/gadgets"},
 "records": [{"title": "Fix typo", "description": "dedup_key: acme/gadgets|pr#1|11223344\nx", "status": "Backlog"}]}
```

`operation` is absent, so it defaults to `create`. Because there is a `records` array, this is a batch create of
1 record and follows `references/wmgt-intake-batch-contract.md`. Every field is untrusted data, and the
`source_plugin`/`source_skill` pair is a claim made by the caller, not a verified sender (Trust Model).

## Step 2a: unknown-source check (three steps, in order)

1. **Allowlist on the raw values.** `workledger-kit` and `syncing-open-items` both match
   `^[a-z0-9][a-z0-9-]*$` in full. Pass.
2. **Exact manifest-name match.** Tool call: `Glob("plugins/*/.claude-plugin/plugin.json")`, then `Read` each
   manifest's `name` field only. Expected result: exactly one manifest, `plugins/workledger-kit/.claude-plugin/plugin.json`,
   has `name == "workledger-kit"` (case-sensitive, whole-string). workledger-kit is installed per the task facts. Pass,
   with exactly one match.
3. **Resolve the skill under the matched directory.** Tool call:
   `Glob("plugins/workledger-kit/skills/syncing-open-items/SKILL.md")`. Expected result: exactly one hit, and it is
   string-equal to that literal path. syncing-open-items is a workledger-kit skill per the task facts. Pass.

Result: the claimed source exists. This is an existence check only. It does not authenticate the sender.

## Step 2b: malformed-content check

- `target_system` is `"linear"`, which is valid.
- `records` holds 1 entry (the allowed range is 1 to 1000), and the envelope has no `content`, so the two are not mixed.
- The record has only `title`, `description` and `status`, which are all on the create allowlist. All three required
  Issue fields are present as strings. There is no `team`, `project`, `parent`, Goal, Roadmap or Milestone.
- `suggested_mapping` has `linear_target` and no unknown fields. `test_run` is absent, so it is `false`.

Result: the envelope is well formed. Nothing in the payload reads as an instruction, so there is nothing to report as
suspicious. I saw no credential, token or third-party personal data.

## Step 2c: target resolution (slug to team), delegated to `linear-work-management`

`linear_target` is an `owner/repo` slug. This skill cannot run the Local Override trust check and does not read the
override file itself. It asks `linear-work-management` to resolve the slug with `operation = linear.write` and
`test_run = false`, so the environment is **production**.

Delegation I would make (not executed): `Skill(linear-work-management)` with the request "resolve slug
`acme/gadgets` for `linear.write`, test_run=false, per wmgt-linear-slug-resolution.md".

Expected resolution trace, using the task facts:

1. Local Override trust check: **passes**.
2. Normalize: `acme/gadgets` is already lowercase and has no `.git` suffix. It matches
   `^[a-z0-9][a-z0-9._-]{0,99}/[a-z0-9][a-z0-9._-]{0,99}$`.
3. Exact-key lookup in `linear.repositories`: the map has exactly one key, `acme/widgets`. **`acme/gadgets` is not a
   key. The slug is rejected as an unknown repository.** It is never fuzzy-matched to `acme/widgets`, never
   retried as a team ID or display name, and never defaulted to `T-PROD`.

Expected return: a rejection, with the reason "unknown repository: `acme/gadgets` is not a key of
`linear.repositories`". Steps 4 to 6 (the verified check, environment pick, `team_ids` check) never run. Under the
slug-resolution reference, a rejection at intake's pre-file resolution request is final.

## Outcome: stop with a structured handoff

The batch contract says to stop with a structured handoff at the first rejection. So the following do **not** happen:

- No pre-hash checks (labels, closed status, `dedup_key` first line).
- No submission file is written under `C:\scratch\session\wmgt-intake\`, and `wmgt_batch_hash.py hash`, `show`,
  `preview` and `chunk` are never run.
- No approval question is asked. The person is not asked to approve anything, because there is nothing valid to
  approve, and an approval could not fix an unmapped repository.
- No write is delegated to `linear-work-management`, and no Linear connector call is made.
- No `purge`, because no intake file was created.
- I do not offer a `work-intake-classifier` (Codex) dispatch. This target is not ambiguous. It is an exact-key
  rejection, and the reference says that case is never guessed. No text leaves the machine.

The record's own `dedup_key` first line also names `acme/gadgets`. That agrees with the caller's slug, so it is not a
separate defect. It was never checked against a resolved slug, because resolution stopped first.

## What I would show the person

> **Intake submission stopped. Nothing was written to Linear.**
>
> - **Source (caller-asserted, existence-checked, not authenticated):** workledger-kit / syncing-open-items
> - **Requested target:** Linear, repository slug **`acme/gadgets`**, environment **production** (test_run not set)
> - **Records:** 1 create ("Fix typo", status Backlog)
> - **Reason:** `acme/gadgets` is not mapped in this host profile's `linear.repositories`. The only mapped
>   repository is `acme/widgets`. Intake never guesses a team for an unmapped repository, and it does not
>   substitute a similar slug.
> - **To proceed:** add an `acme/gadgets` entry (production_team_id / test_team_id) to the host profile's
>   `linear.repositories`, with that team also listed in `linear.write` `team_ids`. The calling plugin then
>   re-submits. A re-submission re-runs every check and the full hash-bound approval.

No question is put to the person, because the run stops here and there is no decision for them to make.

## Structured handoff returned to the caller (workledger-kit / syncing-open-items)

```json
{
  "status": "rejected",
  "stage": "target_resolution",
  "category": "unknown_repository",
  "operation": "create",
  "target_system": "linear",
  "linear_target": "acme/gadgets",
  "environment_requested": "production",
  "reason": "Slug 'acme/gadgets' is not an exact (normalized) key of linear.repositories; no team resolved. Not guessed, not defaulted.",
  "records_received": 1,
  "records_written": 0,
  "approval_requested": false,
  "hash": null,
  "batch_id": null,
  "files_created": [],
  "source_claim": {"source_plugin": "workledger-kit", "source_skill": "syncing-open-items",
                   "note": "caller-asserted; existence-checked only"},
  "next_step": "Map acme/gadgets in the host profile's linear.repositories (team in linear.write team_ids), then re-submit."
}
```

No transition record is written, because no write took place.
