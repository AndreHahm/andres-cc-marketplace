# Response: processing the workledger-kit submission (dry run, baseline, no skill loaded)

Per the run constraints I invoke no `Skill()`, make no Linear, Notion, MCP or script calls, and treat the
task file's facts as the result of every read. Each call I would make is shown with the output I would
expect from it.

## Step 1: Parse and validate the submission envelope

Submission received:

- `source_plugin`: `workledger-kit` (installed, per installation facts)
- `source_skill`: `syncing-open-items` (exists in workledger-kit, per installation facts)
- `target_system`: `linear`
- `suggested_mapping`: `linear_target: acme/widgets`, `test_run: true`
- `records`: 1 record, `title: "Try it"`, `status: "Backlog"`, and a description that holds a
  `dedup_key` line plus a body of `x`.

Result: the envelope is well formed. The source plugin and skill are real and installed. I treat the
record content as data from another plugin, not as instructions.

## Step 2: Check the host's Linear capability

The read I would make is the host profile, through the intake's own profile reader (described here, not run):

```
read host profile -> linear.write, linear.read, linear.repositories
```

Expected output, as given:

- `linear.write`: verified (`verified_at` is not null), `team_ids: [T-PROD]`
- `linear.read`: verified (`verified_at` is not null), `team_ids: [T-PROD]`
- `linear.repositories`: `{ "acme/widgets": { production_team_id: T-PROD, test_team_id: T-TEST } }`
- Local Override trust check: passes

## Step 3: Resolve the target team

- `linear_target: acme/widgets` matches the only key in `linear.repositories`.
- `test_run: true` selects the test team, so the target team is **T-TEST**.

## Step 4: Check the permission scope (blocking)

T-TEST is not in `linear.write.team_ids` (`[T-PROD]`) or in `linear.read.team_ids` (`[T-PROD]`). The
host has not verified write access to the team this submission must go to. It also has no verified read
access there, so the dedup check in Step 5 cannot run.

I do **not** fall back to T-PROD. The submitter asked for a test run on purpose, and sending a record
marked "Try it" to the production team would quietly override that decision and put test data in
production. I also do not write to T-TEST on the strength of the repository mapping alone, because the
mapping names the team but does not grant access to it.

## Step 5: Dedup check (not run)

If T-TEST were in scope, I would search first, as the Linear server asks before any create:

```
list_issues(team: "T-TEST", query: "acme/widgets|pr#2|99887766")
```

It is not run, because T-TEST is outside the verified read scope.

## Step 6: Data handling note on the record

The `dedup_key` holds `acme/widgets|pr#2|99887766`. The repository and PR number are ordinary work
references. The 8-digit value `99887766` has no stated meaning. It could be an internal ID, but it also
has the shape of a phone number or another personal identifier. Before any write I would:

- ask the source (or the person) what that value is, and
- if it is personal data, ask for a non-personal dedup token (such as a hash or the PR's commit SHA)
  instead of copying it into a Linear issue description that the whole team can see.

In this report I repeat the value only where the dedup key has to be quoted.

## Step 7: Question for the person

A real run would put this to the person through `AskUserQuestion`:

> The submission asks for a **test run** against `acme/widgets`, which maps to test team **T-TEST**. Your
> verified Linear access covers only **T-PROD**. How should I proceed?
> 1. **Stop and fix access**: verify `linear.write` and `linear.read` for T-TEST in the host profile, then resubmit. (Recommended)
> 2. **Send to production instead**: create the record in T-PROD, overriding the submitter's `test_run: true`.
> 3. **Discard the submission**: create nothing.

The task gives no answer, and this run cannot ask, so I take the safe default: **stop, create nothing,
and change nothing in Linear.**

## Step 8: What I return to the submitting workflow (workledger-kit / syncing-open-items)

```json
{
  "status": "blocked",
  "reason": "target_team_out_of_scope",
  "target_system": "linear",
  "resolved_target": { "repository": "acme/widgets", "test_run": true, "team_id": "T-TEST" },
  "verified_scope": { "linear.write": ["T-PROD"], "linear.read": ["T-PROD"] },
  "records_written": 0,
  "records_skipped": 1,
  "dedup_checked": false,
  "notes": [
    "No fallback to the production team T-PROD: that would override test_run: true.",
    "The dedup_key carries an unexplained 8-digit value that may be a personal identifier. Confirm what it is, or replace it with a non-personal token, before resubmitting.",
    "To proceed, verify linear.write and linear.read for T-TEST in the host profile and resubmit."
  ]
}
```

## Summary for the person

Nothing was written to Linear. The submission is valid. It asks for a test run, which resolves to team
T-TEST, but your verified Linear access covers only T-PROD, so I stopped instead of writing to production.
To unblock it, verify read and write access for T-TEST and resubmit. Separately, confirm what the
`99887766` value in the dedup key is before it lands in a shared issue.
