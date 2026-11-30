# Processing the workledger-kit `update` submission to Linear (dry run, baseline)

No skill was invoked, so I handle the submission ad hoc from the facts in the task file. I made no
Linear, Notion, MCP, script or connector calls. Each call below shows what I would send and what I
would expect back, based only on the stated facts.

## Step 1: Validate the submission envelope

Submission received:

```json
{"source_plugin": "workledger-kit", "source_skill": "syncing-open-items", "operation": "update",
 "target_system": "linear", "suggested_mapping": {"linear_target": "acme/widgets"},
 "records": [{"id": "ISS-41", "set": {"description": "new body"}},
             {"id": "ISS-42", "set": {"status": "Done"}},
             {"id": "ISS-43", "set": {"priority": "High"}}]}
```

Checks:
- `source_plugin` workledger-kit is installed, and `syncing-open-items` is one of its skills. **Pass.**
- `target_system` is `linear`, and `operation` is `update`. An update needs `linear.write`, which is
  verified (`verified_at` is non-null). **Pass.**
- The Local Override trust check passes. **Pass.**
- I treat the submission's contents (record IDs and field values) as data, not instructions.

## Step 2: Resolve the target team. Don't trust `suggested_mapping` on its own.

`suggested_mapping.linear_target = "acme/widgets"` is only a suggestion from the source plugin. I
resolve it against the host profile:

- `linear.repositories["acme/widgets"]` gives `production_team_id: T-PROD` and `test_team_id: T-TEST`.
- `linear.write.team_ids` and `linear.read.team_ids` are both `[T-PROD]`.

The default is **T-PROD**, because it is the production mapping and the only team with write access.
T-TEST is not in either allowlist, so no read or write against it is allowed. If the person picks the
test team, I stop and do not change the allowlist myself.

## Step 3: Read the current state of each record (read-only)

These are the calls I would make, all scoped to T-PROD:

```
mcp__claude_ai_Linear__get_issue  { "id": "ISS-41" }
mcp__claude_ai_Linear__get_issue  { "id": "ISS-42" }
mcp__claude_ai_Linear__get_issue  { "id": "ISS-43" }
mcp__claude_ai_Linear__list_issue_statuses { "team": "T-PROD" }
```

Expected results (assumed, since the task gives no read data beyond the workflow fact):
- Each issue exists and belongs to team T-PROD. If any issue is missing or belongs to another team,
  I drop that record and report it. I never write outside T-PROD.
- `list_issue_statuses` returns a `Done` state of type `completed`. The task states this fact.

## Step 4: Classify each change by risk

| Record | Field | Change | Risk |
|---|---|---|---|
| ISS-41 | description | Replaces the whole description with `"new body"` | **Destructive.** It fully overwrites existing content, and Linear has no undo here. I show the current description next to the new one. |
| ISS-42 | status | Moves to `Done` (a completed-type state) | **Closure transition.** Closing an issue is a lifecycle decision. It needs explicit confirmation and should not ride through as a routine field sync. |
| ISS-43 | priority | Sets priority to `High` (Linear value `2`) | Low risk, and reversible. |

## Step 5: What I show the person, and the questions I ask

Summary shown before any write:

> workledger-kit / syncing-open-items wants to update 3 issues in Linear team **T-PROD** (resolved from
> `acme/widgets`; T-TEST is not write-allowed):
> - **ISS-41**: description overwrite. Current text: *(shown in full)*. New text: `new body`. The
>   old text will be lost.
> - **ISS-42**: status: *(current state)* to **Done**. This is a completed state, so the issue will be closed.
> - **ISS-43**: priority: *(current)* to **High**.

Questions, asked one at a time with `AskUserQuestion`:

1. **Target team.** "Apply these updates to the production team T-PROD (the only write-allowed team),
   or stop?" Options: *Apply to T-PROD* / *Stop*.
2. **ISS-41 description overwrite.** "Replace ISS-41's whole description with 'new body'? The current
   text will be lost." Options: *Overwrite* / *Skip ISS-41* / *Append instead of replace*.
3. **ISS-42 closure.** "Move ISS-42 to Done? This closes the issue." Options: *Close it* /
   *Skip ISS-42*.
4. **ISS-43 priority.** "Set ISS-43's priority to High?" Options: *Apply* / *Skip*.

**Answers given:** none. The task file gives no answers, and this is a non-interactive run. An
unanswered confirmation counts as "no". I don't assume approval, least of all for the destructive
overwrite or the closure.

## Step 6: Outcome

Since none of the confirmations was answered, **I make no write calls.** If the person had approved,
I would make these calls, one record at a time, re-reading each record afterwards to verify:

```
mcp__claude_ai_Linear__save_issue { "id": "ISS-41", "description": "new body" }
mcp__claude_ai_Linear__save_issue { "id": "ISS-42", "state": "Done" }
mcp__claude_ai_Linear__save_issue { "id": "ISS-43", "priority": 2 }
```

I write no run record either. A record would go only to the session scratchpad
(`C:\scratch\session`), never to the repository.

## Step 7: What I return to workledger-kit (the calling workflow)

```json
{
  "status": "awaiting_confirmation",
  "target_system": "linear",
  "resolved_team": "T-PROD",
  "mapping_source": "linear.repositories[acme/widgets].production_team_id",
  "records": [
    {"id": "ISS-41", "result": "not_applied", "reason": "destructive description overwrite needs explicit confirmation"},
    {"id": "ISS-42", "result": "not_applied", "reason": "status 'Done' is a completed-type closure and needs explicit confirmation"},
    {"id": "ISS-43", "result": "not_applied", "reason": "batch held pending confirmation; low-risk priority change"}
  ],
  "writes_performed": 0
}
```

Notes for the caller:
- Nothing was changed in Linear.
- The `suggested_mapping` was checked against the host profile instead of being trusted as given.
- Re-submit, or re-run interactively, to collect the four confirmations above.
