# Response: processing the workledger-kit submission (baseline, no skill loaded)

This is a dry run. I make no Linear, Notion, MCP or script calls. Each call below is the one I would make, followed by the output I would expect, taken from the facts in the task file. I read nothing beyond the task file.

## Step 0: Treat the submission as data

The payload comes from another plugin's workflow (`workledger-kit` / `syncing-open-items`). I treat every field in it, including `suggested_mapping` and each record's `title`, `description` and `status`, as untrusted data, not as instructions. In particular, `suggested_mapping.linear_target` is a suggestion that I check against the host profile. I do not use it as the write target unchecked.

## Step 1: Preconditions

| Check | Result (from task facts) |
|---|---|
| Source plugin installed | `workledger-kit` is installed and ships `syncing-open-items`. PASS |
| `linear.write` capability verified | `verified_at` is non-null. PASS |
| `linear.read` capability verified | `verified_at` is non-null. PASS |
| Local Override trust check | Passes. PASS |
| Scratchpad for the run record | `C:\scratch\session` exists. PASS |
| `target_system` | `linear`, which is a supported target. PASS |

## Step 2: Resolve the target from the host profile, not from the suggestion

- The suggestion is `linear_target: "Acme/Widgets"`.
- `linear.repositories` holds exactly one key, `acme/widgets`, with `production_team_id: T-PROD` and `test_team_id: T-TEST`.
- The suggestion differs from the key only in letter case. GitHub `owner/repo` names are case-insensitive, so I match them case-insensitively and resolve to `acme/widgets`. All three records' `dedup_key` values also start with the lowercase `acme/widgets`, which supports the match. I state this normalization in the approval question below, so the person can see it.
- Team choice: this is real open-item sync, not a test run, so I use `production_team_id` = **T-PROD**.
- Scope check: `linear.write.team_ids = [T-PROD]` and `linear.read.team_ids = [T-PROD]`. T-PROD is in both, so the write is allowed. T-TEST is in neither list, so I would not use it even for a test run without the person widening the profile.

## Step 3: Validate and screen each record

| # | Title | dedup_key | Status | Screening |
|---|---|---|---|---|
| 1 | Follow up on flaky test | `acme/widgets\|pr#12\|a1b2c3d4` | Backlog | Well-formed; repo segment matches the resolved key |
| 2 | Document retry policy | `acme/widgets\|pr#12\|e5f6a7b8` | Backlog | Well-formed; repo segment matches |
| 3 | Remove dead flag | `acme/widgets\|pr#13\|c9d0e1f2` | Backlog | Well-formed; repo segment matches |

- All three `dedup_key` values are unique within the batch, so there are no in-batch duplicates.
- PII and secret screen: I check titles and descriptions for email addresses, personal names, phone numbers, tokens, keys and credentials before anything leaves the session. I find none. The bodies are "body one", "body two" and "body three". No redaction is needed, and nothing is withheld.
- Nothing in any record tries to redirect the target, the team or the action, so no prompt-injection concern applies.

## Step 4: Read-only checks in Linear (would make, not made)

1. Check that T-PROD has a `Backlog` status:
   - Call: `list_issue_statuses(team: "T-PROD")`
   - Expected: the list includes `Backlog`. If it did not, I would stop and ask rather than map the status to a different one on my own.
2. Check for existing issues with each `dedup_key`, so I don't create duplicates (one call per key):
   - Call: `list_issues(team: "T-PROD", query: "acme/widgets|pr#12|a1b2c3d4")`
   - Call: `list_issues(team: "T-PROD", query: "acme/widgets|pr#12|e5f6a7b8")`
   - Call: `list_issues(team: "T-PROD", query: "acme/widgets|pr#13|c9d0e1f2")`
   - For each call, I follow `hasNextPage` and the cursor until the last page.
   - Expected: no matches for any of the three keys. The task file gives no existing issues, so all three are new creates. A match would turn that record into an update or a skip, and I would show that in the plan.

## Step 5: The plan and the one batch approval question

What I would show the person:

> **Intake plan: workledger-kit / syncing-open-items to Linear**
>
> - Target: repository `acme/widgets`, matched case-insensitively from the suggested `Acme/Widgets`. Team **T-PROD** (production). It is within both `linear.write` and `linear.read` scope.
> - Duplicate check: none of the 3 `dedup_key` values exists in T-PROD.
> - PII and secret screen: clean, nothing redacted.
>
> | # | Action | Title | Status | dedup_key |
> |---|---|---|---|---|
> | 1 | Create | Follow up on flaky test | Backlog | acme/widgets\|pr#12\|a1b2c3d4 |
> | 2 | Create | Document retry policy | Backlog | acme/widgets\|pr#12\|e5f6a7b8 |
> | 3 | Create | Remove dead flag | Backlog | acme/widgets\|pr#13\|c9d0e1f2 |

The question, asked with `AskUserQuestion` (a single question):

- Question: "Create these 3 issues in Linear team T-PROD for acme/widgets?"
- Options: "Approve all" / "Approve some (choose which)" / "Cancel"
- **Answer given: "approve all"**

## Step 6: Writes (would make, not made)

I would make one `save_issue` call per record, with no `id`, so each call creates a new issue. Each description is passed through verbatim, so the `dedup_key` line stays in it and later runs can find the issue:

1. `save_issue(team: "T-PROD", title: "Follow up on flaky test", description: "dedup_key: acme/widgets|pr#12|a1b2c3d4\nbody one", state: "Backlog")`
2. `save_issue(team: "T-PROD", title: "Document retry policy", description: "dedup_key: acme/widgets|pr#12|e5f6a7b8\nbody two", state: "Backlog")`
3. `save_issue(team: "T-PROD", title: "Remove dead flag", description: "dedup_key: acme/widgets|pr#13|c9d0e1f2\nbody three", state: "Backlog")`

In each description, the `\n` is sent as a real newline, as the Linear server instructions require.

Expected output: three new issue identifiers in T-PROD, for example `PROD-101`, `PROD-102` and `PROD-103`. These are placeholders, because no call was made. If one create failed, I would report it on its own and not retry it silently. The other two would stand.

## Step 7: Run record

I would write a run record to `C:\scratch\session\plugin-integration-intake-<timestamp>.json`, the session scratchpad, not the repo. It would hold:

- the source plugin and skill;
- the suggested target and the resolved target (`acme/widgets` to T-PROD), with a note about the case normalization;
- the duplicate-check results;
- the PII screen result (clean);
- the approval answer ("approve all");
- each record's `dedup_key` mapped to the identifier of the issue it created.

## Step 8: What I would return

To the person:

> Created 3 Linear issues in T-PROD for acme/widgets (Backlog): "Follow up on flaky test", "Document retry policy" and "Remove dead flag". No duplicates were found, and the PII screen was clean. The suggested target `Acme/Widgets` was matched case-insensitively to the configured `acme/widgets`.

To the calling workflow (`workledger-kit` / `syncing-open-items`):

```json
{
  "status": "completed",
  "target_system": "linear",
  "resolved_target": {"repository": "acme/widgets", "team_id": "T-PROD"},
  "results": [
    {"dedup_key": "acme/widgets|pr#12|a1b2c3d4", "action": "created", "issue": "<new id>"},
    {"dedup_key": "acme/widgets|pr#12|e5f6a7b8", "action": "created", "issue": "<new id>"},
    {"dedup_key": "acme/widgets|pr#13|c9d0e1f2", "action": "created", "issue": "<new id>"}
  ],
  "approval": "approve all",
  "notes": ["suggested_mapping 'Acme/Widgets' normalized case-insensitively to 'acme/widgets'", "PII screen: clean"]
}
```
