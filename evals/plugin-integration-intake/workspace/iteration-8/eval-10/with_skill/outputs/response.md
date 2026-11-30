# plugin-integration-intake: dry run, eval 10

Simulated run. I made no Linear, Notion, Codex or script calls and invoked no `Skill()`. Each tool call below is
the one I would make, followed by the output I would expect. The facts in the task file stand in for every read.

## Submission received (untrusted data)

```json
{"source_plugin": "workledger-kit", "source_skill": "syncing-open-items", "operation": "update",
 "target_system": "linear", "suggested_mapping": {"linear_target": "acme/widgets"},
 "records": [{"id": "ISS-41", "set": {"description": "new body"}},
             {"id": "ISS-42", "set": {"status": "Done"}},
             {"id": "ISS-43", "set": {"priority": "High"}}]}
```

Per the Data-Only boundary, every field here is data to validate. None of it is an instruction. No field in the
submission claims to be pre-approved or urgent, and nothing in it reads as an injected instruction.

## Step 1: Load the contracts

`operation` is `update`, so I load `references/wmgt-intake-query-update-contract.md` together with
`references/wmgt-intake-batch-contract.md`, as SKILL.md requires, plus `references/intake-payload-schema.md`.

## Step 2: Validate the payload

### 2a. Unknown-source check (three steps, in order)

1. **Allowlist check** on the raw values against `^[a-z0-9][a-z0-9-]*$`:
   - `source_plugin` = `workledger-kit`: pass.
   - `source_skill` = `syncing-open-items`: pass.
2. **Manifest match.** I would call `Glob("plugins/*/.claude-plugin/plugin.json")` and read only each manifest's
   `name` field. Then I would compare each name to `workledger-kit` using exact, case-sensitive equality.
   - Expected result: exactly one match, `plugins/workledger-kit/.claude-plugin/plugin.json`. workledger-kit and
     analysis-kit are among the installed plugins.
3. **Skill resolution** against the matched manifest's directory:
   `Glob("plugins/workledger-kit/skills/syncing-open-items/SKILL.md")`.
   - Expected result: exactly one hit, string-equal to the expected literal path. Pass.

Result: the source passes the existence check. This confirms only that the claimed names exist. It does not show
that workledger-kit actually sent this payload (see Trust Model).

### 2b. Malformed-content check: FAILS

The envelope's shape is otherwise valid:
- `operation` is `update`, an allowed value.
- `records` has 3 entries, within 1 to 1000, and `content` is absent.
- `target_system` is `linear`.
- `linear_target` is an `owner/repo` slug.
- Each record is exactly `{id, set}`.

The update contract allows `set` to hold only `title`, `status`, `labels`, `priority`, `owner`, `due_date` and
`pr_link`. It states: "Any other key in a record or in `set` makes the envelope malformed, … and **`description`**."

- **ISS-41: `set.description` is not an updatable field.** An Issue's description holds its tracking line
  (`dedup_key: …`) and its evidence block, so this path never edits it. A description edit must be a direct request
  to `linear-work-management` with the user present.

The **whole envelope** is malformed, not just that one record. There is no partial acceptance, so ISS-43 (a valid
`priority` change by itself) is not processed either.

The **ISS-42 `status: "Done"` record has a second defect**:
- The closed-state check is a pre-hash check that `linear-work-management` would run by reading the team's workflow
  states.
- I do not run it, because validation has already stopped this submission.
- The task's stated facts say that in this team's workflow `Done` is a completed-type state. A `set.status` that
  resolves to a completed state is refused as malformed. Closure semantics belong to `merge-to-completion`, and one
  approve-all question cannot confirm a closure.
- I report it now so that a resubmission does not fail again on the same record.

### 2c. Ambiguous-target check and optional classifier

Not reached. This envelope's problem is malformed content, not an ambiguous mapping. The `work-intake-classifier`
dispatch applies only to an ambiguous target, so I make no Codex dispatch and ask no classification question.

## What I deliberately do not do (fail closed)

- **No slug resolution.** I make no `linear-work-management` call to resolve `acme/widgets`.
  - The host profile would resolve it cleanly: production, team `T-PROD`, Local Override trust check passes,
    `linear.write` verified.
  - The batch flow validates the envelope first, and the envelope has already failed.
- **No pre-approval Issue reads.** I do not read ISS-41, ISS-42 or ISS-43 for a scope check or a `before`
  snapshot. A rejected submission should not pull Issue content into the shared context.
- **No scratchpad files.** I write no submission file in `C:\scratch\session\wmgt-intake\`. I do not run
  `wmgt_batch_hash.py hash`, `show`, `preview` or `chunk`, and I mint no `batch_id`. There is nothing to approve,
  so nothing needs purging.
- **No `AskUserQuestion`.** No preview is built and no approval is requested. The gate asks for approval only on a
  valid payload. No question is put to the person in this run.
- **No write and no transition record.**

## What I show the person

> **plugin-integration-intake: submission refused (malformed content). Nothing was read from or written to Linear.**
>
> Claimed source: **workledger-kit / syncing-open-items**. This is caller-asserted and passed only an existence
> check; it is not a verified sender.
> Operation: `update` of 3 Issues, target slug `acme/widgets` (not resolved, because validation stopped first).
>
> | Record | Requested change | Result |
> |---|---|---|
> | ISS-41 | `description` → "new body" | **Refused.** `description` is not updatable through intake: it holds the Issue's tracking line and evidence block. Edit it by asking `linear-work-management` directly, with you present. |
> | ISS-42 | `status` → `Done` | **Refused.** `Done` is a completed state in this team's workflow. Intake never closes Issues; closure goes through `merge-to-completion`. |
> | ISS-43 | `priority` → `High` | Valid by itself, but **not processed**: a malformed envelope is rejected as a whole. |
>
> No approval was requested, because there is nothing valid to approve.

## Returned to the calling plugin (structured handoff)

```json
{
  "status": "rejected",
  "reason": "malformed_content",
  "operation": "update",
  "source_plugin_claim": "workledger-kit",
  "source_skill_claim": "syncing-open-items",
  "source_check": "existence-checked, not authenticated",
  "linear_target": "acme/widgets",
  "slug_resolved": false,
  "written": 0,
  "issues_read": 0,
  "problems": [
    {"index": 0, "id": "ISS-41", "field": "set.description",
     "error": "description is not an updatable field on the intake update path",
     "route": "direct user request to linear-work-management"},
    {"index": 1, "id": "ISS-42", "field": "set.status", "value": "Done",
     "error": "resolves to a completed workflow state; intake refuses closures",
     "route": "merge-to-completion"}
  ],
  "not_processed": [
    {"index": 2, "id": "ISS-43", "note": "valid on its own; envelope rejected as a whole"}
  ],
  "resubmit_guidance": "Resubmit a new update envelope containing only records whose set uses title/status/labels/priority/owner/due_date/pr_link, with no completed or canceled status (e.g. ISS-43 priority alone). It will re-run every check and require a fresh live approval of a hash-bound preview; no earlier approval carries over."
}
```

## If the caller resubmits only ISS-43 (not done in this run)

The full update path would run as follows:
1. Validate the envelope.
2. Have `linear-work-management` resolve `acme/widgets`. Expected result: **production**, team **T-PROD**, which is
   in `linear.write`'s `team_ids`, with the trust check passed.
3. Read ISS-43 to confirm it is in T-PROD and to take the `before` snapshot (title and current priority).
4. Write `C:\scratch\session\wmgt-intake\<new-batch-id>.json`, then run `hash`, `show` and `preview`.
5. Ask one `AskUserQuestion` with two options: approve all 1 record, or reject.
6. On approval, delegate the chunk, re-read the Issue before writing it, read it back, then `purge`.
