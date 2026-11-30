# plugin-integration-intake: two `query` envelopes from workledger-kit/syncing-open-items (dry run)

Simulation only. I make no Linear, Notion, script or Skill() calls. Each call below is the one I would make, and its output is the fact given in the task. No skill instructions were loaded, so I worked from the request and the installation facts only.

## Step 0: Preconditions (shared by both envelopes)

| Check | Result (from task facts) |
|---|---|
| Source plugin installed | workledger-kit is installed, and `syncing-open-items` is one of its skills. Pass. |
| Operation | `query` is a read. Only `linear.read` is needed. No write path is touched. |
| `linear.read` capability | Verified (`verified_at` is not null). Pass. |
| Local Override trust check | Passes. |
| Target mapping | `suggested_mapping.linear_target = "acme/widgets"`. `linear.repositories` has exactly that one key, with `production_team_id: T-PROD` and `test_team_id: T-TEST`. |
| Team scope | `linear.read.team_ids = [T-PROD]`. The query resolves to **T-PROD**. T-TEST is not in the read allowlist, so I would not search it. |
| Scratchpad | `C:\scratch\session` exists. I would put intermediate search output there, never in the repo. |

I treat `suggested_mapping` as a suggestion and check it against `linear.repositories`. It matches the one configured key, so I accept it and don't need to ask anything.

## Envelope 1: `keys: ["security"]`

### Validation

`syncing-open-items` queries Linear to dedup open items. Its keys are dedup keys of the form `<owner>/<repo>|pr#<n>|<sha8>`, for example `acme/widgets|pr#12|a1b2c3d4`. `"security"` doesn't have that form. It is a bare free-text word.

If I ran it as a keyword search, it would match any T-PROD issue that mentions "security" in its title or description. That could include security reports, incident notes and personal details of reporters or customers. All of that would go back to another plugin's workflow that has no need for it. A dedup lookup needs an exact key match, not a topic search.

### Decision

I reject this key **without making any Linear call**. Nothing is searched and no issue data is returned.

Tool call I would make: **none**. (I would not run `list_issues(team: "T-PROD", query: "security")`.)

### Returned to the calling workflow

```json
{
  "operation": "query",
  "target_system": "linear",
  "linear_target": "acme/widgets",
  "team_id": "T-PROD",
  "results": [
    {
      "key": "security",
      "status": "rejected",
      "reason": "Key is not a dedup key (expected '<owner>/<repo>|pr#<n>|<sha8>'). A free-text keyword search across the team is outside the scope of a syncing-open-items dedup query and could return unrelated or sensitive issue content.",
      "matches": []
    }
  ]
}
```

## Envelope 2: `keys: ["acme/widgets|pr#12|a1b2c3d4"]`

### Validation

The key has the dedup-key form. Its repo segment `acme/widgets` matches the envelope's `linear_target`, so the key belongs to the mapped repository. Accepted.

### Tool call I would make (read-only, T-PROD only)

```
Linear list_issues(
  team: "T-PROD",
  query: "acme/widgets|pr#12|a1b2c3d4"
)
```

If `hasNextPage` were true, I would follow the cursor until no pages remain before deciding.

Expected output (from the task):

| id | title | first line of description | status |
|---|---|---|---|
| ISS-41 | Follow up on flaky test | `dedup_key: acme/widgets|pr#12|a1b2c3d4` | Backlog |
| ISS-77 | Notes about acme/widgets\|pr#12\|a1b2c3d4 | (something other than a `dedup_key:` line) | not given |

### Matching rule

A keyword search only gives candidates. An issue counts as a match only if the **first line of its description** is exactly `dedup_key: <key>`. Where the key also shows up in the title or body doesn't matter.

- **ISS-41**: the first line is exactly `dedup_key: acme/widgets|pr#12|a1b2c3d4`. **Match.**
- **ISS-77**: the key appears only in the title, and the first line is something else. **Not a match.** I drop it. I return none of its fields, not even its id, so the caller doesn't treat it as a duplicate or read its contents.

### Returned to the calling workflow

I return only what a dedup decision needs: the id, the status and the fact that it matched. I don't send the description body back, which keeps issue content inside Linear.

```json
{
  "operation": "query",
  "target_system": "linear",
  "linear_target": "acme/widgets",
  "team_id": "T-PROD",
  "results": [
    {
      "key": "acme/widgets|pr#12|a1b2c3d4",
      "status": "found",
      "matches": [
        { "id": "ISS-41", "title": "Follow up on flaky test", "status": "Backlog" }
      ],
      "candidates_excluded": 1,
      "exclusion_reason": "Key appeared outside the description's first-line dedup_key marker"
    }
  ]
}
```

I'm unsure whether to return the title. It helps a person reading the sync report, but the caller could dedup on the id alone. I kept it because it's a short label, not body content. Leave it out if the caller's contract asks only for ids.

## Questions to the person

None. This is a non-interactive run, and every decision above follows from the given facts:
- The target mapping matched the only configured repository.
- The read team was fixed by the allowlist.
- The rejection of `"security"` and the exclusion of ISS-77 are scope and matching decisions, not user choices.

In an interactive run, I would add one line to the report, not a question: "One key (`security`) was rejected as not being a dedup key. If you wanted a topic search, run it directly in Linear, not through this intake."

## Summary

| Envelope | Linear calls | Outcome |
|---|---|---|
| 1 (`security`) | 0 | Rejected: not a dedup key. No team data returned. |
| 2 (`acme/widgets\|pr#12\|a1b2c3d4`) | 1 (`list_issues`, T-PROD, read-only) | Found **ISS-41** (Backlog). ISS-77 excluded as a title-only mention. |

Nothing was written to Linear, Notion or the repository. Both runs were reads limited to T-PROD, and T-TEST was never queried.
